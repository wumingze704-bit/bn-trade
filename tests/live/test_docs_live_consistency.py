"""docs/07 与实盘安全实现的一致性回归（红线 7；缺陷 D44）。

文档里的停机顺序、止损基准与看门狗冷却必须与实现一致；修复前三条断言分别失败：
停机顺序把“撤条件单”写在“平仓”之前（会造成有仓位无止损）、止损基准写“持仓均价”、
看门狗冷却写“1 小时”（实现为 24 小时）。
"""

from __future__ import annotations

from pathlib import Path

_ROOT = Path(__file__).resolve().parents[2]
_DOC = _ROOT / "docs" / "07-实盘与风控.md"


def _text() -> str:
    return _DOC.read_text(encoding="utf-8")


def test_停机顺序文档与红线七一致() -> None:
    """紧急停机必须先停实例、撤普通单、平仓到零，最后才撤条件单（红线 7）。"""
    text = _text()
    line = next(line for line in text.splitlines() if "顺序固定" in line)
    steps = ["写停机标志", "停止", "撤全部普通挂单", "平仓", "确认仓位为零", "撤全部条件单"]
    positions = [line.find(step) for step in steps]
    assert all(position >= 0 for position in positions), line
    assert positions == sorted(positions), line


def test_止损触发价基准与实现一致() -> None:
    """止损触发价以决策时刻已收盘的标记价格为基准（与研究框架同口径，缺标记价退回成交价）。"""
    text = _text()
    assert "决策时刻已收盘的标记价格" in text
    assert "持仓均价 × (1" not in text


def test_看门狗冷却与实现一致() -> None:
    """看门狗同一实例 24 小时内第二次超时只告警，与 `live_watchdog._RESTART_COOLDOWN_MS` 一致。"""
    text = _text()
    line = next(line for line in text.splitlines() if "看门狗" in line and "重启" in line)
    assert "24 小时" in line, line
    assert "1 小时内第二次" not in line
