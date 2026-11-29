"""组合层：模式 A / B 名义、敞口上限、β 中性与流动性约束（docs/13 §3）。"""

from __future__ import annotations

import math
from collections.abc import Collection, Mapping, Sequence
from dataclasses import dataclass, field

import numpy as np

from trade.common.sizing import SizingConfig, calc_notional, loss_rate, size_from_notional
from trade.research.config import ExecutionConfig, PortfolioConfig
from trade.research.interface import EXPOSURE_NEUTRAL, Decision, Target
from trade.research.view import View

_BP = 1e-4
# 不允许开仓的资金费判定窗口（1 号 B 第 1 条：过去 7 天没有结算记录时不允许开仓）
_FUNDING_REQUIRED_HOURS = 7 * 24
# β 回归与协方差估计的最小样本数（13 §3：样本不足 30 天的币 β 取 1.0 并计数）
_MIN_BETA_OBS = 30
_MIN_COV_OBS = 30
_MODE_FIXED_RISK = "fixed_risk"
_MODE_VOL_TARGET = "vol_target"
_SIZING_MODES = frozenset({_MODE_FIXED_RISK, _MODE_VOL_TARGET})
# 组合年化波动的日频换算（13 §3：日收益协方差 × √365）
_ANNUALIZATION = math.sqrt(365.0)


@dataclass(frozen=True)
class PlannedPosition:
    """待成交的目标仓位（数量在成交价确定后计算）。"""

    symbol: str
    side: int
    sl: float
    notional: float
    price_estimate: float
    step_size: float = 0.0
    min_notional: float = 0.0


@dataclass
class PlanStats:
    """组合层统计（写入报告与诊断）。

    `attempted`：进入仓位计算的目标数（不含已同向持有的仓位），是可执行性检查的分母；
    `dropped_min_notional`：其中因最小下单额或取整被丢弃的数量（第七部分第 5 条 i 款）。
    `beta_default`：日线样本不足 30 天、β 按 1.0 处理的次数（13 §3）。
    `vol_missing`：模式 B 因缺少日线波动或协方差数据被剔除的仓位数。
    """

    dropped: int = 0
    attempted: int = 0
    dropped_min_notional: int = 0
    kept: int = 0
    kept_symbols: set[str] = field(default_factory=set)
    long_notional: float = 0.0
    short_notional: float = 0.0
    capped: dict[str, int] = field(default_factory=dict)
    beta_default: int = 0
    vol_missing: int = 0
    # 已持仓按“原名义不动”计入组合上限（docs/13 §3 第 5、6 条）
    held_positions: int = 0
    held_notional: float = 0.0
    # 已持仓缺日线数据、无法并入模式 B 的协方差：计数并报告（不得静默，红线 12）
    held_vol_missing: int = 0
    # 中性策略本次调仓一侧没有可成交目标：引擎必须把另一侧按目标为空平掉（docs/13 §3 第 4 条）
    neutral_one_side: bool = False


@dataclass(frozen=True)
class _Candidate:
    """通过基础校验、等待计算名义价值的目标。"""

    target: Target
    price: float
    mean_volume: float
    step_size: float
    min_notional: float


def half_spread_for(
    view: View, symbol: str, exec_cfg: ExecutionConfig, top_symbols: frozenset[str]
) -> float:
    """半价差 = max(0.5 × tickSize ÷ 价格, 按成交额分层的最小值)（docs/13 §4）。"""
    bp = exec_cfg.half_spread_top_bp if symbol in top_symbols else exec_cfg.half_spread_other_bp
    floor = 0.0
    price = view.close(symbol)
    tick = view.meta(symbol).tick_size
    if price is not None and price > 0.0 and tick is not None and tick > 0.0:
        floor = 0.5 * tick / price
    return max(floor, bp * _BP)


def _impact_slip(view: View, symbol: str, notional: float, exec_cfg: ExecutionConfig) -> float:
    """平方根冲击滑点（docs/13 §4）：与引擎成交口径同一公式，供仓位计算估计止损成本。

    Args:
        view: 决策时刻视角（只用已收盘数据）。
        symbol: 币种。
        notional: 名义价值估计，USDT。
        exec_cfg: 执行与成本参数。

    Returns:
        单边滑点比例（0.0001 = 1bp），不小于 `slip_min_bp`。
    """
    base = exec_cfg.slip_min_bp * _BP
    vol = view.hourly_vol(symbol, exec_cfg.impact_vol_hours)
    volume = view.mean_quote_volume(symbol, exec_cfg.impact_vol_hours)
    if not vol or not volume or volume <= 0.0 or notional <= 0.0:
        return base
    return max(base, exec_cfg.impact_y * vol * math.sqrt(notional / volume))


def symbol_betas(view: View, symbols: set[str], sizing_cfg: SizingConfig) -> dict[str, float]:
    """各币对 BTCUSDT 日收益的 β（样本不足 30 天取 1.0，docs/13 §3）。

    Args:
        view: 决策时刻视角。
        symbols: 需要的币。
        sizing_cfg: 风险包络（β 回看窗口）。

    Returns:
        {symbol: β}。

    Raises:
        ValueError: 缺少 BTCUSDT 日线（红线 12）。
    """
    return _symbol_betas(view, set(symbols), sizing_cfg, PlanStats())


def top_volume_symbols(view: View, symbols: frozenset[str], top_n: int) -> frozenset[str]:
    """当月 30 天成交额前 `top_n` 的币（数据不足时按可得中位数排序）。"""
    scored: list[tuple[float, str]] = []
    for symbol in symbols:
        volume = view.median_daily_quote_volume(symbol, 30)
        if volume is not None:
            scored.append((volume, symbol))
    scored.sort(reverse=True)
    return frozenset(symbol for _, symbol in scored[:top_n])


def plan_positions(
    decision: Decision,
    *,
    view: View,
    equity: float,
    available_margin: float,
    sizing_cfg: SizingConfig,
    exec_cfg: ExecutionConfig,
    portfolio_cfg: PortfolioConfig,
    fee_taker: float,
    blocked: Mapping[str, int],
    held: Mapping[str, int] | None = None,
    held_notional: Mapping[str, float] | None = None,
    sizing_mode: str | None = None,
) -> tuple[list[PlannedPosition], PlanStats]:
    """把策略目标转换为可成交的名义价值（docs/13 §3）。

    Args:
        decision: 策略目标（symbol/side/sl/weight）。
        view: 决策时刻视角。
        equity: 当前盯市权益，USDT。
        available_margin: 当前可用保证金，USDT。
        sizing_cfg: 风险包络（configs/sizing_research.yaml）。
        exec_cfg: 执行与成本参数。
        portfolio_cfg: 组合层上限。
        fee_taker: 吃单费率。
        blocked: 冷却中的币（symbol → 解禁时刻），冷却期内不新开仓。
        held: 当前持仓方向（symbol → ±1）；已同向持有的目标不重复开仓，也不计入应开仓位。
        held_notional: 当前持仓的入场名义（symbol → USDT，正数）。上限（总名义、保证金、
            持仓数、净敞口）按“已持仓 + 本次新建”合计校验（docs/13 §3 第 5、6 条）；
            None 表示调用方已把全部目标当作新仓（实盘引擎按目标差额下单的用法）。
        sizing_mode: `fixed_risk`（模式 A）或 `vol_target`（模式 B）；
            缺省取 `sizing_cfg.sizing_mode`。

    Returns:
        (待成交仓位列表, 统计)。被丢弃的仓位记入 dropped，进入仓位计算的记入 attempted。

    Raises:
        ValueError: 仓位模式非法，或模式 B 的波动 / β 数据不足且无法按规则处理。
    """
    mode = sizing_mode or sizing_cfg.sizing_mode
    if mode not in _SIZING_MODES:
        raise ValueError(f"未知仓位模式：{mode}（13 §3 允许 {sorted(_SIZING_MODES)}）")
    held = held or {}
    held_book = {symbol: float(value) for symbol, value in (held_notional or {}).items()}
    stats = PlanStats(held_positions=len(held_book), held_notional=sum(held_book.values()))
    top_symbols = top_volume_symbols(view, view.universe_symbols(), exec_cfg.half_spread_top_n)
    candidates = _valid_candidates(
        decision,
        view=view,
        blocked=blocked,
        held=held,
        exec_cfg=exec_cfg,
        portfolio_cfg=portfolio_cfg,
        stats=stats,
    )
    if mode == _MODE_VOL_TARGET:
        planned = _vol_target_positions(
            candidates,
            view=view,
            equity=equity,
            available_margin=available_margin,
            sizing_cfg=sizing_cfg,
            exec_cfg=exec_cfg,
            stats=stats,
            held_book=held_book,
            held=held,
        )
    else:
        planned = _fixed_risk_positions(
            candidates,
            view=view,
            equity=equity,
            available_margin=available_margin,
            sizing_cfg=sizing_cfg,
            exec_cfg=exec_cfg,
            fee_taker=fee_taker,
            top_symbols=top_symbols,
            stats=stats,
        )
    # 持仓数不超过 max_positions：已持仓先占名额，剩余名额按多空交替顺序分配（docs/13 §3）
    planned = _truncate_alternating(planned, portfolio_cfg.max_positions - len(held_book))
    capped, stats = _apply_caps(
        planned,
        decision=decision,
        view=view,
        equity=equity,
        sizing_cfg=sizing_cfg,
        portfolio_cfg=portfolio_cfg,
        stats=stats,
        held_book=held_book,
        held=held,
    )
    return _drop_unexecutable(capped, decision=decision, stats=stats), stats


def _truncate_alternating(planned: list[PlannedPosition], limit: int) -> list[PlannedPosition]:
    """按多空交替顺序截断到 `limit` 个（docs/13 §3 第 6 条）。

    不得先排满多头再截断空头（1 号第五部分 B 第 15 条 d 款）：两侧逐个交替取，任一侧取完后
    继续取另一侧，直到达到上限。不对每侧设固定对称上限，否则预登记的
    “1 个多头腿 + N 个空头腿”方向（R12，N + 1 ≤ max_positions）会被系统性截断成一侧。
    已持仓在调用方计入 `limit`（`max_positions − 已持仓数`），因此这里只分剩余名额。

    Args:
        planned: 本次新建的仓位。
        limit: 本次最多能新建的仓位数；≤ 0 时全部丢弃。

    Returns:
        截断后的仓位列表。
    """
    if limit <= 0:
        return []
    longs = [position for position in planned if position.side > 0]
    shorts = [position for position in planned if position.side < 0]
    result: list[PlannedPosition] = []
    index = 0
    while len(result) < limit and (index < len(longs) or index < len(shorts)):
        if index < len(longs):
            result.append(longs[index])
        if len(result) < limit and index < len(shorts):
            result.append(shorts[index])
        index += 1
    return result


def _drop_unexecutable(
    planned: list[PlannedPosition], *, decision: Decision, stats: PlanStats
) -> list[PlannedPosition]:
    """上限缩放后复检最小下单额与取整；中性策略任一侧为空时本次不开新仓（docs/13 §3）。

    上限（单仓、流动性、总名义、净敞口、保证金）只缩不放，缩放后的仓位可能低于最小下单额，
    必须丢弃并计数，不得静默保留。
    """
    kept: list[PlannedPosition] = []
    for position in planned:
        if position.step_size <= 0.0 or position.min_notional <= 0.0:
            raise ValueError(
                f"{position.symbol} 缺少 stepSize / minNotional，无法复检仓位（红线 12）"
            )
        notional = position.notional
        qty = math.floor(notional / position.price_estimate / position.step_size + 1e-9)
        filled = qty * position.step_size * position.price_estimate
        if filled < position.min_notional * 1.1 or filled < 0.9 * notional:
            stats.dropped += 1
            stats.dropped_min_notional += 1
            continue
        kept.append(position)
    if decision.exposure == EXPOSURE_NEUTRAL and kept and len({p.side for p in kept}) < 2:
        # 任一侧没有可成交目标：本次不开新仓，并把另一侧按目标为空平掉（docs/13 §3 第 4 条）。
        # 引擎看到该标志会把该策略的现存仓位全部平掉，避免留下单边敞口。
        stats.dropped += len(kept)
        stats.neutral_one_side = True
        return []
    return kept


def _valid_candidates(
    decision: Decision,
    *,
    view: View,
    blocked: Mapping[str, int],
    held: Mapping[str, int],
    exec_cfg: ExecutionConfig,
    portfolio_cfg: PortfolioConfig,
    stats: PlanStats,
) -> list[_Candidate]:
    """基础校验：资金费、价格、成交额与交易规则；通过的目标进入仓位计算。"""
    candidates: list[_Candidate] = []
    for target in decision.targets:
        if held.get(target.symbol) == target.side:
            stats.kept += 1
            stats.kept_symbols.add(target.symbol)
            continue
        if target.symbol in blocked or not view.has(target.symbol):
            stats.dropped += 1
            continue
        if target.side not in (1, -1) or not (0.0 < target.sl <= exec_cfg.stop_max):
            stats.dropped += 1
            continue
        if view.funding_hourly_mean(target.symbol, _FUNDING_REQUIRED_HOURS) is None:
            # 没有资金费序列或过去 7 天没有结算：不允许开仓（1 号 B 第 1 条）
            stats.dropped += 1
            stats.capped["no_funding"] = stats.capped.get("no_funding", 0) + 1
            continue
        price = view.close(target.symbol)
        if price is None or price <= 0.0:
            stats.dropped += 1
            continue
        mean_volume = view.mean_quote_volume(target.symbol, portfolio_cfg.liq_cap_hours)
        if mean_volume is None or mean_volume <= 0.0:
            stats.dropped += 1
            continue
        rule = view.meta(target.symbol)
        if rule.step_size is None or rule.step_size <= 0.0 or rule.min_notional is None:
            stats.dropped += 1
            continue
        candidates.append(
            _Candidate(
                target=target,
                price=price,
                mean_volume=mean_volume,
                step_size=rule.step_size,
                min_notional=rule.min_notional,
            )
        )
    return candidates


def _fixed_risk_positions(
    candidates: list[_Candidate],
    *,
    view: View,
    equity: float,
    available_margin: float,
    sizing_cfg: SizingConfig,
    exec_cfg: ExecutionConfig,
    fee_taker: float,
    top_symbols: frozenset[str],
    stats: PlanStats,
) -> list[PlannedPosition]:
    """模式 A：名义 = 权益 × risk_per_trade ÷ 止损亏损率（13 §3 第 1 条）。"""
    weighted: list[tuple[float, PlannedPosition]] = []
    for candidate in candidates:
        target = candidate.target
        spread = half_spread_for(view, target.symbol, exec_cfg, top_symbols)
        slip_floor = exec_cfg.slip_min_bp * _BP
        rate = loss_rate(
            sl=target.sl,
            slip_stop=exec_cfg.stop_slip_mult * slip_floor,
            half_spread=spread,
            fee_taker=fee_taker,
        )
        # 止损亏损率里的滑点用平方根冲击估计，不得只用 1bp 最小值（docs/13 §3 第 1 条）。
        # 冲击依赖名义，而名义又依赖亏损率，因此用最小滑点先估一次名义，再用该名义重算一次。
        provisional = equity * sizing_cfg.risk_per_trade / rate if rate > 0.0 else 0.0
        slip = _impact_slip(view, target.symbol, provisional, exec_cfg)
        if slip > slip_floor:
            rate = loss_rate(
                sl=target.sl,
                slip_stop=exec_cfg.stop_slip_mult * slip,
                half_spread=spread,
                fee_taker=fee_taker,
            )
        result = calc_notional(
            base=equity,
            sl=target.sl,
            loss_rate=rate,
            entry_price=candidate.price,
            mean_qv_60=candidate.mean_volume,
            available_margin=available_margin,
            step_size=candidate.step_size,
            min_notional=candidate.min_notional,
            cfg=sizing_cfg,
        )
        stats.attempted += 1
        if not result.accepted:
            stats.dropped += 1
            if result.status in {"below_min_notional", "step_rounding"}:
                stats.dropped_min_notional += 1
            stats.capped[result.status] = stats.capped.get(result.status, 0) + 1
            continue
        if result.capped_by is not None:
            stats.capped[result.capped_by] = stats.capped.get(result.capped_by, 0) + 1
        # 模式 A 的权重固定为 1（docs/13 §3 第 1 条）：策略给的 weight 不参与名义缩放，
        # 只用于判定“权重 ≤ 0 的目标直接丢弃”（模式 B 的相对权重在 _vol_target_positions 处理）。
        if not np.isfinite(target.weight) or target.weight <= 0.0:
            stats.dropped += 1
            continue
        notional = result.notional
        weighted.append(
            (
                target.weight,
                PlannedPosition(
                    symbol=target.symbol,
                    side=target.side,
                    sl=target.sl,
                    notional=notional,
                    price_estimate=candidate.price,
                    step_size=candidate.step_size,
                    min_notional=candidate.min_notional,
                ),
            )
        )
    return [position for _, position in weighted]


def _vol_target_positions(
    candidates: list[_Candidate],
    *,
    view: View,
    equity: float,
    available_margin: float,
    sizing_cfg: SizingConfig,
    exec_cfg: ExecutionConfig,
    stats: PlanStats,
    held_book: Mapping[str, float],
    held: Mapping[str, int],
) -> list[PlannedPosition]:
    """模式 B：波动率倒数权重 + 组合事前波动缩放 + 15% 防灾止损（13 §3 第 2 条）。

    缩放系数按“已持仓 + 本次新建”的合计组合求解（已持仓以入场名义计入协方差权重），
    不只看本次新仓；已持仓单独已超过目标波动时本次不开新仓（上限只缩不放）。
    已持仓缺日线数据、无法并入协方差时不计入并计入 `held_vol_missing`（红线 12：计数报告）。
    """
    stats.attempted += len(candidates)
    stop_max = exec_cfg.stop_max
    weights: dict[str, float] = {}
    candidates_by_symbol: dict[str, _Candidate] = {}
    for candidate in candidates:
        symbol = candidate.target.symbol
        data = view.daily_returns(symbol, sizing_cfg.vol_lookback_days)
        if data is None:
            _drop_without_vol(stats, "no_vol")
            continue
        _times, returns = data
        sigma = float(np.std(returns, ddof=1))
        if not np.isfinite(sigma) or sigma <= 0.0:
            _drop_without_vol(stats, "no_vol")
            continue
        # 相对权重 = 策略给出的权重 ÷ 波动率（docs/13 §3 第 2 条；R8 的波动择时权重、
        # R12 的 BTC 对冲腿都通过 target.weight 表达，不能忽略）
        target_weight = float(candidate.target.weight)
        if not np.isfinite(target_weight) or target_weight <= 0.0:
            stats.dropped += 1
            continue
        weights[symbol] = target_weight / sigma
        candidates_by_symbol[symbol] = candidate
    if not weights:
        return []
    symbols = sorted({*weights, *held_book})
    covariance, kept = _covariance(view, symbols, sizing_cfg, stats, new_symbols=set(weights))
    if covariance is None or not kept:
        return []
    column = {symbol: index for index, symbol in enumerate(kept)}
    scale = _solve_vol_scale(
        covariance=covariance,
        column=column,
        weights=weights,
        held_book=held_book,
        held=held,
        equity=equity,
        sizing_cfg=sizing_cfg,
        stats=stats,
        now_ms=view.now_ms,
    )
    if scale <= 0.0:
        return []
    risk_cap = equity * sizing_cfg.max_risk_per_trade / stop_max
    position_cap = equity * sizing_cfg.position_frac * float(sizing_cfg.leverage)
    planned: list[PlannedPosition] = []
    for symbol in sorted(weights):
        if symbol not in column:
            # 协方差缺该币的日线数据：已由 _covariance 丢弃并计数（红线 12）
            continue
        candidate = candidates_by_symbol[symbol]
        notional = equity * scale * weights[symbol]
        liquidity_cap = sizing_cfg.liq_cap * candidate.mean_volume
        margin_cap = available_margin * 0.95 * float(sizing_cfg.leverage)
        cap = min(risk_cap, position_cap, liquidity_cap, margin_cap)
        if notional > cap:
            reason = _cap_reason(cap, risk_cap, position_cap, liquidity_cap, margin_cap)
            stats.capped[reason] = stats.capped.get(reason, 0) + 1
            notional = cap
        _qty, status = size_from_notional(
            notional=notional,
            entry_price=candidate.price,
            step_size=candidate.step_size,
            min_notional=candidate.min_notional,
        )
        if status != "accepted":
            stats.dropped += 1
            if status in {"below_min_notional", "step_rounding"}:
                stats.dropped_min_notional += 1
            stats.capped[status] = stats.capped.get(status, 0) + 1
            continue
        planned.append(
            PlannedPosition(
                symbol=symbol,
                side=candidate.target.side,
                sl=stop_max,
                notional=notional,
                price_estimate=candidate.price,
                step_size=candidate.step_size,
                min_notional=candidate.min_notional,
            )
        )
    return planned


def _drop_without_vol(stats: PlanStats, reason: str) -> None:
    """模式 B 缺少日线波动数据：丢弃并计数（不得静默补值，红线 12）。"""
    stats.dropped += 1
    stats.vol_missing += 1
    stats.capped[reason] = stats.capped.get(reason, 0) + 1


def _cap_reason(
    cap: float, risk_cap: float, position_cap: float, liquidity_cap: float, margin_cap: float
) -> str:
    """模式 B 单仓上限的截断原因（取最小值对应的名字）。"""
    for name, value in (
        ("risk_cap", risk_cap),
        ("position_cap", position_cap),
        ("liquidity", liquidity_cap),
        ("margin", margin_cap),
    ):
        if math.isclose(value, cap, rel_tol=1e-12, abs_tol=1e-12):
            return name
    return "risk_cap"


def _solve_vol_scale(
    *,
    covariance: np.ndarray,
    column: Mapping[str, int],
    weights: Mapping[str, float],
    held_book: Mapping[str, float],
    held: Mapping[str, int],
    equity: float,
    sizing_cfg: SizingConfig,
    stats: PlanStats,
    now_ms: int,
) -> float:
    """求解使“已持仓 + 新建”组合事前年化波动 = `target_vol` 的缩放系数（只缩不放）。

    设新建仓位的杠杆权重向量为 `u = weight`、已持仓为 `h = 入场名义 ÷ 权益`（都取绝对值，
    与既有实现一致的保守口径），组合收益方差 = `s²·uᵀΣu + 2s·hᵀΣu + hᵀΣh`；
    目标方差 = `(target_vol ÷ √365)²`，解一元二次方程取正根。

    Args:
        covariance: 组合日收益协方差（`kept` 的顺序）。
        column: symbol → 协方差矩阵列号。
        weights: 新建仓位的相对权重（`weight ÷ σ`）。
        held_book: 已持仓入场名义（symbol → USDT，正数）。
        held: 已持仓方向（symbol → ±1）。
        equity: 当前权益，USDT。
        sizing_cfg: 风险包络。
        stats: 组合层统计（`held_vol_missing` / `held_exceeds_target` 计数）。
        now_ms: 决策时刻（报错上下文）。

    Returns:
        缩放系数（≥ 0）；已持仓单独已超过目标波动时返回 0.0。

    Raises:
        ValueError: 新建仓位的方差项非正、或已持仓缺少方向（红线 12）。
    """
    size = len(column)
    new_vector = np.zeros(size, dtype="float64")
    held_vector = np.zeros(size, dtype="float64")
    for symbol, weight in weights.items():
        index = column.get(symbol)
        if index is not None:
            new_vector[index] = weight
    for symbol, notional in held_book.items():
        index = column.get(symbol)
        if index is None:
            # 已持仓缺日线数据：不计入协方差，计数报告（红线 12）
            stats.held_vol_missing += 1
            continue
        if held.get(symbol, 0) == 0:
            raise ValueError(f"{now_ms} 已持仓 {symbol} 缺少方向，无法计算组合波动（红线 12）")
        held_vector[index] = notional / equity if equity > 0.0 else 0.0
    variance_new = float(new_vector @ covariance @ new_vector)
    if not np.isfinite(variance_new) or variance_new <= 0.0:
        raise ValueError(
            f"{now_ms} 模式 B 组合事前波动为 {variance_new}，无法缩放到目标波动"
            f"（{sorted(weights)}，13 §3）"
        )
    cross = float(held_vector @ covariance @ new_vector)
    variance_held = float(held_vector @ covariance @ held_vector)
    target_variance = (sizing_cfg.target_vol / _ANNUALIZATION) ** 2
    if variance_held >= target_variance:
        # 已持仓单独已达到目标波动：本次不开新仓（上限只缩不放）
        stats.capped["held_exceeds_target"] = stats.capped.get("held_exceeds_target", 0) + 1
        return 0.0
    discriminant = cross * cross - variance_new * (variance_held - target_variance)
    if discriminant < 0.0:
        return 0.0
    scale = (-cross + math.sqrt(discriminant)) / variance_new
    return scale if np.isfinite(scale) and scale > 0.0 else 0.0


def _covariance(
    view: View,
    symbols: Sequence[str],
    sizing_cfg: SizingConfig,
    stats: PlanStats,
    *,
    new_symbols: Collection[str],
) -> tuple[np.ndarray | None, list[str]]:
    """过去 `cov_lookback_days` 天日收益的协方差矩阵与保留的币（13 §3 第 2 条）。

    Args:
        view: 决策时刻视角。
        symbols: 需要计算的币（新建 + 已持仓）。
        sizing_cfg: 风险包络（协方差窗口）。
        stats: 统计（新建币缺数据计入 dropped，已持仓缺数据计入 held_vol_missing）。
        new_symbols: 其中属于“本次新建”的币；其余视为已持仓。

    Returns:
        (协方差矩阵, 保留的币)；没有足够共同观测时返回 (None, [])。
    """
    series: dict[str, tuple[np.ndarray, np.ndarray]] = {}
    for symbol in symbols:
        data = view.daily_returns(symbol, sizing_cfg.cov_lookback_days)
        if data is None:
            if symbol in new_symbols:
                _drop_without_vol(stats, "no_cov")
            else:
                stats.held_vol_missing += 1
        else:
            series[symbol] = data
    if not series:
        return None, []
    common: np.ndarray | None = None
    for times, _ in series.values():
        common = times if common is None else np.intersect1d(common, times)
    if common is None or common.size < _MIN_COV_OBS:
        for symbol in series:
            if symbol in new_symbols:
                _drop_without_vol(stats, "no_cov")
            else:
                stats.held_vol_missing += 1
        return None, []
    kept = sorted(series)
    matrix = np.empty((common.size, len(kept)), dtype="float64")
    for column, symbol in enumerate(kept):
        times, returns = series[symbol]
        index = np.searchsorted(times, common)
        matrix[:, column] = returns[index]
    covariance = np.atleast_2d(np.cov(matrix, rowvar=False, ddof=1))
    return covariance, kept


def _symbol_betas(
    view: View, symbols: set[str], sizing_cfg: SizingConfig, stats: PlanStats
) -> dict[str, float]:
    """各币对 BTCUSDT 日收益的 β（样本不足 30 天或方差为 0 时取 1.0 并计数，13 §3）。"""
    if view.market.daily.get("BTCUSDT") is None:
        raise ValueError(f"{view.now_ms} 缺少 BTCUSDT 日线，无法计算 β（红线 12）")
    btc = view.daily_returns("BTCUSDT", sizing_cfg.beta_lookback_days)
    betas: dict[str, float] = {}
    for symbol in sorted(symbols):
        betas[symbol] = 1.0
        data = view.daily_returns(symbol, sizing_cfg.beta_lookback_days)
        if data is None or btc is None:
            stats.beta_default += 1
            continue
        times, returns = data
        btc_times, btc_returns = btc
        common, index_symbol, index_btc = np.intersect1d(times, btc_times, return_indices=True)
        if common.size < _MIN_BETA_OBS:
            stats.beta_default += 1
            continue
        benchmark = btc_returns[index_btc]
        variance = float(np.var(benchmark, ddof=1))
        if not np.isfinite(variance) or variance <= 0.0:
            stats.beta_default += 1
            continue
        beta = float(np.cov(returns[index_symbol], benchmark, ddof=1)[0, 1] / variance)
        if not np.isfinite(beta):
            stats.beta_default += 1
            continue
        betas[symbol] = beta
    return betas


def _apply_caps(
    planned: list[PlannedPosition],
    *,
    decision: Decision,
    view: View,
    equity: float,
    sizing_cfg: SizingConfig,
    portfolio_cfg: PortfolioConfig,
    stats: PlanStats,
    held_book: Mapping[str, float],
    held: Mapping[str, int],
) -> tuple[list[PlannedPosition], PlanStats]:
    """β 中性、净敞口、总名义与保证金上限（docs/13 §3 第 3~6 条）。

    总名义、保证金与净敞口按“已持仓 + 本次新建”合计校验：已持仓以入场名义计入，
    本次只能缩小新建仓位；已持仓自身已越过上限时本次不再开新仓（上限只缩不放）。
    """
    if not planned:
        return planned, stats
    if decision.exposure == EXPOSURE_NEUTRAL:
        if len({position.side for position in planned}) < 2:
            # 任一侧没有可成交目标时本次不开新仓，另一侧由引擎按目标为空平掉（docs/13 §3 第 4 条）
            stats.neutral_one_side = True
            return [], stats
        planned = _neutral_balance(
            planned, view=view, equity=equity, sizing_cfg=sizing_cfg, stats=stats
        )
    leverage = float(sizing_cfg.leverage)
    held_long = sum(n for s, n in held_book.items() if held.get(s, 1) > 0)
    held_short = sum(n for s, n in held_book.items() if held.get(s, 1) < 0)
    held_total = held_long + held_short
    planned_long = sum(p.notional for p in planned if p.side > 0)
    planned_short = sum(p.notional for p in planned if p.side < 0)
    if decision.exposure != EXPOSURE_NEUTRAL:
        net_cap = portfolio_cfg.net_exposure_cap * equity
        net = held_long - held_short + planned_long - planned_short
        if net_cap > 0.0 and abs(net) > net_cap:
            excess = abs(net) - net_cap
            heavier_is_long = net > 0.0
            heavier_planned = planned_long if heavier_is_long else planned_short
            if heavier_planned > 0.0:
                scale = max(0.0, (heavier_planned - excess) / heavier_planned)
                planned = [
                    _scaled(p, scale) if (p.side > 0) == heavier_is_long else p for p in planned
                ]
                planned_long = sum(p.notional for p in planned if p.side > 0)
                planned_short = sum(p.notional for p in planned if p.side < 0)
            net = held_long - held_short + planned_long - planned_short
            if abs(net) > net_cap:
                # 缩新建仓位也无法回到上限（已持仓自身越界）：本次不开新仓
                stats.capped["held_net_over_cap"] = stats.capped.get("held_net_over_cap", 0) + 1
                return [], stats
    total_cap = portfolio_cfg.total_notional_cap * equity
    margin_cap = portfolio_cfg.margin_cap * equity
    headroom_total = total_cap - held_total
    headroom_margin = (margin_cap - held_total / leverage) * leverage
    headroom = min(headroom_total, headroom_margin)
    planned_total = planned_long + planned_short
    if planned_total > 0.0:
        if headroom <= 0.0:
            # 已持仓已占满总名义 / 保证金上限：本次不开新仓
            stats.capped["held_at_cap"] = stats.capped.get("held_at_cap", 0) + 1
            return [], stats
        if planned_total > headroom:
            planned = [_scaled(p, headroom / planned_total) for p in planned]
    planned = [p for p in planned if p.notional > 0.0]
    stats.long_notional = sum(p.notional for p in planned if p.side > 0)
    stats.short_notional = sum(p.notional for p in planned if p.side < 0)
    return planned, stats


def _neutral_balance(
    planned: list[PlannedPosition],
    *,
    view: View,
    equity: float,
    sizing_cfg: SizingConfig,
    stats: PlanStats,
) -> list[PlannedPosition]:
    """中性策略的 β 中性调整与多空名义比约束（13 §3）。

    1. 按 β 缩小两边使组合事前 β 为 0；
    2. 多头总名义 ÷ 空头总名义超出 `ls_ratio_range` 时按比例缩小名义较大的一边；
    3. 仍不满足 |β| ≤ `beta_abs_max` 时两边等比缩小（保持多空比）。
    """
    longs = [p for p in planned if p.side > 0]
    shorts = [p for p in planned if p.side < 0]
    if not longs or not shorts:
        return planned
    betas = _symbol_betas(view, {p.symbol for p in planned}, sizing_cfg, stats)

    def beta_sum(items: list[PlannedPosition]) -> float:
        return sum(item.notional * betas[item.symbol] for item in items)

    long_beta = beta_sum(longs)
    short_beta = beta_sum(shorts)
    if long_beta > 0.0 and short_beta > 0.0:
        common = min(long_beta, short_beta)
        longs = [_scaled(p, common / long_beta) for p in longs]
        shorts = [_scaled(p, common / short_beta) for p in shorts]
    ratio_min, ratio_max = sizing_cfg.ls_ratio_range
    long_total = sum(p.notional for p in longs)
    short_total = sum(p.notional for p in shorts)
    if long_total > 0.0 and short_total > 0.0:
        ratio = long_total / short_total
        if ratio > ratio_max:
            longs = [_scaled(p, ratio_max / ratio) for p in longs]
            stats.capped["beta"] = stats.capped.get("beta", 0) + 1
        elif ratio < ratio_min:
            shorts = [_scaled(p, ratio / ratio_min) for p in shorts]
            stats.capped["beta"] = stats.capped.get("beta", 0) + 1
    balanced = [*longs, *shorts]
    exposure = beta_sum(longs) - beta_sum(shorts)
    cap = sizing_cfg.beta_abs_max * equity
    if cap > 0.0 and abs(exposure) > cap:
        balanced = [_scaled(p, cap / abs(exposure)) for p in balanced]
        stats.capped["beta_shrink"] = stats.capped.get("beta_shrink", 0) + 1
    return balanced


def _scaled(position: PlannedPosition, scale: float) -> PlannedPosition:
    return PlannedPosition(
        symbol=position.symbol,
        side=position.side,
        sl=position.sl,
        notional=position.notional * scale,
        price_estimate=position.price_estimate,
        step_size=position.step_size,
        min_notional=position.min_notional,
    )
