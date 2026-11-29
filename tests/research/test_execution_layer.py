"""执行层审计测试：撮合价、止损、强平、资金费、记账与防未来函数（docs/13 §3、§4、§7）。

每个用例都是能在修复前失败、修复后通过的复现测试（AGENTS.md §6 红线 1、4、7、12；
缺陷编号见 `docs/research/review_log.md` D38 起）。
"""

from __future__ import annotations

import copy
import math
from collections.abc import Mapping

import numpy as np
import pytest

from tests.research.helpers import (
    START_MS,
    make_bars,
    make_daily_returns_bars,
    make_market,
    make_research_config,
)
from trade.common.risk_rules import RiskLimits
from trade.common.sizing import SizingConfig
from trade.research.data import HOUR_MS, MarkBars, MarketData
from trade.research.engine import Engine, Position, ScenarioOptions
from trade.research.interface import (
    EXPOSURE_DIRECTIONAL,
    EXPOSURE_NEUTRAL,
    Decision,
    Target,
)
from trade.research.portfolio import half_spread_for, plan_positions, top_volume_symbols
from trade.research.view import View

_BP = 1e-4


class AlwaysLong:
    """测试用：每个调仓时刻都做多同一个币。"""

    name = "test_always_long"
    exposure = EXPOSURE_DIRECTIONAL
    rebalance_hours = 8

    def __init__(self, symbol: str = "AAAUSDT", sl: float = 0.03) -> None:
        self.symbol = symbol
        self.sl = sl

    def decide(self, view: View, held: Mapping[str, int]) -> Decision:
        if view.close(self.symbol) is None:
            return Decision((), EXPOSURE_DIRECTIONAL)
        return Decision((Target(self.symbol, 1, self.sl),), EXPOSURE_DIRECTIONAL)


class AlwaysShort:
    """测试用：每个调仓时刻都做空同一个币。"""

    name = "test_always_short"
    exposure = EXPOSURE_DIRECTIONAL
    rebalance_hours = 8

    def __init__(self, symbol: str = "AAAUSDT", sl: float = 0.03) -> None:
        self.symbol = symbol
        self.sl = sl

    def decide(self, view: View, held: Mapping[str, int]) -> Decision:
        if view.close(self.symbol) is None:
            return Decision((), EXPOSURE_DIRECTIONAL)
        return Decision((Target(self.symbol, -1, self.sl),), EXPOSURE_DIRECTIONAL)


class AlwaysFlip:
    """测试用：每个调仓时刻交替做多 / 做空（每次调仓都产生一笔平仓）。"""

    name = "test_always_flip"
    exposure = EXPOSURE_DIRECTIONAL
    rebalance_hours = 8

    def __init__(self, symbol: str = "AAAUSDT", sl: float = 0.03) -> None:
        self.symbol = symbol
        self.sl = sl
        self.calls = 0

    def decide(self, view: View, held: Mapping[str, int]) -> Decision:
        if view.close(self.symbol) is None:
            return Decision((), EXPOSURE_DIRECTIONAL)
        self.calls += 1
        side = 1 if self.calls % 2 == 1 else -1
        return Decision((Target(self.symbol, side, self.sl),), EXPOSURE_DIRECTIONAL)


def _sizing(**overrides: float) -> SizingConfig:
    values: dict[str, object] = {
        "initial_equity": 1000.0,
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


def _engine(
    market: MarketData,
    strategy: object,
    *,
    options: ScenarioOptions | None = None,
    sizing: SizingConfig | None = None,
) -> Engine:
    config = make_research_config()
    cfg = sizing or _sizing()
    return Engine(
        market=market,
        strategy=strategy,  # type: ignore[arg-type]
        sizing_cfg=cfg,
        exec_cfg=config.execution,
        portfolio_cfg=config.portfolio,
        fee_taker=0.0005,
        risk_limits=_risk(),
        options=options,
        sizing_mode=str(cfg.sizing_mode),
    )


def _half_spread(view: View, symbol: str) -> float:
    exec_cfg = make_research_config().execution
    top = top_volume_symbols(view, view.universe_symbols(), exec_cfg.half_spread_top_n)
    return half_spread_for(view, symbol, exec_cfg, top)


def _impact_slip(view: View, symbol: str, notional: float) -> float:
    exec_cfg = make_research_config().execution
    base = exec_cfg.slip_min_bp * _BP
    vol = view.hourly_vol(symbol, exec_cfg.impact_vol_hours) or 0.0
    volume = view.mean_quote_volume(symbol, exec_cfg.impact_vol_hours) or 0.0
    if volume <= 0.0 or vol <= 0.0:
        return base
    return max(base, exec_cfg.impact_y * vol * math.sqrt(notional / volume))


def _mark_from_bars(symbol: str, bars) -> MarkBars:  # type: ignore[no-untyped-def]
    return MarkBars(
        symbol=symbol,
        open_time=bars.open_time,
        open=bars.open,
        high=bars.high,
        low=bars.low,
        close=bars.close,
    )


def _drop_bars(market: MarketData, symbol: str, *, index: int, price: float) -> None:
    """把 `index` 之后（含）的 K 线与标记价格整体改到 `price`（模拟跳空下杀）。"""
    bars = market.hourly[symbol]
    bars.open[index:] = price
    bars.high[index:] = price * 1.002
    bars.low[index:] = price * 0.998
    bars.close[index:] = price
    mark = market.mark[symbol]
    mark.open[index:] = price
    mark.high[index:] = price * 1.002
    mark.low[index:] = price * 0.998
    mark.close[index:] = price


def test_撮合价等于开盘价加半价差与平方根冲击滑点() -> None:
    """t 时刻的买单在 open_time = t 的开盘价成交，价差与滑点按 docs/13 §4 计算。"""
    market = make_market(n=160, drift_by_symbol={"AAAUSDT": 0.0005})
    start = START_MS + 72 * HOUR_MS
    result = _engine(market, AlwaysLong()).run(start, start + HOUR_MS)
    assert result.trades
    trade = result.trades[0]
    assert trade.entry_ts == start

    view = View(market, start)
    spread = _half_spread(view, "AAAUSDT")
    slip = _impact_slip(view, "AAAUSDT", trade.notional)
    index = int(np.searchsorted(market.hourly["AAAUSDT"].open_time, start))
    open_price = float(market.hourly["AAAUSDT"].open[index])
    assert trade.entry_price == pytest.approx(open_price * (1.0 + spread + slip), rel=1e-12)
    assert trade.entry_price > open_price


def test_卖单成交价按开盘价减半价差与滑点() -> None:
    """卖单方向相反：卖出价 = 开盘价 × (1 − 半价差 − 滑点)（docs/13 §4）。"""
    market = make_market(n=160)
    start = START_MS + 72 * HOUR_MS
    result = _engine(market, AlwaysShort()).run(start, start + HOUR_MS)
    assert result.trades
    trade = result.trades[0]
    view = View(market, start)
    spread = _half_spread(view, "AAAUSDT")
    slip = _impact_slip(view, "AAAUSDT", trade.notional)
    index = int(np.searchsorted(market.hourly["AAAUSDT"].open_time, start))
    open_price = float(market.hourly["AAAUSDT"].open[index])
    assert trade.entry_price == pytest.approx(open_price * (1.0 - spread - slip), rel=1e-12)
    assert trade.entry_price < open_price


def test_成本翻倍时净收益严格下降() -> None:
    """cost2x 情景把手续费与滑点都乘 2，净收益必须严格更低（docs/13 §7）。"""
    market = make_market(n=200, drift_by_symbol={"AAAUSDT": 0.0005})
    start = START_MS + 72 * HOUR_MS
    end = start + 40 * HOUR_MS
    base = _engine(market, AlwaysLong()).run(start, end)
    doubled = _engine(
        market, AlwaysLong(), options=ScenarioOptions(name="cost2x", cost_mult=2.0)
    ).run(start, end)
    assert base.trades and doubled.trades
    assert doubled.cost_total > base.cost_total
    assert sum(trade.net_pnl for trade in doubled.trades) < sum(
        trade.net_pnl for trade in base.trades
    )


def test_止损成交价含半价差与两倍滑点() -> None:
    """止损按标记价格触发，成交价 = 止损价（或跳空开盘价）×(1 − 半价差 − 2×滑点)。"""
    market = make_market(n=160)
    bars = make_bars("AAAUSDT", n=160, drift=0.0, amplitude=0.002)
    bars.open[82:] = 90.0
    bars.high[82:] = 90.2
    bars.low[82:] = 89.8
    bars.close[82:] = 90.0
    market.hourly["AAAUSDT"] = bars
    market.mark["AAAUSDT"] = _mark_from_bars("AAAUSDT", bars)
    start = START_MS + 72 * HOUR_MS
    result = _engine(market, AlwaysLong(sl=0.03)).run(start, START_MS + 150 * HOUR_MS)
    stops = [trade for trade in result.trades if trade.reason == "stop"]
    assert stops
    trade = stops[0]
    entry_base = float(market.mark["AAAUSDT"].close[71])  # 入场时刻已收盘的标记价格
    stop_price = entry_base * (1.0 - 0.03)
    view = View(market, trade.exit_ts)
    spread = _half_spread(view, "AAAUSDT")
    slip = _impact_slip(view, "AAAUSDT", trade.notional)
    index = int(np.searchsorted(bars.open_time, trade.exit_ts))
    base = min(float(bars.open[index]), stop_price)
    expected = base * (1.0 - (spread + 2.0 * slip))
    qty = trade.notional / trade.entry_price
    exit_price = trade.entry_price + trade.gross_pnl / qty
    assert exit_price == pytest.approx(expected, rel=1e-9)


def test_标记价格开盘先越过强平价时按强平处理() -> None:
    """强平判断先于止损：标记价格开盘低于强平价时损失全部逐仓保证金（docs/13 §4）。"""
    market = make_market(n=160)
    bars = make_bars("AAAUSDT", n=160, drift=0.0, amplitude=0.002)
    bars.open[82:] = 70.0
    bars.high[82:] = 70.2
    bars.low[82:] = 69.8
    bars.close[82:] = 70.0
    market.hourly["AAAUSDT"] = bars
    market.mark["AAAUSDT"] = _mark_from_bars("AAAUSDT", bars)
    start = START_MS + 72 * HOUR_MS
    result = _engine(market, AlwaysLong(sl=0.03)).run(start, START_MS + 150 * HOUR_MS)
    assert result.liquidations == 1
    assert not [trade for trade in result.trades if trade.reason == "stop"]
    liquidated = [trade for trade in result.trades if trade.reason == "liquidation"][0]
    margin = liquidated.notional / 5.0
    assert result.liquidation_loss == pytest.approx(margin, rel=1e-12)
    assert liquidated.gross_pnl == pytest.approx(-margin, rel=1e-12)


def test_无标记价格时止损退回成交价K线并计数() -> None:
    """缺 `mark_1h` 时止损退回成交价 K 线触发并计入 `mark_fallback`（docs/13 §4）。"""
    market = make_market(n=160)
    bars = make_bars("AAAUSDT", n=160, drift=0.0, amplitude=0.002)
    bars.open[82:] = 90.0
    bars.high[82:] = 90.2
    bars.low[82:] = 89.8
    bars.close[82:] = 90.0
    market.hourly["AAAUSDT"] = bars
    market.mark.pop("AAAUSDT")
    start = START_MS + 72 * HOUR_MS
    result = _engine(market, AlwaysLong(sl=0.03)).run(start, START_MS + 150 * HOUR_MS)
    assert [trade for trade in result.trades if trade.reason == "stop"]
    assert result.mark_fallback >= 2


def test_资金费缺失按过去七天均值或U中位数估算且不按零() -> None:
    """完全没有资金费序列的持仓按同期 U(R) 中位数估算并计数（docs/13 §1、§4）。"""
    market = make_market(
        n=60,
        funding_by_symbol={"BBBUSDT": 0.002, "CCCUSDT": 0.002, "DDDUSDT": 0.002},
        funding_missing=("AAAUSDT",),
    )
    engine = _engine(market, AlwaysLong())
    engine.run_start_ms = START_MS
    engine._reset_state(1000.0)
    ts = START_MS + 8 * HOUR_MS
    price = float(market.hourly["AAAUSDT"].close[7])
    engine.positions["AAAUSDT"] = Position(
        symbol="AAAUSDT",
        side=1,
        qty=10.0,
        entry_price=price,
        notional=10.0 * price,
        sl=0.03,
        stop_price=price * 0.97,
        entry_ts=START_MS,
        entry_fee=0.0,
        entry_equity=1000.0,
    )
    engine._apply_funding(ts)
    position = engine.positions["AAAUSDT"]
    expected = 10.0 * price * 0.002
    assert engine.funding_missing >= 1
    assert position.funding == pytest.approx(expected, rel=1e-12)
    assert position.funding != 0.0
    assert engine.cash == pytest.approx(1000.0 - expected, rel=1e-12)


def test_记账恒等式与路径结束无持仓() -> None:
    """毛盈亏 − 手续费 ± 资金费 = 权益变化；多空分项相加等于总数；结束时无持仓（docs/13 §7）。"""
    market = make_market(n=200, drift_by_symbol={"AAAUSDT": 0.0005})
    start = START_MS + 72 * HOUR_MS
    result = _engine(market, AlwaysLong()).run(start, START_MS + 180 * HOUR_MS)
    assert result.trades
    net = sum(trade.net_pnl for trade in result.trades)
    assert result.equity[-1] - 1000.0 == pytest.approx(net, rel=1e-9, abs=1e-6)
    assert result.long_gross + result.short_gross == pytest.approx(
        sum(trade.gross_pnl for trade in result.trades), rel=1e-12
    )
    long_net = sum(trade.net_pnl for trade in result.trades if trade.side > 0)
    short_net = sum(trade.net_pnl for trade in result.trades if trade.side < 0)
    assert long_net + short_net == pytest.approx(net, rel=1e-12)
    assert result.net_exposure[-1] == pytest.approx(0.0, abs=1e-12)


def test_决策时刻之后的行情改写不影响之前的成交与权益() -> None:
    """把 t 之后的 K 线、标记价格与资金费全部随机改写，t 之前的成交与日收益逐值不变（红线 1）。"""
    market = make_market(n=200, drift_by_symbol={"AAAUSDT": 0.0005})
    bars = market.hourly["AAAUSDT"]
    mark = market.mark["AAAUSDT"]
    bars.open[90:] = 90.0
    bars.high[90:] = 90.2
    bars.low[90:] = 89.8
    bars.close[90:] = 90.0
    mark.open[90:] = 90.0
    mark.high[90:] = 90.2
    mark.low[90:] = 89.8
    mark.close[90:] = 90.0
    start = START_MS + 72 * HOUR_MS
    end = START_MS + 170 * HOUR_MS
    cutoff = START_MS + 120 * HOUR_MS
    baseline = _engine(market, AlwaysFlip()).run(start, end)

    mutated = copy.deepcopy(market)
    rng = np.random.default_rng(20261129)
    for bars in mutated.hourly.values():
        mask = bars.open_time > cutoff
        count = int(mask.sum())
        if not count:
            continue
        factors = 1.0 + rng.normal(0.0, 0.20, count)
        bars.open[mask] = bars.open[mask] * factors
        bars.close[mask] = bars.close[mask] * factors
        bars.high[mask] = np.maximum(bars.open[mask], bars.close[mask]) * 1.02
        bars.low[mask] = np.minimum(bars.open[mask], bars.close[mask]) * 0.98
        bars.quote_volume[mask] = bars.quote_volume[mask] * (1.0 + rng.random(count))
    for mark in mutated.mark.values():
        mask = mark.open_time > cutoff
        count = int(mask.sum())
        if not count:
            continue
        factors = 1.0 + rng.normal(0.0, 0.20, count)
        mark.open[mask] = mark.open[mask] * factors
        mark.close[mask] = mark.close[mask] * factors
        mark.high[mask] = np.maximum(mark.open[mask], mark.close[mask]) * 1.02
        mark.low[mask] = np.minimum(mark.open[mask], mark.close[mask]) * 0.98
    for series in mutated.funding.values():
        mask = series.calc_time > cutoff
        series.hourly_rate[mask] = rng.normal(0.0, 0.005, int(mask.sum()))

    rewritten = _engine(mutated, AlwaysFlip()).run(start, end)
    keep = baseline.equity_ts <= cutoff
    assert np.array_equal(baseline.equity_ts[keep], rewritten.equity_ts[keep])
    assert np.array_equal(baseline.equity[keep], rewritten.equity[keep])
    before = [trade for trade in baseline.trades if trade.exit_ts <= cutoff]
    after = [trade for trade in rewritten.trades if trade.exit_ts <= cutoff]
    assert before
    assert len(before) == len(after)
    for left, right in zip(before, after, strict=True):
        assert left == right


def test_模式B方向反转时不因已平仓的旧持仓缺少方向而报错() -> None:
    """模式 B：同一根 K 线先平旧仓再开反向仓时，已平仓的币不得留在 held_book（红线 12）。"""

    class Flip:
        name = "test_flip_vol"
        exposure = EXPOSURE_DIRECTIONAL
        rebalance_hours = 8

        def __init__(self) -> None:
            self.calls = 0

        def decide(self, view: View, held: Mapping[str, int]) -> Decision:
            if view.close("AAAUSDT") is None:
                return Decision((), EXPOSURE_DIRECTIONAL)
            self.calls += 1
            side = 1 if self.calls == 1 else -1
            return Decision((Target("AAAUSDT", side, 0.03),), EXPOSURE_DIRECTIONAL)

    market = make_market(symbols=("AAAUSDT", "BBBUSDT"), n=200)
    rng = np.random.default_rng(7)
    for index, symbol in enumerate(("AAAUSDT", "BBBUSDT", "BTCUSDT")):
        values = rng.normal(0.0, 0.02 + 0.01 * index, 60)
        values -= values.mean()
        market.daily[symbol] = make_daily_returns_bars(symbol, values)
    start = START_MS + 72 * HOUR_MS
    engine = _engine(market, Flip(), sizing=_sizing(sizing_mode="vol_target", target_vol=0.20))
    result = engine.run(start, start + 16 * HOUR_MS)
    assert result.trades
    sides = {trade.side for trade in result.trades}
    assert sides == {1, -1}


def test_部分减仓后强平只损失剩余保证金() -> None:
    """部分减仓后按剩余名义重估逐仓保证金；强平损失不得超过剩余保证金（docs/13 §4）。"""
    market = make_market(n=160)
    engine = _engine(market, AlwaysLong())
    engine.run_start_ms = START_MS
    engine._reset_state(1000.0)
    ts = START_MS + 50 * HOUR_MS
    price = float(market.hourly["AAAUSDT"].close[49])
    position = Position(
        symbol="AAAUSDT",
        side=1,
        qty=10.0,
        entry_price=price,
        notional=10.0 * price,
        sl=0.03,
        stop_price=price * 0.97,
        entry_ts=START_MS,
        entry_fee=0.0,
        entry_equity=1000.0,
        entry_mark=price,
        liquidation_price=price * 0.81,
        margin=10.0 * price / 5.0,
    )
    engine.positions["AAAUSDT"] = position
    engine._reduce(position, ts, position.notional * 0.5)
    assert position.qty == pytest.approx(5.0, rel=1e-12)
    assert position.margin == pytest.approx(position.notional / 5.0, rel=1e-12)
    remaining_margin = position.margin
    engine._liquidate(position, ts)
    assert engine.liquidation_loss == pytest.approx(remaining_margin, rel=1e-12)
    assert engine.trades[-1].gross_pnl == pytest.approx(-remaining_margin, rel=1e-12)


def test_模式A名义不乘策略权重() -> None:
    """模式 A 的权重固定为 1，不叠加策略给的波动缩放权重（docs/13 §3 第 1 条）。"""
    market = make_market(n=120)
    view = View(market, START_MS + 100 * HOUR_MS)
    config = make_research_config()
    sizing = _sizing()
    common = {
        "view": view,
        "equity": 1000.0,
        "available_margin": 950.0,
        "sizing_cfg": sizing,
        "exec_cfg": config.execution,
        "portfolio_cfg": config.portfolio,
        "fee_taker": 0.0005,
        "blocked": {},
        "held": {},
        "held_notional": {},
        "sizing_mode": "fixed_risk",
    }
    full, _ = plan_positions(
        Decision((Target("AAAUSDT", 1, 0.03, weight=1.0),), EXPOSURE_DIRECTIONAL), **common
    )
    scaled, _ = plan_positions(
        Decision((Target("AAAUSDT", 1, 0.03, weight=0.5),), EXPOSURE_DIRECTIONAL), **common
    )
    assert full and scaled
    assert scaled[0].notional == pytest.approx(full[0].notional, rel=1e-12)


def test_组合上限漂移幅度可区分轻微与严重越界() -> None:
    """`cap_peak` 记录观测值 ÷ 上限：轻微漂移（0.5%）与严重越界（50%）可区分（docs/13 §7）。"""
    market = make_market(n=48)
    engine = _engine(market, AlwaysLong())
    engine.run_start_ms = START_MS
    engine._reset_state(1000.0)
    for symbol in ("AAAUSDT", "BBBUSDT", "CCCUSDT"):
        engine.positions[symbol] = Position(
            symbol=symbol,
            side=1,
            qty=10.0,
            entry_price=100.0,
            notional=1000.0,
            sl=0.05,
            stop_price=95.0,
            entry_ts=START_MS,
            entry_fee=0.0,
            entry_equity=1000.0,
        )
    engine._book_state(START_MS + 10 * HOUR_MS, 1000.0)
    assert engine.cap_peak["total_notional"] == pytest.approx(1.0, rel=1e-12)

    engine.positions["AAAUSDT"].qty = 15.0
    engine.positions["AAAUSDT"].notional = 1500.0
    engine._book_state(START_MS + 11 * HOUR_MS, 1000.0)
    assert engine.cap_peak["total_notional"] == pytest.approx(3_500.0 / 3_000.0, rel=1e-12)


def test_单仓与流动性上限生效() -> None:
    """单仓名义 ≤ 权益 × position_frac × leverage，且 ≤ liq_cap × 24h 成交额（docs/13 §3）。"""
    market = make_market(n=120)
    view = View(market, START_MS + 100 * HOUR_MS)
    config = make_research_config()
    sizing = _sizing()
    planned, _ = plan_positions(
        Decision((Target("AAAUSDT", 1, 0.001),), EXPOSURE_DIRECTIONAL),
        view=view,
        equity=1000.0,
        available_margin=950.0,
        sizing_cfg=sizing,
        exec_cfg=config.execution,
        portfolio_cfg=config.portfolio,
        fee_taker=0.0005,
        blocked={},
        held={},
        held_notional={},
        sizing_mode="fixed_risk",
    )
    assert planned
    position_cap = 1000.0 * sizing.position_frac * float(sizing.leverage)
    volume = view.mean_quote_volume("AAAUSDT", config.portfolio.liq_cap_hours) or 0.0
    liquidity_cap = sizing.liq_cap * volume
    assert planned[0].notional <= min(position_cap, liquidity_cap) + 1e-9


def test_目标方向反转时同一根K线先平后开() -> None:
    """方向反转：同一根 K 线先平旧仓再开新仓，两笔成本都计入（docs/13 §4）。"""

    class Flip:
        name = "test_flip"
        exposure = EXPOSURE_DIRECTIONAL
        rebalance_hours = 8

        def __init__(self) -> None:
            self.calls = 0

        def decide(self, view: View, held: Mapping[str, int]) -> Decision:
            self.calls += 1
            side = 1 if self.calls == 1 else -1
            return Decision((Target("AAAUSDT", side, 0.03),), EXPOSURE_DIRECTIONAL)

    market = make_market(n=200)
    start = START_MS + 72 * HOUR_MS
    result = _engine(market, Flip()).run(start, start + 16 * HOUR_MS)
    closes = [trade for trade in result.trades if trade.reason == "rebalance"]
    assert closes
    assert closes[0].exit_ts == start + 8 * HOUR_MS
    entries = [trade.entry_ts for trade in result.trades]
    assert closes[0].exit_ts <= max(entries)


def test_下架强平同时统计次数与损失() -> None:
    """D52：下架 / 断档强平要“单独统计次数与损失”（docs/13 §4）。"""
    market = make_market(n=200)
    bars = make_bars("AAAUSDT", n=100)
    market.hourly["AAAUSDT"] = bars
    market.mark["AAAUSDT"] = _mark_from_bars("AAAUSDT", bars)
    start = START_MS + 72 * HOUR_MS
    result = _engine(market, AlwaysLong()).run(start, START_MS + 170 * HOUR_MS)
    delisted = [trade for trade in result.trades if trade.reason == "delist"]
    assert delisted
    assert result.forced_liquidations == len(delisted)
    assert result.forced_loss == pytest.approx(sum(trade.net_pnl for trade in delisted), rel=1e-12)
    assert result.forced_loss < 0.0


def test_每日中性调整把β缩到上限内而不是翻转方向() -> None:
    """D53：每日 β 检查按“缩到上限”求解缩放系数，不得把偏多头缩成偏空头（docs/13 §3 第 4 条）。"""

    class Neutral:
        name = "test_neutral"
        exposure = EXPOSURE_NEUTRAL
        rebalance_hours = 24

        def decide(self, view: View, held: Mapping[str, int]) -> Decision:
            return Decision((), EXPOSURE_NEUTRAL)

    market = make_market(n=200)
    engine = _engine(market, AlwaysLong())
    engine.strategy = Neutral()  # type: ignore[assignment]
    engine.run_start_ms = START_MS
    engine._reset_state(1000.0)
    ts = START_MS + 50 * HOUR_MS
    price = float(market.hourly["AAAUSDT"].close[49])
    for symbol, side, qty in (("AAAUSDT", 1, 12.0), ("BBBUSDT", -1, 9.5)):
        engine.positions[symbol] = Position(
            symbol=symbol,
            side=side,
            qty=qty,
            entry_price=price,
            notional=qty * price,
            sl=0.03,
            stop_price=price * (1.0 - side * 0.03),
            entry_ts=START_MS,
            entry_fee=0.0,
            entry_equity=1000.0,
            entry_mark=price,
            liquidation_price=price * (1.0 - side * 0.19),
            margin=qty * price / 5.0,
        )
    engine._adjust_neutral_positions(ts)
    long_notional = engine.positions["AAAUSDT"].notional
    short_notional = engine.positions["BBBUSDT"].notional
    exposure = (long_notional - short_notional) / 1000.0
    assert abs(exposure) <= engine.sizing_cfg.beta_abs_max + 1e-9
    # 只把 1.25 倍的偏多头缩到 1.05 倍：不得缩到 0.48 倍（旧口径会把敞口翻成 −0.47）
    assert long_notional > 0.85 * 12.0 * price


def test_保证金上限计数按盯市名义() -> None:
    """docs/13 §3 第 6 条：总保证金 = 总名义 ÷ 杠杆，总名义取盯市值而不是入场名义。"""
    market = make_market(n=48)
    engine = _engine(market, AlwaysLong())
    engine.run_start_ms = START_MS
    engine._reset_state(1000.0)
    engine.positions["AAAUSDT"] = Position(
        symbol="AAAUSDT",
        side=1,
        qty=10.0,
        entry_price=100.0,
        notional=1000.0,
        sl=0.05,
        stop_price=95.0,
        entry_ts=START_MS,
        entry_fee=0.0,
        entry_equity=1000.0,
    )
    market.hourly["AAAUSDT"].close[:] = 150.0
    engine._book_state(START_MS + 10 * HOUR_MS, 1000.0)
    # 盯市名义 10 × 150 = 1500，保证金 1500/5 = 300；入场名义口径只有 200
    assert engine.cap_peak["margin"] == pytest.approx(300.0 / (0.95 * 1000.0), rel=1e-12)


def test_每日中性调整按盯市名义检查β() -> None:
    """D55：价格漂移后每日 00:00 的 β 检查必须按盯市名义（docs/13 §3 第 4 条）。

    修复前：`_shrink_beta` 与多空名义比都按入场名义（`Position.notional`）计算，两条腿入场时
    等名义、之后一条腿涨 50% 的情况下实际 β 敞口已达 0.33 倍权益，但检查判定“平衡”而不调整。
    """

    class Neutral:
        name = "test_neutral_mark"
        exposure = EXPOSURE_NEUTRAL
        rebalance_hours = 24

        def decide(self, view: View, held: Mapping[str, int]) -> Decision:
            return Decision((), EXPOSURE_NEUTRAL)

    market = make_market(n=200)
    engine = _engine(market, AlwaysLong())
    engine.strategy = Neutral()  # type: ignore[assignment]
    engine.run_start_ms = START_MS
    engine._reset_state(1000.0)
    ts = START_MS + 50 * HOUR_MS
    price = float(market.hourly["AAAUSDT"].close[49])
    for symbol, side in (("AAAUSDT", 1), ("BBBUSDT", -1)):
        engine.positions[symbol] = Position(
            symbol=symbol,
            side=side,
            qty=10.0,
            entry_price=price,
            notional=10.0 * price,
            sl=0.03,
            stop_price=price * (1.0 - side * 0.03),
            entry_ts=START_MS,
            entry_fee=0.0,
            entry_equity=1000.0,
            entry_mark=price,
            liquidation_price=price * (1.0 - side * 0.19),
            margin=10.0 * price / 5.0,
        )
    # 只有多头腿涨幅 50%：盯市名义 1500 vs 1000，权益 1500，β 敞口 0.333 > 0.10
    market.hourly["AAAUSDT"].close[49:] = price * 1.5
    engine._adjust_neutral_positions(ts)
    long_mark = engine.positions["AAAUSDT"].qty * price * 1.5
    short_mark = engine.positions["BBBUSDT"].qty * price
    equity = 1500.0
    assert abs((long_mark - short_mark) / equity) <= engine.sizing_cfg.beta_abs_max + 1e-9
    assert long_mark < 10.0 * price * 1.5


def test_成本翻倍时半价差也翻倍() -> None:
    """D57：cost2x 把半价差、滑点与手续费全部 × 2（docs/13 §4、§7）。

    修复前：半价差没有乘 `cost_mult`，cost2x 的成交价只把滑点与手续费翻倍，压力情景低估成本。
    """

    market = make_market(n=200, drift_by_symbol={"AAAUSDT": 0.0005})
    start = START_MS + 72 * HOUR_MS
    base = _engine(market, AlwaysLong()).run(start, start + HOUR_MS)
    doubled = _engine(
        market, AlwaysLong(), options=ScenarioOptions(name="cost2x", cost_mult=2.0)
    ).run(start, start + HOUR_MS)
    assert base.trades and doubled.trades
    open_price = float(market.hourly["AAAUSDT"].open[72])
    base_entry = base.trades[0].entry_price
    # 买入价 = 开盘价 × (1 + 半价差 + 滑点)：两项都翻倍时 = 2 × base_entry − open_price
    assert doubled.trades[0].entry_price == pytest.approx(2.0 * base_entry - open_price, rel=1e-12)


def test_路径结束按最后收盘价平仓且计入统计() -> None:
    """运行结束时未平仓位按最后一根收盘价平仓（加常规成本）并计入交易统计（docs/13 §4）。"""
    market = make_market(n=160)
    start = START_MS + 72 * HOUR_MS
    end = start + 2 * HOUR_MS
    result = _engine(market, AlwaysLong()).run(start, end)
    ends = [trade for trade in result.trades if trade.reason == "end"]
    assert ends
    trade = ends[0]
    assert trade.exit_ts == end - HOUR_MS
    bars = market.hourly["AAAUSDT"]
    index = int(np.searchsorted(bars.open_time, trade.exit_ts))
    view = View(market, trade.exit_ts)
    spread = _half_spread(view, "AAAUSDT")
    slip = _impact_slip(view, "AAAUSDT", trade.notional)
    expected = float(bars.close[index]) * (1.0 - spread - slip)
    qty = trade.notional / trade.entry_price
    assert trade.entry_price + trade.gross_pnl / qty == pytest.approx(expected, rel=1e-9)
