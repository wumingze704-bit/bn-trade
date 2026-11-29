"""通用低频实盘引擎主循环（shadow / paper / live）。

规格：docs/07-实盘与风控.md §4、§6

调度：每个整点后 `rebalance_delay_sec` 秒拉取刚收盘的 1h K 线；到策略声明的
调仓时刻做决策并执行差额，其余整点只巡检（止损是否齐全、净敞口、风控状态、
下架检查）；每 `heartbeat_minutes` 分钟写一次心跳。

判断持仓一律以交易所（paper / live）或状态库虚拟持仓（shadow）为准，不依赖本地记忆。
"""

from __future__ import annotations

import asyncio
import importlib
import os
import statistics
import zlib
from collections.abc import Awaitable, Callable, Mapping, Sequence
from datetime import UTC, datetime
from pathlib import Path
from typing import Any

from trade.common.risk_rules import HALT_STRICT, RiskLimits
from trade.common.sizing import SizingConfig
from trade.live.candidate import CandidateSpec
from trade.live.control import effective_sizing_from_store
from trade.live.credentials import check_secret_permissions
from trade.live.execution import (
    ExchangeExecutor,
    ExecutionReport,
    ShadowExecutor,
    SymbolRules,
    estimate_slip,
)
from trade.live.feed import FeedError, LiveFeed
from trade.live.notifier.dispatcher import NotifierDispatcher
from trade.live.orders import round_step_qty
from trade.live.riskguard import RiskGuard
from trade.live.stops import StopManager, stop_trigger_price
from trade.live.store import Store
from trade.live.targets import TradeIntent, held_directions, net_exposure, plan_delta
from trade.research.config import ExecutionConfig, PortfolioConfig
from trade.research.data import DAY_MS, HOUR_MS
from trade.research.interface import EXPOSURE_NEUTRAL, Strategy, Target
from trade.research.portfolio import half_spread_for, plan_positions
from trade.research.view import View
from trade.strategies.registry import build_strategy

_MS_PER_MINUTE = 60_000
_BP = 1e-4
_VERSION = "p5-1"
# 影子盘下架 / 断档强平的触发阈值（docs/13 §4：超过 24 小时）
_GAP_HOURS = 24
# 资金费缺失的估算窗口（docs/13 §1：过去 7 天）
_FUNDING_FALLBACK_DAYS = 7

# 实盘 / 测试网 / 影子盘的停机方式固定 strict（docs/07 §6）；reset 只用于研究与最终检验。
LIVE_HALT_MODE = HALT_STRICT
# strict 下停机不再恢复，重置天数不被使用；保留字段以复用 RiskLimits。
LIVE_HALT_RESET_DAYS = 1
_RUN_MODES = ("shadow", "paper", "live")


class RunnerError(RuntimeError):
    """引擎启动条件不满足或运行中出现不可恢复错误。"""


def strategy_equity(
    *, wallet_start: float, wallet_now: float, unrealized: float, capital_cap: float
) -> float:
    """策略权益（docs/07 §5、3 号第五部分第 3 条）。

    公式：`min(启动时钱包余额, live_capital_cap) + 启动以来已实现盈亏 + 未实现盈亏`，
    不使用账户总余额，避免账户里多出的资金稀释 R5~R8 的回撤阈值。

    Args:
        wallet_start: 启动时的合约钱包余额，USDT。
        wallet_now: 当前合约钱包余额，USDT。
        unrealized: 当前未实现盈亏，USDT。
        capital_cap: 实盘资金上限，USDT。

    Returns:
        策略权益，USDT。
    """
    base = min(float(wallet_start), float(capital_cap))
    return base + (float(wallet_now) - float(wallet_start)) + float(unrealized)


def dedicated_account_errors(
    *,
    wallet_balance: float,
    capital_cap: float,
    positions: Mapping[str, float],
    known_symbols: set[str] | frozenset[str],
    open_client_ids: set[str] | frozenset[str],
    known_client_ids: set[str] | frozenset[str],
    eps: float = 1e-9,
) -> list[str]:
    """专用账户检查（3 号第五部分第 3 条）：外部持仓、外部挂单、余额超过上限 1.5 倍。

    Args:
        wallet_balance: 账户合约钱包余额，USDT。
        capital_cap: 实盘资金上限，USDT。
        positions: symbol → 带方向的持仓数量。
        known_symbols: 本候选状态库记录的持仓币。
        open_client_ids: 交易所当前普通挂单的 clientOrderId。
        known_client_ids: 状态库记录的挂单 clientOrderId。
        eps: 视为零仓位的容差。

    Returns:
        错误文案列表；空表示通过。
    """
    errors: list[str] = []
    if float(wallet_balance) > float(capital_cap) * 1.5:
        errors.append(
            f"合约钱包余额 {float(wallet_balance):.2f} 超过上限 {capital_cap} 的 1.5 倍"
            "（必须使用只放本策略资金的子账户）"
        )
    external = sorted(
        symbol
        for symbol, qty in positions.items()
        if abs(float(qty)) > eps and symbol not in known_symbols
    )
    if external:
        errors.append(f"账户存在不属于本候选状态库记录的持仓：{external[:5]}")
    unknown_orders = sorted(set(open_client_ids) - set(known_client_ids))
    if unknown_orders:
        errors.append(f"账户存在不属于本候选状态库记录的挂单：{unknown_orders[:5]}")
    return errors


def load_risk_limits(sizing: SizingConfig, mode: str) -> RiskLimits:
    """构造实盘 / 影子盘的风控参数（docs/07 §6、docs/13 §2）。

    停机方式固定为 `strict`：实盘、测试网与影子盘触发 R6/R8 后停机，由使用者复核再恢复；
    `reset` 只用于研究与最终检验（`configs/research.yaml: risk`）。

    Args:
        sizing: 候选的风险包络（已按风险档位取值的 `SizingConfig`）。
        mode: `shadow` / `paper` / `live`。

    Returns:
        RiskLimits，`halt_mode` 恒为 `strict`。

    Raises:
        RunnerError: `mode` 不在三种运行模式内。
    """
    if mode not in _RUN_MODES:
        raise RunnerError(f"未知运行模式：{mode}")
    return RiskLimits(
        daily_loss_stop=sizing.daily_loss_stop,
        daily_loss_halt=sizing.daily_loss_halt,
        max_drawdown_halt=sizing.max_drawdown_halt,
        max_consecutive_losses=sizing.max_consecutive_losses,
        consecutive_loss_pause_min=sizing.consecutive_loss_pause_min,
        halt_mode=LIVE_HALT_MODE,
        halt_reset_days=LIVE_HALT_RESET_DAYS,
    )


def load_strategy(spec: CandidateSpec, *, stop_max: float) -> Strategy:
    """按候选的 family 与冻结参数构造策略（红线 4：与研究报告同一份代码）。"""
    expected = "src/trade/research"
    if spec.framework_dir.strip("/") != expected:
        raise RunnerError(
            f"候选 {spec.candidate_id} 的 framework_dir={spec.framework_dir}，"
            f"当前仓库只有 {expected}"
        )
    # 显式导入框架模块，确保引擎与研究使用同一份接口与组合层
    importlib.import_module("trade.research.interface")
    importlib.import_module("trade.research.portfolio")
    return build_strategy(spec.family, spec.params, stop_max=stop_max)


def rebalance_hour(hour_id: int, rebalance_hours: int) -> bool:
    """判断某个 UTC 小时是否为调仓时刻（对齐 8h → 00/08/16）。"""
    return (hour_id * HOUR_MS) % (rebalance_hours * HOUR_MS) == 0


def next_rebalance_ms(now_ms: int, rebalance_hours: int) -> int:
    """返回下一个调仓整点（UTC 毫秒）。"""
    period = rebalance_hours * HOUR_MS
    return (now_ms // period + 1) * period


def alias_for(symbol: str) -> str:
    """把交易对转为订单 ID 中可用的 ASCII 别名（≤ 10 字符）。"""
    base = symbol[:-4] if symbol.endswith("USDT") else symbol
    cleaned = "".join(ch for ch in base.upper() if ch.isalnum())
    return cleaned[:10] or "SYM"


class Runner:
    """低频引擎主循环（docs/07 §4、§6）。

    Args:
        mode: `shadow` / `paper` / `live`。
        config: `configs/live.yaml`。
        root: 仓库根目录。
        spec: 候选冻结参数。
        entry: 总账中的候选条目。
        store: 状态库。
        feed: 实盘行情缓存。
        sizing: 研究期风险包络（`configs/sizing_research.yaml`）。
        exec_cfg: 执行成本参数（`configs/research.yaml: execution`）。
        portfolio_cfg: 组合层上限（`configs/research.yaml: portfolio`）。
        fee_taker: 吃单费率（`configs/base.yaml: fees.taker`）。
        risk: 风控状态机。
        client: 交易所客户端（paper / live）。
        notifier: 通知分发器（可选）。
        now_ms: 当前 UTC 毫秒时间函数。
        sleep: 异步等待函数。
    """

    def __init__(
        self,
        *,
        mode: str,
        config: Any,
        root: Path,
        spec: CandidateSpec,
        entry: Mapping[str, Any],
        store: Store,
        feed: LiveFeed,
        sizing: SizingConfig,
        exec_cfg: ExecutionConfig,
        portfolio_cfg: PortfolioConfig,
        fee_taker: float,
        risk: RiskGuard,
        client: Any = None,
        notifier: NotifierDispatcher | None = None,
        now_ms: Callable[[], int] | None = None,
        sleep: Callable[[float], Awaitable[None]] = asyncio.sleep,
    ) -> None:
        if mode not in {"shadow", "paper", "live"}:
            raise RunnerError(f"未知运行模式：{mode}")
        self.mode = mode
        self._config = config
        self._root = root
        self.candidate = spec
        self._entry = dict(entry)
        self._store = store
        self._feed = feed
        self._sizing = sizing
        self._exec_cfg = exec_cfg
        self._portfolio_cfg = portfolio_cfg
        self._fee_taker = fee_taker
        self._risk = risk
        self._client = client
        self._notifier = notifier
        self._now_ms = now_ms or (lambda: int(datetime.now(tz=UTC).timestamp() * 1000))
        self._sleep = sleep
        self._strategy = load_strategy(spec, stop_max=exec_cfg.stop_max)
        if self._strategy.rebalance_hours != spec.rebalance_hours:
            raise RunnerError(
                f"候选 rebalance_hours={spec.rebalance_hours} 与策略声明 "
                f"{self._strategy.rebalance_hours} 不一致"
            )
        self._engine_cfg = config.engine
        self._executor: ExchangeExecutor | None = None
        self._stops: StopManager | None = None
        if mode != "shadow":
            if client is None:
                raise RunnerError("paper / live 模式需要交易所客户端")
            self._executor = ExchangeExecutor(
                client,
                now_ms=self._now_ms,
                sleep=sleep,
                wait_sec=self._engine_cfg.post_only_wait_sec,
                tick_buffer=self._engine_cfg.ioc_tick_buffer,
                fee_rate=fee_taker,
            )
            self._stops = StopManager(client)
        self._blocked_until: dict[str, int] = {}
        self._pending_shadow: list[tuple[TradeIntent, str, float, float]] = []
        self._pending_shadow_hour: int | None = None
        self._last_hour_id: int | None = None
        self._last_heartbeat_ms = 0
        self._last_rebalance_ms: int | None = None
        self._started_ms = 0
        self._shadow_fills = 0
        self._last_report_day: str | None = None
        self._equity_baseline: float | None = None
        self._mark_fallback = 0
        # symbol → 该持仓的止损条件单 clientAlgoId（仓位消失后判断是否止损出场，docs/07 §9）
        self._algo_ids: dict[str, str] = {}
        # 本小时由本引擎主动平掉的币：区分“自己平的”与“交易所止损成交的”（R7 计数）
        self._engine_closed: set[str] = set()

    async def run(self, stop_event: asyncio.Event | None = None) -> None:
        """启动并进入主循环。

        Args:
            stop_event: 置位后在下一次循环结束时正常退出（systemd stop / SIGTERM），
                正常退出时删除心跳文件（3 号第六部分第 10 条）。
        """
        await self.startup()
        while stop_event is None or not stop_event.is_set():
            await self.tick_once(self._now_ms())
            await self._sleep(float(self._engine_cfg.loop_sleep_sec))

    async def startup(self) -> None:
        """启动检查、回补行情、恢复风控状态并核对交易所侧止损。"""
        self._started_ms = self._now_ms()
        await self._startup_exchange_checks()
        symbols = self._symbols(self._now_ms())
        await self._feed.warmup(symbols, self._now_ms())
        await self._init_equity_baseline()
        self._restore_risk()
        await self._reconcile_stops(self._now_ms())
        self._write_status(self._now_ms(), note="started")
        await self._notify("start", {"候选": self.candidate.candidate_id, "模式": self.mode})

    async def tick_once(self, now_ms: int) -> None:
        """执行一次循环节拍（测试可直接调用）。

        Args:
            now_ms: 当前 UTC 毫秒时间。
        """
        await self._maybe_heartbeat(now_ms)
        hour_id = now_ms // HOUR_MS
        if self._last_hour_id is None:
            self._last_hour_id = hour_id - 1
        if hour_id <= self._last_hour_id:
            return
        delay_ms = self._engine_cfg.rebalance_delay_sec * 1000
        if now_ms < hour_id * HOUR_MS + delay_ms:
            return
        self._last_hour_id = hour_id
        symbols = self._symbols(now_ms)
        try:
            await self._feed.refresh(symbols, now_ms)
            self._risk.set_data_stale(False)
        except FeedError as error:
            self._risk.set_data_stale(True)
            await self._alert(f"行情拉取失败：{error}")
        await self._settle_shadow(hour_id)
        await self._patrol(now_ms)
        if rebalance_hour(hour_id, self._strategy.rebalance_hours):
            await self._rebalance(now_ms)
        self._write_status(now_ms)
        await self._maybe_daily_report(now_ms)

    async def _startup_exchange_checks(self) -> None:
        """启动时核对时钟、费率、逐仓 / 单向 / 杠杆与 API Key 权限（docs/07 §5）。"""
        if self.mode == "shadow":
            return
        if self._client is None:
            raise RunnerError("paper / live 模式缺少交易所客户端")
        drift = await self._client.sync_time_offset()
        self._risk.set_clock_drift(drift)
        if abs(drift) > self._engine_cfg.clock_drift_ms:
            raise RunnerError(f"启动时钟漂移 {drift}ms 超过上限（07 §2）")
        try:
            fee = await self._client.commission_rate("BTCUSDT")
        except Exception as error:  # noqa: BLE001 - 启动阶段直接失败并带上下文
            raise RunnerError(f"读取手续费率失败：{error}") from error
        if fee.taker_commission_rate > self._fee_taker * self._engine_cfg.fee_reject_ratio:
            raise RunnerError(
                f"实际吃单费率 {fee.taker_commission_rate} > 配置 {self._fee_taker} × "
                f"{self._engine_cfg.fee_reject_ratio}，拒绝启动（docs/07 §5）"
            )
        symbols = set(self._feed.rules()) | set(self._positions_now()[0]) | {"BTCUSDT"}
        for symbol in sorted(symbols):
            rows = await self._client.position_risk(symbol)
            for item in rows:
                margin_type = str(item.get("marginType", "")).upper()
                if margin_type and margin_type != "ISOLATED":
                    raise RunnerError(f"{symbol} 不是逐仓（marginType={margin_type}），拒绝启动")
                leverage = int(float(item.get("leverage", 0) or 0))
                if leverage not in (0, self._sizing.leverage):
                    raise RunnerError(
                        f"{symbol} 杠杆为 {leverage}x，与风险包络 {self._sizing.leverage}x 不一致"
                        "（杠杆只能由使用者决定，红线 5）"
                    )
        if await self._client.dual_side_position():
            raise RunnerError("账户为双向持仓模式，引擎只支持单向持仓")
        if self.mode == "live":
            restrictions = await self._client.api_restrictions()
            if bool(restrictions.get("enableWithdrawals", False)):
                raise RunnerError("API Key 开启了提现权限，拒绝启动（红线 6）")
            if not bool(restrictions.get("ipRestrict", False)):
                raise RunnerError("API Key 没有设置 IP 白名单，拒绝启动（红线 6）")
            if not bool(restrictions.get("enableFutures", True)):
                raise RunnerError("API Key 未开启合约权限，拒绝启动")
            await self._verify_dedicated_account()
            env_file = Path(self._engine_cfg.env_file)
            if not env_file.is_absolute():
                env_file = self._root / env_file
            private_key = os.environ.get("BINANCE_PRIVATE_KEY_PATH")
            check_secret_permissions(
                [env_file, Path(private_key) if private_key else None],
                expected_uid=os.getuid() if hasattr(os, "getuid") else None,
            )

    async def _verify_dedicated_account(self) -> None:
        """专用账户检查（3 号第五部分第 3 条）：外部持仓 / 挂单、余额 1.5 倍上限。

        Raises:
            RunnerError: 账户里存在不属于本候选状态库记录的持仓或挂单，或余额超限。
        """
        if self._client is None:
            raise RunnerError("live 模式缺少交易所客户端")
        account = await self._client.account()
        positions = await self._client.position_risk()
        qtys = {
            str(item.get("symbol", "")): float(item.get("positionAmt", 0.0)) for item in positions
        }
        orders = await self._client.open_orders()
        known_symbols = {
            str(row["symbol"])
            for row in self._store.list_strategy_positions(self.candidate.candidate_id)
        }
        known_client_ids = {str(row["client_id"]) for row in self._store.open_orders()}
        errors = dedicated_account_errors(
            wallet_balance=float(account.total_wallet_balance),
            capital_cap=self._engine_cfg.live_capital_cap,
            positions=qtys,
            known_symbols=known_symbols,
            open_client_ids={str(item.get("clientOrderId", "")) for item in orders},
            known_client_ids=known_client_ids,
        )
        if errors:
            raise RunnerError(
                "专用账户检查未通过（必须使用只放本策略资金的子账户）：" + "；".join(errors)
            )

    def _symbols(self, now_ms: int) -> set[str]:
        """当前需要行情的币：当月选币 ∪ BTC/ETH ∪ 已有持仓 ∪ 已加载过的币。"""
        symbols = set(self._feed.hourly)
        try:
            symbols |= set(self._feed.market().universe.symbols_at(now_ms))
        except KeyError as error:
            raise RunnerError(f"缺少当月选币快照：{error}") from error
        symbols |= {"BTCUSDT", "ETHUSDT"}
        symbols |= set(self._positions_now()[0])
        return symbols

    def _prices(self) -> dict[str, float]:
        """已收盘 1h 的最近收盘价（用于名义与敞口统计）。"""
        prices: dict[str, float] = {}
        for symbol, bars in self._feed.hourly.items():
            if bars.close.size:
                prices[symbol] = float(bars.close[-1])
        return prices

    def _positions_now(self) -> tuple[dict[str, float], dict[str, float]]:
        """同步读取当前持仓（shadow 从状态库，paper / live 从交易所）。

        本方法只给同步调用方（启动检查 / 心跳）使用；paper / live 的市场循环使用
        `_positions_async`，因为它必须等待 REST。
        """
        if self.mode != "shadow":
            return {}, {}
        return self._shadow_positions()

    def _shadow_positions(self) -> tuple[dict[str, float], dict[str, float]]:
        qtys: dict[str, float] = {}
        entries: dict[str, float] = {}
        for row in self._store.list_shadow_positions(self.candidate.candidate_id):
            qty = float(row["qty"]) * int(row["side"])
            qtys[str(row["symbol"])] = qty
            entries[str(row["symbol"])] = float(row["entry_price"])
        return qtys, entries

    async def _positions_async(self) -> tuple[dict[str, float], dict[str, float]]:
        """读取当前持仓（带方向的交易所快照或影子盘虚拟持仓）。"""
        if self.mode == "shadow":
            return self._shadow_positions()
        if self._client is None:
            raise RunnerError("paper / live 模式缺少交易所客户端")
        qtys: dict[str, float] = {}
        entries: dict[str, float] = {}
        for item in await self._client.position_risk():
            qty = float(item.get("positionAmt", 0.0))
            if abs(qty) <= 1e-9:
                continue
            symbol = str(item.get("symbol", ""))
            qtys[symbol] = qty
            entries[symbol] = float(item.get("entryPrice", 0.0))
        return qtys, entries

    async def _init_equity_baseline(self) -> None:
        """确定策略权益的启动基准（docs/07 §5）。

        - shadow：`sizing.initial_equity`（虚拟账户）；
        - paper / live：首次启动时的合约钱包余额，写入状态库后不再覆盖（重启不重置）。
        """
        if self.mode == "shadow":
            self._equity_baseline = float(self._sizing.initial_equity)
            return
        if self._client is None:
            raise RunnerError("paper / live 模式缺少交易所客户端")
        row = self._store.get_equity_baseline(candidate=self.candidate.candidate_id, mode=self.mode)
        if row is not None:
            self._equity_baseline = float(row["wallet_balance"])
            return
        account = await self._client.account()
        self._equity_baseline = float(account.total_wallet_balance)
        self._store.set_equity_baseline(
            candidate=self.candidate.candidate_id,
            mode=self.mode,
            wallet_balance=self._equity_baseline,
        )
        self._store.commit()

    async def _equity(self, positions: Mapping[str, float]) -> float:
        """策略权益（docs/07 §5，3 号第五部分第 3 条）。

        `min(启动时钱包余额, live_capital_cap) + 启动以来已实现与未实现盈亏`；
        不使用账户总余额，避免多出的资金稀释 R5~R8 的回撤阈值。

        Raises:
            RunnerError: 持仓币缺少已收盘价格（红线 12，不用 0 代替）。
        """
        if self._equity_baseline is None:
            await self._init_equity_baseline()
        baseline = float(self._equity_baseline or 0.0)
        if self.mode == "shadow":
            prices = self._prices()
            entries = self._shadow_positions()[1]
            unrealized = 0.0
            for symbol, qty in positions.items():
                if abs(qty) <= 1e-9:
                    continue
                if symbol not in prices or symbol not in entries:
                    raise RunnerError(f"{symbol} 缺少盯市价格或入场价，无法计算权益（红线 12）")
                unrealized += (prices[symbol] - entries[symbol]) * qty
            return baseline + self._store.sum_realized_pnl() + unrealized
        if self._client is None:
            raise RunnerError("paper / live 模式缺少交易所客户端")
        account = await self._client.account()
        return strategy_equity(
            wallet_start=baseline,
            wallet_now=float(account.total_wallet_balance),
            unrealized=float(account.total_unrealized_profit),
            capital_cap=self._engine_cfg.live_capital_cap,
        )

    async def _sync_positions(self, sl_map: Mapping[str, float] | None = None) -> None:
        """把实际持仓写入策略持仓快照（重启对账与止损核对的依据）。

        每个持仓的止损条件单 ID 也一并保存：仓位消失后据此判断是不是止损出场
        （docs/07 §9 R7 连续止损暂停）。
        """
        qtys, entries = await self._positions_async()
        sls = dict(sl_map or {})
        stored = {
            str(row["symbol"]): row
            for row in self._store.list_strategy_positions(self.candidate.candidate_id)
        }
        rows = []
        for symbol, qty in qtys.items():
            previous = stored.get(symbol) or {}
            algo_id = self._algo_ids.get(symbol) or previous.get("client_algo_id")
            sl = sls.get(symbol) or float(previous.get("sl") or 0.0)
            rows.append(
                {
                    "symbol": symbol,
                    "qty": qty,
                    "entry_price": entries.get(symbol, 0.0),
                    "sl": sl,
                    "client_algo_id": algo_id,
                }
            )
        for symbol in list(self._algo_ids):
            if symbol not in qtys:
                del self._algo_ids[symbol]
        self._store.sync_strategy_positions(candidate=self.candidate.candidate_id, rows=rows)
        self._store.commit()

    def _restore_risk(self) -> None:
        """从状态库恢复当日风控状态与停机标志（重启不丢失峰值与连续止损计数）。"""
        day = datetime.fromtimestamp(self._now_ms() / 1000, tz=UTC).strftime("%Y-%m-%d")
        row = self._store.get_risk_state(day)
        halt = self._store.get_engine_halt(candidate=self.candidate.candidate_id, mode=self.mode)
        halted = bool(halt["halted"]) if halt is not None else False
        if row is None:
            return
        self._risk.restore(
            peak_equity=float(row.get("peak_equity") or 0.0),
            day=day,
            day_start_equity=float(row.get("day_start_equity") or 0.0),
            consecutive_losses=int(row.get("consecutive_losses") or 0),
            halted=halted,
            halt_reason=halt["reason"] if halt is not None else None,
        )

    async def _reconcile_stops(self, now_ms: int) -> None:
        """启动 / 巡检：每个持仓必须有交易所侧止损；缺失立即平掉该仓位（红线 7）。"""
        if self.mode == "shadow":
            return
        if self._client is None or self._stops is None:
            raise RunnerError("paper / live 模式缺少客户端或止损管理器")
        qtys, entries = await self._positions_async()
        if not qtys:
            return
        stored = {
            row["symbol"]: row
            for row in self._store.list_strategy_positions(self.candidate.candidate_id)
        }
        for symbol, qty in qtys.items():
            if symbol not in stored:
                # 没有本引擎记录的仓位（人工或残留）：无止损依据，直接平掉
                await self._close_symbol(symbol, qty, now_ms, reason="无止损依据的持仓")
                continue
            orders = await self._client.algo_open_orders(symbol)
            if not orders:
                await self._alert(f"{symbol} 持仓缺少交易所止损，立即平仓（红线 7）")
                await self._close_symbol(symbol, qty, now_ms, reason="止损缺失")
                continue
            await self._verify_stop(
                symbol,
                qty,
                orders[0],
                sl=float(stored[symbol].get("sl") or 0.0),
                now_ms=now_ms,
            )
        self._store.commit()

    async def _verify_stop(
        self,
        symbol: str,
        qty: float,
        order: Mapping[str, Any],
        *,
        sl: float,
        now_ms: int,
    ) -> None:
        """核对交易所侧止损单的方向、数量与触发价（docs/07 §8）。

        陈旧或反向的条件单不能被当成“已有止损”。字段缺失时写事件并告警，不把
        “字段没返回”当成“止损有效”；不一致时按“先挂新、确认后再撤旧”替换（红线 7）。

        Args:
            symbol: 交易对。
            qty: 当前持仓数量（带方向）。
            order: `openAlgoOrders` 返回的单张条件单。
            sl: 状态库记录的止损距离（0 表示缺失）。
            now_ms: 当前 UTC 毫秒时间。
        """
        expected_side = "SELL" if qty > 0 else "BUY"
        problems: list[str] = []
        side = str(order.get("side") or "").upper()
        if side != expected_side:
            problems.append(f"方向 {side or '缺失'} ≠ {expected_side}")
        order_qty = order.get("quantity")
        if order_qty is None:
            problems.append("数量缺失")
        elif float(order_qty) + 1e-9 < abs(qty):
            problems.append(f"数量 {float(order_qty)} < 持仓 {abs(qty)}")
        trigger = order.get("triggerPrice")
        mark = View(self._feed.market(), now_ms).mark_close(symbol)
        if trigger is None:
            problems.append("触发价缺失")
        elif mark is not None:
            value = float(trigger)
            if (qty > 0 and value >= float(mark)) or (qty < 0 and value <= float(mark)):
                problems.append(f"触发价 {value} 不在持仓方向的安全侧（标记价 {mark}）")
        if not problems:
            return
        await self._alert(f"{symbol} 交易所侧止损单异常：{'；'.join(problems)}，重挂止损")
        self._store.insert_event(
            level="error",
            event=f"{symbol} 止损单异常：{'；'.join(problems)}",
            symbol=symbol,
            detail={"candidate": self.candidate.candidate_id},
        )
        if sl <= 0.0:
            await self._alert(f"{symbol} 状态库缺少止损距离，无法重挂止损，保留现有条件单")
            self._store.commit()
            return
        await self._sync_symbol_stop(
            symbol,
            sl=sl,
            minute=self._minute_label(now_ms),
            seq=0,
            open_hour_ms=(now_ms // HOUR_MS) * HOUR_MS,
        )
        self._store.commit()

    async def _classify_missing_positions(self, now_ms: int) -> None:
        """仓位从交易所消失时判断是否止损出场，并登记 R7（docs/07 §9）。

        只处理状态库里仍记录、且带止损条件单 ID 的仓位；已实现盈亏取交易所
        `userTrades` 的 `realizedPnl - commission`。查询失败或没有成交记录时写事件并跳过，
        不用估算值冒充（红线 8、12）。调仓差额成交由 `_persist_report` 记账，此处跳过。
        """
        if self._client is None:
            return
        stored = self._store.list_strategy_positions(self.candidate.candidate_id)
        if not stored:
            return
        qtys, _entries = await self._positions_async()
        for row in stored:
            symbol = str(row["symbol"])
            if symbol in qtys or symbol in self._engine_closed:
                continue
            algo_id = row.get("client_algo_id")
            triggered = False
            if algo_id:
                try:
                    data = await self._client.get_algo_order(symbol, str(algo_id))
                except Exception as error:  # noqa: BLE001 - 查询失败不猜结论
                    await self._alert(f"{symbol} 条件单状态查询失败，未登记止损出场：{error}")
                    continue
                status = str(data.get("algoStatus") or data.get("status") or "").upper()
                triggered = "TRIGGER" in status
            try:
                trades = await self._client.user_trades(
                    symbol, start_time=int(row["updated_ms"]), end_time=now_ms, limit=1000
                )
            except Exception as error:  # noqa: BLE001 - 查询失败不猜结论
                await self._alert(f"{symbol} 成交明细查询失败，未登记止损出场：{error}")
                continue
            if not trades:
                await self._alert(f"{symbol} 仓位消失但无成交记录，未登记止损出场")
                continue
            net = float(sum(trade.realized_pnl - trade.commission for trade in trades))
            self._risk.record_exit(ts_ms=now_ms, net_pnl=net, hit_stop_type=triggered)
            self._add_realized(now_ms, net)
            self._store.insert_event(
                level="warn",
                event=f"{symbol} 交易所侧离场（{'止损' if triggered else '非止损'}）",
                symbol=symbol,
                detail={"realized": net, "triggered": triggered},
            )
        self._store.commit()

    async def _maybe_heartbeat(self, now_ms: int) -> None:
        """每 `heartbeat_minutes` 分钟写一次心跳（看门狗依据）。"""
        interval = self._engine_cfg.heartbeat_minutes * _MS_PER_MINUTE
        if now_ms - self._last_heartbeat_ms >= interval:
            self._last_heartbeat_ms = now_ms
            self._write_status(now_ms)

    def _write_status(self, now_ms: int, *, note: str | None = None) -> None:
        """写入引擎心跳与下一次调仓时间；同时写文件供看门狗读取。"""
        next_ms: int | None = None
        if self._last_rebalance_ms is not None:
            next_ms = self._last_rebalance_ms + self._strategy.rebalance_hours * HOUR_MS
        self._store.upsert_engine_status(
            candidate=self.candidate.candidate_id,
            mode=self.mode,
            pid=os.getpid(),
            started_ms=self._started_ms or now_ms,
            heartbeat_ms=now_ms,
            last_rebalance_ms=self._last_rebalance_ms,
            next_rebalance_ms=next_ms,
            version=_VERSION,
            note=note,
        )
        self._store.commit()
        path = self._heartbeat_path()
        path.parent.mkdir(parents=True, exist_ok=True)
        path.write_text(str(now_ms), encoding="utf-8")

    def _heartbeat_path(self) -> Path:
        """心跳文件路径：`<状态库目录>/<候选ID>-<模式>.heartbeat`。"""
        db_path = Path(self._config.storage.db_path)
        if not db_path.is_absolute():
            db_path = self._root / db_path
        return db_path.parent / f"{self.candidate.candidate_id}-{self.mode}.heartbeat"

    def remove_heartbeat(self) -> None:
        """正常退出（systemd stop）时删除心跳文件，看门狗据此判断是否需要重启。"""
        path = self._heartbeat_path()
        if path.is_file():
            path.unlink()

    def _minute_label(self, now_ms: int) -> str:
        return datetime.fromtimestamp(now_ms / 1000, tz=UTC).strftime("%Y%m%d%H%M")

    def _rules_for(self, symbol: str) -> SymbolRules:
        meta = self._feed.rules().get(symbol)
        if meta is None or meta.tick_size is None or meta.step_size is None:
            raise RunnerError(f"缺少 {symbol} 的 tickSize / stepSize（红线 12）")
        return SymbolRules(tick_size=float(meta.tick_size), step_size=float(meta.step_size))

    async def _rebalance(self, now_ms: int) -> None:
        """调仓时刻：取目标与实际对账，执行差额并记录调仓明细。"""
        hour_start = (now_ms // HOUR_MS) * HOUR_MS
        qtys, entries = await self._positions_async()
        equity = await self._equity(qtys)
        flatten = self._risk.on_equity(ts_ms=now_ms, equity=equity)
        self._save_risk_state(now_ms, equity)
        control = self._store.get_control_flags(self.candidate.candidate_id)
        if flatten:
            await self._halt_and_flatten(
                now_ms, qtys, entries, reason=str(self._risk.state.halt_reason or "R6/R8")
            )
            return
        if control["flatten_requested"]:
            await self._execute_intents(self._close_intents(qtys), hour_start, now_ms, entries, {})
            await self._sync_positions({})
            self._store.clear_flatten_request(self.candidate.candidate_id)
            self._store.commit()
            return

        blocked_reason = self._risk.open_blocked_reason(now_ms)
        if control["pause_open"]:
            blocked_reason = "控制页暂停开仓"
        if blocked_reason is not None:
            self._store.insert_event(
                level="warn",
                event=f"本次调仓只平不开：{blocked_reason}",
                symbol=None,
                detail={"candidate": self.candidate.candidate_id},
            )
            self._store.commit()
            self._write_scan(hour_start, [], qtys, reason=blocked_reason)
            return
        view = View(self._feed.market(), hour_start)
        sizing = effective_sizing_from_store(self._store, self._sizing)
        available_margin = await self._available_margin(equity)
        # 权益已按 min(启动余额, live_capital_cap) + 启动以来盈亏计算（docs/07 §5）
        base_equity = equity
        held = held_directions(qtys)
        # 已持仓按决策时刻已收盘价重估名义，与研究组合层同一口径（docs/13 §3，D44）
        held_book = self._held_notional(view, qtys)
        blocked = {
            symbol: until for symbol, until in self._blocked_until.items() if until > hour_start
        }
        decision = self._strategy.decide(view, held)
        planned, plan_stats = plan_positions(
            decision,
            view=view,
            equity=base_equity,
            available_margin=available_margin,
            sizing_cfg=sizing,
            exec_cfg=self._exec_cfg,
            portfolio_cfg=self._portfolio_cfg,
            fee_taker=self._fee_taker,
            blocked=blocked,
            held=held,
            held_notional=held_book,
            sizing_mode=str(sizing.sizing_mode),
        )
        books = await self._decision_books(decision.targets)
        step_sizes = {symbol: self._rules_for(symbol).step_size for symbol in self._feed.rules()}
        targets: dict[str, float] = {}
        # 中性策略本次目标只有一侧：本次不开新仓，已持仓按目标为空全部平掉（docs/13 §3 第 4 条）
        neutral_one_side = (
            decision.exposure == EXPOSURE_NEUTRAL
            and bool(decision.targets)
            and len({target.side for target in decision.targets}) < 2
        )
        if not (plan_stats.neutral_one_side or neutral_one_side):
            # 调仓目标是“完整组合”：组合层已跳过的同向持仓保留实际数量，只对新仓做差额，
            # 否则已持有的仓位会被当成目标为空平掉，与研究口径不一致（docs/07 §6、红线 4）。
            for symbol in sorted(plan_stats.kept_symbols):
                qty = float(qtys.get(symbol, 0.0))
                if abs(qty) > 1e-9:
                    targets[symbol] = qty
        for position in planned:
            qty = round_step_qty(
                position.notional / position.price_estimate, step_sizes[position.symbol]
            )
            if qty > 0.0:
                targets[position.symbol] = position.side * qty
        intents = plan_delta(qtys, targets, step_sizes=step_sizes)
        sl_map = {position.symbol: position.sl for position in planned}
        notionals = {position.symbol: position.notional for position in planned}
        reports = await self._execute_intents(
            intents, hour_start, now_ms, entries, sl_map, notional_by_symbol=notionals
        )
        await self._sync_positions(sl_map)
        self._last_rebalance_ms = now_ms

        self._write_scan(hour_start, planned, qtys)
        self._store.insert_rebalance_log(
            candidate=self.candidate.candidate_id,
            mode=self.mode,
            open_time=hour_start,
            finished_ms=self._now_ms(),
            equity=equity,
            long_notional=sum(
                qty * self._prices().get(symbol, 0.0) for symbol, qty in targets.items() if qty > 0
            ),
            short_notional=sum(
                -qty * self._prices().get(symbol, 0.0) for symbol, qty in targets.items() if qty < 0
            ),
            cost_bp=self._cost_bp(reports),
            est_cost_bp=self._estimated_cost_bp(reports, hour_start),
            n_targets=len(targets),
            n_orders=sum(len(report.fills) for report in reports),
            detail={
                "targets": targets,
                "intents": [
                    {"symbol": item.symbol, "qty": item.qty, "reduce_only": item.reduce_only}
                    for item in intents
                ],
                "blocked": blocked_reason,
                "book": books,
            },
        )
        self._store.insert_equity_snapshot(
            ts_ms=now_ms,
            wallet_balance=equity,
            unrealized_pnl=0.0,
            available_margin=available_margin,
        )
        self._store.commit()
        await self._notify(
            "open" if intents else "heartbeat",
            {
                "候选": self.candidate.candidate_id,
                "模式": self.mode,
                "目标数": len(targets),
                "订单数": sum(len(report.fills) for report in reports),
                "非金额摘要": "见看板调仓记录",
            },
        )

    async def _halt_and_flatten(
        self,
        now_ms: int,
        qtys: Mapping[str, float],
        entries: Mapping[str, float],
        *,
        reason: str,
    ) -> None:
        """R6 / R8 触发：告警、平掉全部持仓并写停机标志（docs/07 §9）。

        调仓整点与整点巡检都走这一条路径，避免回撤熔断要等到下一个调仓整点才发现。

        Args:
            now_ms: 当前 UTC 毫秒时间。
            qtys: 当前持仓（symbol → 带方向数量）。
            entries: 当前持仓入场价（paper / live 计算已实现盈亏用）。
            reason: 停机规则（`R6` / `R8`）。
        """
        await self._alert(f"{reason} 触发，平掉全部持仓")
        hour_start = (now_ms // HOUR_MS) * HOUR_MS
        if self.mode == "shadow":
            self._pending_shadow = [
                (intent, self._minute_label(hour_start), 0.0, 0.0)
                for intent in self._close_intents(qtys)
            ]
            self._pending_shadow_hour = now_ms // HOUR_MS
        else:
            await self._execute_intents(self._close_intents(qtys), hour_start, now_ms, entries, {})
        await self._sync_positions({})
        self._store.set_engine_halt(
            candidate=self.candidate.candidate_id,
            mode=self.mode,
            halted=True,
            reason=reason,
        )
        self._store.commit()

    def _held_notional(self, view: View, qtys: Mapping[str, float]) -> dict[str, float]:
        """已持仓按决策时刻已收盘价重估的名义价值（docs/13 §3，D44）。

        Args:
            view: 决策时刻视角（只用已收盘数据）。
            qtys: 当前持仓（symbol → 带方向数量）。

        Returns:
            symbol → 名义绝对值（USDT）。

        Raises:
            RunnerError: 某个持仓缺少已收盘价格（红线 12：不得用入场名义或 0 顶替）。
        """
        book: dict[str, float] = {}
        for symbol, qty in qtys.items():
            price = view.close(symbol)
            if price is None or price <= 0.0:
                raise RunnerError(f"{symbol} 缺少已收盘价格，无法按盯市名义计入组合上限（红线 12）")
            book[symbol] = abs(float(qty)) * float(price)
        return book

    async def _decision_books(self, targets: Sequence[Target]) -> dict[str, dict[str, float | str]]:
        """记录影子盘决策时刻的盘口（docs/07 §7）。

        Args:
            targets: 策略给出的目标。

        Returns:
            symbol → {`bid`, `ask`} 或 {`error`}；paper / live 返回空字典（执行器自带盘口检查）。
        """
        if self.mode != "shadow":
            return {}
        books: dict[str, dict[str, float | str]] = {}
        for symbol in sorted({target.symbol for target in targets}):
            try:
                bid, ask = await self._feed.book(symbol)
            except FeedError as error:
                books[symbol] = {"error": str(error)}
                continue
            books[symbol] = {"bid": bid, "ask": ask}
        return books

    async def _available_margin(self, equity: float) -> float:
        """可用保证金：paper / live 取账户，shadow 按权益 × 杠杆。"""
        if self.mode == "shadow":
            return equity * float(self._sizing.leverage) * 0.95
        if self._client is None:
            raise RunnerError("缺少交易所客户端")
        account = await self._client.account()
        return float(account.available_balance)

    def _close_intents(self, qtys: Mapping[str, float]) -> list[TradeIntent]:
        return [
            TradeIntent(symbol, -qty, True)
            for symbol, qty in sorted(qtys.items())
            if abs(qty) > 1e-9
        ]

    async def _execute_intents(
        self,
        intents: list[TradeIntent],
        hour_start: int,
        now_ms: int,
        entries: Mapping[str, float],
        sl_map: Mapping[str, float],
        notional_by_symbol: Mapping[str, float] | None = None,
    ) -> list[ExecutionReport]:
        """执行差额：shadow 记入待成交，paper / live 立即下单并挂止损。"""
        if not intents:
            return []
        if self.mode == "shadow":
            notionals = dict(notional_by_symbol or {})
            self._pending_shadow = [
                (
                    intent,
                    self._minute_label(hour_start),
                    float(sl_map.get(intent.symbol, 0.0)),
                    float(notionals.get(intent.symbol, 0.0)),
                )
                for intent in intents
            ]
            self._pending_shadow_hour = hour_start // HOUR_MS
            self._store.insert_event(
                level="info",
                event=f"影子盘待成交 {len(intents)} 笔（下一根 1h 开盘价）",
                symbol=None,
                detail={"candidate": self.candidate.candidate_id},
            )
            self._store.commit()
            return []
        if self._executor is None or self._client is None or self._stops is None:
            raise RunnerError("paper / live 模式缺少执行器")
        reports: list[ExecutionReport] = []
        minute = self._minute_label(hour_start)
        for seq, intent in enumerate(intents):
            rules = self._rules_for(intent.symbol)
            try:
                report = await self._executor.execute(
                    intent,
                    rules=rules,
                    alias=alias_for(intent.symbol),
                    minute=minute,
                    seq=seq,
                )
            except Exception as error:  # noqa: BLE001 - 单笔失败不得中断循环，也不得留下无止损仓位
                self._risk.record_order_error(now_ms)
                await self._alert(f"{intent.symbol} 执行失败：{error}")
                await self._protect_after_failed_intent(
                    intent,
                    sl=sl_map.get(intent.symbol),
                    minute=minute,
                    seq=seq,
                    hour_start=hour_start,
                )
                continue
            reports.append(report)
            self._persist_report(intent, report, entries.get(intent.symbol, 0.0))
            await self._sync_symbol_stop(
                intent.symbol,
                sl=sl_map.get(intent.symbol),
                minute=minute,
                seq=seq,
                open_hour_ms=hour_start,
            )

        self._store.commit()
        return reports

    async def _protect_after_failed_intent(
        self,
        intent: TradeIntent,
        *,
        sl: float | None,
        minute: str,
        seq: int,
        hour_start: int,
    ) -> None:
        """开仓意图执行失败后的兜底：按实际持仓补挂止损，补挂失败立即平仓（红线 7）。"""
        if intent.reduce_only:
            # 减仓失败时原止损仍在（reduceOnly 只减仓，不会扩大敞口）
            return
        try:
            await self._sync_symbol_stop(
                intent.symbol, sl=sl, minute=minute, seq=seq, open_hour_ms=hour_start
            )
        except Exception as stop_error:  # noqa: BLE001 - 补挂失败必须平仓并告警
            await self._alert(f"{intent.symbol} 执行失败后补挂止损失败：{stop_error}；立即平仓")
            qtys, _ = await self._positions_async()
            if abs(qtys.get(intent.symbol, 0.0)) > 1e-9:
                await self._close_symbol(
                    intent.symbol, qtys[intent.symbol], self._now_ms(), reason="止损补挂失败"
                )

    def _persist_report(
        self, intent: TradeIntent, report: ExecutionReport, entry_price: float
    ) -> None:
        """把成交写入 orders / fills（同一 clientOrderId 只记一次）。"""
        if report.filled_qty <= 0.0:
            return
        self._store.upsert_order(
            client_id=report.fills[0].client_id,
            symbol=intent.symbol,
            side=report.fills[0].side,
            order_type="MIXED",
            price=report.avg_price,
            qty=report.filled_qty,
            status="FILLED",
        )
        side = 1 if intent.qty > 0 else -1
        realized = 0.0
        if intent.reduce_only and entry_price > 0.0:
            # reduceOnly 单的方向与持仓相反：持仓方向 = −下单方向（否则已实现盈亏符号相反）
            position_side = -side
            realized = (report.avg_price - entry_price) * report.filled_qty * position_side
            self._add_realized(report.fills[0].ts_ms, realized)
        if intent.reduce_only:
            # 本引擎自己的减仓/平仓成交已在这里记账，避免交易所侧离场再算一次（docs/07 §9）
            self._engine_closed.add(intent.symbol)
        for fill in report.fills:
            self._store.insert_fill(
                exchange_trade_id=self._trade_id(fill.client_id),
                client_id=fill.client_id,
                symbol=fill.symbol,
                price=fill.price,
                qty=fill.qty,
                fee=fill.fee,
                fee_asset="USDT",
                realized_pnl=realized if len(report.fills) == 1 else 0.0,
                ts_ms=fill.ts_ms,
            )

    @staticmethod
    def _trade_id(client_id: str) -> int:
        """由 clientOrderId 得到稳定的伪成交 ID（状态库唯一约束用）。"""
        return zlib.crc32(client_id.encode("utf-8")) & 0x7FFFFFFF

    async def _sync_symbol_stop(
        self,
        symbol: str,
        *,
        sl: float | None,
        minute: str,
        seq: int,
        open_hour_ms: int,
    ) -> str | None:
        """按实际持仓与止损距离挂新止损、替换旧止损；无持仓则撤掉止损。

        触发价以开仓时刻（决策整点前一根已收盘）的标记价格为基准，
        与研究框架 `mark_1h` 口径一致（docs/13 §4）；缺标记价格时退回成交价并告警。

        Returns:
            新止损的 `clientAlgoId`；无持仓或已平仓时返回 None。
        """
        if self._client is None or self._stops is None:
            return None
        qty = 0.0
        entry = 0.0
        for item in await self._client.position_risk(symbol):
            value = float(item.get("positionAmt", 0.0))
            if abs(value) > 1e-9:
                qty = value
                entry = float(item.get("entryPrice", 0.0))
        if abs(qty) <= 1e-9:
            await self._stops.cancel_symbol(symbol)
            self._algo_ids.pop(symbol, None)
            return None
        if sl is None or entry <= 0.0:
            await self._close_symbol(symbol, qty, self._now_ms(), reason="缺少止损参数")
            return None
        rules = self._rules_for(symbol)
        reference = View(self._feed.market(), open_hour_ms).mark_close(symbol)
        if reference is None or reference <= 0.0:
            reference = entry
            await self._alert(f"{symbol} 缺少标记价格，止损基准退回成交价（mark_fallback）")
        trigger = stop_trigger_price(
            side=1 if qty > 0 else -1, sl=sl, reference_price=reference, tick_size=rules.tick_size
        )

        existing = await self._client.algo_open_orders(symbol)
        old_id = str(existing[0].get("clientAlgoId")) if existing else None
        try:
            algo_id = await self._stops.ensure(
                symbol=symbol,
                side=1 if qty > 0 else -1,
                qty=abs(qty),
                trigger_price=trigger,
                alias=alias_for(symbol),
                minute=minute,
                seq=seq,
                old_client_algo_id=old_id,
            )
        except Exception as error:  # noqa: BLE001 - 红线 7：止损无法确认（含交易所异常）立即平仓
            await self._alert(f"{symbol} 止损挂出失败，立即平仓：{error}")
            await self._close_symbol(symbol, qty, self._now_ms(), reason="止损挂出失败")
            return None
        self._algo_ids[symbol] = algo_id
        return algo_id

    async def _close_symbol(self, symbol: str, qty: float, now_ms: int, *, reason: str) -> None:
        """市价平掉某币全部持仓（reduceOnly），确认清零后才撤止损（红线 7）。

        Args:
            symbol: 交易对。
            qty: 当前持仓数量（带方向）。
            now_ms: 当前 UTC 毫秒时间。
            reason: 平仓原因（写事件与告警）。

        Raises:
            RunnerError: 缺少交易规则（红线 12）。
        """
        if self._client is None:
            return
        rules = self._rules_for(symbol)
        quantity = round_step_qty(abs(qty), rules.step_size)
        if quantity > 0.0:
            await self._client.place_order(
                symbol=symbol,
                side="SELL" if qty > 0 else "BUY",
                type="MARKET",
                quantity=f"{quantity:.10f}".rstrip("0").rstrip("."),
                reduceOnly="true",
            )
        remaining, _ = await self._positions_async()
        leftover = float(remaining.get(symbol, 0.0))
        if abs(leftover) > 1e-9:
            # 红线 7：平仓单可能只部分成交；确认清零之前不得撤条件单
            await self._alert(f"{symbol} 平仓后仍有持仓 {leftover}，保留止损单（红线 7）")
            self._store.insert_event(
                level="error",
                event=f"{symbol} 平仓未确认清零（{reason}）：保留止损单",
                symbol=symbol,
                detail={"candidate": self.candidate.candidate_id, "remaining": leftover},
            )
            self._store.commit()
            return
        if self._stops is not None:
            await self._stops.cancel_symbol(symbol)
        self._store.insert_event(
            level="warn",
            event=f"{symbol} 平仓：{reason}",
            symbol=symbol,
            detail={"candidate": self.candidate.candidate_id},
        )
        self._store.commit()

    async def _settle_shadow(self, hour_id: int) -> None:
        """影子盘在下一根 1h 收盘后按该根开盘价成交（与研究框架口径一致）。"""
        if self.mode != "shadow" or not self._pending_shadow:
            return
        if self._pending_shadow_hour is None or hour_id <= self._pending_shadow_hour:
            return
        open_time = self._pending_shadow_hour * HOUR_MS
        market = self._feed.market()
        # 与研究引擎同一视角：`open_time + 1h ≤ open_time` 的 K 线才可见（红线 1）。
        view = View(market, open_time)
        executor = ShadowExecutor(fee_rate=self._fee_taker)
        top = self._top_symbols(view)
        for intent, _, stop_distance, notional in self._pending_shadow:
            bars = self._feed.hourly.get(intent.symbol)
            if bars is None:
                await self._alert(f"影子盘成交缺少 {intent.symbol} 的 K 线")
                continue
            index = bars.bar_index(open_time)
            if index is None:
                await self._alert(f"影子盘成交缺少 {intent.symbol} 在 {open_time} 的 1h K 线")
                continue
            open_price = float(bars.open[index])
            # 半价差含 tickSize 下限、滑点用决策时刻已收盘的数据（与 docs/13 §4 同一实现）
            half_spread = half_spread_for(view, intent.symbol, self._exec_cfg, top)
            slip = estimate_slip(
                notional=notional if notional > 0.0 else abs(intent.qty) * open_price,
                mean_hourly_volume=view.mean_quote_volume(
                    intent.symbol, self._exec_cfg.impact_vol_hours
                )
                or 0.0,
                hourly_vol=view.hourly_vol(intent.symbol, self._exec_cfg.impact_vol_hours) or 0.0,
                slip_min_bp=self._exec_cfg.slip_min_bp,
                impact_y=self._exec_cfg.impact_y,
            )
            stop_price = 0.0
            entry_mark = 0.0
            if not intent.reduce_only:
                # 影子盘持仓保存止损价（不是止损距离），与研究引擎同一基准：
                # 决策时刻已收盘的标记价格 × (1 − side × sl)（docs/13 §4）
                reference = view.mark_close(intent.symbol)
                if reference is None or reference <= 0.0:
                    previous = bars.last_index_before(open_time)
                    reference = float(bars.close[previous]) if previous >= 0 else open_price
                    self._mark_fallback += 1
                entry_mark = reference
                if stop_distance > 0.0:
                    side = 1 if intent.qty > 0 else -1
                    stop_price = reference * (1.0 - side * stop_distance)
            fill = executor.fill(
                intent,
                open_price=open_price,
                half_spread=half_spread,
                slip=slip,
                ts_ms=open_time,
                client_id=f"sdw-{alias_for(intent.symbol)}-{self._minute_label(open_time)}",
            )
            self._apply_shadow_fill(intent, fill, stop_price, open_time, entry_mark)
        self._pending_shadow = []
        self._pending_shadow_hour = None
        self._store.commit()

    def _top_symbols(self, view: View) -> frozenset[str]:
        """当月 30 天成交额前 N 的币（决定半价差档位，docs/13 §4）。"""
        from trade.research.portfolio import top_volume_symbols

        return top_volume_symbols(view, view.universe_symbols(), self._exec_cfg.half_spread_top_n)

    def _apply_shadow_fill(
        self, intent: TradeIntent, fill: Any, stop_price: float, ts_ms: int, entry_mark: float = 0.0
    ) -> None:
        """更新影子盘虚拟持仓与已实现盈亏（`stop_price` 是止损价，不是止损距离）。

        Args:
            intent: 待成交差额。
            fill: 影子盘虚拟成交。
            stop_price: 止损价（0 表示无，例如平仓意图）。
            ts_ms: 成交时刻（毫秒）。
            entry_mark: 入场时的标记价格，用于逐仓强平价（docs/13 §4）。
        """
        candidate = self.candidate.candidate_id
        rows = {str(row["symbol"]): row for row in self._store.list_shadow_positions(candidate)}
        row = rows.get(intent.symbol)
        realized = 0.0
        if intent.reduce_only:
            if row is None:
                return
            side = int(row["side"])
            entry = float(row["entry_price"])
            opened = float(row["qty"])
            closed = min(opened, fill.qty)
            realized = (fill.price - entry) * closed * side - fill.fee
            remaining = opened - closed
            if remaining <= 1e-9:
                self._store.delete_shadow_position(candidate=candidate, symbol=intent.symbol)
            else:
                self._store.upsert_shadow_position(
                    candidate=candidate,
                    symbol=intent.symbol,
                    side=side,
                    qty=remaining,
                    entry_price=entry,
                    sl=float(row["sl"]),
                    opened_ms=int(row["opened_ms"]),
                    entry_mark=float(row.get("entry_mark") or 0.0),
                    liquidation_price=float(row.get("liquidation_price") or 0.0),
                    last_funding_ms=int(row.get("last_funding_ms") or 0),
                )
            self._risk.record_exit(ts_ms=ts_ms, net_pnl=realized, hit_stop_type=False)
            if realized:
                self._add_realized(ts_ms, realized)
        else:
            side = 1 if intent.qty > 0 else -1
            mark = entry_mark if entry_mark > 0.0 else fill.price
            liquidation = self._liquidation_price(side=side, entry_mark=mark)
            if row is not None and int(row["side"]) == side:
                opened = float(row["qty"])
                entry = float(row["entry_price"])
                qty = opened + fill.qty
                entry = (entry * opened + fill.price * fill.qty) / qty
                opened_ms = int(row["opened_ms"])
                previous_mark = float(row.get("entry_mark") or mark)
                previous_liquidation = float(row.get("liquidation_price") or 0.0)
            else:
                qty = fill.qty
                entry = fill.price
                opened_ms = ts_ms
                previous_mark = mark
                previous_liquidation = liquidation
            self._store.upsert_shadow_position(
                candidate=candidate,
                symbol=intent.symbol,
                side=side,
                qty=qty,
                entry_price=entry,
                sl=stop_price,
                opened_ms=opened_ms,
                entry_mark=previous_mark,
                liquidation_price=previous_liquidation or liquidation,
                last_funding_ms=ts_ms,
            )
            # 开仓手续费计入已实现（影子盘权益 = 初始权益 + 累计已实现 + 未实现）
            realized = -fill.fee
            self._add_realized(ts_ms, realized)

        self._store.insert_fill(
            exchange_trade_id=self._trade_id(fill.client_id),
            client_id=fill.client_id,
            symbol=fill.symbol,
            price=fill.price,
            qty=fill.qty,
            fee=fill.fee,
            fee_asset="USDT",
            realized_pnl=realized,
            ts_ms=fill.ts_ms,
        )
        self._store.upsert_order(
            client_id=fill.client_id,
            symbol=fill.symbol,
            side=fill.side,
            order_type="SHADOW",
            price=fill.price,
            qty=fill.qty,
            status="FILLED",
        )
        self._store.insert_event(
            level="info",
            event=f"影子盘成交 {fill.side} {intent.symbol}",
            symbol=intent.symbol,
            detail={"qty": fill.qty, "price": fill.price, "fee": fill.fee},
        )

    def _write_scan(
        self,
        hour_start: int,
        planned: list[Any],
        qtys: Mapping[str, float],
        *,
        reason: str | None = None,
    ) -> None:
        """把本次调仓的目标与过滤结果写入旧看板的 scan 表（调仓记录页数据源）。"""
        now = self._now_ms()
        states = [
            {
                "symbol": position.symbol,
                "alias": alias_for(position.symbol),
                "open_time": hour_start,
                "seq": seq,
                "status": "tradable",
                "prefilter": 1,
                "p": None,
                "m": float(position.side),
                "decision": "open" if reason is None else "skip",
                "skip_reason": reason,
                "spread_bp": None,
                "processed_ms": None,
            }
            for seq, position in enumerate(planned)
        ]
        self._store.write_scan(
            cycle={
                "open_time": hour_start,
                "started_ms": hour_start,
                "finished_ms": now,
                "n_symbols": len({p.symbol for p in planned} | set(qtys)),
                "n_prefilter": len(planned),
                "n_signal": len(planned),
                "n_opened": 0 if reason is not None else len(planned),
            },
            states=states,
        )

    def _save_risk_state(self, now_ms: int, equity: float) -> None:
        """把当日风控状态写入状态库（看板读取；停机标志同步旧表）。

        当日 00:00 权益一并写入：重启后 R5 / R6 的当日亏损基准不能重设为重启时刻权益
        （docs/07 §2 第 5 条、§9）。
        """
        day = datetime.fromtimestamp(now_ms / 1000, tz=UTC).strftime("%Y-%m-%d")
        row = self._store.get_risk_state(day)
        realized = float(row["realized_pnl"]) if row is not None else 0.0
        halted = 1 if self._risk.halt_flag(now_ms) else 0
        self._store.set_halt_flag(halted, date=day)
        self._store.update_risk_state(
            day,
            realized_pnl=realized,
            peak_equity=max(self._risk.state.peak_equity, equity),
            day_start_equity=float(self._risk.state.day_start_equity),
            consecutive_losses=self._risk.state.consecutive_losses,
            safe_mode_reason=self._risk.safe_reason,
        )

    def _add_realized(self, now_ms: int, pnl: float) -> None:
        """累加当日已实现盈亏（影子盘与交易所成交都走这里）。"""
        day = datetime.fromtimestamp(now_ms / 1000, tz=UTC).strftime("%Y-%m-%d")
        row = self._store.get_risk_state(day)
        realized = (float(row["realized_pnl"]) if row is not None else 0.0) + pnl
        halted = 1 if self._risk.halt_flag(now_ms) else 0
        self._store.set_halt_flag(halted, date=day)
        self._store.update_risk_state(day, realized_pnl=realized)

    def _cost_bp(self, reports: list[ExecutionReport]) -> float | None:
        """实际成交相对最近收盘价的成本（bp，正数为成本）。"""
        prices = self._prices()
        total_notional = 0.0
        total_cost = 0.0
        for report in reports:
            ref = prices.get(report.symbol)
            if not ref or ref <= 0.0 or report.filled_qty <= 0.0:
                continue
            side = 1 if report.fills[0].side == "BUY" else -1
            cost = side * (report.avg_price - ref) / ref
            total_cost += cost * report.notional
            total_notional += report.notional
        if total_notional <= 0.0:
            return None
        return total_cost / total_notional / _BP

    def _estimated_cost_bp(self, reports: list[ExecutionReport], hour_start: int) -> float | None:
        """研究框架的保守成本口径（半价差 + 最小滑点，bp）。"""
        if not reports:
            return None
        return float(self._exec_cfg.half_spread_other_bp + self._exec_cfg.slip_min_bp)

    async def _patrol(self, now_ms: int) -> None:
        """非调仓整点巡检：影子盘结算、敞口、下架、控制请求、止损齐全与止损 / 强平。"""
        self._engine_closed.clear()
        if self.mode == "shadow":
            # 与研究执行口径一致：资金费 → 逐仓强平 → 止损 → 下架 / 断档（docs/13 §4）
            self._shadow_funding(now_ms)
            self._shadow_liquidations(now_ms)
        else:
            await self._classify_missing_positions(now_ms)
        qtys, entries = await self._positions_async()
        prices = self._prices()
        equity = await self._equity(qtys)
        if qtys:
            if not all(symbol in prices for symbol in qtys):
                self._risk.set_data_stale(True)
            else:
                net = net_exposure(qtys, prices)
                if self._risk.update_net_exposure(net=net, equity=equity, ts_ms=now_ms):
                    self._risk.enter_safe_mode("净敞口超限超过宽限期")
                    await self._alert(
                        f"净敞口 {net:.2f} 超过上限 {self._engine_cfg.net_exposure_cap}"
                    )
        # R5~R8 每小时巡检同样推进（docs/07 §6、§9）：R6 / R8 触发即全平并写停机标志
        if self._risk.on_equity(ts_ms=now_ms, equity=equity):
            await self._halt_and_flatten(
                now_ms, qtys, entries, reason=str(self._risk.state.halt_reason or "R6/R8")
            )
            qtys = {}
        for symbol, qty in list(qtys.items()):
            status = self._feed.status(symbol)
            if status and status != "TRADING":
                await self._alert(f"{symbol} 交易状态为 {status}，平仓")
                if self.mode == "shadow":
                    self._force_shadow_close(symbol, qty, now_ms, reason="交易状态非 TRADING")
                else:
                    await self._close_symbol(symbol, qty, now_ms, reason="交易状态非 TRADING")
        control = self._store.get_control_flags(self.candidate.candidate_id)
        if control["flatten_requested"]:
            if self.mode == "shadow":
                self._pending_shadow = [
                    (intent, self._minute_label((now_ms // HOUR_MS) * HOUR_MS), 0.0, 0.0)
                    for intent in self._close_intents(qtys)
                ]
                self._pending_shadow_hour = now_ms // HOUR_MS
            else:
                await self._execute_intents(
                    self._close_intents(qtys),
                    (now_ms // HOUR_MS) * HOUR_MS,
                    now_ms,
                    {},
                    {},
                )
            self._store.clear_flatten_request(self.candidate.candidate_id)
            self._store.commit()
        if self.mode == "shadow":
            self._shadow_stop_checks(now_ms)
            self._shadow_gaps(now_ms)
        else:
            await self._reconcile_stops(now_ms)
        await self._sync_positions()
        equity = await self._equity(qtys)

        self._store.insert_equity_snapshot(
            ts_ms=now_ms,
            wallet_balance=equity,
            unrealized_pnl=0.0,
            available_margin=equity * float(self._sizing.leverage),
        )
        self._save_risk_state(now_ms, equity)
        self._store.commit()

    def _liquidation_price(self, *, side: int, entry_mark: float) -> float:
        """逐仓强平价（与 `docs/13` §4、研究引擎同一公式）。"""
        leverage = float(self._sizing.leverage)
        buffer = 1.0 / leverage - self._sizing.maint_margin_rate
        return entry_mark * (1.0 - side * buffer)

    def _shadow_close_before(self, symbol: str, ts_ms: int) -> float | None:
        """`ts_ms` 时刻已收盘的最后一根 1h 收盘价（红线 1）。"""
        bars = self._feed.hourly.get(symbol)
        if bars is None:
            return None
        index = bars.last_index_before(ts_ms)
        if index < 0:
            return None
        return float(bars.close[index])

    def _shadow_funding_estimate(self, symbol: str, series: Any, now_ms: int) -> float | None:
        """资金费缺失时的每小时费率估计（docs/13 §1）：7 天均值 → U(R) 中位数。"""
        lookback = _FUNDING_FALLBACK_DAYS * DAY_MS
        if series is not None:
            recent = series.mean_between(now_ms - lookback, now_ms)
            if recent is not None:
                self._store.insert_event(
                    level="warn",
                    event=f"{symbol} 资金费缺失：按过去 7 天均值估算",
                    symbol=symbol,
                    detail={"hourly_rate": float(recent)},
                )
                return float(recent)
        market = self._feed.market()
        values: list[float] = []
        for other in sorted(market.universe.symbols_at(now_ms)):
            other_series = market.funding_series(other)
            if other_series is None:
                continue
            value = other_series.mean_between(now_ms - lookback, now_ms)
            if value is not None:
                values.append(float(value))
        if not values:
            self._store.insert_event(
                level="error",
                event=f"{symbol} 资金费缺失且 U(R) 无记录：本次不结算（不按 0 计）",
                symbol=symbol,
                detail={},
            )
            return None
        median = float(statistics.median(values))
        self._store.insert_event(
            level="warn",
            event=f"{symbol} 资金费缺失：按 U(R) 中位数估算",
            symbol=symbol,
            detail={"hourly_rate": median},
        )
        return median

    def _shadow_funding(self, now_ms: int) -> None:
        """按研究口径结算影子盘资金费（docs/13 §4、§1）：多头付正费率。"""
        market = self._feed.market()
        candidate = self.candidate.candidate_id
        for row in self._store.list_shadow_positions(candidate):
            symbol = str(row["symbol"])
            side = int(row["side"])
            qty = float(row["qty"])
            last_ms = int(row.get("last_funding_ms") or row.get("opened_ms") or 0)
            if qty <= 0.0 or last_ms >= now_ms:
                continue
            series = market.funding_series(symbol)
            applied = False
            if series is not None:
                times, rates = series.settlements_between(last_ms, now_ms)
                for calc_ms, rate in zip(times.tolist(), rates.tolist(), strict=True):
                    price = self._shadow_close_before(symbol, int(calc_ms))
                    if price is None or price <= 0.0:
                        raise RunnerError(
                            f"{symbol} 在 {int(calc_ms)} 结算资金费缺少已收盘价格（红线 12）"
                        )
                    self._add_realized(int(calc_ms), -(side * qty * price * float(rate)))
                    applied = True
                if not applied:
                    last = series.last_calc_time(now_ms)
                    gap_hours = None if last is None else (now_ms - last) / HOUR_MS
                    if gap_hours is None or gap_hours > series.typical_gap_hours() * 1.5:
                        rate = self._shadow_funding_estimate(symbol, series, now_ms)
                        if rate is None:
                            continue
                        price = self._shadow_close_before(symbol, now_ms)
                        if price is None or price <= 0.0:
                            raise RunnerError(
                                f"{symbol} 在 {now_ms} 结算资金费缺少已收盘价格（红线 12）"
                            )
                        self._add_realized(now_ms, -(side * qty * price * rate))
            else:
                rate = self._shadow_funding_estimate(symbol, None, now_ms)
                if rate is None:
                    continue
                price = self._shadow_close_before(symbol, now_ms)
                if price is None or price <= 0.0:
                    raise RunnerError(f"{symbol} 在 {now_ms} 结算资金费缺少已收盘价格（红线 12）")
                self._add_realized(now_ms, -(side * qty * price * rate))
            self._store.set_shadow_funding_ms(
                candidate=candidate, symbol=symbol, last_funding_ms=now_ms
            )
        self._store.commit()

    def _shadow_liquidations(self, now_ms: int) -> None:
        """影子盘逐仓强平（docs/13 §4）：标记价格开盘越过强平价时损失全部逐仓保证金。"""
        hour_start = (now_ms // HOUR_MS) * HOUR_MS
        market = self._feed.market()
        candidate = self.candidate.candidate_id
        for row in self._store.list_shadow_positions(candidate):
            symbol = str(row["symbol"])
            side = int(row["side"])
            qty = float(row["qty"])
            entry = float(row["entry_price"])
            if qty <= 0.0:
                continue
            liquidation = float(row.get("liquidation_price") or 0.0)
            if liquidation <= 0.0:
                mark_entry = float(row.get("entry_mark") or 0.0) or entry
                liquidation = self._liquidation_price(side=side, entry_mark=mark_entry)
                self._store.upsert_shadow_position(
                    candidate=candidate,
                    symbol=symbol,
                    side=side,
                    qty=qty,
                    entry_price=entry,
                    sl=float(row["sl"]),
                    opened_ms=int(row["opened_ms"]),
                    entry_mark=mark_entry,
                    liquidation_price=liquidation,
                    last_funding_ms=int(row.get("last_funding_ms") or 0),
                )
                self._store.insert_event(
                    level="warn",
                    event=f"{symbol} 影子盘缺强平价：按入场价重算（旧记录迁移）",
                    symbol=symbol,
                    detail={"liquidation_price": liquidation},
                )
            bars = self._feed.hourly.get(symbol)
            if bars is None:
                continue
            index = bars.last_index_before(hour_start)
            if index < 0:
                continue
            bar_ts = int(bars.open_time[index])
            mark = market.mark_bars(symbol)
            mark_index = mark.bar_index(bar_ts) if mark is not None else None
            if mark is not None and mark_index is not None:
                mark_open = float(mark.open[mark_index])
            else:
                mark_open = float(bars.open[index])
            if (side > 0 and mark_open > liquidation) or (side < 0 and mark_open < liquidation):
                continue
            self._close_shadow_forced(
                symbol=symbol,
                side=side,
                qty=qty,
                price=mark_open,
                realized=-qty * entry / float(self._sizing.leverage),
                ts_ms=now_ms,
                reason="逐仓强平",
            )
        self._store.commit()

    def _shadow_gaps(self, now_ms: int) -> None:
        """影子盘下架 / 断档超过 24 小时强平（docs/13 §4）：最后收盘价 + 2×滑点 + 1% 惩罚。"""
        candidate = self.candidate.candidate_id
        for row in self._store.list_shadow_positions(candidate):
            symbol = str(row["symbol"])
            side = int(row["side"])
            qty = float(row["qty"])
            entry = float(row["entry_price"])
            bars = self._feed.hourly.get(symbol)
            if bars is None or bars.open_time.size == 0:
                continue
            index = bars.last_index_before(now_ms + 1)
            if index < 0:
                continue
            last_ts = int(bars.open_time[index])
            if now_ms - last_ts <= _GAP_HOURS * HOUR_MS:
                continue
            price = float(bars.close[index])
            view = View(self._feed.market(), last_ts)
            slip = estimate_slip(
                notional=qty * entry,
                mean_hourly_volume=view.mean_quote_volume(symbol, self._exec_cfg.impact_vol_hours)
                or 0.0,
                hourly_vol=view.hourly_vol(symbol, self._exec_cfg.impact_vol_hours) or 0.0,
                slip_min_bp=self._exec_cfg.slip_min_bp,
                impact_y=self._exec_cfg.impact_y,
            )
            exit_price = price * (
                1.0 - side * (slip * self._exec_cfg.stop_slip_mult + self._exec_cfg.delist_penalty)
            )
            realized = (exit_price - entry) * qty * side - qty * exit_price * self._fee_taker
            self._close_shadow_forced(
                symbol=symbol,
                side=side,
                qty=qty,
                price=exit_price,
                realized=realized,
                ts_ms=now_ms,
                reason="下架或断档超过 24 小时",
            )
        self._store.commit()

    def _close_shadow_forced(
        self,
        *,
        symbol: str,
        side: int,
        qty: float,
        price: float,
        realized: float,
        ts_ms: int,
        reason: str,
    ) -> None:
        """影子盘强制离场：删虚拟持仓、记成交与已实现盈亏、登记 R7、写事件。"""
        candidate = self.candidate.candidate_id
        client_id = f"sdw-{alias_for(symbol)}-{self._minute_label(ts_ms)}"
        fee = 0.0 if reason == "逐仓强平" else qty * price * self._fee_taker
        self._store.delete_shadow_position(candidate=candidate, symbol=symbol)
        self._add_realized(ts_ms, realized)
        self._risk.record_exit(ts_ms=ts_ms, net_pnl=realized, hit_stop_type=True)
        self._store.insert_fill(
            exchange_trade_id=self._trade_id(f"{client_id}-{reason}"),
            client_id=client_id,
            symbol=symbol,
            price=price,
            qty=qty,
            fee=fee,
            fee_asset="USDT",
            realized_pnl=realized,
            ts_ms=ts_ms,
        )
        self._store.insert_event(
            level="error",
            event=f"{symbol} 影子盘离场：{reason}",
            symbol=symbol,
            detail={"side": side, "qty": qty, "price": price, "realized": realized},
        )
        self._store.commit()

    def _shadow_stop_checks(self, now_ms: int) -> None:
        """影子盘止损：按标记价格触发、按成交价 K 线开盘成交（docs/13 §4）。

        与研究框架一致：触发用 `mark_1h` 的 low/high，缺标记价格时退回成交价 K 线并计数；
        成交价含半价差与 `stop_slip_mult` 倍滑点。
        """
        positions = self._store.list_shadow_positions(self.candidate.candidate_id)
        hour_start = (now_ms // HOUR_MS) * HOUR_MS
        for row in positions:
            symbol = str(row["symbol"])
            bars = self._feed.hourly.get(symbol)
            if bars is None or bars.open_time.size == 0:
                continue
            index = bars.last_index_before(hour_start)
            if index < 0:
                continue
            side = int(row["side"])
            stop = float(row["sl"])
            qty = float(row["qty"])
            if stop <= 0.0 or qty <= 0.0:
                continue
            bar_ts = int(bars.open_time[index])
            mark = self._feed.market().mark_bars(symbol)
            mark_index = mark.bar_index(bar_ts) if mark is not None else None
            if mark is not None and mark_index is not None:
                low = float(mark.low[mark_index])
                high = float(mark.high[mark_index])
            else:
                low = float(bars.low[index])
                high = float(bars.high[index])
                self._mark_fallback += 1
            open_price = float(bars.open[index])
            # 与研究引擎同一口径：视角停在触发 K 线的 open_time（只用该时刻之前已收盘的数据），
            # 半价差含 tickSize 下限，滑点用持仓名义（入场数量 × 入场价）。
            view = View(self._feed.market(), bar_ts)
            top = self._top_symbols(view)
            half_spread = half_spread_for(view, symbol, self._exec_cfg, top)
            entry = float(row["entry_price"])
            slip = estimate_slip(
                notional=qty * entry,
                mean_hourly_volume=view.mean_quote_volume(symbol, self._exec_cfg.impact_vol_hours)
                or 0.0,
                hourly_vol=view.hourly_vol(symbol, self._exec_cfg.impact_vol_hours) or 0.0,
                slip_min_bp=self._exec_cfg.slip_min_bp,
                impact_y=self._exec_cfg.impact_y,
            )
            cost = half_spread + slip * self._exec_cfg.stop_slip_mult
            triggered = (side > 0 and low <= stop) or (side < 0 and high >= stop)
            if not triggered:
                continue
            base = min(open_price, stop) if side > 0 else max(open_price, stop)
            price = base * (1.0 - cost) if side > 0 else base * (1.0 + cost)

            realized = (price - entry) * qty * side - qty * price * self._fee_taker
            self._store.delete_shadow_position(candidate=self.candidate.candidate_id, symbol=symbol)
            client_id = f"stp-{alias_for(symbol)}-{self._minute_label(now_ms)}"
            self._store.insert_fill(
                exchange_trade_id=self._trade_id(client_id),
                client_id=client_id,
                symbol=symbol,
                price=price,
                qty=qty,
                fee=qty * price * self._fee_taker,
                fee_asset="USDT",
                realized_pnl=realized,
                ts_ms=now_ms,
            )
            self._add_realized(now_ms, realized)
            self._risk.record_exit(ts_ms=now_ms, net_pnl=realized, hit_stop_type=True)
            self._blocked_until[symbol] = now_ms + self._exec_cfg.cooldown_hours * HOUR_MS
            self._store.insert_event(
                level="warn",
                event=f"影子盘止损触发 {symbol}",
                symbol=symbol,
                detail={"price": price, "pnl": realized},
            )
        self._store.commit()

    def _force_shadow_close(self, symbol: str, qty: float, now_ms: int, *, reason: str) -> None:
        """影子盘按最近收盘价立即平仓（下架 / 状态异常）。"""
        price = self._prices().get(symbol)
        if price is None:
            return
        rows = {
            str(item["symbol"]): item
            for item in self._store.list_shadow_positions(self.candidate.candidate_id)
        }
        row = rows.get(symbol)
        if row is None:
            return
        entry = float(row["entry_price"])
        side = int(row["side"])
        realized = (price - entry) * abs(qty) * side - abs(qty) * price * self._fee_taker
        self._store.delete_shadow_position(candidate=self.candidate.candidate_id, symbol=symbol)
        client_id = f"ext-{alias_for(symbol)}-{self._minute_label(now_ms)}"
        self._store.insert_fill(
            exchange_trade_id=self._trade_id(client_id),
            client_id=client_id,
            symbol=symbol,
            price=price,
            qty=abs(qty),
            fee=abs(qty) * price * self._fee_taker,
            fee_asset="USDT",
            realized_pnl=realized,
            ts_ms=now_ms,
        )
        self._add_realized(now_ms, realized)
        self._store.insert_event(
            level="warn",
            event=f"影子盘强制平仓 {symbol}：{reason}",
            symbol=symbol,
            detail={"price": price, "pnl": realized},
        )

    async def _maybe_daily_report(self, now_ms: int) -> None:
        """每日 UTC 日报（权益、持仓、风控状态；受盈亏遮蔽约束）。"""
        target = self._engine_cfg.daily_report_utc
        hour, minute = (int(part) for part in target.split(":"))
        now = datetime.fromtimestamp(now_ms / 1000, tz=UTC)
        if (now.hour, now.minute) < (hour, minute):
            return
        day = now.strftime("%Y-%m-%d")
        if self._last_report_day == day:
            return
        self._last_report_day = day
        qtys, _ = await self._positions_async()
        equity = await self._equity(qtys)
        payload: dict[str, object] = {
            "候选": self.candidate.candidate_id,
            "模式": self.mode,
            "日期": day,
            "持仓数": len(qtys),
            "风控": self._risk.safe_reason or "正常",
        }
        if not self._pnl_hidden():
            payload["权益"] = round(equity, 4)
        await self._notify("daily", payload)

    async def _notify(self, event: str, payload: Mapping[str, object]) -> None:
        """发送通知；失败只记状态库，绝不影响交易（docs/07 §6.9）。"""
        if self._notifier is None:
            return
        try:
            await self._notifier.send(event, dict(payload))
        except Exception as error:  # noqa: BLE001 - 通知失败不能影响交易
            self._store.insert_event(
                level="error",
                event=f"通知失败：{event}：{error}",
                symbol=None,
                detail={"candidate": self.candidate.candidate_id},
            )
            self._store.commit()

    async def _alert(self, text: str) -> None:
        """记录并推送一条告警。"""
        self._store.insert_event(
            level="error",
            event=text,
            symbol=None,
            detail={"candidate": self.candidate.candidate_id, "mode": self.mode},
        )
        self._store.commit()
        await self._notify(
            "alert", {"候选": self.candidate.candidate_id, "模式": self.mode, "原因": text}
        )

    def _pnl_hidden(self) -> bool:
        """shadow / paper 且候选尚未通过最终检验时不展示虚拟收益（docs/07 §6.11）。"""
        if not self._engine_cfg.hide_pnl_until_final:
            return False
        return self.mode in {"shadow", "paper"} and self._entry.get("final") in {
            "pending",
            "running",
        }
