"""研究指标：夏普、实现 β、alpha 夏普、回撤、月度、bootstrap 与 Deflated Sharpe（docs/13 §7）。"""

from __future__ import annotations

from datetime import UTC, datetime

import numpy as np
import pandas as pd  # type: ignore[import-untyped]

from trade.research.config import BootstrapConfig
from trade.research.dsr import deflated_sharpe_research as _deflated
from trade.research.engine import RunResult, Trade


def utc_day(ts_ms: int) -> str:
    """UTC 日 `YYYY-MM-DD`。"""
    day = datetime.fromtimestamp(ts_ms // 1000, tz=UTC)
    return f"{day.year:04d}-{day.month:02d}-{day.day:02d}"


def daily_equity(result: RunResult) -> pd.Series:
    """按 UTC 日取最后权益（自然日补齐）。"""
    series = pd.Series(result.equity, index=pd.to_datetime(result.equity_ts, unit="ms", utc=True))
    daily = series.resample("1D").last().dropna()
    if daily.empty:
        return daily
    return daily.reindex(pd.date_range(daily.index.min(), daily.index.max(), freq="D")).ffill()


def max_drawdown(equity: pd.Series) -> float:
    """最大回撤（正数，0.2 = 20%）。"""
    if equity.size < 2:
        return 0.0
    peak = equity.cummax()
    return float(((peak - equity) / peak).max())


def monthly_returns(equity: pd.Series) -> pd.Series:
    """月度收益（补零月）。"""
    if equity.size < 2:
        return pd.Series(dtype="float64")
    monthly = equity.resample("1ME").last().dropna()
    if monthly.size < 2:
        return pd.Series(dtype="float64")
    returns = monthly.pct_change().dropna()
    full = pd.date_range(returns.index.min(), returns.index.max(), freq="1ME")
    return returns.reindex(full).fillna(0.0)


def yearly_returns(equity: pd.Series) -> dict[str, float]:
    """每年收益。"""
    if equity.size < 2:
        return {}
    yearly = equity.resample("1YE").last().dropna()
    if yearly.size < 2:
        return {}
    returns = yearly.pct_change().dropna()
    return {str(index.year): float(value) for index, value in returns.items()}


def compound_monthly(equity: pd.Series) -> float:
    """复合月化 = (期末 ÷ 期初)^(1 ÷ 月数) − 1（docs/13 §7）。"""
    if equity.size < 2 or float(equity.iloc[0]) <= 0.0:
        return 0.0
    months = max(1.0, (equity.index[-1] - equity.index[0]).days / 30.4375)
    growth = float(equity.iloc[-1]) / float(equity.iloc[0])
    if growth <= 0.0:
        return -1.0
    return float(growth ** (1.0 / months) - 1.0)


def longest_drawdown_days(equity: pd.Series) -> float:
    """最长回撤持续天数（日权益在水下连续天数，docs/13 §7）。"""
    if equity.size < 2:
        return 0.0
    peak = equity.cummax()
    under = equity < peak
    longest = 0
    current = 0
    for flag in under.to_numpy():
        current = current + 1 if bool(flag) else 0
        longest = max(longest, current)
    return float(longest)


def worst_week(equity: pd.Series) -> float:
    """最差单周收益（按 UTC 周重采样，docs/13 §7）。"""
    if equity.size < 2:
        return 0.0
    weekly = equity.resample("1W").last().dropna()
    if weekly.size < 2:
        return 0.0
    returns = weekly.pct_change().dropna()
    return float(returns.min()) if returns.size else 0.0


def block_bootstrap_mean(
    values: np.ndarray, *, block_days: int, iters: int, seed: int
) -> dict[str, float]:
    """日收益均值的移动块 bootstrap 置信区间（docs/13 §7，块长按 UTC 日）。

    块长 `block_days` 天、`iters` 次、`seed`；输出均值的 90% 与 95% 置信区间。

    Args:
        values: 日收益数组（已按 UTC 日补齐）。
        block_days: 块长（天），必须 ≥ 1。
        iters: 重抽次数。
        seed: 随机种子。

    Returns:
        {`mean`, `lower_90`, `upper_90`, `lower_95`, `upper_95`, `n_obs`}。

    Raises:
        ValueError: 块长非正（红线 12：不得静默退回逐日独立重抽）。
    """
    array = np.asarray(values, dtype="float64")
    if block_days <= 0:
        raise ValueError(f"bootstrap 块长必须为正：{block_days}（docs/13 §7）")
    if array.size == 0:
        return {
            "mean": 0.0,
            "lower_90": 0.0,
            "upper_90": 0.0,
            "lower_95": 0.0,
            "upper_95": 0.0,
            "n_obs": 0.0,
        }
    n_obs = int(array.size)
    block = min(int(block_days), n_obs)
    n_blocks = int(np.ceil(n_obs / block))
    rng = np.random.default_rng(seed)
    means = np.empty(iters, dtype="float64")
    for index in range(iters):
        starts = rng.integers(0, n_obs - block + 1, size=n_blocks)
        sample = np.concatenate([array[start : start + block] for start in starts])[:n_obs]
        means[index] = float(sample.mean())
    return {
        "mean": float(array.mean()),
        "lower_90": float(np.quantile(means, 0.05)),
        "upper_90": float(np.quantile(means, 0.95)),
        "lower_95": float(np.quantile(means, 0.025)),
        "upper_95": float(np.quantile(means, 0.975)),
        "n_obs": float(n_obs),
    }


def deflated_sharpe_research(
    sharpe: float,
    trial_sharpes: list[float],
    *,
    skew: float,
    kurtosis: float,
    n_obs: int,
) -> float:
    """Deflated Sharpe（研究框架口径，docs/13 §7、1 号 B 第 15 条 l 款）。

    实现在 `trade.research.dsr`，此处保留同名入口供指标层调用。
    """
    return _deflated(sharpe, trial_sharpes, skew=skew, kurtosis=kurtosis, n_obs=n_obs)


def bootstrap_trade_bp(
    trades: list[Trade], *, iters: int, seed: int, block_days: int, alpha: float = 0.05
) -> dict[str, float]:
    """单笔净期望（bp）的 UTC 日移动块 bootstrap 95% 置信区间（docs/13 §7）。

    块长与全部 bootstrap 相同（`bootstrap.block_days` 天），不得逐日独立重抽。

    Args:
        trades: 交易列表（名义 ≤ 0 的不计入）。
        iters: 重抽次数。
        seed: 随机种子。
        block_days: 块长（UTC 日）。
        alpha: 显著性水平（默认 0.05，输出 95% 区间）。

    Returns:
        {`lower_bp`, `upper_bp`, `mean_bp`, `n_days`, `n_trades`}。

    Raises:
        ValueError: 块长非正（红线 12）。
    """
    if block_days <= 0:
        raise ValueError(f"bootstrap 块长必须为正：{block_days}（docs/13 §7）")
    valid = [trade for trade in trades if trade.notional > 0.0]
    if not valid:
        return {"lower_bp": 0.0, "upper_bp": 0.0, "mean_bp": 0.0, "n_days": 0.0, "n_trades": 0.0}
    by_day: dict[str, list[float]] = {}
    for trade in valid:
        by_day.setdefault(utc_day(trade.entry_ts), []).append(
            trade.net_pnl / trade.notional * 10_000.0
        )
    days = sorted(by_day)
    totals = np.asarray([sum(by_day[day]) for day in days], dtype="float64")
    counts = np.asarray([len(by_day[day]) for day in days], dtype="float64")
    n_days = int(totals.size)
    mean_bp = float(totals.sum() / counts.sum()) if counts.sum() > 0 else 0.0
    block = min(int(block_days), n_days)
    n_blocks = int(np.ceil(n_days / block))
    rng = np.random.default_rng(seed)
    means = np.empty(iters, dtype="float64")
    for index in range(iters):
        starts = rng.integers(0, n_days - block + 1, size=n_blocks)
        offsets = [
            offset for start in starts.tolist() for offset in range(int(start), int(start) + block)
        ]
        picked = np.asarray(offsets[:n_days], dtype="int64")
        total = float(totals[picked].sum())
        count = float(counts[picked].sum())
        means[index] = total / count if count > 0 else 0.0
    return {
        "lower_bp": float(np.quantile(means, alpha / 2.0)),
        "upper_bp": float(np.quantile(means, 1.0 - alpha / 2.0)),
        "mean_bp": mean_bp,
        "n_days": float(n_days),
        "n_trades": float(len(valid)),
    }


def fold_returns(result: RunResult, start_ms: int, end_ms: int) -> pd.Series:
    """取 [start_ms, end_ms) 内的日收益（滚动验证拼接用）。"""
    daily = result.daily_returns()
    if daily.empty:
        return daily
    mask = (daily.index >= pd.Timestamp(start_ms, unit="ms", tz="UTC")) & (
        daily.index < pd.Timestamp(end_ms, unit="ms", tz="UTC")
    )
    return daily[mask]


def annualized_sharpe(returns: pd.Series) -> float:
    """日收益年化夏普。"""
    if returns.size < 2:
        return 0.0
    std = float(returns.std(ddof=1))
    return float(returns.mean() / std * np.sqrt(365)) if std > 0.0 else 0.0


def annualized_vol(returns: pd.Series) -> float:
    """日收益年化波动 = 日收益标准差 × √365（docs/13 §7，选档条件 d 款使用）。"""
    if returns.size < 2:
        return 0.0
    value = float(returns.std(ddof=1) * np.sqrt(365.0))
    return value if np.isfinite(value) else 0.0


def drawdown_probability(
    returns: pd.Series,
    *,
    block_days: int,
    iters: int,
    seed: int,
    horizon_days: int = 365,
    threshold: float = 0.8,
) -> float:
    """移动块 bootstrap 模拟 1 年路径，返回“期内从峰值回撤达 `threshold`”的概率。

    docs/13 §7 选档条件 b 款：用与全部 bootstrap 相同的 7 天移动块设置模拟 1 年路径，
    统计路径内最大回撤 ≥ `threshold` 的比例。

    Args:
        returns: 拼接曲线的日收益（已按 UTC 日补齐）。
        block_days: 块长（UTC 日）。
        iters: 路径数。
        seed: 随机种子。
        horizon_days: 每条路径的天数（默认 365）。
        threshold: 回撤阈值（0.8 = 80%，只防爆仓级损失）。

    Returns:
        概率（0~1）；输入为空或块长非正时返回 0.0。

    Raises:
        ValueError: 块长或路径长度非正（红线 12：不得静默退回逐日独立重抽）。
    """
    if block_days <= 0 or horizon_days <= 0:
        raise ValueError(
            f"回撤概率的块长与路径长度必须为正：block_days={block_days}, "
            f"horizon_days={horizon_days}（docs/13 §7）"
        )
    array = np.asarray(returns, dtype="float64")
    if array.size == 0:
        return 0.0
    block = min(int(block_days), int(array.size))
    n_blocks = int(np.ceil(horizon_days / block))
    rng = np.random.default_rng(seed)
    starts = rng.integers(0, array.size - block + 1, size=(iters, n_blocks))
    offsets = np.arange(block)
    index = (starts[:, :, None] + offsets[None, None, :]).reshape(iters, n_blocks * block)
    paths = array[index[:, :horizon_days]]
    equity = np.cumprod(1.0 + paths, axis=1)
    peak = np.maximum.accumulate(equity, axis=1)
    drawdown = (peak - equity) / peak
    return float(np.mean(drawdown.max(axis=1) >= threshold))


def benchmark_daily_returns(result: RunResult) -> pd.Series:
    """BTCUSDT 日收益（与结果同一天然日口径，docs/13 §7）。

    Raises:
        ValueError: 结果里没有 BTCUSDT 日线（红线 12：β 与 alpha 夏普不得静默跳过）。
    """
    if result.benchmark_ts.size < 2:
        raise ValueError("结果缺少 BTCUSDT 日线，无法计算实现 β 与 alpha 夏普（红线 12）")
    index = pd.to_datetime(result.benchmark_ts, unit="ms", utc=True)
    series = pd.Series(result.benchmark_close, index=index)
    return series.pct_change().dropna()


def realized_beta(returns: pd.Series, benchmark: pd.Series) -> float:
    """日收益对 BTCUSDT 日收益的实现 β = cov(r, b) ÷ var(b)（docs/13 §7）。

    BTC 日收益方差为 0（例如测试用常数价格）时无法定义 β，返回 0.0。
    """
    frame = pd.concat(
        [returns.rename("strategy"), benchmark.rename("benchmark")], axis=1, join="inner"
    ).dropna()
    if frame.shape[0] < 2:
        return 0.0
    variance = float(frame["benchmark"].var(ddof=1))
    if variance <= 0.0:
        return 0.0
    return float(frame["strategy"].cov(frame["benchmark"]) / variance)


def alpha_sharpe(returns: pd.Series, benchmark: pd.Series) -> float:
    """剔除 BTC 收益后的年化夏普：超额收益 = 日收益 − β × BTC 日收益（docs/13 §7）。"""
    frame = pd.concat(
        [returns.rename("strategy"), benchmark.rename("benchmark")], axis=1, join="inner"
    ).dropna()
    if frame.shape[0] < 2:
        return annualized_sharpe(returns)
    beta = realized_beta(frame["strategy"], frame["benchmark"])
    excess = frame["strategy"] - beta * frame["benchmark"]
    return annualized_sharpe(excess)


def trades_between(trades: list[Trade], start_ms: int, end_ms: int) -> int:
    """[start_ms, end_ms) 内开仓的交易数。"""
    return sum(1 for trade in trades if start_ms <= trade.entry_ts < end_ms)


def summarize(
    result: RunResult, *, bootstrap: BootstrapConfig, trial_sharpes: list[float]
) -> dict[str, object]:
    """把回测结果整理成报告指标（docs/13 §7）。"""
    returns = result.daily_returns()
    equity = daily_equity(result)
    annualized = annualized_sharpe(returns)
    benchmark = benchmark_daily_returns(result)
    beta = realized_beta(returns, benchmark)
    monthly = monthly_returns(equity)
    total_costs = sum(trade.fees for trade in result.trades)
    gross = sum(trade.gross_pnl for trade in result.trades)
    net = sum(trade.net_pnl for trade in result.trades)
    exposures = np.asarray(result.net_exposure, dtype="float64")
    reasons: dict[str, int] = {}
    for trade in result.trades:
        reasons[trade.reason] = reasons.get(trade.reason, 0) + 1
    return {
        "annualized_sharpe": annualized,
        "daily_sharpe": result.daily_sharpe(),
        "annualized_vol": annualized_vol(returns),
        "drawdown_prob_80_1y": drawdown_probability(
            returns,
            block_days=bootstrap.block_days,
            iters=bootstrap.iters,
            seed=bootstrap.seed,
        ),
        "realized_beta": beta,
        "alpha_sharpe": alpha_sharpe(returns, benchmark),
        "max_drawdown": max_drawdown(equity),
        "longest_drawdown_days": longest_drawdown_days(equity),
        "compound_monthly": compound_monthly(equity),
        "monthly_returns": {str(index.date()): float(value) for index, value in monthly.items()},
        "loss_months": int((monthly < 0.0).sum()),
        "worst_month": float(monthly.min()) if monthly.size else 0.0,
        "worst_week": worst_week(equity),
        "yearly_returns": yearly_returns(equity),
        "trades": len(result.trades),
        "turnover": result.turnover / float(result.trades[0].entry_equity)
        if result.trades
        else 0.0,
        "cost_total": total_costs,
        "cost_ratio": total_costs / abs(gross) if gross != 0.0 else 0.0,
        "funding_total": result.funding_total,
        "gross_pnl": gross,
        "net_pnl": net,
        "long_gross": result.long_gross,
        "short_gross": result.short_gross,
        "long_net": sum(trade.net_pnl for trade in result.trades if trade.side > 0),
        "short_net": sum(trade.net_pnl for trade in result.trades if trade.side < 0),
        "dropped": result.dropped,
        "dropped_min_notional": result.dropped_min_notional,
        "attempted": result.attempted,
        "funding_estimated": result.funding_estimated,
        "funding_missing": result.funding_missing,
        "mark_fallback": result.mark_fallback,
        "neutral_skipped": result.neutral_skipped,
        "forced_liquidations": result.forced_liquidations,
        "forced_loss": result.forced_loss,
        "net_exposure_mean": float(exposures.mean()) if exposures.size else 0.0,
        "net_exposure_abs_p95": float(np.quantile(np.abs(exposures), 0.95))
        if exposures.size
        else 0.0,
        "exit_reasons": reasons,
        "spread_gross": result.long_gross + result.short_gross,
        "bootstrap": block_bootstrap_mean(
            returns.to_numpy(),
            block_days=bootstrap.block_days,
            iters=bootstrap.iters,
            seed=bootstrap.seed,
        ),
        "trade_bp": bootstrap_trade_bp(
            result.trades,
            iters=bootstrap.iters,
            seed=bootstrap.seed,
            block_days=bootstrap.block_days,
        ),
        "deflated_sharpe": result.deflated(trial_sharpes),
        "risk_events": len(result.risk_events),
        "cap_breaches": dict(result.cap_breaches),
        "cap_peak": dict(result.cap_peak),
    }
