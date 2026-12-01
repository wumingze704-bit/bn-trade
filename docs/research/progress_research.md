# 研究循环进度（1 号自动研究循环）


## 当前状态（2026-11-30 23:45 UTC / 2026-12-01 07:45 中国时间）：R1 判定 failed，R2 运行中（本会话在此停止）

- 本会话：R1（截面动量多空，24 组）在服务器 HEAD=`fb422fd` 上重跑完成（16:10 UTC 启动、21:46 UTC 结束，约 5h36m），
  判定 `failed`（夏普 −1.6404、净 −42.06%、a/b/c/d/e/g/h/i/j 不通过，β 一项通过），详见 `rounds/R1.md`。
  `trials_used` 120 → 144（`kind=tuning` 144 条、`kind=exec` 64 条）。
- R2（资金费拥挤多空，12 组）已预登记（`rounds/R2.md`）并在 23:16 UTC 启动（tmux `R2`，PID 3001007），
  停止写本文件时仍在数据加载阶段（`groups/` 0 个，`EXPERIMENTS.log` 仍为 208 行）；服务器上的监视脚本在进程结束后
  把日志尾部写入 `/tmp/r2_watch.log`。
- 本会话同时预登记了 R6~R12 的假设与网格（`rounds/R6.md`~`rounds/R12.md`，只含假设与网格、无结果）。
- 停止原因：0 号调度第九部分第 0 条 c 款（上下文预算），进度与提交已完成；R2 在服务器继续运行，
  下次会话读取 `artifacts/reports/R2/grid.json` 判定后按 ledger 顺序继续 R4。
- 服务器无 `trade-runner*` 实例；看板与看门狗未改动；未读取任何最终检验窗口、未访问币安。


## 当前状态（2026-11-29 19:45 UTC / 2026-11-30 03:45 中国时间）：X0~X4 全部结束（研究期中途停止点）

- X0~X4 全部 `reported_fail`，汇总报告 `docs/research/short_report.md` 已写出（第一行 `结论：REPORT`）：
  - X0 无条件做空山寨篮子：夏普 0.4435、净 +13.48%（唯一正收益，但 DSR 0.0269、bootstrap 下限为负）。
  - X1 BTC 熊市过滤：夏普 0.3562、净 +9.70%，相对 X0 超额夏普 +0.116。
  - X2 多头拥挤暴涨：夏普 −0.1560、净 −13.14%，成本/毛 1.32。
  - X3 永续溢价：夏普 −0.5667、净 −29.46%，四个自然年全亏。
  - X4 主动买入衰竭：夏普 −0.2307、净 −17.67%，成本 1,571.34 为毛亏损的 2.9 倍。
- 试验：`kind=tuning = 104`、`kind=exec = 56`；`trials_used = 104`（预算 400，剩余 296）。
  `qualified_pool` 与 `candidates` 仍为空；`ledger` 中 R3、R1、R2、R4、R5~R12 仍为 `pending`（R4 的 12 次试验已计入）。
- 服务器：`HEAD = 6d26f0a`，无研究进程、无 `trade-runner*` 实例；看板与看门狗状态未改动。
- 下一步（下次继续）：按 ledger 顺序执行 R3 → R1 → R2 → R4 → R5 → R6~R10 → R11、R12（均需用新代码重跑）；
  R3 起为普通研究轮次，按 1 号第七部分写假设、跑网格、判定。


## 当前状态（2026-11-29 17:35 UTC / 2026-11-30 01:35 中国时间）：X0~X3 已判定，X4 运行中

- X0 → `reported_fail`（夏普 0.4435、净 +13.48%、DSR 0.0269），详见 `rounds/X0.md`。
- X1 → `reported_fail`（夏普 0.3562、净 +9.70%、相对 X0 超额 +0.116），详见 `rounds/X1.md`。
- X2 → `reported_fail`（夏普 −0.1560、净 −13.14%、成本/毛 1.32、四档净收益为负），详见 `rounds/X2.md`。
- X3 → `reported_fail`（夏普 −0.5667、净 −29.46%、四年全亏、shuffle 与 delay1 均不通过），详见 `rounds/X3.md`。
- X4（`short_taker_exhaustion`，4 组 + 20 种子 shuffle，加载 `klines_1h_flow`）2026-11-29 17:31:22 UTC 在服务器启动
  （tmux `X4`，`nice -n 10`，PID 2574514）。
- 试验：`kind=tuning = 100`、`kind=exec = 52`；`trials_used = 100`（X0 4、X1 12、X2 8、X3 8）。
- 下一步：X4 结束后写判定 → 写 `docs/research/short_report.md` → 按 1 号第十二部分第 5 条停一次（使用者要先看纯做空结果）。


## 当前状态（2026-11-29 15:50 UTC / 23:50 中国时间）：X0、X1 已判定，X2 运行中

- X0 → `reported_fail`（夏普 0.4435、净 +13.48%、DSR 0.0269、bootstrap 下限为负），详见 `rounds/X0.md`。
- X1 → `reported_fail`（夏普 0.3562、净 +9.70%、DSR 0.01485、相对 X0 超额夏普 +0.116），详见 `rounds/X1.md`；
  服务器 `HEAD = 153f641`，2026-11-29 15:15:49 UTC 出结果。
- X2（`short_crowded_pump`，4 组 + 20 种子 shuffle）2026-11-29 15:30:42 UTC 在服务器启动（tmux `X2`，`nice -n 10`），
  20:07 UTC 时已完成 4 组基础运行（`groups/` 4 个文件），正在跑情景与 shuffle。
- 试验：`kind=tuning = 92`、`kind=exec = 44`；`trials_used = 92`，X0 4、X1 12。剩余 X2、X3、X4 各 4 组。
- 下一步：X2 结束后写判定并启动 X3，然后 X4；X0~X4 全部结束后写 `docs/research/short_report.md`，
  按 1 号第十二部分第 5 条停一次（使用者要先看纯做空结果）。


## 当前状态（2026-11-29 14:20 UTC / 22:20 中国时间）：X0 已判定，继续 X1

- X0（`short_basket_baseline`，只做空基准，模式 B，N ∈ {10, 20}）已用新代码（服务器 `HEAD = 6b5e306`）跑完：
  2026-11-29 11:35:24 UTC 启动、12:54:13 UTC 结束，`artifacts/reports/X0/grid.json`（`generated_at` 12:32:26Z）。
  选中 `basket_n = 20`（5 折全部）；信号口径夏普 0.4435、净 +13.48%、最大回撤 12.89%、5 折 4 折为正、
  cost2x +12.63%、delay1 0.4540、shuffle 不适用、bootstrap 下限为负、DSR 0.0269；
  四档 500 USDT 的进取 / 激进 / 极限满足 i 款。a、c、d 不通过 → **`reported_fail`**（X 轨不修订、不冻结），详见 `rounds/X0.md`。
- 试验登记：`EXPERIMENTS.log` 累计 `kind=tuning = 86`、`kind=exec = 40`；`ledger.trials_used` 84 → 86，X0 `trials` 2 → 4。
- 诊断要点（供 X1~X4 与 R11 比较）：无条件做空山寨篮子在研究期净 +13.48% 但夏普只有 0.44，收益集中在
  2024-08 之后的下跌段；模式 B 的实现波动约为各档 target_vol 的 33%~37%（σ̂ 偏高，推断），
  若冻结模式 B 候选，第九部分第 2 条 d 款会不满足。
- 下一步：按 ledger 顺序启动 X1（`short_basket_btc_regime`，6 组 = M ∈ {50, 100, 200} × N ∈ {10, 20}，只用模式 B），
  然后 X2、X3、X4，全部结束后写 `docs/research/short_report.md` 并按 1 号第十二部分第 5 条停一次。


## 当前状态（2026-11-29 11:38 UTC / 19:38 中国时间）：执行层审计完成，X0 已启动

- 0 号调度第四部分判断：M1~M7 全部完成（`progress_migration.md`）、`RESET_DONE.md` 与 `SETUP_DONE.md` 均为“结论：DONE”、
  `review_log.md` 无 OPEN 缺陷、`candidates` 为空、`trials_used = 84 < 400`、X0~X4 与 R1~R12 的 `status` 均为 `pending`
  → 第 8 条 a 款成立，执行 1 号；按 ledger 顺序第一个待跑轮次是 **X0**。
- 前置复核（2026-11-29 11:38 UTC，详见 `review_log.md`）：研究框架逐条对照 1 号第五部分 B 第 1~15 条全部符合，
  第 14 条结果可信度测试 `43 passed`，服务器 `EXPERIMENTS.log` 的 `kind=tuning` = 84 与 `trials_used` 一致 → 可以运行。
- 代码同步：本地 develop `6b5e306` 以 bundle 方式同步到服务器 `~/trade`，`git rev-parse HEAD` = `6b5e3061ae5161e1f2aaaa52b6a177b059b5a34c`，
  服务器工作树无本地改动；未在服务器执行 `git clean`。
- X0（`short_basket_baseline`，只做空基准，只用模式 B，N ∈ {10, 20}）：假设与网格已写入 `docs/research/rounds/X0.md`；
  2026-11-29 11:35:24 UTC 在服务器 tmux 会话 `X0`（`nice -n 10`）启动，日志 `artifacts/reports/X0.log`，
  结果目录 `artifacts/reports/X0/`；运行前 `trials_used = 84`，本轮 2 组（`kind=tuning`）+ 4 条 `kind=exec`。
- 下一步：等 `grid.json` 写出后按 1 号第七部分第 4、5 条写诊断与判定，追加 `rounds/X0.md` 结果、更新 `ledger.yaml`
  （X0 `status` = `reported_pass` / `reported_fail`，`trials` 84 计数内累加），提交推送，然后按顺序启动 X1。
- 2026-11-29 11:50 UTC 观察：X0 进程仍在运行（`portfolio_backtest.py --grid round_X0.yaml`，CPU ~98%、RSS ~1.0 GB，
  已运行约 12 分钟，尚未写第一组结果）；本轮因上下文接近上限按 0 号第九部分第 0 条 c 款先写进度并提交再停，
  **服务器上的 X0 继续运行**，下次会话读取 `artifacts/reports/X0/grid.json` 与 `EXPERIMENTS.log` 判定后接着跑 X1~X4。


> 2026-11-29：`docs/research/rounds/` 下 X0~X4、R1~R3 的判定文档与 `docs/research/short_report.md` 已按使用者要求用 `git rm` 删除（这些轮次的判定因 D38~D53 代码变更作废、需重跑，历史可用 git 恢复）；文中对它们的引用对应文件已不存在，各轮数字仍保留在 `ledger.yaml` 的 `result` 与 `EXPERIMENTS.log`。

## 2026-11-29 11:22 UTC / 19:22 中国时间：执行层复核第三轮（D54~D57）与修复

- 本次不是轮次执行，是使用者要求的执行层审计与实证测试：逐文件读完研究侧执行模拟、组合层、共用实现、
  实盘侧执行与风控、调度入口，逐条对照 `docs/13` §3/§4/§7 与 `docs/07`，新登记并修复 4 个缺陷
  （D54 影子盘 / 实盘调仓把仍持有的同向仓位平掉、D55 每日中性 β 检查用入场名义、D56 重启后当日亏损基准丢失、
  D57 `cost2x` 未翻倍半价差），每个都有修复前失败的复现测试，详见 `review_log.md` 同名小节。
- 质量命令（本地 Windows，Python 3.11.9）：`ruff format --check .` = `390 files already formatted`；
  `ruff check .` = `All checks passed!`；`mypy --strict src/trade/common src/trade/backtest src/trade/live` = 56 files 通过；
  `mypy src/trade/dashboard` = 8 files 通过；`pytest -q tests/research tests/strategies tests/live` = `363 passed, 2 skipped`；
  `pytest -q` 见下方“本轮审计的命令输出”。
- 未访问币安、未启动任何运行实例、未修改风险包络数值、未读取任何未使用的最终检验窗口。
- 代码变化使 `code_hash` 失效：`artifacts/reports/*/groups/` 的断点缓存全部失效；X0~X4、R1~R4 的旧数字都是旧口径，
  需按 0 号第五部分第 5 条 c 款在使用者已确认的前提下重跑（本次未重跑）。
- 需使用者决定的事项（未自行决定）：① 调仓之间的盯市漂移仍不强制减仓（上轮实测 3.01 倍、≤0.5%、456 小时）；
  ② paper / live 的 `_close_symbol` 主动平仓路径不写成交明细，其已实现盈亏不进入当日 `risk_state.realized_pnl`；
  ③ paper / live 的止损出场不设置 `execution.cooldown_hours` 冷却（`docs/07` §9 只对影子盘写明冷却）；
  ④ 是否实现 R13 价差异常的硬阈值过滤（需要新增逐币价差历史采集，`docs/07` §9 已按真实行为改写为“未实现”）。
- 第二轮复核（2026-11-29 11:35 UTC）：重新逐条对照 `docs/07` §2/§4~§12 与入口路径，登记 D58（R13 文档与实现不一致，
  只改文档）并关闭；除 D58 外未再发现不符合项。
- 修复提交：本轮工作单元提交（见 `git log`，提交信息 `fix(research|live): ... (D54~D57)`）。

### 本轮审计的命令输出（原文统计行）

- `ruff format --check .` → `390 files already formatted`
- `ruff check .` → `All checks passed!`
- `mypy --strict src/trade/common src/trade/backtest src/trade/live` → `Success: no issues found in 56 source files`
- `mypy src/trade/dashboard` → `Success: no issues found in 8 source files`
- `python -m pytest -q tests/research tests/strategies tests/live` → `363 passed, 2 skipped in 100.30s`
- `python -m pytest -q` → `1 failed, 972 passed, 3 skipped, 16 warnings in 191.66s`（唯一失败为本机无 CUDA 的既有
  `tests/models/test_dataset.py::test_pinned_cpu_placement`，`RuntimeError: Cannot access accelerator device when none is available`，未修改该测试）


## 2026-11-29 07:57 UTC / 15:57 中国时间：执行层审计与修复（D38~D43、D46）

- 本次不是轮次执行，是使用者要求的执行层审计：读 `docs/13` §3/§4/§7、`docs/07` 与执行层全部文件，新增 25 项复现/回归测试
  （`tests/research/test_execution_layer.py` 16、`tests/live/test_shadow_execution_audit.py` 6、
  `tests/live/test_docs_live_consistency.py` 3），修复 D38~D43、D46（影子盘止损把距离当价格、执行异常不补止损、
  影子盘成本口径另写一份、部分减仓后保证金不重估、模式 A 乘策略权重、docs/07 与红线 7 不一致、模式 B 方向反转崩溃、模式 A 仓位偏小）。
- 质量命令：`ruff format --check .` = 398 files、`ruff check .` 通过；两组 `mypy` 通过；
  `pytest -q tests/research tests/strategies tests/live` = `344 passed, 2 skipped`；
  `pytest -q` = `1 failed, 953 passed, 3 skipped`（唯一失败为本机无 CUDA 的既有测试，未改测试）。
- 服务器最小规模运行（东京，临时 worktree `/tmp/audit_402797e`，HEAD `63c0947`，临时 ledger 2025-07-01~2026-07-31、`configs/strategies/round_R3.yaml`，3 个月）：`vol_target` 在修复前因 D46 崩溃，修复后成功（148 / 124 笔）；`fixed_risk` 在修复前为 136 / 130 笔、修复后为 152 / 139 笔。未访问币安、未改变服务器 `~/trade` 工作树与 R4 进程。
- 研究代码（`engine.py`、`portfolio.py`）已变化 → `code_hash` 失效，X0~X4、R3、R1、R2 与运行中的 R4 均为旧口径；
  按 0 号第五部分第 5 条 c 款，判定是否作废重跑由使用者决定，本次未重跑、未读取未使用的最终检验窗口。
- 未修复的 OPEN 项：D44（实盘/影子盘调仓把全部目标当新仓，与研究“已持仓保留入场名义”不同）、
  D45（影子盘未计资金费、未模拟下架/断档强平、未记录决策盘口）；均需使用者决定，详见 `review_log.md`。
- 本次未访问币安、未启动任何运行实例、未修改风险包络数值。


## 2026-11-29 06:48 UTC / 14:48 中国时间：评审修复 D29~D36（研究框架口径）

- 本次不是轮次执行，是按使用者要求做的评审修复：组合上限纳入已持仓、模式 B 缩放纳入已持仓、资金费结算价不用未来价格、
  模式 A 止损亏损率用平方根冲击、中性目标只有一侧时平掉另一侧、补选档指标（实现年化波动与 1 年回撤概率）、
  X0 基准曲线校验哈希、单笔期望 bootstrap 用 7 天块。缺陷编号 D29~D36，均已在 `review_log.md` 记 CLOSED 并附复现测试
  （新增 `tests/research/test_held_caps.py`，13 项）；修复提交 `da22f17`。
- 质量命令：`ruff format --check .`、`ruff check .`、两组 `mypy` 通过；`pytest -q` = `1 failed, 927 passed, 3 skipped`
  （唯一失败为本机无 CUDA 的既有 `tests/models/test_dataset.py::test_pinned_cpu_placement`，未改测试）。
- 对研究流程的影响：`code_hash` 覆盖 `src/trade/research/**`，`artifacts/reports/*/groups/` 的缓存全部失效；
  X0~X4、R3、R1、R2 的判定受口径影响（0 号第五部分第 5 条 c 款），重跑会把同一批网格再登记一次试验，**是否作废重跑由使用者决定**。
- 服务器上的 R4：2026-11-29 06:01 UTC 启动，运行的是 `HEAD = 227221a`（修复前代码）。其结果属旧口径，
  不能与新代码的结果混用；本文件下方“当前状态”记录的 R4 数字在同步新代码后需要重跑才能进入 `rounds/R4.md` 的判定。
- 下一步（等使用者决定后）：同步新代码到服务器（bundle → `git checkout --detach <新提交>`）并按顺序继续 R4/R5；
  若决定作废已跑轮次，按 0 号第五部分第 5 条 c 款先记作废再重跑。


## 当前状态（2026-11-29 06:10 UTC / 14:10 中国时间）：R2 判定 failed，启动 R4

- R2（`funding_carry_ls`，中性，12 组）已在服务器 `HEAD = 4ac8cd0` 上跑完并判定 `failed`
  （夏普 −0.7306、净 −40.10%、5 折 2 折为正、四档净收益均 < 0、资金费净支出 −3,397.62），详见 `rounds/R2.md`；
  `trials_used` 60 → 72，`EXPERIMENTS.log` = 72 条 `kind=tuning` + 32 条 `kind=exec`。
- 前置复核：`review_log.md` 2026-11-29 06:05 UTC（代码未变化、117 项可信度测试通过、无新缺陷、无 OPEN 项）。
- 下一轮 R4（`configs/strategies/round_R4.yaml`，12 组 = 6 组 `{lookback_days, top_k}` × `{A, B}`，
  中性、24 小时调仓）：2026-11-29 06:01 UTC（14:01 中国时间）在服务器启动，启动时 `HEAD = 227221a`
  （代码树与本地一致），tmux 会话 `R4`（`/tmp/start_r4.sh`，`nice -n 10`），日志 `artifacts/reports/R4.log`；
  启动 30 秒时 CPU 100%、RSS 526 MB。参照 R2（12 组约 5.2 小时）预计 5 小时左右
  （约 2026-11-29 11:00~12:00 UTC，即 19:00~20:00 中国时间结束）。
- 等进程结束后：读 `artifacts/reports/R4/grid.json` 与 `EXPERIMENTS.log`（预期新增 12 条 `kind=tuning` +
  4 条 `kind=exec`）→ 在 `rounds/R4.md` 写结果与判定 → `ledger` 的 R4 行改为 `failed` / `qualified` 并把
  `trials_used` 加 12（72 → 84）→ 提交推送 → 按第八部分顺序继续 R5。


## 当前状态（2026-11-29 00:40 UTC）：R1 判定 failed，启动 R2

- R1（`xs_momentum_ls`，中性，24 组）已在服务器 `HEAD = d1404f5` 上跑完并判定 `failed`
  （信号口径夏普 −1.0573、净 −47.45%、5 折 1 折为正、四档 500 USDT 净收益均 < 0），详见 `rounds/R1.md`；
  `trials_used` 36 → 60，`EXPERIMENTS.log` = 60 条 `kind=tuning` + 28 条 `kind=exec`。
- 前置复核：`review_log.md` 2026-11-29 00:32 UTC（无新缺陷、无 OPEN 项；§8 全部通过，唯一失败为本机无 CUDA
  的既有测试）。
- 下一轮 R2（`configs/strategies/round_R2.yaml`，12 组 = 6 组 `{lookback_days, top_k}` × `{A, B}`，
  中性、8 小时调仓）：2026-11-29 00:33 UTC 在服务器启动，启动时服务器 `HEAD = 4ac8cd0`（代码树与本地一致；
  此后本地只新增文档提交 `0b0c185`，不影响运行），
  tmux 会话 `R2`（启动脚本 `/tmp/start_r2.sh`，`nice -n 10`），日志 `artifacts/reports/R2.log`；
  启动 2 分 29 秒时 CPU 97.6%、RSS 1.06 GB、可用内存 2.0 GB，运行正常。参照 R1（24 组约 6.7 小时）
  预计 3~4 小时（约 2026-11-29 03:30~04:30 UTC 结束）。
- 等 R2 进程结束后：读 `artifacts/reports/R2/grid.json` 与 `EXPERIMENTS.log`（预期新增 12 条 `kind=tuning` +
  4 条 `kind=exec`）→ 按 1 号第七部分在 `rounds/R2.md` 写结果与判定 → `ledger` 的 R2 行改为 `failed` /
  `qualified` 并把 `trials_used` 加 12（60 → 72）→ 提交推送 → 按第八部分顺序继续 R4。



## 当前状态（2026-11-28 14:50 UTC）：R1 第二次运行崩溃 → D28 修复并重启

- R1 第二次运行（服务器 `HEAD = e90711e`，2026-11-28 10:16 UTC 启动）在 14:16 UTC 崩溃：
  `ValueError: 1645920000000 调整 ONEUSDT 仓位缺少该 K 线（红线 12）`（`artifacts/reports/R1.log`）。
  原因：ONEUSDT 1h 数据止于 2022-02-25 23:00（合约下架），2022-02-27 00:00 断档 25 小时；
  每日 β 调整先于 `_handle_gaps` 执行，减仓时取不到该根 K 线。崩溃前 `ensure_groups` 未完成、
  `EXPERIMENTS.log` 未新增记录（仍 36 条 `kind=tuning`、24 条 `exec`），`trials_used` 不变（36）。
- 已登记并修复缺陷 D28（`review_log.md` 2026-11-28 14:50 UTC）：中性每日调整对无 K 线仓位跳过并计数
  `neutral_skipped`，断档 > 24 小时仍由 `_handle_gaps` 强制平仓；复现测试
  `tests/research/test_engine.py::test_中性调整遇到无K线仓位时跳过并按断档强平`
  （修复前 1 failed、同样 ValueError，修复后通过）；提交 `09a3747`。
- 质量命令：`ruff format --check .`（394 files）、`ruff check .`、`mypy --strict`（56 files）、
  `mypy src/trade/dashboard`（8 files）通过；`pytest -q` = `1 failed, 914 passed, 3 skipped`
  （唯一失败为本机无 CUDA 的既有 `tests/models/test_dataset.py::test_pinned_cpu_placement`，未改测试）。
- 服务器最小规模验证（`HEAD = 09a3747`，窗口 2021-02-01 ~ 2022-03-01，信号口径 10,000 USDT，
  24 组全部跑完、不写 `EXPERIMENTS.log`；结果文件 `artifacts/reports/smoke/r1_gap_check_20261128*.json`）：
  全部 24 组均正常结束，无异常；ONEUSDT 在 2022-02-25 停牌后被断档规则强制平仓（第 9、10、13、14、20、
  23、24 组等 `delist_symbols` 含 `ONEUSDT`）；修复分支在真实数据上生效：第 20 组 `neutral_skipped = 2`、
  第 22 组 `neutral_skipped = 1`，未再抛 `ValueError`。其余币的强平记录：BZRXUSDT（第 5、8 组）、
  LINAUSDT（第 13、14 组）、XRPUSDT（第 20、22、24 组）、ZECUSDT（第 19、23、24 组）。
- R1 第三次启动：2026-11-28 15:19 UTC（服务器本地 23:19 CST），服务器 `HEAD = d1404f5`（与本地一致，
  含 D28 与本文档提交），tmux 会话 `R1`（启动脚本 `/tmp/start_r1.sh`，`nice -n 10`），日志
  `artifacts/reports/R1.log`；启动 4 分钟后 RSS ≈ 1.0 GB、CPU ≈ 100%，运行正常。网格 24 组不变。
- 说明：重启前有一次误启动（未在 tmux 内，2026-11-28 15:13 UTC），运行约 6 分钟后被终止；
  该进程未进入 `ensure_groups` 落盘阶段，`EXPERIMENTS.log` 仍为 60 行（36 条 `kind=tuning` + 24 条
  `kind=exec`），`trials_used` 不变（36）。上一次崩溃日志另存为 `artifacts/reports/R1_crash_20261128T1416Z.log`。
- 下一步：等 R1 进程结束 → 读 `artifacts/reports/R1/grid.json` 与 `EXPERIMENTS.log`（预期新增 24 条
  `kind=tuning` + 4 条 `kind=exec`）→ 按 1 号第七部分在 `rounds/R1.md` 写结果与判定 → `ledger` 的 R1 行
  改为 `failed` / `qualified` 并把 `trials_used` 加 24（36 → 60）→ 提交推送 → 按第八部分顺序继续 R2。


## 当前状态（2026-11-28 09:55 UTC）

- 研究重置后第 3 轮：X0~X4 全部 `reported_fail`（`short_report.md` 第一行 `结论：REPORT`），
  R3 已判定 `failed`（`rounds/R3.md`），下一轮 **R1**（`configs/strategies/round_R1.yaml`，24 组 = 12 × {A, B}）。
- `ledger`：`trials_used: 36`（X0 2 + X1 6 + X2 4 + X3 4 + X4 4 + R3 16 组 `kind=tuning`），
  `global_trial_budget: 400`；`qualified_pool: []`、`candidates: []`。
- 执行顺序（1 号第八部分与 0 号调度 M7 第 3 条）：X0~X4 → R3（已完成）→ R1、R2、R4、R5 →
  R6~R10 → R11、R12。
- 数据：`data/klines_1h`、`klines_1d`、`funding`、`klines_1h_flow`、`premium_1h`、`mark_1h`、
  `universe_hist` 均已在服务器（M3 完成）；`research_start = 2021-02-01`、`research_end = 2026-07-31`。
- 服务器 `HEAD = c62626e`（代码与本地一致）；本地此后只改 `docs/research/` 与研究框架的 D26 修复
  （净敞口记录，判定不受影响，见 `review_log.md` 2026-11-28 09:52 UTC），运行 R1 前需把该提交同步到服务器。

## R1（运行中，第二次启动）

- 第一次启动 2026-11-28 08:59 UTC（服务器 `HEAD = b243098`）在 10:53 UTC 崩溃：
  `KeyError: 'YFIIUSDT'`（`engine._close`），已登记缺陷 **D27**（中性策略两侧同一根 K 线都触发止损时，
  快照里的旧对象被重复平仓）并修复，见 `review_log.md` 2026-11-28 10:55 UTC。崩溃日志保留为
  `artifacts/reports/R1_crash_20261128T1053Z.log`。崩溃发生在 `ensure_groups` 完成之前，
  `EXPERIMENTS.log` 未新增记录（仍 36 条 `kind=tuning`、60 行），`trials_used` 不变（36）。
- 第二次启动 2026-11-28 10:16 UTC（服务器 `HEAD = e90711e`，含 D26、D27 修复），命令
  `nice -n 10 /home/ubuntu/trade-venv/bin/python -u scripts/portfolio_backtest.py --grid
  configs/strategies/round_R1.yaml`，tmux 会话 `R1`，日志 `artifacts/reports/R1.log`。
- 网格 24 组（`L ∈ {7,14,28}` × `K ∈ {3,5}` × 调仓 `{8h,24h}` × `sizing_mode ∈ {A,B}`）；假设、补充规格与
  可执行性预检见 `rounds/R1.md`。
- 已知耗时特征：`ensure_groups` 先按顺序跑完全部组的基础运行（24 组 × 2 次全期运行 = 48 次）才落盘
  `groups/`，服务器 `workers = 1`，R3 实测约 11 分钟/次 → 预计 6~9 小时（约 2026-11-28 16:00~19:00 UTC 结束）。
  运行期间 `groups/` 为空属正常。
- 下次继续的步骤：等 R1 进程结束 → 读 `artifacts/reports/R1/grid.json` 与 `EXPERIMENTS.log`
  （预期新增 24 条 `kind=tuning` + 4 条 `kind=exec`）→ 按 1 号第七部分在 `rounds/R1.md` 写结果与判定 →
  `ledger` 的 R1 行改为 `failed` / `qualified` 并把 `trials_used` 加 24（36 → 60）→ 提交推送 →
  按第八部分顺序继续 R2。



- 第一次启动（2026-11-27 16:02 UTC，服务器 `HEAD = cccce68`）12 秒即退出：
  `ValueError: 1612137600000 BTCUSDT 日线不足 50 根`（训练曲线从 `research_start` 起跑时 BTC 日线
  只有 1 根）。已按 0 号调度第五部分第 5 条 b 款登记缺陷 **D25** 并修复（`View.daily_warmup` 区分
  预热段与缺数据；X1 / R11 / R12 在预热段空仓；`docs/13` §5 增加规格；4 项复现测试），
  详见 `review_log.md` 2026-11-27 16:45 UTC 一节。两次崩溃都发生在任何试验登记之前，
  `EXPERIMENTS.log` 仍为 6 行（2 条 tuning + 4 条 exec），`trials_used` 不变。
- 第二次启动（2026-11-27 16:18 UTC，`HEAD = c62626e`）又出现同一异常：第一版 `daily_warmup`
  用“内存行数 < count”判断，而日线是整段窗口（2021-02 ~ 2026-07）一次性装入，行数恒大于 count，
  于是仍按缺数据抛错。已改为“已收盘根数不足且最早一根日线晚于 `now − count` 天”才视为预热段，
  并补回归测试 `test_X1日线从决策时刻才开始时按预热处理`；`pytest -q` = `1 failed, 911 passed, 3 skipped`
  （唯一失败为本机无 CUDA 的既有测试），已提交并同步到服务器。
- 第三次启动（2026-11-27 16:18 UTC，`HEAD = c62626e`）：运行 1 小时 10 分，17:28 UTC 结束。
- 结果（信号口径 10,000 USDT，`artifacts/reports/X1/grid.json`）：选中参数随折变化
  （200/10、200/20、50/20、50/20、100/10；M / N），拼接曲线年化夏普 **−0.1244**、净 **−38.62%**、
  复合月化 −0.9013%、最大回撤 59.29%、最长水下 1,506 天、最差月 −27.88%、最差单周 −15.83%；
  交易 1,078 笔、换手 117.3、成本 586.61（占毛收益 0.178）、资金费 +6.11、空头毛 −3,291.89、
  实现 β −0.3878、alpha 夏普 0.1588、DSR 0.00324、bootstrap 90% [−0.000819, +0.000563]。
- 5 折净收益 +3.23% / −9.57% / +3.78% / **−39.19%** / +4.19%（3/5 为正）；情景：cost2x −41.83%、
  nohalt +19.01%、delay1 年化夏普 0.0387 / 净 −21.27%（≤ base + 0.30，通过）、shuffle 不适用。
- 四档 500 USDT：标准 夏普 0.0369 / 月化 −0.451% / 丢弃（全部原因）59.9%；进取 0.1429 / −1.179% / 34.0%；
  激进 0.0212 / −3.020% / 72.9%；极限 0.2379 / −2.429% / 73.8% → `qualified_exec_tiers = []`
  （i 款口径的最小下单额/取整丢弃比例为 47.5% / 17.6% / 64.8% / 65.6%，标准档仍 > 25%）。
- 达标：仅 b（3/5 折为正）与 g（shuffle 不适用 + delay1）通过；a、c、d、e、h、i、l 均不通过 →
  `reported_fail`。扣除 X0（N = 20）后的超额年化夏普 −0.2368（l 款）。诊断：BTC 熊市过滤把持仓集中在
  下跌后的反弹窗口，轧空损失更大（第 4 折 −39.19%、空头毛 −3,713.70）；详见 `rounds/X1.md`。
- 试验登记：`EXPERIMENTS.log` 新增 6 条 `kind=tuning` + 4 条 `kind=exec`；`trials_used` 由 2 改为 8。
  哈希：`code_hash b74a3478…`、`config_hash a419c687…`、`data_hash c847434d…`。

## R3（已完成，failed）

- 启动 2026-11-28 01:50:32 UTC、结束 07:43 UTC（服务器 `HEAD = c62626e`，与本地代码同一提交），
  网格 16 组（`L ∈ {10,20,40,80}` × `btc_filter ∈ {0,1}` × `sizing_mode ∈ {A,B}`）。
- 结果（信号口径 10,000 USDT，`artifacts/reports/R3/grid.json`）：5 折全部选中模式 B
  （L40/bf0、L20/bf0、L40/bf1、L20/bf0、L40/bf1），拼接曲线年化夏普 **−0.1768**、净 **−56.48%**、
  复合月化 −1.531%、最大回撤 67.71%、最长水下 1,621 天、最差月 −22.08%、最差单周 −14.46%；
  交易 1,760 笔、换手 169.7、成本 848.48（占毛收益 0.208）、资金费 +725.69、多头毛 −989.04、
  空头毛 −3,096.49、实现 β −0.0376、alpha 夏普 −0.1574、DSR 0.06886、
  bootstrap 90% [−0.001159, +0.000762]、强平 1 次。
- 5 折净收益 −52.52% / +11.21% / +0.35% / −6.73% / −11.93%（2/5 为正）；情景：cost2x −64.83%、
  delay1 −63.85%（夏普 −0.2826）、nohalt −38.23%、long_only −18.75%、short_only −36.76%、
  shuffle 20 个种子 −0.3514 ~ −1.3130 全部低于 base。
- 四档 500 USDT：标准 −0.4038 / −1.763% / 丢弃 62.3%；进取 −0.1386 / −2.680% / 61.6%；
  激进 −0.1554 / −4.489% / 76.9%；极限 −0.1503 / −5.095% / 84.9% → `qualified_exec_tiers = []`。
- 达标：仅 g 通过；a、b、c、d、e、h、i 均不通过 → `failed`。诊断：多空两侧同亏（毛收益 −4,085.53），
  成本与资金费都不是主因；折 1 亏 52.5%（训练期趋势段不能外推）；5 折全部选模式 B。
  不做修订（与 a 款差 0.98 个夏普、h 款两侧都亏，单条规则无法修复）；详见 `rounds/R3.md`。
- 试验登记：`EXPERIMENTS.log` 新增 16 条 `kind=tuning` + 4 条 `kind=exec`；`trials_used` 由 20 改为 36。
  哈希：`code_hash d6d674f7…`、`config_hash 062d8751…`、`data_hash c847434d…`。

## X4

- 启动 2026-11-28 00:14 UTC（`HEAD = c62626e`），结束 01:44 UTC（约 1 小时 30 分，含 20 个种子 shuffle）。
- 结果（信号口径 10,000 USDT）：选中参数 D1/K3、D3/K3、D1/K3、D3/K3、D3/K3，拼接曲线年化夏普
  **+0.0325**、净 **−9.78%**、复合月化 −0.1906%、最大回撤 46.54%、最长水下 1,311 天、
  最差月 −20.47%、最差单周 −9.39%；交易 3,068 笔、换手 616.9、成本 3,084.43（成本/毛收益 1.867）、
  资金费 −423.00、空头毛 +1,652.31、实现 β −0.2938、alpha 夏普 0.3910、DSR 0.00699、
  bootstrap 90% [−0.000499, +0.000550]。
- 5 折净收益 +31.05% / −13.51% / −16.65% / −12.60% / +9.26%（2/5 为正）；情景：cost2x −42.15%、
  nohalt −16.50%、delay1 −63.10%（夏普 −0.7768 ≤ base + 0.30，通过）、shuffle 20 个种子最高 −0.2273（通过）。
- 四档 500 USDT：标准 0.0579 / −0.153% / 丢弃 8.9%；进取 0.0588 / −0.821% / 8.8%；
  激进 0.0461 / −1.798% / 8.6%；极限 0.0139 / −2.785% / 8.9% → `qualified_exec_tiers = []`。
- 达标：仅 g 通过；a、b、c、d、e、h、i、l 均不通过 → `reported_fail`。诊断：毛收益 +1,652.31 被成本
  3,084.43 与资金费 −423.00 吃光，换手 616.9 倍为四轮最高；详见 `rounds/X4.md`。
- 试验登记：`EXPERIMENTS.log` 新增 4 条 `kind=tuning` + 4 条 `kind=exec`（32 → 40 行）；
  `trials_used` 由 16 改为 20。哈希：`code_hash c2085148…`、`config_hash eaef1ed5…`、`data_hash c847434d…`。
- X 轨全部结束，汇总报告写入 `docs/research/short_report.md`（第一行“结论：REPORT”）。

## X3

- 启动 2026-11-27 18:47 UTC（`HEAD = c62626e`），结束 19:33 UTC（约 46 分钟，含 20 个种子 shuffle）。
- 结果（信号口径 10,000 USDT）：选中参数 W72/K3（四折）与 W24/K3（第三折），拼接曲线年化夏普
  **−0.0525**、净 **−13.23%**、复合月化 −0.2630%、最大回撤 36.10%、最长水下 1,314 天、
  最差月 −18.19%、最差单周 −8.71%；交易 935 笔、换手 163.6、成本 817.78（占毛收益 0.516）、
  资金费 **−1,080.67**（净支出）、空头毛 −1,586.35、实现 β −0.1778、alpha 夏普 0.1723、
  DSR 0.00418、bootstrap 90% [−0.000470, +0.000417]。
- 5 折净收益 −3.82% / −3.29% / −14.83% / +7.45% / +1.92%（2/5 为正）；情景：cost2x −18.74%、
  nohalt −22.03%、delay1 +6.42%（夏普 0.1687 ≤ base + 0.30，通过）、shuffle 20 个种子最高 **+0.3186**
  高于 base（g 款不通过）。
- 四档 500 USDT：标准 −0.0443 / −0.248% / 丢弃 19.1%；进取 0.0384 / −0.548% / 18.6%；
  激进 −0.2738 / −2.549% / 19.0%；极限 −0.1925 / −2.818% / 19.0% → `qualified_exec_tiers = []`。
- 达标：仅 delay1 一项通过；a、b、c、d、e、g（shuffle）、h、i、l 均不通过 → `reported_fail`。
  诊断：溢价排序没有信息（随机替换标的的 shuffle 种子夏普更高），资金费净支出 −1,080.67；详见
  `rounds/X3.md`。
- 试验登记：`EXPERIMENTS.log` 新增 4 条 `kind=tuning` + 4 条 `kind=exec`（24 → 32 行）；
  `trials_used` 由 12 改为 16。哈希：`code_hash 3dff846e…`、`config_hash aec8ae56…`、`data_hash c847434d…`。

## X2

- 启动 2026-11-27 17:46 UTC（`HEAD = c62626e`），结束 18:47 UTC（约 1 小时 1 分，含 20 个种子的 shuffle）。


## 执行层复核第二轮（2026-11-29，D47~D53）

- 复核对象：`HEAD = 9e2269a`（修复前）的研究侧 `engine.py` / `portfolio.py` / `metrics.py`、`trade.common.{sizing,costs,risk_rules}`、实盘侧 `trade.live.{runner,execution,stops,reconcile,store,riskguard,killswitch}`、`scripts.{live_runner,kill_switch,live_watchdog,portfolio_backtest}`。未改风险包络，未读未使用最终检验窗口数据，未访问币安，未启动 shadow / paper / live。
- 新增缺陷 D47~D53（D51 仍 OPEN），全部先写复现测试确认修复前失败：
  - D47 平仓未确认清零即撤止损；D48 paper / live 已实现盈亏符号相反；D49 挂止损抛交易所异常时进程退出且仓位无止损；D50 巡检未推进 R5~R8；D52 下架强平未统计损失；D53 每日 β 调整过度减仓并把敞口翻到反方向（−0.47）。
  - D51（OPEN）：paper / live 无法识别“止损被触发”，R7 连续止损暂停不生效，需使用者决定是否补做（涉及状态库字段）。
- 修复提交 `9c5308e`；新增 `tests/live/test_execution_audit.py`（5 项），`tests/research/test_execution_layer.py` 追加 2 项。
- 质量命令：`ruff format --check .` 399 files；`ruff check .` 通过；两组 mypy 通过；`pytest -q tests/research tests/strategies tests/live` = 351 passed / 2 skipped；`pytest -q` = 1 failed（本机无 CUDA 的既有 `test_pinned_cpu_placement`）/ 960 passed / 3 skipped。
- 最小规模运行：在东京服务器临时 worktree `/tmp/audit2`（`HEAD = 6a357ac`）+ 临时总账（`research_start = 2025-07-01`，窗口 2026-05-01 ~ 2026-07-31）+ `configs/strategies/round_R4.yaml`（中性 `xs_reversal_ls`）跑通两种仓位模式：fixed_risk 信号口径交易 525 / 应开仓 457 / 夏普 −2.797，执行口径 487 / 462 / 丢弃 25 / 夏普 −2.911；vol_target 信号口径 511 / 456 / 丢弃 4 / β 0.022 / alpha −0.006，执行口径 369 / 492 / 丢弃 155 / 夏普 −2.516。输出 `/tmp/audit2/artifacts/reports/smoke/20261129T1002*Z.json`、`20261129T100603Z.json`（服务器临时目录，未提交）；未改动 `~/trade` 工作树与运行中的 R4 进程。
- 对既有判定的影响：`code_hash` 变化使 `artifacts/reports/*/groups/` 缓存失效；D53 只改变中性持仓跨 UTC 日 00:00 的减仓路径。X0~X4、R3、R1、R2 与服务器上的 R4 均为旧代码产出，是否作废重跑由使用者决定（未重跑任何已判定轮次）。

## 收尾（2026-11-29，D44 / D45 / D51 与作废结果清理）

- D44 CLOSED：`runner._rebalance` 改为传 `held` 与盯市 `held_notional`（`_held_notional`，取不到价格抛错），实盘组合层与研究同一口径。
- D45 CLOSED：影子盘补齐资金费结算、逐仓强平、下架 / 断档 24 小时强平，并把决策时刻盘口写进 `rebalance_log.detail_json.book`；`shadow_positions` 增 `entry_mark` / `liquidation_price` / `last_funding_ms`（旧库启动时幂等补列）。
- D51 CLOSED：`strategy_positions` 增 `client_algo_id`；巡检用条件单状态 + `userTrades` 的 `realizedPnl − commission` 登记 R7 止损出场，查询失败只写事件不估算。
- 顺带：`_book_state` 的保证金诊断改用盯市名义（`docs/13` §3 第 6 条）；`_reconcile_stops` 增加方向 / 数量 / 触发价核对（`_verify_stop`，不一致先挂新后撤旧）。
- 作废结果清理（红线 13 清单）：服务器删除 `reports/{X0,X1,X2,X3,X4,R1,R2,R3,R4}` 与 `reports/smoke` 共 116 个文件 / 25,430,186 字节（R4 在旧代码上自行跑完后删除）；本地删除 `artifacts/reports/{R1_grid_local,R2_grid_local}.json` 共 2 个文件 / 58,129 字节；`docs/research/rounds/{X0,X1,X2,X3,X4,R1,R2,R3}.md`（8 个文件 / 79,482 字节）与 `docs/research/short_report.md`（6,506 字节）用 `git rm` 删除。保留 `EXPERIMENTS.log`、`_void_*`、各轮 `.log`、`rounds/{R4,R5}.md`（只有规格、无结果）、`hypotheses_R1_R10.md`（预登记假设）。
- 总账新增 `void_after_audit`：X0~X4、R3、R1、R2、R4 判定作废需重跑；`trials_used` 72 → 84（`kind=tuning` 实测 84 条，R4 占 12 条），R4 行 `trials` 0 → 12。
- 质量命令：`ruff format --check .` 399 files；`ruff check .` 通过；两组 mypy 通过；`pytest -q tests/research tests/strategies tests/live` = 359 passed / 2 skipped。
- 下一步（未执行，需使用者决定）：用新代码重跑 X0~X4、R3、R1、R2 与 R4（含停掉旧代码的 R4 实例），以及是否补“每日按盯市强制减仓”。
- 2026-11-29 11:02 UTC（使用者决定：只改状态、不跑）：把 `X0~X4`、`R3`、`R1`、`R2` 的 `status` 改回 `pending`、`result` 前缀改为“【已作废·待重跑】”，`trials` 保留、`trials_used` 仍为 84（各轮 trials 之和 = 84，已用 `yaml.safe_load` 校验）；R4~R12 本来就是 `pending`。**未启动任何研究、未动服务器、未读取任何最终检验窗口**，等使用者发送 0 号后再按 ledger 顺序重跑（重跑累计至多 168 次试验）。
- 同日把调度指令改为“连续执行、不中途汇报”：`指令/自动多轮/0-自动调度-每次发这个.txt`（新增“一次发送就连续跑完”、第八部分改为连续执行、第九部分改为停止点清单）、`1-自动研究循环.txt`（每轮跑完立刻进入下一轮、不逐轮汇报），并新增本地指令文件 `指令/自动多轮/6-执行层审计与迭代-单独发送.txt`（审计→修复→复跑→再审计的闭环，达标后自动转交 0 号）。`指令/` 按 AGENTS.md §9 不入 git。

- 结果（信号口径 10,000 USDT）：选中参数随折为 L3/K5（前两折）与 L3/K3（后三折），拼接曲线年化夏普
  **+0.1522**、净 **+4.31%**、复合月化 +0.0783%、最大回撤 37.60%、最长水下 1,083 天、最差月 −18.32%、
  最差单周 −7.33%；交易 1,926 笔、换手 410.0、成本 2,050.13（成本/毛收益 1.476）、资金费 **−1,010.55**
  （净支出）、空头毛 +1,388.85、实现 β −0.2402、alpha 夏普 0.4970、DSR 0.01345、
  bootstrap 90% [−0.000383, +0.000590]。
- 5 折净收益 +15.08% / −18.37% / −4.02% / +4.50% / +10.71%（3/5 为正）；情景：cost2x −12.80%、
  nohalt +6.03%、delay1 +23.84%（夏普 0.3292 ≤ base + 0.30，通过）、shuffle 20 个种子最高 0.1417 < base。
- 四档 500 USDT：标准 0.1792 / +0.102% / 丢弃 11.4%；进取 0.2809 / +0.179% / 11.3%；激进 0.2670 /
  −0.234% / 11.4%；极限 0.1570 / −1.181% / 11.5% → `qualified_exec_tiers = ['standard', 'progressive']`
  （X 轨首个通过 i 款的方向）。
- 达标：b、g、h、i 通过；a、c、d、e、l 不通过（a 0.1522、c −0.000383、d 0.01345、e −12.80%、
  l 超额夏普 +0.0971）→ `reported_fail`。诊断：毛收益 +1,388.85 被成本 2,050.13 与资金费 −1,010.55 吃光，
  换手 410 倍是主因；详见 `rounds/X2.md`。
- 试验登记：`EXPERIMENTS.log` 新增 4 条 `kind=tuning` + 4 条 `kind=exec`；`trials_used` 由 8 改为 12。
  哈希：`code_hash 05328049…`、`config_hash 6f163b26…`、`data_hash c847434d…`。

## X0

已完成并判定 `reported_fail`（2026-11-27 13:52 UTC 启动、15:51 UTC 结束，约 2 小时）。

- 选中参数 `basket_n = 20`（5 折全部选中），信号口径 10,000 USDT 拼接曲线：年化夏普 **0.1243**、
  净收益 **−10.50%**、复合月化 −0.2056%、最大回撤 48.86%、最长水下 1,054 天、最差月 −18.80%、
  最差单周 −16.43%；交易 1,204 笔、换手 97.6 倍、成本 488.09（占毛收益 0.485）、资金费收入 +443.49、
  空头毛 −1,005.52、实现 β −0.5245、alpha 夏普 0.6270、DSR 0.0137、bootstrap 90% [−0.000648, +0.000910]。
- 5 折净收益 +24.83% / +4.88% / −24.23% / −0.17% / −9.63%（2/5 为正）；情景：cost2x −22.29%、
  nohalt +19.74%、delay1 +51.12%（> base + 0.30，g 款不通过）。
- 四档 500 USDT：标准 夏普 0.1179 / 月化 −0.165% / 丢弃 20.2%；进取 −0.2681 / −2.276% / 54.6%；
  激进 −0.4938 / −3.925% / 78.2%；极限 −0.1501 / −3.705% / 77.7% → `qualified_exec_tiers = []`。
- 达标：仅 shuffle（不适用）一条通过，其余 a、b、c、d、e、g（delay1）、h、i 均不通过 →
  `reported_fail`。结论：做空山寨篮子本身不赚钱（毛亏损 −1,006 + 成本 488，资金费 +443 只补回四成），
  且对执行时点高度敏感（delay1 反而 +51%）。
- 试验登记：`EXPERIMENTS.log` 新增 2 条 `kind=tuning` + 4 条 `kind=exec`；`trials_used` 由 0 改为 2。
- 结果与诊断全文见 `rounds/X0.md`；`grid.json` 的 `code_hash 77eed9e4…`、`data_hash c847434d…`、
  `config_hash 32a9a2d2…`。


## R3（重跑，2026-11-29 23:20 UTC 启动）

- 前置复核：见 `review_log.md` 2026-11-29 23:19 UTC（研究框架与 R3 网格，结论符合；B 第 14 条可信度测试
  `pytest -q tests/research tests/strategies` = 152 passed）。
- 服务器 `~/trade` HEAD = `fb422fd889ead89b70d1de6e0f1dbc13a90f26bf`（与本地一致，bundle 同步；`data/history/manifest.json`
  SHA256 同步前后均为 `bcb2dca3…`）。
- 命令：`~/trade-venv/bin/python -u scripts/portfolio_backtest.py --grid configs/strategies/round_R3.yaml`
  （tmux 会话 `R3`，`nice -n 10`）；日志 `artifacts/reports/R3.log`（旧的作废运行另存 `R3_void_20261128.log`），
  结果 `artifacts/reports/R3/grid.json`、逐组 `artifacts/reports/R3/groups/`。
- 起点状态：`trials_used = 104`；本轮 16 组（8 组参数 × {fixed_risk, vol_target}）+ 选中参数的 20 个种子 shuffle。
- 结果：2026-11-30 03:54 UTC 结束（约 4 小时 34 分）。信号口径夏普 0.4386、净 +34.81%、复合月化 +0.556%、
  5 折 3 折为正、bootstrap [−0.000171, +0.000656]、DSR 0.02407；cost2x +27.11%、delay1 −0.0324、
  shuffle 20 种子最高 0.4254 < base；四档丢弃 45.8%/22.8%/24.3%/17.8%，进取/激进/极限满足 i 款。
  达标项 b、e、g、h、i 通过，a、c、d 不通过 → `failed`，不做修订（诊断与理由见 `rounds/R3.md`）。
- 试验：`EXPERIMENTS.log` 新增 16 条 `kind=tuning` + 4 条 `kind=exec`（累计 120 / 60）；`trials_used` 104 → 120。
- 下一步：R1（截面动量多空，24 组）。

## R1（重跑，2026-11-30 14:22 UTC 启动）

- 前置复核：研究框架与 R1 策略模块的提交哈希与 2026-11-29 23:19 UTC 复核相同（`src/trade/research/` = `2c3afd9`、
  `src/trade/strategies/` = `edcaafd`，`xs_momentum_ls.py` 逐条对照第八部分 R1 与 B 第 15 条 a、d、f、j 款符合：
  打分 = L 天对数收益（截止决策前 4h）÷ 同窗口 1h 波动、资金费双侧分位过滤、做空候选上线 ≥ 90 天、
  做多只取打分 > 0 / 做空只取 < 0、止损 3 × ATR14(4h) ≤ 15%、缓冲区 2K），沿用该次 B 第 1~15 条“符合”结论。
- 服务器 `~/trade` HEAD = `fb422fd`（与本地一致），R3 之后未改代码。
- 命令：`~/trade-venv/bin/python -u scripts/portfolio_backtest.py --grid configs/strategies/round_R1.yaml`
  （tmux 会话 `R1`，`nice -n 10`）；日志 `artifacts/reports/R1.log`（旧的作废运行另存 `R1_void_20261128.log`）。
- 起点状态：`trials_used = 120`；本轮 24 组（12 组参数 × {fixed_risk, vol_target}）+ 选中参数的 20 个种子 shuffle。

### R1 重新启动（2026-11-30 16:10 UTC）

- 上一次启动（14:22 UTC）没有留下任何输出：`artifacts/reports/R1.log` 为 0 字节、无 `artifacts/reports/R1/` 目录、
  无残留进程、tmux `R1` 的 pane 是空 shell；`EXPERIMENTS.log` 仍为 120 条 `kind=tuning`，因此本次运行没有消耗试验。
- 本会话前置复核见 `review_log.md` 2026-11-30 16:05 UTC（研究框架与 R1 网格未变化，沿用 2026-11-29 11:38 UTC 的
  B 第 1~15 条结论；可信度测试 `152 passed`；服务器 HEAD `fb422fd` 与本地代码树一致）。
- 重新启动：2026-11-30 16:10 UTC，`~/trade-venv/bin/python -u scripts/portfolio_backtest.py --grid configs/strategies/round_R1.yaml`
  （tmux `R1`，`nice -n 10`，PID 2897197），日志 `artifacts/reports/R1.log`，网格与代码均未改动。

### R1 结果（2026-11-30 21:46 UTC 结束，约 5h36m）

- 信号口径夏普 **−1.6404**、净 **−42.06%**、复合月化 −1.007%、最大回撤 46.60%、最长水下 1,640 天、
  5 折 1 折为正；成本 1,392.28（占毛 48.8%）、换手 278.5、资金费 −24.67；多头毛 −3,021.60、空头毛 +166.57；
  实现 β +0.0025、alpha 夏普 −1.6490、bootstrap 下限 < 0、DSR 4.48e−14；cost2x −57.42%、delay1 −0.4436、
  shuffle 20 种子 [−3.0248, −1.2458]（最高仍高于 base）；四档丢弃 44.0%/34.2%/36.9%/41.9%，净收益全为负。
- 判定 `failed`（a、b、c、d、e、g、h、i、j 不通过）；不做修订，理由见 `rounds/R1.md` 与 `decisions.md`。
- 试验：`EXPERIMENTS.log` 新增 24 条 `kind=tuning` + 4 条 `kind=exec`（累计 144 / 64）；`trials_used` 120 → 144。
- 下一步：R2（资金费拥挤多空，12 组）。

## R2（重跑，2026-11-30 23:16 UTC 启动）

- 假设与网格已在 `docs/research/rounds/R2.md` 预登记（照抄 `hypotheses_R1_R10.md` §R2，12 组 = 6 组 × {A, B}）。
- 前置复核：见 `review_log.md` 2026-11-30 23:15 UTC（研究框架与 R2 网格未变化，沿用 2026-11-29 11:38 UTC 的
  B 第 1~15 条结论；`funding_carry_ls.py` 逐条对照第八部分 R2 符合；可信度测试 `152 passed`）。
- 服务器 `~/trade` HEAD = `fb422fd`（与本地代码树一致）；命令
  `~/trade-venv/bin/python -u scripts/portfolio_backtest.py --grid configs/strategies/round_R2.yaml`
  （tmux `R2`，`nice -n 10`，PID 3001007）；日志 `artifacts/reports/R2.log`，结果 `artifacts/reports/R2/`。
- 起点状态：`trials_used = 144`；本轮 12 组 + 选中参数的 20 个种子 shuffle。




