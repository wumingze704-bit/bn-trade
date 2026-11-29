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

from tests.research.helpers import START_MS, make_bars, make_market, make_research_config
from trade.common.risk_rules import RiskLimits
from trade.common.sizing import SizingConfig
from trade.live.execution import ExecutionReport, Fill, ReadOnlyMarketClient, ShadowModeError
from trade.live.riskguard import RiskGuard
from trade.live.runner import Runner
from trade.live.store import Store
from trade.live.targets import TradeIntent
from trade.research.data import HOUR_MS, MarkBars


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
    runner._algo_ids = {}
    runner._engine_closed = set()
    runner._alert = _noop  # type: ignore[assignment]
    return runner


def test_平掉多头后已实现盈亏为正(tmp_path: Path) -> None:
    """D48：平掉多头（reduceOnly SELL）时已实现盈亏必须是 `(出场 − 入场) × 数量` 的正数。"""
    store = Store(tmp_path / "state.db")
    runner = Runner.__new__(Runner)
    runner.mode = "paper"
    runner.candidate = SimpleNamespace(candidate_id="C1")  # type: ignore[assignment]
    runner._store = store
    runner._algo_ids = {}
    runner._engine_closed = set()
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


def _shadow_runner(store: Store, market: Any, *, sizing: SizingConfig | None = None) -> Runner:
    """构造只填影子盘结算所需属性的 Runner。"""
    runner = _runner(store, mode="shadow")
    runner._sizing = sizing or _sizing()
    runner._risk = SimpleNamespace(record_exit=lambda **kwargs: None)  # type: ignore[assignment]
    runner._feed = SimpleNamespace(  # type: ignore[attr-defined]
        hourly=market.hourly,
        market=lambda: market,
        rules=lambda: market.rules,
        status=lambda symbol: "TRADING",
    )
    return runner


def test_影子盘资金费按已收盘价格与方向结算(tmp_path: Path) -> None:
    """D45：影子盘按研究口径结算资金费（多头付正费率、结算价用已收盘价）。"""
    store = Store(tmp_path / "state.db")
    market = make_market(symbols=("AAAUSDT",), n=40, funding_by_symbol={"AAAUSDT": 0.001})
    runner = _shadow_runner(store, market)
    recorded: list[tuple[int, float]] = []
    runner._add_realized = lambda ts, pnl: recorded.append((ts, pnl))  # type: ignore[method-assign]
    start = START_MS
    store.upsert_shadow_position(
        candidate="C1",
        symbol="AAAUSDT",
        side=1,
        qty=10.0,
        entry_price=100.0,
        sl=95.0,
        opened_ms=start,
        entry_mark=100.0,
        liquidation_price=81.0,
        last_funding_ms=start,
    )
    store.commit()
    now = start + 9 * HOUR_MS  # 08:00 的结算已发生
    try:
        runner._shadow_funding(now)
        row = store.list_shadow_positions("C1")[0]
    finally:
        store.close()
    price = float(market.hourly["AAAUSDT"].close[7])
    expected = -(1 * 10.0 * price * 0.001 * 8)
    assert recorded
    assert sum(pnl for _ts, pnl in recorded) == pytest.approx(expected, rel=1e-12)
    assert row["last_funding_ms"] == now


def test_影子盘逐仓强平损失全部保证金(tmp_path: Path) -> None:
    """D45：标记价格开盘越过强平价时按强平处理，损失入场名义 ÷ 杠杆。"""
    store = Store(tmp_path / "state.db")
    market = make_market(symbols=("AAAUSDT",), n=40)
    runner = _shadow_runner(store, market)
    recorded: list[float] = []
    runner._add_realized = lambda ts, pnl: recorded.append(pnl)  # type: ignore[method-assign]
    start = START_MS
    for frame in (market.hourly["AAAUSDT"], market.mark["AAAUSDT"]):
        frame.open[10] = 80.0
        frame.high[10] = 80.2
        frame.low[10] = 79.8
        frame.close[10] = 80.0
    store.upsert_shadow_position(
        candidate="C1",
        symbol="AAAUSDT",
        side=1,
        qty=10.0,
        entry_price=100.0,
        sl=95.0,
        opened_ms=start,
        entry_mark=100.0,
        liquidation_price=81.0,
        last_funding_ms=start,
    )
    store.commit()
    now = start + 11 * HOUR_MS + 30_000
    try:
        runner._shadow_liquidations(now)
        rows = store.list_shadow_positions("C1")
    finally:
        store.close()
    assert rows == []
    assert recorded == [pytest.approx(-10.0 * 100.0 / 5.0, rel=1e-12)]


def test_影子盘下架断档超过24小时按惩罚强平(tmp_path: Path) -> None:
    """D45：最后 K 线超过 24 小时按最后收盘价加惩罚强平并删除持仓。"""
    store = Store(tmp_path / "state.db")
    market = make_market(symbols=("AAAUSDT",), n=40)
    short = make_bars("AAAUSDT", n=10)
    market.hourly["AAAUSDT"] = short
    market.mark["AAAUSDT"] = MarkBars(
        symbol="AAAUSDT",
        open_time=short.open_time,
        open=short.open,
        high=short.high,
        low=short.low,
        close=short.close,
    )
    runner = _shadow_runner(store, market)
    recorded: list[float] = []
    runner._add_realized = lambda ts, pnl: recorded.append(pnl)  # type: ignore[method-assign]
    start = START_MS
    store.upsert_shadow_position(
        candidate="C1",
        symbol="AAAUSDT",
        side=1,
        qty=10.0,
        entry_price=100.0,
        sl=95.0,
        opened_ms=start,
        entry_mark=100.0,
        liquidation_price=81.0,
        last_funding_ms=start,
    )
    store.commit()
    now = start + 10 * HOUR_MS + 25 * HOUR_MS  # 最后一根是 09:00，断档 26 小时
    try:
        runner._shadow_gaps(now)
        rows = store.list_shadow_positions("C1")
    finally:
        store.close()
    assert rows == []
    assert recorded
    assert recorded[0] < 0.0


class _VanishedClient:
    """交易所侧仓位已消失的伪客户端：可返回条件单状态与成交明细。"""

    def __init__(self, *, triggered: bool, trades: list[Any] | None = None) -> None:
        self._triggered = triggered
        self._trades = trades

    async def position_risk(self, symbol: str | None = None) -> list[dict[str, Any]]:
        return []

    async def get_algo_order(self, symbol: str, client_algo_id: str) -> dict[str, Any]:
        status = "TRIGGERED" if self._triggered else "CANCELLED"
        return {"clientAlgoId": client_algo_id, "algoStatus": status}

    async def user_trades(self, symbol: str, **kwargs: Any) -> list[Any]:
        if self._trades is None:
            return [
                SimpleNamespace(realized_pnl=-21.0, commission=0.5),
                SimpleNamespace(realized_pnl=0.0, commission=0.5),
            ]
        return self._trades


def test_仓位消失且条件单已触发时登记止损出场(tmp_path: Path) -> None:
    """D51：仓位消失、条件单已触发时用交易所成交明细登记 R7 止损出场。"""
    store = Store(tmp_path / "state.db")
    runner = _runner(store, client=_VanishedClient(triggered=True))
    exits: list[dict[str, Any]] = []
    runner._risk = SimpleNamespace(record_exit=lambda **kwargs: exits.append(kwargs))  # type: ignore[assignment]
    realized: list[float] = []
    runner._add_realized = lambda ts, pnl: realized.append(pnl)  # type: ignore[method-assign]
    store.sync_strategy_positions(
        candidate="C1",
        rows=[
            {
                "symbol": "AAAUSDT",
                "qty": 2.0,
                "entry_price": 100.0,
                "sl": 0.03,
                "client_algo_id": "stp-1",
            }
        ],
    )
    store.commit()
    try:
        asyncio.run(runner._classify_missing_positions(START_MS + 10 * HOUR_MS))
    finally:
        store.close()
    assert exits and exits[0]["hit_stop_type"] is True
    assert exits[0]["net_pnl"] == pytest.approx(-22.0, rel=1e-12)
    assert realized == [pytest.approx(-22.0, rel=1e-12)]


def test_仓位消失但成交明细查不到时不登记止损出场(tmp_path: Path) -> None:
    """D51：查不到成交明细时不得用估算值冒充已实现盈亏（红线 8、12）。"""
    store = Store(tmp_path / "state.db")
    runner = _runner(store, client=_VanishedClient(triggered=True, trades=[]))
    exits: list[dict[str, Any]] = []
    runner._risk = SimpleNamespace(record_exit=lambda **kwargs: exits.append(kwargs))  # type: ignore[assignment]
    store.sync_strategy_positions(
        candidate="C1",
        rows=[
            {
                "symbol": "AAAUSDT",
                "qty": 2.0,
                "entry_price": 100.0,
                "sl": 0.03,
                "client_algo_id": "stp-1",
            }
        ],
    )
    store.commit()
    try:
        asyncio.run(runner._classify_missing_positions(START_MS + 10 * HOUR_MS))
    finally:
        store.close()
    assert exits == []


def test_止损单方向不符时按先新后旧重挂(tmp_path: Path) -> None:
    """D45 复核项：陈旧或反向的条件单不得当成“已有止损”（红线 7）。"""
    store = Store(tmp_path / "state.db")
    runner = _runner(store, client=_StubbornClient(), stops=_RecordingStops())
    calls: list[dict[str, Any]] = []

    async def fake_sync(symbol: str, **kwargs: Any) -> str:
        calls.append({"symbol": symbol, **kwargs})
        return "stp-new"

    runner._sync_symbol_stop = fake_sync  # type: ignore[method-assign]
    mark = float(make_market(symbols=("AAAUSDT",), n=40).mark["AAAUSDT"].close[9])
    try:
        asyncio.run(
            runner._verify_stop(
                "AAAUSDT",
                2.0,
                {"side": "BUY", "quantity": 1.0, "triggerPrice": mark * 1.1},
                sl=0.03,
                now_ms=START_MS + 10 * HOUR_MS,
            )
        )
    finally:
        store.close()
    assert calls and calls[0]["sl"] == pytest.approx(0.03)


def _async_positions(qtys: dict[str, float], entries: dict[str, float]) -> Any:
    async def _call() -> tuple[dict[str, float], dict[str, float]]:
        return qtys, entries

    return _call


def _async_value(value: float) -> Any:
    async def _call(*args: Any, **kwargs: Any) -> float:
        return value

    return _call


def _async_ignore() -> Any:
    async def _call(*args: Any, **kwargs: Any) -> None:
        return None

    return _call


def _rebalance_runner(
    store: Store,
    market: Any,
    *,
    decide: Any,
    qtys: dict[str, float],
    entries: dict[str, float],
) -> tuple[Runner, dict[str, Any]]:
    """构造能跑完整 `_rebalance` 的 Runner，并捕获实际提交的差额。"""
    runner = _shadow_runner(store, market)
    runner._portfolio_cfg = make_research_config().portfolio
    runner._strategy = SimpleNamespace(  # type: ignore[assignment]
        decide=decide,
        rebalance_hours=8,
    )
    captured: dict[str, Any] = {}

    async def execute(intents: Any, *args: Any, **kwargs: Any) -> list[Any]:
        captured["intents"] = list(intents)
        return []

    async def positions() -> tuple[dict[str, float], dict[str, float]]:
        return dict(qtys), dict(entries)

    async def equity(_qtys: Any) -> float:
        return 1000.0

    async def margin(_equity: float) -> float:
        return 950.0

    async def ignore(*args: Any, **kwargs: Any) -> None:
        return None

    runner._risk = SimpleNamespace(  # type: ignore[assignment]
        on_equity=lambda **kwargs: False,
        open_blocked_reason=lambda ts: None,
    )
    runner._save_risk_state = lambda *args, **kwargs: None  # type: ignore[method-assign]
    runner._positions_async = positions  # type: ignore[method-assign]
    runner._equity = equity  # type: ignore[method-assign]
    runner._available_margin = margin  # type: ignore[method-assign]
    runner._execute_intents = execute  # type: ignore[method-assign]
    runner._sync_positions = ignore  # type: ignore[method-assign]
    runner._write_scan = lambda *args, **kwargs: None  # type: ignore[method-assign]
    runner._notify = ignore  # type: ignore[method-assign]
    runner._decision_books = ignore  # type: ignore[method-assign]
    runner._last_rebalance_ms = None
    return runner, captured


def test_调仓目标是完整组合_保留同向持仓且中性单侧清仓(tmp_path: Path) -> None:
    """D54：调仓按“目标 − 实际”执行，策略仍持有的同向仓位必须保留（docs/07 §6、docs/13 §3）。

    修复前：`_rebalance` 只把 `plan_positions` 返回的新建仓位当作目标，已持有的同向仓位不在
    `targets` 里，`plan_delta` 按“目标为零”把它们平掉——影子盘与实盘因此每个调仓周期都把持仓
    清空，与研究生/研究口径（红线 4）不一致。
    """
    from trade.research.interface import Target

    # 情形 1：方向性策略，策略仍要求持有 AAA 多头 → 本次不得产生任何订单
    store = Store(tmp_path / "case1.db")
    market = make_market(symbols=("AAAUSDT", "BBBUSDT"), n=40)
    runner, captured = _rebalance_runner(
        store,
        market,
        decide=lambda view, held: SimpleNamespace(
            targets=(Target("AAAUSDT", 1, 0.03, weight=1.0),), exposure="directional"
        ),
        qtys={"AAAUSDT": 10.0},
        entries={"AAAUSDT": 100.0},
    )
    try:
        asyncio.run(runner._rebalance(START_MS + 10 * HOUR_MS))
    finally:
        store.close()
    assert captured.get("intents") == [], "已持有的同向仓位被当成目标为零平掉"

    # 情形 2：中性策略本次目标只有一侧 → 本次不开新仓，已持仓全部按目标为空平掉
    store2 = Store(tmp_path / "case2.db")
    runner2, captured2 = _rebalance_runner(
        store2,
        market,
        decide=lambda view, held: SimpleNamespace(
            targets=(Target("BBBUSDT", 1, 0.03, weight=1.0),), exposure="neutral"
        ),
        qtys={"AAAUSDT": 10.0},
        entries={"AAAUSDT": 100.0},
    )
    try:
        asyncio.run(runner2._rebalance(START_MS + 10 * HOUR_MS))
    finally:
        store2.close()
    intents = captured2.get("intents") or []
    assert [item.symbol for item in intents] == ["AAAUSDT"]
    assert all(item.reduce_only for item in intents)
    assert any(abs(item.qty) > 0 for item in intents), "中性单侧目标必须把已持仓平掉"


def test_重启后按状态库恢复当日亏损基准(tmp_path: Path) -> None:
    """D56：重启后必须恢复当日 00:00 权益，R5 / R6 的当日亏损基准不得被重置（docs/07 §2、§9）。

    修复前：`risk_state` 没有 `day_start_equity` 列，`_restore_risk` 读到 0，重启后
    `RiskGuard.on_equity` 把当日基准重设为重启时刻权益——同日 8% 的日亏损（R6）不再触发。
    """
    store = Store(tmp_path / "state.db")
    now = START_MS + 10 * HOUR_MS
    runner = _runner(store, mode="shadow")
    runner._risk = RiskGuard(
        limits=_limits(),
        net_exposure_cap=1.5,
        net_exposure_grace_min=60,
        clock_drift_limit_ms=500,
        order_error_limit=3,
    )
    try:
        assert runner._risk.on_equity(ts_ms=now, equity=1000.0) is False
        runner._save_risk_state(now, 1000.0)
        store.commit()

        restarted = _runner(store, mode="shadow")
        restarted._risk = RiskGuard(
            limits=_limits(),
            net_exposure_cap=1.5,
            net_exposure_grace_min=60,
            clock_drift_limit_ms=500,
            order_error_limit=3,
        )
        restarted._restore_risk()
        restored = restarted._risk.state.day_start_equity
        # 当日亏损 10% > daily_loss_halt 8%：必须按 00:00 基准判定为 R6
        flatten = restarted._risk.on_equity(ts_ms=now + HOUR_MS, equity=900.0)
    finally:
        store.close()
    assert restored == pytest.approx(1000.0, rel=1e-12)
    assert flatten is True


def test_实盘调仓把已持仓盯市名义交给组合层(
    tmp_path: Path, monkeypatch: pytest.MonkeyPatch
) -> None:
    """D44：实盘 / 影子盘调仓与研究中心一致，传 held 与盯市的 held_notional。"""
    import trade.live.runner as runner_module

    store = Store(tmp_path / "state.db")
    market = make_market(symbols=("AAAUSDT",), n=40)
    runner = _shadow_runner(store, market)
    runner._portfolio_cfg = make_research_config().portfolio
    runner._strategy = SimpleNamespace(  # type: ignore[assignment]
        decide=lambda view, held: SimpleNamespace(targets=(), exposure="directional"),
        rebalance_hours=8,
    )
    captured: dict[str, Any] = {}

    def spy(decision: Any, **kwargs: Any) -> Any:
        captured.update(kwargs)
        return [], SimpleNamespace(
            dropped=0,
            attempted=0,
            dropped_min_notional=0,
            neutral_one_side=False,
            kept_symbols=set(),
        )

    monkeypatch.setattr(runner_module, "plan_positions", spy)
    runner._risk = SimpleNamespace(  # type: ignore[assignment]
        on_equity=lambda **kwargs: False,
        open_blocked_reason=lambda ts: None,
    )
    runner._save_risk_state = lambda *args, **kwargs: None  # type: ignore[method-assign]
    runner._positions_async = _async_positions({"AAAUSDT": 10.0}, {"AAAUSDT": 100.0})  # type: ignore[method-assign]
    runner._equity = _async_value(1000.0)  # type: ignore[method-assign]
    runner._available_margin = _async_value(950.0)  # type: ignore[method-assign]
    runner._execute_intents = _async_value([])  # type: ignore[method-assign]
    runner._sync_positions = _async_ignore()  # type: ignore[method-assign]
    runner._write_scan = lambda *args, **kwargs: None  # type: ignore[method-assign]
    runner._notify = _async_ignore()  # type: ignore[method-assign]
    try:
        asyncio.run(runner._rebalance(START_MS + 10 * HOUR_MS))
    finally:
        store.close()
    assert captured["held"] == {"AAAUSDT": 1}
    assert captured["held_notional"]["AAAUSDT"] == pytest.approx(1000.0, rel=1e-12)
