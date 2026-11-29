"""已持仓纳入组合上限、模式 B 组合波动、资金费结算价与选档指标（D29~D36）。"""

from __future__ import annotations

import json
from collections.abc import Mapping
from pathlib import Path

import numpy as np
import pandas as pd
import pytest

from tests.research.helpers import (
    START_MS,
    execution_config,
    make_daily_returns_bars,
    make_market,
    make_research_config,
    portfolio_config,
)
from trade.common.risk_rules import RiskLimits
from trade.common.sizing import SizingConfig
from trade.research.data import DAY_MS, HOUR_MS, Bars, MarketData
from trade.research.engine import Engine, Position, RunResult, Trade
from trade.research.interface import EXPOSURE_DIRECTIONAL, EXPOSURE_NEUTRAL, Decision, Target
from trade.research.metrics import annualized_vol, bootstrap_trade_bp, drawdown_probability
from trade.research.pipeline import (
    RecordHashes,
    _block_metrics,
    _x0_reference_daily,
    group_cache_path,
    params_key,
)
from trade.research.portfolio import plan_positions
from trade.research.view import View


def _sizing(**overrides: float) -> SizingConfig:
    values: dict[str, object] = {
        "initial_equity": 10_000.0,
        "mode": "fixed_risk",
        "position_frac": 0.08,
        "leverage": 5,
        "max_positions": 10,
        "base": "equity",
        "risk_per_trade": 0.0075,
        "max_risk_per_trade": 0.025,
        "daily_loss_stop": 0.05,
        "daily_loss_halt": 0.08,
        "max_drawdown_halt": 0.20,
        "max_consecutive_losses": 6,
        "consecutive_loss_pause_min": 120,
        "liq_cap": 0.005,
        "maint_margin_rate": 0.01,
    }
    values.update(overrides)
    return SizingConfig(**values)


def _risk() -> RiskLimits:
    return RiskLimits(
        daily_loss_stop=0.05,
        daily_loss_halt=0.08,
        max_drawdown_halt=0.20,
        max_consecutive_losses=6,
        consecutive_loss_pause_min=120,
        halt_mode="strict",
        halt_reset_days=1,
    )


def _engine(market: MarketData, strategy: object, *, sizing: SizingConfig | None = None) -> Engine:
    config = make_research_config()
    return Engine(
        market=market,
        strategy=strategy,  # type: ignore[arg-type]
        sizing_cfg=sizing or _sizing(),
        exec_cfg=config.execution,
        portfolio_cfg=config.portfolio,
        fee_taker=0.0005,
        risk_limits=_risk(),
        sizing_mode=str((sizing or _sizing()).sizing_mode),
    )


def _calls(
    targets: tuple[Target, ...],
    *,
    exposure: str,
    held: dict[str, int],
    held_book: dict[str, float],
    equity: float = 10_000.0,
    view: View,
    sizing: SizingConfig | None = None,
) -> tuple[list, object]:
    cfg = sizing or _sizing()
    return plan_positions(
        Decision(targets, exposure),
        view=view,
        equity=equity,
        available_margin=0.95 * equity - sum(held_book.values()) / float(cfg.leverage),
        sizing_cfg=cfg,
        exec_cfg=execution_config(),
        portfolio_cfg=portfolio_config(),
        fee_taker=0.0005,
        blocked=set(),
        held=held,
        held_notional=held_book,
        sizing_mode=str(cfg.sizing_mode),
    )


def test_已持仓占用最大持仓名额() -> None:
    """D29：持仓数上限按“已持仓 + 本次新建”计算；已持仓 10 个时不再开新仓。"""
    held_symbols = [f"H{index}USDT" for index in range(10)]
    new_symbols = [f"N{index}USDT" for index in range(4)]
    market = make_market(symbols=tuple(held_symbols + new_symbols), n=120)
    view = View(market, START_MS + 100 * HOUR_MS)
    held = {symbol: 1 for symbol in held_symbols}
    held_book = {symbol: 400.0 for symbol in held_symbols}
    targets = tuple(Target(symbol, 1, 0.02) for symbol in [*held_symbols, *new_symbols])
    planned, stats = _calls(
        targets, exposure=EXPOSURE_DIRECTIONAL, held=held, held_book=held_book, view=view
    )
    assert planned == []
    assert stats.held_positions == 10
    assert stats.held_notional == pytest.approx(4_000.0)


def test_总名义与保证金上限包含已持仓() -> None:
    """D29：总名义 ≤ 权益 × 3、保证金 ≤ 权益 × 0.95 按“已持仓 + 新建”合计校验。

    用中性组合（多空都有）让总名义上限先于净敞口上限生效。
    """
    held_long = [f"L{index}USDT" for index in range(4)]
    held_short = [f"S{index}USDT" for index in range(4)]
    new_long = ["NL0USDT", "NL1USDT"]
    new_short = ["NS0USDT", "NS1USDT"]
    symbols = tuple([*held_long, *held_short, *new_long, *new_short])
    market = make_market(symbols=symbols, n=120)
    view = View(market, START_MS + 100 * HOUR_MS)
    held = {symbol: 1 for symbol in held_long} | {symbol: -1 for symbol in held_short}
    held_book = {symbol: 3_600.0 for symbol in [*held_long, *held_short]}  # 合计 28,800 = 2.88 倍
    targets = tuple(
        [Target(symbol, 1, 0.02) for symbol in [*held_long, *new_long]]
        + [Target(symbol, -1, 0.02) for symbol in [*held_short, *new_short]]
    )
    planned, stats = _calls(
        targets, exposure=EXPOSURE_NEUTRAL, held=held, held_book=held_book, view=view
    )
    assert stats.held_notional == pytest.approx(28_800.0)
    assert planned
    new_total = sum(position.notional for position in planned)
    total = stats.held_notional + new_total
    assert total <= 3.0 * 10_000.0 + 1e-6
    assert total / 5.0 <= 0.95 * 10_000.0 + 1e-6
    # 已持仓占 2.88 倍后只剩 0.12 倍名额：新建仓位被缩到这一份额
    assert total == pytest.approx(3.0 * 10_000.0, rel=1e-6)


def test_已持仓已占满上限时不再开新仓() -> None:
    """D29：已持仓单独已达到总名义上限时本次不开新仓（只缩不放）。"""
    held_symbols = [f"H{index}USDT" for index in range(3)]
    new_symbols = ["N0USDT", "N1USDT"]
    market = make_market(symbols=tuple(held_symbols + new_symbols), n=120)
    view = View(market, START_MS + 100 * HOUR_MS)
    held = {symbol: 1 for symbol in held_symbols}
    held_book = {symbol: 10_000.0 for symbol in held_symbols}  # 合计 3 倍权益
    targets = tuple(Target(symbol, 1, 0.02) for symbol in [*held_symbols, *new_symbols])
    planned, stats = _calls(
        targets, exposure=EXPOSURE_DIRECTIONAL, held=held, held_book=held_book, view=view
    )
    assert planned == []
    assert stats.capped.get("held_net_over_cap") == 1


def _returns(seed: int, sigma: float, n: int = 60) -> np.ndarray:
    rng = np.random.default_rng(seed)
    values = rng.normal(0.0, sigma, n)
    values -= values.mean()
    values *= sigma / float(values.std(ddof=1))
    return values


def test_模式B的缩放系数包含已持仓() -> None:
    """D30：组合缩放系数按“已持仓 + 新建”求解，新仓不再按“自己就是整个组合”放大。"""
    symbols = ("AAAUSDT", "BBBUSDT", "CCCUSDT", "DDDUSDT")
    series = {symbol: _returns(index, 0.05) for index, symbol in enumerate(symbols)}
    market = make_market(symbols=symbols, n=120)
    for symbol, values in series.items():
        market.daily[symbol] = make_daily_returns_bars(symbol, values)
    market.daily["BTCUSDT"] = make_daily_returns_bars("BTCUSDT", _returns(99, 0.03))
    view = View(market, START_MS + 100 * HOUR_MS)
    sizing = _sizing(sizing_mode="vol_target", target_vol=0.20)
    held_symbols = ("AAAUSDT", "BBBUSDT")
    held = {symbol: 1 for symbol in held_symbols}
    held_book = {symbol: 1_000.0 for symbol in held_symbols}
    planned, stats = _calls(
        tuple(Target(symbol, 1, 0.03) for symbol in symbols),
        exposure=EXPOSURE_DIRECTIONAL,
        held=held,
        held_book=held_book,
        view=view,
        sizing=sizing,
    )
    ordered = list(symbols)
    weights = {}
    for symbol in ordered:
        data = view.daily_returns(symbol, sizing.vol_lookback_days)
        assert data is not None
        weights[symbol] = 1.0 / float(np.std(data[1], ddof=1))
    matrix = np.column_stack(
        [view.daily_returns(symbol, sizing.cov_lookback_days)[1] for symbol in ordered]
    )
    covariance = np.cov(matrix, rowvar=False, ddof=1)
    new_vector = np.asarray(
        [0.0 if symbol in held_symbols else weights[symbol] for symbol in ordered], dtype="float64"
    )
    held_vector = np.asarray(
        [held_book.get(symbol, 0.0) / 10_000.0 for symbol in ordered], dtype="float64"
    )
    variance_new = float(new_vector @ covariance @ new_vector)
    cross = float(held_vector @ covariance @ new_vector)
    variance_held = float(held_vector @ covariance @ held_vector)
    target = (0.20 / np.sqrt(365.0)) ** 2
    root = np.sqrt(cross * cross - variance_new * (variance_held - target))
    expected_scale = (-cross + root) / variance_new
    by_symbol = {position.symbol: position.notional for position in planned}
    for index, symbol in enumerate(ordered):
        if symbol in held_symbols:
            continue
        assert by_symbol[symbol] == pytest.approx(
            10_000.0 * expected_scale * new_vector[index], rel=1e-9
        )
    # 忽略已持仓会把新仓放大（缺陷方向）：旧口径的缩放系数更大
    assert expected_scale < np.sqrt(target / variance_new)
    assert stats.held_vol_missing == 0


def test_已持仓已超过目标波动时本次不开新仓() -> None:
    """D30：已持仓单独已超过 target_vol 时不开新仓（上限只缩不放）。"""
    symbols = ("AAAUSDT", "BBBUSDT")
    market = make_market(symbols=symbols, n=120)
    for index, symbol in enumerate(symbols):
        market.daily[symbol] = make_daily_returns_bars(symbol, _returns(index, 0.05))
    market.daily["BTCUSDT"] = make_daily_returns_bars("BTCUSDT", _returns(99, 0.03))
    view = View(market, START_MS + 100 * HOUR_MS)
    sizing = _sizing(sizing_mode="vol_target", target_vol=0.20)
    planned, stats = _calls(
        (Target("BBBUSDT", 1, 0.03),),
        exposure=EXPOSURE_DIRECTIONAL,
        held={"AAAUSDT": 1},
        held_book={"AAAUSDT": 50_000.0},  # 5 倍权益，单仓已远超目标波动
        view=view,
        sizing=sizing,
    )
    assert planned == []
    assert stats.capped.get("held_exceeds_target") == 1


def _jump_bars(symbol: str, *, n: int = 40, start_ms: int = START_MS, jump_index: int = 8) -> Bars:
    """构造在第 `jump_index` 根突然翻倍的 K 线（资金费结算价的未来信息测试用）。"""
    times = start_ms + np.arange(n, dtype=np.int64) * HOUR_MS
    closes = np.where(np.arange(n) < jump_index, 100.0, 200.0)
    return Bars(
        symbol=symbol,
        open_time=times,
        open=closes.copy(),
        high=closes * 1.001,
        low=closes * 0.999,
        close=closes,
        quote_volume=np.full(n, 5_000_000.0),
    )


class AlwaysLong:
    """测试用：每个调仓时刻都做多同一个币。"""

    name = "test_always_long"
    exposure = EXPOSURE_DIRECTIONAL
    rebalance_hours = 8

    def decide(self, view: View, held: Mapping[str, int]) -> Decision:
        if view.close("AAAUSDT") is None:
            return Decision((), EXPOSURE_DIRECTIONAL)
        return Decision((Target("AAAUSDT", 1, 0.15),), EXPOSURE_DIRECTIONAL)


def test_资金费结算价不用决策时刻之后的价格() -> None:
    """D31：资金费按结算时刻已收盘的价格扣减，不用 open_time = ts 那根的收盘价（红线 1）。"""
    market = make_market(n=40, funding_by_symbol={"AAAUSDT": 0.001}, history_days=1)
    market.hourly["AAAUSDT"] = _jump_bars(
        "AAAUSDT", n=40 + 24, start_ms=START_MS - DAY_MS, jump_index=24 + 8
    )
    engine = _engine(market, AlwaysLong())
    result = engine.run(START_MS, START_MS + 9 * HOUR_MS)
    assert len(result.trades) == 1
    trade = result.trades[0]
    quantity = trade.notional / trade.entry_price
    # 结算发生在 START + 8h：已知价格是第 7 根收盘价 100（200 是第 8 根收盘价）
    assert trade.funding == pytest.approx(quantity * 100.0 * 0.001 * 8, rel=1e-9)
    assert trade.funding != pytest.approx(quantity * 200.0 * 0.001 * 8, rel=1e-9)


class TwoSymbolsLong:
    """测试用：每个调仓时刻做多 AAAUSDT 与 BBBUSDT（24 小时调仓）。"""

    name = "test_two_symbols_long"
    exposure = EXPOSURE_DIRECTIONAL
    rebalance_hours = 24

    def decide(self, view: View, held: Mapping[str, int]) -> Decision:
        if view.close("AAAUSDT") is None:
            return Decision((), EXPOSURE_DIRECTIONAL)
        return Decision(
            (Target("AAAUSDT", 1, 0.05), Target("BBBUSDT", 1, 0.05)), EXPOSURE_DIRECTIONAL
        )


class TwoThenLongOnly:
    """测试用：先同时做多与做空，之后只给多头目标（中性策略只剩一侧）。"""

    name = "test_neutral_one_side"
    exposure = EXPOSURE_NEUTRAL
    rebalance_hours = 8

    def decide(self, view: View, held: Mapping[str, int]) -> Decision:
        if view.now_ms < START_MS + 8 * HOUR_MS:
            return Decision(
                (Target("AAAUSDT", 1, 0.05), Target("BBBUSDT", -1, 0.05)), EXPOSURE_NEUTRAL
            )
        return Decision((Target("AAAUSDT", 1, 0.05),), EXPOSURE_NEUTRAL)


def test_中性策略一侧无可成交目标时平掉另一侧() -> None:
    """D33：中性策略目标只剩一侧时，本次不开新仓并把另一侧平掉（docs/13 §3 第 4 条）。"""
    market = make_market(n=80, history_days=1)
    engine = _engine(market, TwoThenLongOnly())
    result = engine.run(START_MS, START_MS + 30 * HOUR_MS)
    second = START_MS + 8 * HOUR_MS
    exits = {
        (trade.symbol, trade.exit_ts, trade.reason)
        for trade in result.trades
        if trade.reason == "rebalance"
    }
    assert ("AAAUSDT", second, "rebalance") in exits
    assert ("BBBUSDT", second, "rebalance") in exits
    # 之后没有任何持仓（否则结束时会出现 reason="end" 的交易）
    assert all(trade.reason != "end" for trade in result.trades)


def _volatile_bars(symbol: str, *, n: int = 120, volume: float = 200_000.0) -> Bars:
    """构造 1h 收盘价交替 ±1% 的 K 线（小时波动率约 2%，用于冲击滑点测试）。"""
    times = START_MS + np.arange(n, dtype=np.int64) * HOUR_MS
    closes = 100.0 * (1.0 + 0.01 * np.where(np.arange(n) % 2 == 0, 1.0, -1.0))
    return Bars(
        symbol=symbol,
        open_time=times,
        open=closes.copy(),
        high=closes * 1.01,
        low=closes * 0.99,
        close=closes,
        quote_volume=np.full(n, volume),
    )


def test_模式A止损亏损率用平方根冲击() -> None:
    """D32：止损亏损率里的滑点取平方根冲击估计，不只 1bp（docs/13 §3 第 1 条）。"""
    market = make_market(n=120, history_days=40)
    market.hourly["AAAUSDT"] = _volatile_bars("AAAUSDT")
    view = View(market, START_MS + 100 * HOUR_MS)
    sizing = _sizing(liq_cap=0.5)  # 放大流动性上限，单独看亏损率的影响
    planned, _stats = _calls(
        (Target("AAAUSDT", 1, 0.03),),
        exposure=EXPOSURE_DIRECTIONAL,
        held={},
        held_book={},
        view=view,
        sizing=sizing,
    )
    vol = view.hourly_vol("AAAUSDT", 24)
    volume = view.mean_quote_volume("AAAUSDT", 24)
    assert vol is not None and volume is not None
    spread = max(0.5 * view.meta("AAAUSDT").tick_size / float(view.close("AAAUSDT") or 1.0), 1e-4)
    fee = 0.0005
    rate_floor = 0.03 + 2 * 1e-4 + spread + 2 * fee
    provisional = 10_000.0 * 0.0075 / rate_floor
    slip = max(1e-4, 1.0 * vol * np.sqrt(provisional / volume))
    assert slip > 1e-4
    rate = 0.03 + 2 * slip + spread + 2 * fee
    expected = 10_000.0 * 0.0075 / rate
    assert planned[0].notional == pytest.approx(expected, rel=1e-9)
    assert planned[0].notional < provisional


def test_组合上限越界按小时计数() -> None:
    """D29：`_book_state` 记录总名义、保证金与净敞口越界（用于事后核对风险包络）。"""
    market = make_market(n=48)
    engine = _engine(market, AlwaysLong())
    engine.run_start_ms = START_MS
    engine._reset_state(1_000.0)
    for symbol in ("AAAUSDT", "BBBUSDT", "CCCUSDT", "DDDUSDT"):
        engine.positions[symbol] = Position(
            symbol=symbol,
            side=1,
            qty=12.0,
            entry_price=100.0,
            notional=1_200.0,
            sl=0.05,
            stop_price=95.0,
            entry_ts=START_MS,
            entry_fee=0.6,
            entry_equity=1_000.0,
        )
    net_ratio, breaches = engine._book_state(START_MS + 10 * HOUR_MS, 1_000.0)
    assert "total_notional" in breaches
    assert "margin" in breaches
    assert "net_exposure" in breaches
    assert net_ratio > 1.5
    # 越界幅度也要记录（区分轻微漂移与严重越界）
    assert engine.cap_peak["total_notional"] == pytest.approx(4_800.0 / 3_000.0, rel=1e-12)
    assert engine.cap_peak["margin"] == pytest.approx(960.0 / 950.0, rel=1e-12)


def test_已持仓按盯市名义计入上限(monkeypatch: pytest.MonkeyPatch) -> None:
    """D37：已持仓的名义按决策时刻已收盘价格重估，不用入场名义（漂移后上限不失效）。"""
    from trade.research import engine as engine_module

    market = make_market(symbols=("AAAUSDT", "BBBUSDT"), n=60, history_days=1)
    market.hourly["AAAUSDT"] = _jump_bars(
        "AAAUSDT", n=60 + 24, start_ms=START_MS - DAY_MS, jump_index=24 + 8
    )
    original = engine_module.plan_positions
    record: list[tuple[int, float, float]] = []

    def spy(*args, **kwargs):  # type: ignore[no-untyped-def]
        planned, stats = original(*args, **kwargs)
        record.append(
            (len(kwargs.get("held") or {}), float(stats.held_notional), float(stats.long_notional))
        )
        return planned, stats

    monkeypatch.setattr("trade.research.engine.plan_positions", spy)
    engine = _engine(market, TwoSymbolsLong())
    engine.run(START_MS, START_MS + 30 * HOUR_MS)
    assert len(record) >= 2
    first_held, first_held_notional, first_entry_notional = record[0]
    assert (first_held, first_held_notional) == (0, 0.0)
    assert first_entry_notional > 0.0
    second_held, second_held_notional, _ = record[1]
    assert second_held == 2
    # AAAUSDT 已翻倍：已持仓名义约为入场名义的 1.5 倍（AAA 2 倍 + BBB 1 倍）
    assert second_held_notional > 1.35 * first_entry_notional
    assert second_held_notional < 1.65 * first_entry_notional


def test_选档指标含实现波动与一年回撤概率() -> None:
    """D34：选档条件 b、d 款的指标按手算值输出（docs/13 §7）。"""
    returns = pd.Series([0.01, -0.02, 0.03, -0.01, 0.02, 0.0, -0.03, 0.04])
    assert annualized_vol(returns) == pytest.approx(
        float(returns.std(ddof=1)) * np.sqrt(365.0), rel=1e-12
    )
    assert drawdown_probability(pd.Series([0.0] * 90), block_days=7, iters=200, seed=42) == 0.0
    assert drawdown_probability(pd.Series([-0.01] * 90), block_days=7, iters=200, seed=42) == 1.0


def test_指标块输出实现波动与一年回撤概率() -> None:
    """D34：`_block_metrics` 的可执行口径统计含选档所需字段与越界小时数。"""
    count = 24 * 30
    equity = np.full(count, 10_000.0)
    result = RunResult(
        trades=[],
        equity_ts=START_MS + np.arange(count, dtype=np.int64) * HOUR_MS,
        equity=equity,
        turnover=0.0,
        dropped=0,
        forced_liquidations=0,
        cost_total=0.0,
        funding_total=0.0,
        long_gross=0.0,
        short_gross=0.0,
        net_exposure=[],
        risk_events=[],
        cap_breaches={"total_notional": 2},
    )
    metrics = _block_metrics(result, make_research_config().bootstrap)
    assert metrics["annualized_vol"] == pytest.approx(0.0, abs=1e-12)
    assert metrics["drawdown_prob_80_1y"] == pytest.approx(0.0)
    assert metrics["cap_breach_hours"] == pytest.approx(2.0)


def test_X0基准曲线哈希不一致时报错(tmp_path: Path, monkeypatch: pytest.MonkeyPatch) -> None:
    """D35：X0 基准曲线的哈希与当前不一致时必须报错，不得拿旧口径当基准。"""
    params = {"basket_n": 20, "sizing_mode": "vol_target"}
    path = group_cache_path(tmp_path / "X0" / "groups", "short_basket_baseline", params_key(params))
    path.parent.mkdir(parents=True)
    path.write_text(
        json.dumps(
            {
                "hashes": {"code_hash": "old", "data_hash": "old", "config_hash": "old"},
                "own": {"daily": [], "meta": {}},
            }
        ),
        encoding="utf-8",
    )
    monkeypatch.setattr(
        "trade.research.pipeline.compute_hashes",
        lambda **_: RecordHashes("new", "new", "new"),
    )
    root = Path(__file__).resolve().parents[2]
    with pytest.raises(ValueError, match="X0 基准曲线"):
        _x0_reference_daily(root=root, out_dir=tmp_path, config=make_research_config())


def test_单笔期望的bootstrap用7天移动块() -> None:
    """D36：单笔净期望的 bootstrap 也是 7 天移动块（1 号 B 第 15 条 m 款）。"""
    trades = [
        Trade(
            symbol="AAAUSDT",
            side=1,
            entry_ts=START_MS + day * DAY_MS,
            exit_ts=START_MS + day * DAY_MS,
            notional=1_000.0,
            fees=0.0,
            funding=0.0,
            gross_pnl=0.0,
            net_pnl=float((day % 7) - 3),
            reason="test",
            entry_equity=1_000.0,
        )
        for day in range(30)
    ]
    result = bootstrap_trade_bp(trades, iters=200, seed=7, block_days=7)
    totals = np.asarray([float((day % 7) - 3) / 1_000.0 * 10_000.0 for day in range(30)])
    rng = np.random.default_rng(7)
    means = []
    for _ in range(200):
        starts = rng.integers(0, 30 - 7 + 1, size=5)
        picked = np.asarray(
            [start + offset for start in starts.tolist() for offset in range(7)][:30], dtype="int64"
        )
        means.append(float(totals[picked].sum() / 30.0))
    assert result["lower_bp"] == pytest.approx(float(np.quantile(means, 0.025)), rel=1e-12)
    assert result["upper_bp"] == pytest.approx(float(np.quantile(means, 0.975)), rel=1e-12)
    assert result["mean_bp"] == pytest.approx(float(totals.mean()), rel=1e-12)
