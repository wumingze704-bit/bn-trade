"""实盘执行层复核（第二轮）：平仓清零、已实现盈亏符号、补挂止损异常、巡检风控。

每个用例都是能在修复前失败、修复后通过的复现测试（AGENTS.md §6 红线 4、7、12；
缺陷编号见 `docs/research/review_log.md` D47 起）。

规格：docs/07-实盘与风控.md §6、§8、§9
"""

from __future__ import annotations

import asyncio
from datetime import UTC, datetime
from pathlib import Path
from types import SimpleNamespace
from typing import Any

import pytest

from tests.research.helpers import START_MS, make_market, make_research_config
from trade.common.risk_rules import RiskLimits
from trade.common.sizing import SizingConfig
from trade.live.execution import ExecutionReport, Fill, ReadOnlyMarketClient, ShadowModeError
from trade.live.riskguard import RiskGuard
from trade.live.runner import Runner
from trade.live.store import Store
from trade.live.targets import TradeIntent
from trade.research.data import HOUR_MS


async def _noop(*args: object, **kwargs: object) -> None:
    """异步空回调（测试注入的告警函数）。"""
    return None


def _sizing() -> SizingConfig:
    """测试用风险包络（与 configs/sizing_research.yaml 同结构）。"""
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


def _limits() -> RiskLimits:
    """测试用风控参数（停机方式与实盘一致：strict）。"""
    return RiskLimits(
        daily_loss_stop=0.05,
        daily_loss_halt=0.08,
        max_drawdown_halt=0.20,
        max_consecutive_losses=6,
        consecutive_loss_pause_min=120,
        halt_mode="strict",
        halt_reset_days=1,
    )


def _day(ts_ms: int) -> str:
    """UTC 日 `YYYY-MM-DD`。"""
    return datetime.fromtimestamp(ts_ms / 1000, tz=UTC).strftime("%Y-%m-%d")


class _StubbornClient:
    """平仓下单后交易所仍有持仓（部分成交 / 拒单未生效），并记录下单。"""

    def __init__(self) -> None:
        self.placed: list[dict[str, Any]] = []

    async def position_risk(self, symbol: str | None = None) -> list[dict[str, Any]]:
        return [{"symbol": "AAAUSDT", "positionAmt": "2.0", "entryPrice": "100.0"}]

    async def algo_open_orders(self, symbol: str | None = None) -> list[dict[str, Any]]:
        return []

    async def place_order(self, **params: Any) -> dict[str, Any]:
        self.placed.append(dict(params))
        return {}


class _RecordingStops:
    """记录撤条件单调用的止损管理器。"""

    def __init__(self) -> None:
        self.cancelled: list[str] = []

    async def cancel_symbol(self, symbol: str) -> int:
        self.cancelled.append(symbol)
        return 1


class _RaisingStops:
    """挂止损直接抛非 StopError 异常的止损管理器（模拟交易所超时）。"""

    def __init__(self) -> None:
        self.calls: list[dict[str, Any]] = []

    async def ensure(self, **kwargs: Any) -> str:
        self.calls.append(dict(kwargs))
        raise RuntimeError("place_algo_order 超时")


def _runner(
    store: Store,
    *,
    mode: str = "paper",
    client: Any = None,
    stops: Any = None,
    now_ms: int = START_MS + 10 * HOUR_MS,
) -> Runner:
    """构造只填执行路径所需属性的 Runner（不启动主循环）。"""
    market = make_market(symbols=("AAAUSDT",), n=40)
    runner = Runner.__new__(Runner)
    runner.mode = mode
    runner.candidate = SimpleNamespace(candidate_id="C1")  # type: ignore[assignment]
    runner._store = store
    runner._client = client
    runner._stops = stops
    runner._sizing = _sizing()
    runner._feed = SimpleNamespace(  # type: ignore[attr-defined]
        hourly=market.hourly,
        market=lambda: market,
        rules=lambda: market.rules,
        status=lambda symbol: "TRADING",
    )
    runner._exec_cfg = make_research_config().execution
    runner._fee_taker = 0.0005
    runner._now_ms = lambda: now_ms
    runner._blocked_until = {}
    runner._pending_shadow = []
    runner._pending_shadow_hour = None
    runner._mark_fallback = 0
    runner._equity_baseline = 1000.0
    runner._alert = _noop  # type: ignore[assignment]
    return runner


def test_平掉多头后已实现盈亏为正(tmp_path: Path) -> None:
    """D48：平掉多头（reduceOnly SELL）时已实现盈亏必须是 `(出场 − 入场) × 数量` 的正数。"""
    store = Store(tmp_path / "state.db")
    runner = Runner.__new__(Runner)
    runner.mode = "paper"
    runner.candidate = SimpleNamespace(candidate_id="C1")  # type: ignore[assignment]
    runner._store = store
    recorded: list[float] = []
    runner._add_realized = lambda ts, pnl: recorded.append(pnl)  # type: ignore[method-assign]
    report = ExecutionReport(
        symbol="AAAUSDT",
        requested_qty=2.0,
        filled_qty=2.0,
        notional=220.0,
        maker_qty=0.0,
        fills=[
            Fill(
                symbol="AAAUSDT",
                side="SELL",
                qty=2.0,
                price=110.0,
                fee=0.11,
                client_id="trd-AAA-1",
                maker=False,
                ts_ms=START_MS,
            )
        ],
    )
    try:
        runner._persist_report(TradeIntent("AAAUSDT", -2.0, True), report, 100.0)
    finally:
        store.close()
    assert recorded == [pytest.approx(20.0, rel=1e-12)]


def test_平仓未确认清零前不撤止损(tmp_path: Path) -> None:
    """D47：市价平仓后交易所仍有持仓时不得撤掉止损（红线 7）。"""
    store = Store(tmp_path / "state.db")
    client = _StubbornClient()
    stops = _RecordingStops()
    runner = _runner(store, client=client, stops=stops)
    try:
        asyncio.run(runner._close_symbol("AAAUSDT", 2.0, START_MS + 10 * HOUR_MS, reason="测试"))
    finally:
        store.close()
    assert client.placed, "必须已下市价平仓单"
    assert client.placed[0]["reduceOnly"] == "true"
    assert stops.cancelled == [], "持仓未清零时撤掉止损会造成有仓位无止损"


def test_止损挂出抛交易所异常时立即平仓(tmp_path: Path) -> None:
    """D49：挂止损抛非 StopError 异常时也必须立即市价平仓（红线 7）。"""
    store = Store(tmp_path / "state.db")
    client = _StubbornClient()
    stops = _RaisingStops()
    runner = _runner(store, client=client, stops=stops)
    start = START_MS + 10 * HOUR_MS
    try:
        asyncio.run(
            runner._sync_symbol_stop(
                "AAAUSDT", sl=0.03, minute="202401011000", seq=0, open_hour_ms=start
            )
        )
    finally:
        store.close()
    assert stops.calls, "必须尝试挂出止损"
    assert client.placed, "止损无法确认时必须立即平仓"


def test_巡检每小时推进风控并在回撤停机时全平(tmp_path: Path) -> None:
    """D50：整点巡检也要推进 R5~R8，R8 触发即写停机标志（docs/07 §6、§9）。"""
    store = Store(tmp_path / "state.db")
    runner = _runner(store, mode="shadow")
    runner._risk = RiskGuard(
        limits=_limits(),
        net_exposure_cap=1.5,
        net_exposure_grace_min=60,
        clock_drift_limit_ms=500,
        order_error_limit=3,
    )
    now = START_MS + 10 * HOUR_MS
    try:
        asyncio.run(runner._patrol(now))
        assert store.get_engine_halt(candidate="C1", mode="shadow") is None
        # 已实现亏损 250 → 权益 750：日亏损 25% > daily_loss_halt 8%（R6），回撤 25% > 20%（R8）
        store.update_risk_state(_day(now + HOUR_MS), realized_pnl=-250.0)
        store.commit()
        asyncio.run(runner._patrol(now + HOUR_MS))
        halt = store.get_engine_halt(candidate="C1", mode="shadow")
    finally:
        store.close()
    assert halt is not None, "巡检未推进风控：R6 / R8 停机要到下一个调仓整点才触发"
    assert halt["halted"] == 1
    assert halt["reason"] in {"R6", "R8"}


def test_影子盘只读客户端拒绝全部交易类接口() -> None:
    """shadow 模式的下单、撤单、改杠杆、改保证金模式等接口必须直接抛错（红线 7）。"""
    guard = ReadOnlyMarketClient(object())  # type: ignore[arg-type]
    calls = [
        lambda: guard.place_order(symbol="AAAUSDT"),
        lambda: guard.cancel_order("AAAUSDT", "x"),
        lambda: guard.cancel_all_open_orders("AAAUSDT"),
        lambda: guard.place_algo_order(symbol="AAAUSDT"),
        lambda: guard.cancel_algo_order(symbol="AAAUSDT", clientAlgoId="x"),
        lambda: guard.set_leverage("AAAUSDT", 5),
        lambda: guard.set_margin_type("AAAUSDT", "ISOLATED"),
        lambda: guard.set_dual_side_position(False),
    ]
    for call in calls:
        with pytest.raises(ShadowModeError):
            asyncio.run(call())
