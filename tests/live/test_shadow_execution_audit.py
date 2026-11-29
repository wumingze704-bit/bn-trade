"""影子盘执行层审计测试（docs/07 §7、docs/13 §4；缺陷 D38~D40）。

这些用例覆盖：止损距离换算成止损价、影子盘成交价与研究引擎逐值一致、
以及开仓执行异常后仍必须为已成交仓位挂止损（红线 7）。
"""

from __future__ import annotations

import math
from pathlib import Path
from types import SimpleNamespace
from typing import Any

import pytest

from tests.research.helpers import START_MS, make_bars, make_market, make_research_config
from trade.common.sizing import SizingConfig
from trade.data.universe import SymbolMeta
from trade.live.execution import ExecutionError, Fill
from trade.live.runner import Runner
from trade.live.store import Store
from trade.live.targets import TradeIntent
from trade.research.config import ExecutionConfig
from trade.research.data import HOUR_MS, MarketData
from trade.research.interface import EXPOSURE_DIRECTIONAL, Decision, Target
from trade.research.portfolio import top_volume_symbols
from trade.research.view import View


async def _async_noop(*args: object, **kwargs: object) -> None:
    return None


def _exec_cfg() -> ExecutionConfig:
    return make_research_config().execution


def _sizing() -> SizingConfig:
    return SizingConfig(
        initial_equity=1000.0,
        mode="fixed_risk",
        position_frac=0.08,
        leverage=5,
        max_positions=10,
        base="equity",
        risk_per_trade=0.0075,
        max_risk_per_trade=0.025,
        daily_loss_stop=0.05,
        daily_loss_halt=0.08,
        max_drawdown_halt=0.20,
        max_consecutive_losses=6,
        consecutive_loss_pause_min=120,
        liq_cap=0.005,
        maint_margin_rate=0.01,
    )


def _assert_runner(store: Store, market: MarketData) -> Runner:
    """构造只填影子盘执行所需属性的 Runner（不启动主循环）。"""
    runner = Runner.__new__(Runner)
    runner.mode = "shadow"
    runner.candidate = SimpleNamespace(candidate_id="C1")  # type: ignore[assignment]
    runner._store = store
    runner._feed = SimpleNamespace(hourly=market.hourly, market=lambda: market)  # type: ignore[attr-defined]
    runner._exec_cfg = _exec_cfg()
    runner._fee_taker = 0.0005
    runner._sizing = _sizing()
    runner._blocked_until = {}
    runner._mark_fallback = 0
    runner._algo_ids = {}
    runner._engine_closed = set()
    runner._risk = SimpleNamespace(record_exit=lambda **kwargs: None)  # type: ignore[assignment]
    runner._add_realized = lambda *args, **kwargs: None  # type: ignore[assignment]
    runner._alert = _async_noop  # type: ignore[assignment]
    runner._top_symbols = lambda view: top_volume_symbols(  # type: ignore[method-assign]
        view, view.universe_symbols(), runner._exec_cfg.half_spread_top_n
    )
    return runner


def _set_bar(
    market: MarketData,
    symbol: str,
    index: int,
    *,
    open_: float,
    low: float,
    high: float,
    close: float,
) -> None:
    bars = market.hourly[symbol]
    bars.open[index] = open_
    bars.high[index] = high
    bars.low[index] = low
    bars.close[index] = close
    mark = market.mark[symbol]
    mark.open[index] = open_
    mark.high[index] = high
    mark.low[index] = low
    mark.close[index] = close


def test_影子盘把止损距离换算成止损价并触发(tmp_path: Path) -> None:
    """D38：`shadow_positions.sl` 必须是止损价（基准标记价 × (1−sl)），触发按该价格判断。"""
    store = Store(tmp_path / "state.db")
    market = make_market(symbols=("AAAUSDT",), n=40)
    runner = _assert_runner(store, market)
    start = START_MS + 10 * HOUR_MS
    notional = 100.0
    intent = TradeIntent("AAAUSDT", 1.0, False)
    runner._pending_shadow = [(intent, "", 0.03, notional)]
    runner._pending_shadow_hour = start // HOUR_MS
    try:
        asyncio_run(runner._settle_shadow(start // HOUR_MS + 1))
        rows = store.list_shadow_positions("C1")
        assert len(rows) == 1
        reference = float(market.mark["AAAUSDT"].close[9])  # 决策时刻已收盘标记价格
        assert rows[0]["sl"] == pytest.approx(reference * 0.97, rel=1e-12)

        # 下一根已收盘 K 线的标记价格 low 跌破止损价：必须触发并按止损价成交
        _set_bar(market, "AAAUSDT", 12, open_=96.5, low=96.0, high=96.6, close=96.2)
        now_ms = start + 3 * HOUR_MS + 30_000
        runner._shadow_stop_checks(now_ms)
        assert store.list_shadow_positions("C1") == []
    finally:
        store.close()


def test_影子盘低价币不会把止损距离当价格误触发(tmp_path: Path) -> None:
    """D38：价格 0.00002 的币不会因为把止损距离 0.05 当价格而每小时都“止损”。"""
    store = Store(tmp_path / "state.db")
    market = make_market(symbols=("AAAUSDT",), n=40)
    price = 0.00002
    bars = make_bars("AAAUSDT", n=40, price=price, amplitude=0.0)
    bars.high[:] = price * 1.02
    bars.low[:] = price * 0.98
    market.hourly["AAAUSDT"] = bars
    from trade.research.data import MarkBars

    market.mark["AAAUSDT"] = MarkBars(
        symbol="AAAUSDT",
        open_time=bars.open_time,
        open=bars.open,
        high=bars.high,
        low=bars.low,
        close=bars.close,
    )
    market.rules["AAAUSDT"] = SymbolMeta(
        symbol="AAAUSDT", tick_size=1e-7, step_size=1.0, min_notional=5.0
    )
    runner = _assert_runner(store, market)
    start = START_MS + 10 * HOUR_MS
    runner._pending_shadow = [(TradeIntent("AAAUSDT", 1.0, False), "", 0.05, 5.0)]
    runner._pending_shadow_hour = start // HOUR_MS
    try:
        asyncio_run(runner._settle_shadow(start // HOUR_MS + 1))
        rows = store.list_shadow_positions("C1")
        assert len(rows) == 1
        assert rows[0]["sl"] == pytest.approx(price * 0.95, rel=1e-9)
        runner._shadow_stop_checks(start + 3 * HOUR_MS + 30_000)
        assert [row["symbol"] for row in store.list_shadow_positions("C1")] == ["AAAUSDT"]
    finally:
        store.close()


def asyncio_run(coro: Any) -> Any:
    """运行协程（测试内同步调用）。"""
    import asyncio

    return asyncio.run(coro)


class AlwaysLongForLive:
    """测试用策略：每 8 小时做多 AAAUSDT。"""

    name = "test_always_long_live"
    exposure = EXPOSURE_DIRECTIONAL
    rebalance_hours = 8

    def decide(self, view: View, held: Any) -> Decision:
        if view.close("AAAUSDT") is None:
            return Decision((), EXPOSURE_DIRECTIONAL)
        return Decision((Target("AAAUSDT", 1, 0.03),), EXPOSURE_DIRECTIONAL)


def _engine(market: MarketData):  # type: ignore[no-untyped-def]
    from trade.common.risk_rules import RiskLimits
    from trade.research.engine import Engine

    config = make_research_config()
    return Engine(
        market=market,
        strategy=AlwaysLongForLive(),  # type: ignore[arg-type]
        sizing_cfg=_sizing(),
        exec_cfg=config.execution,
        portfolio_cfg=config.portfolio,
        fee_taker=0.0005,
        risk_limits=RiskLimits(
            daily_loss_stop=0.05,
            daily_loss_halt=0.08,
            max_drawdown_halt=0.20,
            max_consecutive_losses=6,
            consecutive_loss_pause_min=120,
            halt_mode="strict",
            halt_reset_days=1,
        ),
        sizing_mode="fixed_risk",
    )


def _planned_notional(market: MarketData, start: int) -> float:
    from trade.research.portfolio import plan_positions

    config = make_research_config()
    planned, _ = plan_positions(
        Decision((Target("AAAUSDT", 1, 0.03),), EXPOSURE_DIRECTIONAL),
        view=View(market, start),
        equity=1000.0,
        available_margin=950.0,
        sizing_cfg=_sizing(),
        exec_cfg=config.execution,
        portfolio_cfg=config.portfolio,
        fee_taker=0.0005,
        blocked={},
        held={},
        held_notional={},
        sizing_mode="fixed_risk",
    )
    assert planned
    return planned[0].notional


def test_影子盘成交价与研究引擎逐值一致(tmp_path: Path) -> None:
    """D40：同一 open 价、同一名义下，影子盘成交价/数量/费用与研究引擎逐值一致（红线 4）。"""
    store = Store(tmp_path / "state.db")
    market = make_market(n=160, drift_by_symbol={"AAAUSDT": 0.0005})
    market.rules["AAAUSDT"] = SymbolMeta(
        symbol="AAAUSDT", tick_size=0.1, step_size=0.001, min_notional=5.0
    )
    start = START_MS + 72 * HOUR_MS
    result = _engine(market).run(start, start + HOUR_MS)
    trade = result.trades[0]
    notional = _planned_notional(market, start)
    qty = math.floor(notional / trade.entry_price / 0.001 + 1e-9) * 0.001
    assert qty == pytest.approx(trade.notional / trade.entry_price, rel=1e-12)

    runner = _assert_runner(store, market)
    captured: list[Fill] = []
    runner._pending_shadow = [(TradeIntent("AAAUSDT", qty, False), "", 0.03, notional)]
    runner._pending_shadow_hour = start // HOUR_MS
    runner._apply_shadow_fill = lambda intent, fill, stop, ts_ms, entry_mark=0.0: captured.append(
        fill
    )  # type: ignore[method-assign]
    try:
        asyncio_run(runner._settle_shadow(start // HOUR_MS + 1))
    finally:
        store.close()
    assert captured
    fill = captured[0]
    assert fill.qty == pytest.approx(qty, rel=1e-15)
    assert fill.price == pytest.approx(trade.entry_price, rel=1e-12)
    assert fill.fee == pytest.approx(fill.qty * fill.price * 0.0005, rel=1e-15)


def test_影子盘止损成交价与研究引擎逐值一致(tmp_path: Path) -> None:
    """D40：影子盘止损的半价差（含 tick 下限）与滑点窗口与研究引擎一致（红线 4）。"""
    store = Store(tmp_path / "state.db")
    market = make_market(n=160, drift_by_symbol={"AAAUSDT": 0.0005})
    market.rules["AAAUSDT"] = SymbolMeta(
        symbol="AAAUSDT", tick_size=0.1, step_size=0.001, min_notional=5.0
    )
    _set_bar(market, "AAAUSDT", 74, open_=95.0, low=94.0, high=95.5, close=95.2)
    start = START_MS + 72 * HOUR_MS
    result = _engine(market).run(start, start + 6 * HOUR_MS)
    stops = [trade for trade in result.trades if trade.reason == "stop"]
    assert stops
    trade = stops[0]
    qty = trade.notional / trade.entry_price
    exit_price = trade.entry_price + trade.gross_pnl / qty
    entry_base = float(market.mark["AAAUSDT"].close[71])
    stop_price = entry_base * 0.97

    runner = _assert_runner(store, market)
    store.upsert_shadow_position(
        candidate="C1",
        symbol="AAAUSDT",
        side=1,
        qty=qty,
        entry_price=trade.entry_price,
        sl=stop_price,
        opened_ms=start,
    )
    store.commit()
    records: list[dict[str, Any]] = []
    original = store.insert_fill

    def spy(**kwargs: Any) -> Any:
        records.append(dict(kwargs))
        return original(**kwargs)

    store.insert_fill = spy  # type: ignore[method-assign]
    try:
        runner._shadow_stop_checks(start + 3 * HOUR_MS + 30_000)
        assert store.list_shadow_positions("C1") == []
    finally:
        store.close()
    assert records
    assert records[0]["price"] == pytest.approx(exit_price, rel=1e-9)


def test_影子盘止损只用已收盘K线且按止损价触发(tmp_path: Path) -> None:
    """红线 1：未收盘 K 线的 low 不得触发止损；下一根收盘后跌破止损价才成交。"""
    store = Store(tmp_path / "state.db")
    market = make_market(symbols=("AAAUSDT",), n=40)
    runner = _assert_runner(store, market)
    start = START_MS + 10 * HOUR_MS
    store.upsert_shadow_position(
        candidate="C1",
        symbol="AAAUSDT",
        side=1,
        qty=1.0,
        entry_price=100.0,
        sl=95.0,
        opened_ms=start,
    )
    store.commit()
    try:
        # 13:00 这根尚未收盘（now=13:00:30），其 low=90 不得触发
        _set_bar(market, "AAAUSDT", 13, open_=100.0, low=90.0, high=100.5, close=91.0)
        runner._shadow_stop_checks(start + 3 * HOUR_MS + 30_000)
        assert [row["symbol"] for row in store.list_shadow_positions("C1")] == ["AAAUSDT"]
        # 收盘后（now=14:00:30）同一根 low 跌破止损价，必须触发
        runner._shadow_stop_checks(start + 4 * HOUR_MS + 30_000)
        assert store.list_shadow_positions("C1") == []
    finally:
        store.close()


class _FailingExecutor:
    async def execute(self, *args: Any, **kwargs: Any) -> Any:
        raise ExecutionError("下单状态未知（测试）")


class _FakeClient:
    async def position_risk(self, symbol: str | None = None) -> list[dict[str, Any]]:
        return [{"symbol": "AAAUSDT", "positionAmt": 1.0, "entryPrice": 100.0}]

    async def algo_open_orders(self, symbol: str | None = None) -> list[dict[str, Any]]:
        return []


class _FakeStops:
    def __init__(self) -> None:
        self.calls: list[dict[str, Any]] = []

    async def ensure(self, **kwargs: Any) -> str:
        self.calls.append(dict(kwargs))
        return "stp-test-01"


def test_开仓执行出错后立即补挂止损(tmp_path: Path) -> None:
    """D39：开仓执行抛错（可能已部分成交）后必须按实际持仓补挂止损（红线 7）。"""
    store = Store(tmp_path / "state.db")
    market = make_market(symbols=("AAAUSDT",), n=40)
    runner = _assert_runner(store, market)
    runner.mode = "paper"
    runner._executor = _FailingExecutor()  # type: ignore[assignment]
    runner._client = _FakeClient()  # type: ignore[assignment]
    stops = _FakeStops()
    runner._stops = stops  # type: ignore[assignment]
    runner._feed = SimpleNamespace(  # type: ignore[attr-defined]
        hourly=market.hourly,
        market=lambda: market,
        rules=lambda: market.rules,
    )
    runner._now_ms = lambda: START_MS + 10 * HOUR_MS + 30_000
    runner._risk = SimpleNamespace(record_order_error=lambda ts: False)  # type: ignore[assignment]
    start = START_MS + 10 * HOUR_MS
    try:
        asyncio_run(
            runner._execute_intents(
                [TradeIntent("AAAUSDT", 1.0, False)],
                start,
                start + 30_000,
                {"AAAUSDT": 100.0},
                {"AAAUSDT": 0.03},
                notional_by_symbol={"AAAUSDT": 100.0},
            )
        )
    finally:
        store.close()
    assert stops.calls
    assert stops.calls[0]["qty"] == pytest.approx(1.0, rel=1e-12)
    assert stops.calls[0]["trigger_price"] == pytest.approx(97.0, rel=1e-12)
