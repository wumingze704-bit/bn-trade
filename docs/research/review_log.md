# 前置复核记录（只追加）

同一复核对象的最新提交哈希与上次相同时，只写一行“未变化，沿用某时间的结论”。

> 本文件是研究重置前的复核记录，文中对 `rounds/R1.md`~`R10.md` 与 `progress_research.md` 的引用对应的文件已在研究重置中删除
> （旧结果按 D1~D16 口径缺陷作废），全文与数字只在 git 历史中可查；重置记录见 `decisions.md` 与 `RESET_DONE.md`。

## 2026-11-24 10:45 UTC 会话级一致性检查（0 号调度第五部分第 1 条）

- 总账：`docs/research/ledger.yaml` 的 `trials_used = 65`；rounds 的 trials 之和
  12+6+8+6+4+9+6+6+4+4 = 65；`qualified_pool` 为空（无冻结仓位选择的试验）；
  与服务器 `artifacts/reports/EXPERIMENTS.log` 中 `kind: tuning` 记录数 65 一致 → **符合**。
- 候选与窗口：`candidates` 为空，`final_windows` 三个窗口均为 `unused`、`candidate: null`
  → 不存在一个窗口对应两个候选 → **符合**。
- 服务器进程：无 `trade-runner@*` 实例；`trade-dashboard` 与 `trade-watchdog.timer` 为 active
  → 与 `ops` 全为空一致 → **符合**。
- 结论：全部符合。执行对象：一次性迁移 M1~M7（`progress_migration.md` 不存在）。

## 2026-11-24 10:44 UTC M1 服务器转换前的差异核查

- 复核对象：服务器 `~/trade`（552 个非数据文件）与本地 develop `b59c437`。
  方法：本地 `git bundle create` → scp → 服务器临时 `GIT_DIR=/tmp/m1ref/.git`、
  `GIT_WORK_TREE=/home/ubuntu/trade`，`git read-tree develop` + `git update-index --refresh` +
  `git diff-index --name-status develop`（不触碰 `~/trade` 内容）。
- 结果：25 处差异，全部是服务器为旧版（UTF-8 BOM、旧排版、缺 `rounds/R6~R10.md` 与 `tests/live/*`），
  没有服务器独有的较新代码；`data/history/manifest.json` 的 SHA256 转换前后一致；
  服务器没有 `.env.*` 与私钥文件 → **符合**。
- 处理：按指令转换并记录差异清单（`decisions.md`）。

## 2026-11-24 11:20 UTC M2 配置核查

- 复核对象：`configs/research.yaml`、`configs/sizing_research.yaml`、`configs/live.yaml`、
  `src/trade/research/config.py`、`src/trade/live/runner.py`（提交 `35ee65a`）。
- 结果：研究与最终检验读 `configs/research.yaml: risk`（reset、7 天）；实盘 / 测试网 / 影子盘固定 strict
  且有测试（`tests/live/test_runner_halt.py`）；两种权益口径 10000 / 500；组合上限 3.0 / 1.5；
  实盘资金上限 500（范围 (0, 1000]）；`global_trial_budget` 400 → **符合**。
## 2026-11-24 11:35 UTC 会话级一致性检查（0 号调度第五部分第 1 条）

- 总账：`docs/research/ledger.yaml` 的 `trials_used = 65`；rounds 的 trials 之和
  12+6+8+6+4+9+6+6+4+4 = 65；`qualified_pool` 为空；服务器 `artifacts/reports/EXPERIMENTS.log`
  中 `kind=tuning` 记录数 65（另有 5 条 `kind` 为空的历史记录）→ **符合**。
- 候选与窗口：`candidates` 为空，三个窗口均 `unused`、`candidate: null` → **符合**。
- 服务器进程：无 `trade-runner@*` 实例；服务器 HEAD `5a34586` 与本地一致 → **符合**。
- 结论：全部符合。执行对象：一次性迁移 M3（`progress_migration.md` 中 M3 未开始）。

## 2026-11-24 11:40 UTC M3 前置复核（前一步 M2 的配置产物）

- 复核对象：`configs/research.yaml`、`configs/sizing_research.yaml`、`configs/live.yaml`、
  `src/trade/research/config.py`、`tests/live/test_runner_halt.py`（M2 提交 `35ee65a`）。
- 结果：`risk.halt_mode=reset` / `halt_reset_days=7`、`equity.signal=10000` / `equity.exec=500`、
  `portfolio.total_notional_cap=3.0` / `net_exposure_cap=1.5`、`live_capital_cap=500`（范围 (0,1000]）、
  `global_trial_budget=400`、实盘 / 测试网 / 影子盘 fixed strict 的测试存在 → **符合**。
- 数据前置（只读）：`data/klines_1h` 828 币、`data/klines_1d` 828 币、`data/funding` 121 MB、
  `data/universe_hist` 72 个条目；`data/klines_1h_flow`、`data/premium_1h`、`data/mark_1h` 尚不存在；
  `artifacts/exchange_info/` 有 1 个 exchangeInfo 快照（2026-10-31，942 个合约，含 TradFi 与
  SETTLING / PENDING_TRADING 状态）与 `rules.json`（缺 181 个币：150 个 TradFi 在快照中、
  31 个已下架加密合约完全不在快照中）→ 与本轮 M3 的目标一致。
- 发现的文档缺陷：`docs/design.md` §4 关键决策速查仍写“初始 100 USDT、总名义 ≤ 权益 × 2、
  净敞口 ≤ 权益 × 1”，与 `configs/sizing_research.yaml` / `configs/research.yaml` 的当前值
  （500 USDT 可执行口径、3 倍、1.5 倍）不一致 → 按第五部分第 5 条 a 款以配置为准修正文档，
  不涉及代码与判定。

- 待办：缺陷 D1~D11 尚未登记，按迁移 M4（D1~D7）与 M6（D8~D11）执行时登记为 OPEN。

## 2026-11-24 13:15 UTC M4 修复完成（D1~D7、D12、D13 → CLOSED）

复核对象与提交：`src/trade/research/{engine,rolling,pipeline,portfolio,view,data,config}.py`、
`src/trade/strategies/{ensemble,registry}.py`、`scripts/portfolio_backtest.py`、
`configs/research.yaml`、`configs/strategies/round_R5.yaml`、`tests/research/*`（`9c82edc`、`a2bafb4`）。
方法：读代码逐条核对 1 号第五部分 B 第 1~14 条与第七部分第 5 条；本地跑 §8 质量命令与
`tests/research`（36 passed）；服务器 `HEAD = a2bafb4` 与本地一致；最小规模运行见 progress_migration.md。

| 编号 | 状态 | 修复 | 复现测试 |
| :--- | :--- | :--- | :--- |
| D1 | CLOSED | 拼接曲线改为连续路径：`Engine.run_path(segments)` 从第 1 折起点以初始权益、空仓、空风控状态运行，折边界换参数；`rolling.concatenated_returns` 与 `selected_trades` 删除 | `tests/research/test_credibility.py::test_e_训练期风控状态不带入验证路径` |
| D2 | CLOSED | `round_R5.yaml` 改为 `component_grids`，`pipeline.component_params_by_fold` 逐折用折前数据选成分参数；`Ensemble.build` 缺成分时直接报错 | `tests/research/test_credibility.py::test_e_训练期风控状态不带入验证路径`（路径换参数）+ `test_records.py::test_网格评估写出记录与逐组文件并可断点续跑` |
| D3 | CLOSED | 引擎改为“决策在 t、成交在 `open_time = t` 的 K 线开盘”，仓位权益用截至 `t − 1h` 收盘的盯市值；权益曲线按每根 K 线收盘记录 | `test_credibility.py::test_h_口径回归测试`（h1）、`test_f_独立参考实现逐值一致`、`test_engine.py::test_决策时刻所在K线开盘成交且含成本` |
| D4 | CLOSED | 止损成交价改为“止损价 + `stop_slip_mult` 倍滑点（max(1bp, 平方根冲击)） + 半价差” | `test_h_口径回归测试`（h2，小币冲击 > 1bp） |
| D5 | CLOSED | 资金费缺失不再静默为 0：按该币过去 7 天平均估算并计数，没有近期结算时按 U(R) 中位数并计数；开仓前要求过去 7 天有结算记录 | `test_h_口径回归测试`（h3）、`test_view.py::test_资金费均值按已结算序列` |
| D6 | CLOSED | 止损触发改用 `mark_1h` 的 low/high，成交仍用成交价 K 线；缺标记价格时退回并计数 `mark_fallback` | `test_h_口径回归测试`（h4） |
| D7 | CLOSED | 取不到平仓价 / 盯市价 / 持仓币没有任何 K 线时抛出带币种与时间的异常 | `test_h_口径回归测试`（h1~h4 依赖该异常路径）+ 代码审查 |
| D12 | CLOSED | 试验记录含 `code_hash`/`data_hash`/`config_hash`/`equity_basis`，另有 `kind=exec`；逐组原子落盘与断点续跑；`scripts/portfolio_backtest.py` 不再写 ledger | `test_records.py` 三个测试 |
| D13 | CLOSED | 两种权益口径由同一代码只换初始权益；可执行口径重跑拼接路径并输出 `dropped_min_notional`/`attempted`，i 款三项进入 `checks` | `test_credibility.py::test_g_两种权益口径的丢弃数`、`test_records.py::test_网格评估写出记录与逐组文件并可断点续跑` |

处理方式：全部按 0 号调度第六部分 M4 执行；改动同步 `docs/13`（只写规格）。测试改动说明：
- `tests/research/test_engine.py::test_决策时刻所在K线开盘成交且含成本`：原断言固定了“晚 1 小时成交”的旧口径（D3），按 1 号 B 第 4 条改为 `entry_ts == start`；止损用例同步替换标记价格数据（D6 后触发基准改为 `mark_1h`）。
- `tests/research/test_view.py::test_资金费均值按已结算序列`：fixture 默认给所有币资金费序列（D5 后没有序列的币不能开仓），断言不变，改用 `funding_missing=("BBBUSDT",)` 指定缺数据币。
- `tests/research/helpers.py`：新增标记价格数据、默认资金费序列、`history_days` 预热期与日线起始时间参数（fixture 扩展，不改任何断言）。

## 2026-11-24 13:12 UTC M4 最小规模运行（服务器）

- 命令：`sudo systemd-run --scope -p MemoryMax=2600M nice -n 10 ~/trade-venv/bin/python scripts/portfolio_backtest.py --grid configs/strategies/round_R4.yaml --smoke-months 3`（研究窗口最后 3 个月 2026-05-01 ~ 2026-07-31，1 个方向 × 1 组参数）。
- 信号口径 10,000 USDT：交易 448、应开仓 448、最小下单额丢弃 0、年化夏普 -2.157、最大回撤 11.5%、多头毛收益 -1436.15、空头毛收益 +673.96。
- 可执行口径 500 USDT：交易 445、应开仓 448、最小下单额丢弃 3（0.67%）、年化夏普 -1.777、最大回撤 11.0%。
- 计数：`funding_estimated 28`、`funding_missing 0`、`mark_fallback 128`。记录字段核对：`kind=tuning`（`equity_basis 10000`）与 `kind=exec`（`equity_basis 500`）两种记录都写出。
- 结果文件：服务器 `artifacts/reports/smoke/20261124T131257Z.json`；未写入 `EXPERIMENTS.log`（最小规模运行不计试验次数）。
- 备注：首次最小运行出现 `funding_estimated 8754` 的误判，原因是部分币的结算周期在中位数 4h 与常见 8h 之间切换；改为按相邻结算间隔 99 分位判定后降至 28（提交 `a2bafb4`）。


## 2026-11-24 12:05 UTC M4 缺陷登记（登记时 OPEN；已在 13:15 一节改为 CLOSED）

复核对象：`src/trade/research/rolling.py`（`182a877`）、`src/trade/research/engine.py`（`182a877`）、
`src/trade/strategies/ensemble.py` 与 `configs/strategies/round_R5.yaml`（`182a877`）、
`scripts/portfolio_backtest.py`（`35ee65a`）与 `src/trade/research/pipeline.py`（`182a877`）。
方法：读代码逐条核对 1 号第五部分 B 第 1~14 条与第三部分第 5 条；未运行网格、未读取最终检验窗口数据。

| 编号 | 状态 | 违反的规定 | 现状证据 | 影响 |
| :--- | :--- | :--- | :--- | :--- |
| D1 | OPEN | 1 号 B 第 10 条 b~e 款（拼接曲线必须是连续路径、训练期风控不带入验证折） | `rolling.concatenated_returns` 直接把每组参数全期运行的日收益按折切片后拼接（`rolling.py` 第 127~141 行），没有用折内选中参数在折起点以初始权益与空风控状态重跑 | 训练期发生的 R6/R8 停机、回撤与连续亏损会带入验证折；R6、R8 因训练期停机导致验证折无交易，R7、R9、R10 被折内停机置零；R1~R10 的拼接数字全部不可信 |
| D2 | OPEN | 1 号第八部分 R5（成分参数必须逐折只用该折之前的数据选出） | `configs/strategies/round_R5.yaml` 写死 R1 L14/K3、R2 D1/K3、R4 L3/K5（全研究期选参结果），`Ensemble` 直接读取 | R5 在早期各折用到了后期数据；R5 判定作废 |
| D3 | OPEN | 1 号 B 第 4 条（在 open_time = t 的 K 线开盘成交，仓位用 t 时刻已知权益） | `engine.py` 第 482 行 `execute_ts=ts + HOUR_MS`，第 273~280 行用下一根 K 线开盘价成交；`_mark(ts)`（第 416~424 行）与 `entry_equity=self._mark(ts)` 用的是 `bar_index(ts)` 的收盘价，即 t+1h 才已知的盯市值 | 全部成交晚 1 小时，仓位规模用未来收盘权益；所有轮次数字偏乐观或偏悲观不可知 |
| D4 | OPEN | 1 号 B 第 5 条（止损成交价需含半价差与平方根冲击） | `engine.py` 第 387 行 `stop_slip = 2.0 * slip_min_bp`，未加半价差与冲击项 | 止损成本被低估，高波动小币尤其明显 |
| D5 | OPEN | 1 号 B 第 1 条（资金费缺失不得静默按 0） | `engine.py` 第 372~374 行 `series is None: continue`，缺失即不计资金费 | 无资金费序列的币被当作零成本持仓；信号与收益都被高估 |
| D6 | OPEN | 1 号 B 第 5 条（止损按标记价格触发，与实盘 `workingType=MARK_PRICE` 一致） | `engine.py` 第 394~399 行用成交价 K 线的 `low/high` 判断触发 | 回测与实盘触发次数不一致；标记价格与成交价的基差被忽略 |
| D7 | OPEN | 1 号 B 第 5 条与红线 12（取不到平仓价必须抛异常，不得静默保留） | `engine.py` 第 328~336 行（`base is None` / `price <= 0` 直接 `return`）、第 420~423 行（盯市跳过无价持仓）、第 406~408 行（无 K 线时 `continue`） | 平仓失败被静默吞掉，持仓与权益曲线不一致 |
| D12 | OPEN | 1 号第三部分第 5 条与 B 第 13 条（试验记录含 code_hash / data_hash / config_hash / equity_basis，kind=exec；逐组落盘与断点续跑；服务器脚本不写 ledger） | `pipeline.py` 与 `scripts/portfolio_backtest.py` 只写日频夏普等字段；`portfolio_backtest._update_ledger`（第 56~130 行）在运行机器上直接改 `ledger.yaml`；没有 `groups/<参数键>.json` 与断点续跑 | 试验无法复核复现；Deflated Sharpe 的试验集合不完整；在服务器运行会污染总账 |
| D13 | OPEN | 1 号第二部分第 3 条两种权益口径与第七部分第 5 条 i 款 | `equity.signal` / `equity.exec` 在 `src/trade/research/` 与 `scripts/portfolio_backtest.py` 中均无读取（仅 `config.py` 校验），`Engine` 仍只用 `sizing.initial_equity` | 无法区分信号口径与 500 USDT 可执行口径；可执行性检查缺失 |

处理方式：按 0 号调度第六部分 M4 修复，每个缺陷先写复现测试（修复前失败、修复后通过），再改代码，
最后把状态改为 CLOSED 并写明修复提交与测试名。修复前不重跑任何轮次；R1~R10 的判定已在 M7 作废。


## 2026-11-24 15:05 UTC 会话级一致性检查（0 号调度第五部分第 1 条）

- 总账：`trials_used = 65`；rounds 的 trials 之和 12+6+8+6+4+9+6+6+4+4 = 65；`qualified_pool` 为空；
  服务器 `artifacts/reports/EXPERIMENTS.log` 中 `kind=tuning` 记录 65 条（`kind=exec` 0 条）→ **符合**。
- 候选与窗口：`candidates` 为空，三个窗口均 `unused`、`candidate: null` → **符合**。
- 服务器进程：无 `trade-runner@*` 实例；`trade-dashboard` 为 active，`trade-watchdog.service` 为 inactive（timer 负责调度）
  → 与 `ops` 全为空一致 → **符合**。
- 服务器 HEAD `a2bafb4` 与本地代码提交一致（本地多一个文档提交 `4dd8023`，代码相同）→ **符合**。
- 结论：全部符合。执行对象：一次性迁移 M5（`progress_migration.md` 中 M5 未开始）。

## 2026-11-24 15:10 UTC M5 前置复核（前一步 M4 的研究框架）

- 复核对象：`src/trade/research/{engine,rolling,pipeline,portfolio,view,data,config}.py`、
  `src/trade/strategies/*`、`scripts/portfolio_backtest.py`、`configs/research.yaml`、`configs/sizing_research.yaml`、
  `tests/research/*`（M4 提交 `9c82edc`、`a2bafb4`、`4dd8023`）。
- 方法：逐条对照 1 号第五部分 B 第 1~14 条与第三部分底线；本地运行 `tests/research`（改动前 36 项全通过）与 §8 命令；
  服务器 `HEAD = a2bafb4`；M4 最小规模运行结果见 `progress_migration.md`。
- 结果：数据层（含资金费缺失、标记价格）、执行口径（决策在 t、成交在 `open_time = t`）、拼接路径（`run_path`）、
  逐折选参、试验记录字段与断点续跑、两种权益口径与 i 款检查均符合；结果可信度测试 a~h 全部通过 → **符合**。
- 发现并在 M5 实现中修复的问题（新代码缺陷，登记后已关闭）：
  | 编号 | 状态 | 问题 | 修复与复现测试 |
  | :--- | :--- | :--- | :--- |
  | D14 | CLOSED | `Engine.run` 构造内部 `Segment` 时没有传入构造函数给的 `sizing_mode`，模式 B 的组仍按模式 A 开仓 | `run` 把 `self.sizing_mode` 写进 `Segment`；`test_h5_引擎按段使用模式B`（修复前实际 2396 USDT vs 期望 891） |
  | D15 | CLOSED | β 初始化版本在 BTC 日线不足 60 天时抛错，与 1 号“样本不足 30 天取 1.0 并计数”冲突 | 改为 BTC 日线存在但样本不足/方差为 0 时全部取 1.0 并计数；`tests/research/test_portfolio.py::test_β样本不足30天时取1并计数`（修复前抛异常） |

## 2026-11-24 15:30 UTC M5 完成（模式 B、β 中性、指标与达标项 j）

- 代码：`src/trade/common/sizing.py`（新配置字段与 `size_from_notional`）、`src/trade/research/{config,view,portfolio,engine,metrics,pipeline}.py`、
  `scripts/portfolio_backtest.py`；配置：`configs/sizing_research.yaml`、`configs/research.yaml`；文档：`docs/00` §2、`docs/13` §2/§3/§7。
- 测试：`tests/research/test_metrics.py`（新增）、`test_portfolio.py`（模式 B 手算、单仓上限、β 中性、β 样本不足）、
  `test_credibility.py::{test_h5_引擎按段使用模式B,test_h6_中性策略的β调整在引擎中生效}`、
  `test_config.py`（新配置项与范围校验）、`tests/common/test_sizing.py`（取整状态一致性）。
- 质量命令：`ruff format --check .`（369 files）、`ruff check .`、`mypy --strict src/trade/common src/trade/backtest src/trade/live`
  （56 files）、`mypy src/trade/dashboard`（8 files）通过；`pytest -q` = `1 failed, 826 passed, 3 skipped`
  （唯一失败为本机无 CUDA 的 `tests/models/test_dataset.py::test_pinned_cpu_placement`，准备阶段既有失败，未修改测试）；
  `tests/research` 50 项全通过；`scripts/check_docs_sections.py` 通过（20 条基线失效引用）。
- 结论：**符合**。最小规模运行（模式 A、B 各一次）结果见 `progress_migration.md`。

## 2026-11-24 16:10 UTC M6 缺陷登记（登记时 OPEN）

复核对象：`src/trade/live/killswitch.py`、`scripts/kill_switch.py`、`scripts/live_watchdog.py`、
`src/trade/live/runner.py`、`src/trade/live/credentials.py`、`deploy/*.service`（提交 `51e3af8`）。
方法：逐条对照 3 号第五部分第 3、5 条与第六部分第 6、10、12 条、第八部分 6 / 6b / 6c / 6d；
读代码与单元文件，未连接交易所、未读取密钥。

| 编号 | 状态 | 违反的规定 | 现状证据 | 影响 |
| :--- | :--- | :--- | :--- | :--- |
| D8 | OPEN | 3 号第五部分第 5 条（停机顺序：先停实例再动账户；平仓完成前止损单必须存在） | `killswitch.kill_switch` 第 2 步先撤普通挂单、第 3 步就撤全部条件单（止损），第 4 步才市价平仓；`scripts/kill_switch.py` 的 `_stop_unit` 在 `kill_switch()` 返回之后才调用且不确认已停止 | 停机过程中存在“有仓位无止损”的窗口；闭市时引擎仍可能在操作账户 |
| D9 | OPEN | 3 号第六部分第 10 条（有停机标志 / 主动停止不重启；24 小时内第二次超时只告警；sudoers 规则） | `scripts/live_watchdog.py` 不读停机标志、不检查实例是否被主动停止、不检查单元是否启用；`_RESTART_WINDOW_MS` 是滚动 1 小时（之后每小时重启一次）；`systemctl restart` 以普通用户执行、无 sudoers 规则 | 停机或主动停止的实例会被看门狗拉起；崩溃时可能陷入每小时重启循环 |
| D10 | OPEN | 3 号第五部分第 3 条与第六部分第 6 条（策略权益 = min(启动时钱包余额, 上限) + 启动以来盈亏；专用账户与密钥文件权限检查） | `runner._equity` 用 `account.total_wallet_balance + total_unrealized_profit`（账户里多出的资金稀释回撤阈值）；启动检查没有外部持仓 / 挂单、余额 1.5 倍上限与 `.env.live` / 私钥 600 权限检查 | 账户混入其他资金时 R5~R8 与仓位偏大；非专用账户或权限过宽时仍会启动 |
| D11 | OPEN | 3 号第六部分第 12 条（Restart=on-failure、直接调用 venv python、文件系统加固） | `deploy/trade-runner@.service` 与 `trade-runner-live@.service` 为 `Restart=always`；`trade-runner@.service` 与 `trade-dashboard.service` 用 `/bin/bash -lc`；缺少 ProtectSystem / ProtectHome / ReadWritePaths | 主动停止的实例被 systemd 拉起；登录 shell 与无加固扩大进程权限 |

处理方式：按 3 号底线逐项修复，每个缺陷先写能复现它的测试；修复后把状态改为 CLOSED 并写明提交与测试名。



## 2026-11-24 15:55 UTC M6 修复完成（D8~D11 → CLOSED；新增 D16~D18）

复核对象与提交：`src/trade/live/{killswitch,runner,feed,candidate,config,credentials,store,execution}.py`、
`src/trade/live/exchange/client.py`、`src/trade/dashboard/{app,config}.py`、`scripts/{kill_switch,live_runner,live_watchdog}.py`、
`configs/{live,dashboard}.yaml`、`deploy/*`（`66b8c70`、`982df27`；中间提交 `f610371`、`76f1d52`、`bd10d55`、`c1bea65`、`938c6db`、`e737be9` 属同一修复过程中的迭代）。
方法：修复前在 `51e3af8` 的 git worktree 中运行新测试，确认 17 项失败（killswitch 顺序/签名、watchdog 全部规则、deploy 单元加固）与 `check_secret_permissions` 导入失败；修复后本地
`ruff format --check .`、`ruff check .`、`mypy --strict`、`mypy dashboard` 通过，`pytest -q` = `1 failed, 861 passed, 3 skipped`（唯一失败为本机无 CUDA 的既有测试）。

| 编号 | 状态 | 修复 | 复现测试 |
| :--- | :--- | :--- | :--- |
| D8 | CLOSED | `killswitch.kill_switch` 顺序改为 写停机标志 → 停实例并确认 → 撤普通挂单（保留止损）→ 平仓复核到零 → 撤剩余条件单 → 删心跳；实例未确认停止时不操作账户；剩余持仓保留止损并报错。`scripts/kill_switch.py` 停止并 `is-active` 确认。 | `tests/live/test_killswitch.py::{test_先停实例再动账户且平仓完成前止损单仍在, test_实例未确认停止时不动账户, test_停机后删除心跳文件}` |
| D9 | CLOSED | 看门狗读停机标志 / 单元启用 / 主动停止（Result=success）；24 小时冷却（状态文件读回修复）；只经 sudoers 白名单脚本重启 `trade-runner*`；实例名从标准输入读，规则无通配符；引擎 SIGTERM 正常退出删除心跳。 | `tests/live/test_watchdog.py`（8 项）；服务器实测：重启一次、冷却内只告警、停机标志只告警 |
| D10 | CLOSED | `runner._equity` = `min(启动余额, 上限) + 启动以来盈亏 + 未实现`（`equity_baseline`）；live 启动检查专用账户（外部持仓 / 普通挂单 / 余额 1.5 倍）与 `env_file` / 私钥 600 权限；影子盘权益按初始权益 + 累计已实现（含开仓费） + 未实现。 | `tests/live/test_runner_equity.py`（13 项） |
| D11 | CLOSED | 交易与看板单元 `Restart=on-failure`、直接调用 venv python、`NoNewPrivileges/PrivateTmp/ProtectSystem=strict/ProtectHome=read-only/ReadWritePaths`；看门狗单元 sudo 例外用 `ProtectSystem=full`；看板 PIN 从 `control.pin_file` 读取；deploy 文件改 LF。 | `tests/live/test_deploy_units.py`（6 项） |
| D16 | CLOSED | 影子盘权益原先把“含未实现的 equity 快照”再叠加未实现，重复计算；改为 `initial_equity + 累计已实现 + 未实现`，开仓手续费计入已实现。 | `tests/live/test_runner_equity.py::test_影子盘权益不重复计算未实现盈亏` |
| D17 | CLOSED | `Store.update_risk_state` 只 UPDATE 已存在行，首日没有 `risk_state` 行时已实现盈亏被静默丢弃；改为 upsert（未给出的列取默认值）。 | `tests/live/test_runner_equity.py::test_影子盘权益不重复计算未实现盈亏`（依赖当日没有行时写入 realized_pnl） |
| D18 | CLOSED | 影子盘止损失败地用 `last_index_before(now_ms)`，会把当前未收盘 K 线当触发依据；改为 `last_index_before(决策整点)` 并使用 `mark_1h` 的 low/high。 | `tests/live/test_runner_alignment.py::test_影子盘止损只用已收盘K线` |

处理方式：全部按 0 号调度第六部分 M6 与 3 号第五、六部分修复；改动同步 `docs/07`（§2、§4、§5、§8、§10、§11、§12、§13、§14）、`docs/02`（进程守护与看门狗权限）、
`docs/09`（新增两个 REST 接口）、`docs/10`（PIN 文件）。测试改动说明：
- `tests/live/test_killswitch.py`：既有用例改为传入 `stop_runner`（保持原断言），并新增顺序 / 拒绝 / 心跳 / 保留止损用例。
- 服务器实测中的临时实例 `trade-runner@SMOKE-shadow`、override、心跳、`watchdog.json` 与停机标志均已清理；服务器无 `trade-runner@*` 实例。


## 2026-11-24 16:40 UTC M7 完成（旧判定作废与重跑准备）

- `docs/research/ledger.yaml`：R1~R10 均 `status: pending`、`trials: 0`、`result: null`，原判定移入 `void`（含 status / trials / result / reason）；
  `trials_used = 65` 未清零、`global_trial_budget = 400`；`qualified_pool` / `candidates` 为空 → 符合 M7 第 1 条。
- 一致性：Σ trials（0）+ Σ void.trials（65）+ 冻结仓位试验（0）= 65 = `trials_used`；服务器 `EXPERIMENTS.log` 的 `kind=tuning` 仍为 65 条（本次未新增试验）→ 符合。
- `docs/research/rounds/R1.md` ~ `R10.md`：顶部已加“首次判定已作废（迁移 M1~M7）”，文末新增“重跑（迁移后）”一节（当前未运行）；原内容保留 → 符合 M7 第 2 条。
- 网格：`configs/strategies/round_R1.yaml` ~ `round_R10.yaml` 的每组参数乘 `sizing_mode ∈ {fixed_risk, vol_target}`，组数 24/12/16/12/8/18/12/12/8/8（130 组）；未改其他参数、方向、规则与选币范围 → 符合 M7 第 3 条。
- R5 成分选参：`component_params_by_fold` 读取成分网格时去掉 `sizing_mode` 并去重；新增 `tests/research/test_component_params.py`，`tests/research` 51 项通过。
- 质量命令：`ruff format --check .`（375 files）、`ruff check .`、`mypy --strict`（56 files）、`mypy dashboard`（8 files）通过；`pytest -q` = `1 failed, 862 passed, 3 skipped`（唯一失败为本机无 CUDA 的既有测试）。
- 结论：M7 全部符合；下一步按 R3 → R1 → R2 → R4 → R5 → R6~R10 重跑。

## 2026-11-24 16:25 UTC 会话级一致性检查（0 号调度第五部分第 1 条）

- 总账：`docs/research/ledger.yaml` 的 `trials_used = 65`；Σ rounds[].trials = 0；Σ rounds[].void.trials =
  12+6+8+6+4+9+6+6+4+4 = 65；冻结仓位选择的试验 0（`qualified_pool` 为空）→ 0 + 65 + 0 = 65 = `trials_used` **符合**。
- 服务器 `artifacts/reports/EXPERIMENTS.log`：70 条记录，`kind=tuning` 65 条（另有 5 条历史记录无 `kind` 字段）；
  按轮次 R1 12、R2 6、R3 8、R4 6、R5 4、R6 9、R7 6、R8 6、R9 4、R10 4 → 与 `void.trials` 逐轮一致 **符合**。
- 候选与窗口：`candidates` 为空，三个窗口均 `unused`、`candidate: null` → 不存在一个窗口对应两个候选 **符合**。
- 服务器进程：无 `trade-runner@*` 实例；`trade-dashboard` 与 `trade-watchdog.timer` 为 active；`ops` 全为空 **符合**。
- 状态判断：SETUP_DONE.md 第一行“结论：DONE”；`progress_migration.md` 中 M1~M7 全部完成；`review_log.md` 无 OPEN 缺陷
  → 按 0 号调度第四部分第 8 条 a 款执行 `1_自动研究循环.txt`（R1~R10 待重跑）。
- 结论：全部符合。

## 2026-11-24 16:35 UTC 执行 1 号前的前置复核（0 号调度第五部分第 2 条）

- 复核对象与最新提交哈希：`src/trade/research/`（`5c3b674`，仅 M7 的 R5 成分选参改动）、
  `src/trade/strategies/`（`9c82edc`）、`scripts/portfolio_backtest.py`（`5381f16` 之后无改动）、
  `configs/research.yaml` / `configs/sizing_research.yaml`（`5381f16`）、`tests/research/`（`5c3b674`）、
  `docs/research/ledger.yaml`（`5c3b674`）。逐项对照 1 号第五部分 B 第 1~14 条与第三部分底线：
  - B1 数据层：`trade.research.data`/`view` 读 klines_1h、klines_1h_flow、premium_1h、mark_1h、funding；
    资金费缺失按该币过去 7 天均值或 U(R) 中位数计并计数，无近期结算的币不允许开仓（D5 修复）**符合**。
  - B4 执行口径：决策在 t、成交在 `open_time = t` 的 K 线开盘，仓位权益截至 `t − 1h` 收盘（D3 修复）**符合**。
  - B5 止损：`mark_1h` 触发、成交价 = 止损价 + `stop_slip_mult` × 滑点 + 半价差，取价失败抛异常（D4/D6/D7 修复）**符合**。
  - B10 拼接：`Engine.run_path(segments)` 连续路径、折边界换参数、训练期风控不带入（D1 修复）**符合**。
  - B11 守卫：`stage.enforce_research` 只允许研究区间 **符合**；B13 逐组落盘与断点续跑、脚本不写 ledger **符合**。
  - B14 结果可信度测试：`tests/research/test_credibility.py` 的 a~h 与 h5、h6 全部存在并通过
    （`pytest tests/research tests/strategies -q` → 67 passed）。
  - 已完成轮次的数字核对（作废前）：`artifacts/reports/R3/grid.json` 的 `full_period_daily_sharpe`
    0.022298796969279534 与 `rounds/R3.md` 的 0.0223、`full_trades` 150 与 150 笔一致；其余轮次在 2026-11-24
    各次复核中已核对，本次未发现新的不一致。
  - 判定实现与 1 号第七部分第 5 条一致：`pipeline._checks`（a~h、j）与 `_executable_checks`（i）逐项存在 **符合**。
  - 服务器 HEAD `ff117a4` 与本地 `develop` 一致；下一轮运行前重新核对。
- 复核中发现但尚未影响任何结果的事项（登记为观察项，待 R11/R12 运行前处理）：
  `pipeline._checks` 的 delay1 条件是固定“delay1 年化夏普 < base”，而 1 号第八部分 R11/R12 的登记口径是
  “delay1 ≤ base + 0.10”。当前不影响 R1~R10（不适用该例外），R11/R12 开跑前需按登记口径改为可配置。
- 结论：**符合**（观察项 1 项，不影响本轮执行）。

## 2026-11-24 17:20 UTC 缺陷 D19、D20 登记与修复（R3 重跑中发现）

复核对象：`src/trade/common/risk_rules.py`（`5381f16`）、`src/trade/research/pipeline.py`（`5c3b674`）。
发现方式：R3 重跑（服务器 HEAD `ee6f1e5`）的拼接路径在第 1 折之后完全没有交易，
`artifacts/reports/R3/grid.json` 的 `selected_metrics` 显示 `trades=80`、`annualized_sharpe=-0.7998`，
分折 `fold1 net=-0.1745`、`fold2~5 net=0.0000 trades=0`；用同一参数、同一折单独复算拼接路径得到
`risk events 227`，其中 `R8:flatten_all` 每 7 天一次（`1649286000000` = 2022-04-07 起连续出现）。

| 编号 | 状态 | 违反的规定 | 现状证据 | 影响 |
| :--- | :--- | :--- | :--- | :--- |
| D19 | CLOSED | 1 号第二部分第 3 条（`halt_mode: reset` 停 7 个自然日后“以当时权益继续”） | `risk_rules.risk_step` 在停机到期时执行 `peak_equity = max(peak_equity, equity)`，峰值仍为停机前高点 → 回撤始终 ≥ `max_drawdown_halt` → 每次到期立刻再触发 R8，每 7 天循环一次，路径永久停摆 | 任何在路径内触发 R8 的轮次，其后各折全部无交易、收益记 0，判定与试验登记全部失真 |
| D20 | CLOSED | 1 号第三部分第 5 条与 B 第 13 条（`code_hash` 不一致必须整轮重跑） | `pipeline.compute_hashes` 只哈希 `src/trade/research`、`src/trade/strategies` 与 `scripts/portfolio_backtest.py`，不含共享风控 / 仓位模块 `src/trade/common`；修 D19 后哈希不变，断点续跑会静默复用缺陷结果 | 修复后仍复用旧组结果，等于把修复作废；同口径风险在后续任何 `trade.common` 改动时都会重现 |

修复（`src/trade/common/risk_rules.py`、`src/trade/research/pipeline.py`）：
- D19：reset 模式到期恢复时 `state.peak_equity = equity`（按恢复时刻权益重设回撤基准），strict 模式仍用 `_NEVER_MS` 不再恢复。
- D20：`code_hash` 覆盖 `src/trade/common/**/*.py`；`docs/13` §4（reset 停机语义）与 §8（试验记录字段）同步。

复现测试（修复前失败、修复后通过）：
- `tests/common/test_risk_rules.py::test_reset模式停机到期后按恢复时权益继续`（修复前在到期时刻返回 `flatten`、`halted_until_ms` 再次被推后 7 天）；
- `tests/common/test_risk_rules.py::test_strict模式停机后不再恢复`；
- `tests/research/test_records.py::test_代码哈希覆盖共享风控与仓位模块`（修复前两个 `code_hash` 相同）。

质量命令：`ruff format --check .`（376 files）、`ruff check .`、`mypy --strict`（56 files）、`mypy dashboard`（8 files）通过；
`pytest -q` = `1 failed, 865 passed, 3 skipped`（唯一失败为本机无 CUDA 的既有测试）。未修改任何既有测试断言。

处理：R3 的第一次重跑结果与判定作废（试验次数照常计入），修复后重跑整轮（1 号第三部分第 8 条）；
R3 第一次重跑的原始报告保留为 `artifacts/reports/R3/grid_before_D19_fix.json`（服务器）。

对实盘引擎的影响：`src/trade/live/` 固定 `strict`（`halted_until_ms = _NEVER_MS`），不会进入 D19 修改的
“到期恢复”分支，行为不变；`engine.md` 的文件清单（`trade.live` / `trade.dashboard` / `deploy`）不包含
`trade.common.risk_rules`，无需更新。观察项：建议 3 号下次复核时把 `trade.common.risk_rules`、`trade.common.sizing`
纳入 engine.md 的 SHA256 清单（它们是实盘与影子盘共用的执行口径）。


## 2026-11-24 23:08 UTC 会话级一致性检查与执行 1 号前的前置复核（R1 运行中）

- 会话级总账一致性（0 号调度第五部分第 1 条）：`trials_used = 97`；Σ rounds[].trials = 32（R3 的两次重跑）+ Σ rounds[].void.trials = 65 + 冻结仓位选择的试验 0 = 97 **符合**。
  服务器 `artifacts/reports/EXPERIMENTS.log` 的 `"kind": "tuning"` 共 97 条（R1 12、R2 6、R3 40、R4 6、R5 4、R6 9、R7 6、R8 6、R9 4、R10 4；
  R3 的 40 = 作废首轮 8 + 第 1 次重跑 16 + D19 修复后重跑 16），另有 2 条 R3 `kind=exec` 与 5 条无 `round` / `kind` 的历史记录 **符合**。
- 复核对象与最新提交哈希：`src/trade/research/`（`64a0dde`）、`src/trade/strategies/`（`9c82edc`）、`scripts/portfolio_backtest.py`（`5381f16`）、
  `configs/research.yaml` 与 `configs/sizing_research.yaml`（`5381f16`）、`src/trade/common/risk_rules.py`（`64a0dde`）、`tests/research/`（`64a0dde`）、
  `docs/research/ledger.yaml`（`58898a9`）。逐项对照 1 号第五部分 B 第 1~14 条与第三部分底线：
  - B1 数据层：`trade.research.data` / `view` 读 `klines_1h`、`klines_1h_flow`、`premium_1h`、`mark_1h`、`funding`；资金费缺失按该币过去 7 天均值或
    U(R) 中位数估算并计数，完全没有结算记录的币不允许开仓（D5）**符合**。
  - B2 策略接口与 view 防未来函数：`tests/research` 的 view 系列测试通过 **符合**。B3 组合层：模式 A / B、β 中性、总名义 3 倍、净敞口 1.5 倍、
    保证金 0.95、单币成交额与最小下单额约束 **符合**。
  - B4 执行口径：决策在 t、成交在 `open_time = t` 的 K 线开盘、仓位权益截至 `t − 1h` 收盘（D3 修复）**符合**。
  - B5 止损：`mark_1h` 触发、成交价含半价差与平方根冲击、取价失败抛异常（D4 / D6 / D7 修复）**符合**；B6 下架强平 **符合**。
  - B7 风控复用 `trade.common.risk_rules`，reset 模式到期重设回撤峰值（D19 修复）**符合**；B8 七种情景 **符合**。
  - B9 指标含实现 β、alpha 夏普与 Deflated Sharpe（`read_trial_sharpes` 读全部 `kind=tuning`）**符合**。
  - B10 拼接曲线为连续路径（`Engine.run_path`）、折边界换参数、训练期风控不带入（D1）**符合**；B11 守卫 `stage.enforce_research` 只允许研究区间 **符合**。
  - B12 单元测试：`pytest tests/research tests/strategies -q` → 68 passed **符合**。
  - B13 逐组落盘与断点续跑：`ensure_groups` 在全部组的训练曲线与自身拼接曲线跑完后逐组写 `groups/<参数键哈希>.json` 并追加 `EXPERIMENTS.log`
    （因此运行中 `groups/` 目录尚不存在属正常），脚本不写 `ledger.yaml` **符合**。
  - B14 结果可信度测试 a~h（含 h5 / h6）：`tests/research/test_credibility.py` 全部存在并通过 **符合**。
- 判定实现与 1 号第七部分第 5 条：`pipeline._checks` 覆盖 a~h、j，`_executable_checks` 覆盖 i 款三项（丢弃比例 ≤ 20%、净收益 > 0、夏普 ≥ 70%）
  **符合**；发现 g 款的 R11 / R12 登记例外未实现，见下方 D21。
- 已完成轮次的数字核对：`artifacts/reports/R3/grid.json` 的 `selected_metrics` 与 `rounds/R3.md` 第 2 次重跑一节逐项一致
  （年化夏普 0.0702713、最大回撤 0.598931、交易 1511、成本 816.664、资金费 1484.003、多头毛 2736.925、空头毛 -2172.130、
  DSR 0.053547、最差月 -0.158515、亏损月 32、换手 161.723、bootstrap 下限 -133.386）；`exec_metrics` 与文档一致
  （夏普 0.0879345、净 -13.346%、交易 1414、应开仓 3298、因最小下单额丢弃 1506 = 45.7%）。
- 服务器代码：`git rev-parse HEAD` = `93d1b87`（R1 正在该版本运行）；本地 `develop` = `58898a9`，
  `git diff --stat 93d1b87..HEAD` 只有 `docs/research/` 三个文件（ledger / progress_research / review_log）→ 代码与运行版本一致 **符合**。
- R1 首轮（已作废）结果留档：服务器 `artifacts/reports/R1/grid.json` 与 `selected_daily_returns.csv` 复制为
  `grid_first_run_void.json`、`selected_daily_returns_first_run_void.csv`，避免重跑报告覆盖后作废判定的原始证据丢失（未删除任何文件）。

### 缺陷登记与修复

| 编号 | 状态 | 违反的规定 | 现状证据 | 影响 |
| :--- | :--- | :--- | :--- | :--- |
| D21 | CLOSED | 1 号第八部分 R11、R12 的登记口径“delay1 年化夏普 ≤ base + 0.10”（对这两轮替代 g 款的“低于 base”） | `pipeline._checks` 的 `delay1_lt_base` 固定为 `delay1 < base`，网格与配置文件没有可登记该例外的字段 | R11 / R12 若按登记口径本应通过 g 款，会被误判为不达标；不影响 R1~R10（未登记例外，仍为严格口径） |

修复（`src/trade/research/pipeline.py`、`tests/research/test_metrics.py`、`docs/13` §7、§9）：
- 网格可选字段 `delay1_max_excess`（非负，默认 0）：0 时保持 g 款严格口径 `delay1 < base`；正数时 `delay1 ≤ base + delay1_max_excess`；
  非法值直接抛 `ValueError`（红线 12）；`grid.json` 记录该字段，便于复核判定依据。
- 复现（修复前失败、修复后通过）：在 `58898a9` 的临时 worktree 上运行新测试文件 → `ImportError: cannot import name '_delay1_max_excess'`
  （代码没有该口径）；修复后 `tests/research/test_metrics.py` 7 passed。
- 新增测试：`test_delay1条件在容忍度为0时要求严格低于base`、`test_delay1条件按网格容忍度判定`、`test_网格delay1容忍度必须是非负数`。
- 质量命令：`ruff format --check .`（376 files）、`ruff check .`、`mypy --strict src/trade/common src/trade/backtest src/trade/live`（56 files）、
  `mypy src/trade/dashboard`（8 files）通过；`pytest -q` = `1 failed, 868 passed, 3 skipped`（唯一失败为本机无 CUDA 的既有测试，未修改任何既有测试）。
- 与 R1 的关系：R1 在服务器 `93d1b87` 上运行，报告的 `checks` 由该版本计算；R1 未登记 delay1 例外，D21 不改变其判定口径。
  R11、R12 开跑前须在其网格写入 `delay1_max_excess: 0.10`（已记入 `progress_research.md` 的下一步）。

### 观察项

1. R1 于 2026-11-24 21:34 UTC 在服务器 tmux 会话 `r1` 启动（`sudo -n systemd-run --scope -p MemoryMax=2000M nice -n 10`），24 组 = 48 次全期运行；
   逐组落盘在全部运行结束后才写入，运行期间不要重复启动（重复启动会重复登记试验）。
2. R3 的两条 `kind=exec` 记录属同一轮第 1 次与第 2 次重跑；`equity_basis` 均为 500，不计入 Deflated Sharpe，符合 1 号第三部分第 5 条。

- 结论：**符合**（新增缺陷 D21 已修复并关闭；观察项 2 项）。


## 2026-11-25 00:10 UTC 会话级一致性检查与执行 1 号前的前置复核（R1 仍在运行）

- 会话前检查（0 号调度第二部分）：当前目录是 git 仓库（origin = `https://github.com/wumingze704-bit/bn-trade.git`），分支 `develop`，
  `git pull --rebase origin develop` → Already up to date（`cc3fd09`，与 `origin/develop` 同步）；`ssh tokyo` 可连通；服务器无 `trade-runner@*` 实例。
- 会话级总账一致性（第五部分第 1 条）：`trials_used = 97`；Σ rounds[].trials = 32（R3 修复后重跑）+ Σ rounds[].void.trials = 65 +
  冻结仓位选择的试验 0 = 97 **符合**；服务器 `artifacts/reports/EXPERIMENTS.log` 的 `"kind": "tuning"` 97 条 **符合**。
- 状态判断（第四部分）：`SETUP_DONE.md` 第一行“结论：DONE”；`progress_migration.md` 中 M1~M7 全部完成；`review_log.md` 无 OPEN 缺陷（D21 已 CLOSED）；
  `candidates` / `qualified_pool` 为空；三个窗口均 `unused`；`engine.md` 为 `ENGINE_READY` → 按第 8 条 a 款执行 1 号（R1 正在运行，R2、R4~R12 待跑）。
- 复核对象与最新提交哈希：`src/trade/research/`（`7a7de4f`）、`tests/research/`（`7a7de4f`）、`src/trade/strategies/`（`9c82edc`）、
  `scripts/portfolio_backtest.py`（`5381f16`）、`configs/research.yaml` 与 `configs/sizing_research.yaml`（`5381f16`）、
  `src/trade/common/risk_rules.py`（`64a0dde`）、`src/trade/common/sizing.py`（`5381f16`）、`docs/research/ledger.yaml`（`0d602df`）、
  `docs/research/rounds/R3.md`（`93d1b87`）。
  - 与 2026-11-24 23:08 的复核相比，只有 `src/trade/research/` 与 `tests/research/` 变化（`7a7de4f`，D21 的 `delay1_max_excess` 可选字段）。
    逐项复核该改动：默认 0 时仍要求 `delay1 < base`；正数时 `delay1 ≤ base + 容忍度`；负数 / 非数值直接抛 `ValueError`（红线 12）；
    `grid.json` 记录该字段；3 项新测试通过。`git diff 93d1b87..HEAD` 显示 R1 正在运行的 `93d1b87` 与当前代码的差异只有该字段（默认值不改变判定）
    与文档，故 B1~B14 与判定实现的结论沿用 23:08 的“符合”。
  - 其余对象自 23:08 复核后未变化，沿用 2026-11-24 23:08 的复核结论（B1~B14 符合；`trade.common` 已计入 `code_hash`）。
  - `rounds/R3.md` 与服务器 `artifacts/reports/R3/grid.json`（21:28 UTC 写入，此后无改动）在 23:08 已逐项核对一致。
- §8 质量命令（本次复跑，代码 `7a7de4f`）：`ruff format --check .`（376 files）、`ruff check .`、`mypy --strict src/trade/common src/trade/backtest src/trade/live`
  （56 files）、`mypy src/trade/dashboard`（8 files）通过；`pytest -q tests/research tests/strategies` → 71 passed；
  `pytest -q` → `1 failed, 868 passed, 3 skipped`（唯一失败为本机无 CUDA 的既有 `tests/models/test_dataset.py::test_pinned_cpu_placement`，
  未修改任何测试）。
- R1 运行状态：服务器 tmux 会话 `r1`（`systemd-run --scope` 下 PID 924634），2026-11-24 21:34 UTC 启动；23:31 UTC 已运行 1h57m、RSS 1.05 GB、
  CPU 99.7%、服务器可用内存 1.99 GB；`artifacts/reports/R1/groups/` 尚未生成（逐组落盘在全部组跑完后写入）；本次未重复启动。
- 结论：复核**全部符合**，未发现新缺陷。本次会话不推进 R1 判定（运行中），只完成 R11 / R12 的 500 USDT 可执行性预检（记录见 `decisions.md`）。

## 2026-11-25 10:47 UTC 会话级一致性检查与执行 1 号前的前置复核（R2 运行中）

- 会话前检查（0 号调度第二部分）：当前目录是 git 仓库（origin = `https://github.com/wumingze704-bit/bn-trade.git`），分支 `develop`，
  本地 HEAD `54ec510`；`git pull --rebase origin develop` 因 GitHub 连接被重置（`Recv failure: Connection was reset`）失败，
  本地无未推送的新内容丢失风险，按第五部分第 5 条 d 款记为“无法核实远端是否领先”，继续本地工作；
  `ssh tokyo` 可连通；服务器无 `trade-runner@*` 实例（只有 `trade-dashboard` 与 `trade-watchdog.timer`）。
- 会话级总账一致性（第五部分第 1 条）：`trials_used = 121` = Σ rounds[].trials 56（R1 24 + R3 32）+
  Σ rounds[].void.trials 65 + 冻结仓位选择的试验 0 = 121 **符合**；服务器 `artifacts/reports/EXPERIMENTS.log` 的
  `kind=tuning` 121 条（全文 129 行，另 3 条 `kind=exec` 与 5 条无 `kind` 的历史记录）**符合**。
- 复核对象与最新提交哈希：`src/trade/research/`（`7a7de4f`）、`src/trade/strategies/`（`9c82edc`）、
  `scripts/portfolio_backtest.py`（`5381f16`）、`configs/research.yaml` 与 `configs/sizing_research.yaml`（`5381f16`）、
  `src/trade/common/risk_rules.py`（`64a0dde`）、`src/trade/common/sizing.py`（`5381f16`）、`tests/research/`（`7a7de4f`）。
  以上哈希与 2026-11-25 10:30 UTC 复核完全相同 → 未变化，沿用 2026-11-25 10:30 UTC 的复核结论（B1~B14 与判定实现全部符合）。
- `docs/research/ledger.yaml`（`c037ee8`，R1 判定与 `trials_used 121`）已在 10:30 UTC 复核中逐项核对原始输出；
  R2 由该次会话启动，运行于服务器 `c037ee8`（本地此后只多出 `54ec510` 一个 `docs/research/` 提交，无代码差异）。
- 运行状态：服务器 `~/trade` HEAD `c037ee8`；R2 于 2026-11-25 10:28 UTC 启动（tmux `r2`，`systemd-run --scope`，MemoryMax 2000M），
  本次检查时仍在运行（`ps` 有 3 个匹配进程），未重复启动。
- 结论：复核**全部符合**，无新缺陷；本次会话等待 R2 完成后写判定并启动下一轮。


- 会话前检查（0 号调度第二部分）：当前目录是 git 仓库（origin = `https://github.com/wumingze704-bit/bn-trade.git`），分支 `develop`，
  `git pull --rebase origin develop` → Already up to date（起点 `2fd2186`）；`ssh tokyo` 可连通；服务器无 `trade-runner@*` 实例（`candidates` 为空）。
- 会话级总账一致性（第五部分第 1 条）：`trials_used = 121` = Σ rounds[].trials 56（R1 24 + R3 32）+
  Σ rounds[].void.trials 65 + 冻结仓位选择的试验 0 **符合**；服务器 `artifacts/reports/EXPERIMENTS.log` 的 `"kind": "tuning"` 121 条 **符合**
  （R1 36 = 作废首轮 12 + 重跑 24；R3 40 = 作废首轮 8 + 第 1 次重跑 16 + 修复后重跑 16；其余轮次首轮合计 45）。
- 状态判断（第四部分）：`SETUP_DONE.md` 第一行“结论：DONE”；`progress_migration.md` 中 M1~M7 全部完成；`review_log.md` 无 OPEN 缺陷；
  `candidates` / `qualified_pool` 为空；三个窗口均 `unused`；`engine.md` 为 `ENGINE_READY` → 按第 8 条 a 款执行 1 号。
- 复核对象与最新提交哈希：`src/trade/research/`（`7a7de4f`）、`tests/research/`（`7a7de4f`）、`src/trade/strategies/`（`9c82edc`）、
  `scripts/portfolio_backtest.py`（`5381f16`）、`configs/research.yaml` 与 `configs/sizing_research.yaml`（`5381f16`）、
  `src/trade/common/risk_rules.py`（`64a0dde`）、`src/trade/common/sizing.py`（`5381f16`）、`docs/research/rounds/R1.md`（`c037ee8`）。
  - 代码对象（前六项）的最新提交与 2026-11-25 00:10 复核相同：未变化，沿用该次复核的 B1~B14“符合”结论。
  - `docs/research/rounds/R1.md` 为本会话新写内容，逐项对照服务器原始输出：

    `artifacts/reports/R1/grid.json`（`generated_at` 2026-11-25T04:21:30Z，`hashes.code_hash 9d4479fb…`、`config_hash 1d63621f…`、
    `data_hash bcb2dca3…`，`equity_basis {signal: 10000, exec: 500}`，`params` 24 组）**符合**：
    - `selected_metrics` 逐项一致：年化夏普 −0.530427、日频 −0.027764、净收益 −4159.476、最大回撤 0.529341、
      成本合计 1866.351、成本 / 毛 0.8065、资金费 −20.961、多头净 −6202.548、空头净 +2043.072、实现 β −0.047972、
      alpha 夏普 −0.474024、DSR 0.003344、bootstrap [−49.213, +19.030]、交易 4079、换手 373.270、亏损月 33、最差月 −0.103155、
      风险事件 11、强制平仓 3、资金费估算 6 / 缺失 0、标记价格回退 731、丢弃 351 / 应开仓 4100。
    - `fold_stats` 与文档分折表一致（训练夏普 0.4595 / −0.1528 / −0.1324 / −0.3122 / −0.2695，折内净收益
      −0.15671 / −0.00473 / −0.14355 / −0.31972 / +0.20360，多头毛 − 空头毛 5 折仅第 3 折为正）。
    - `scenarios` 七项与文档情景表一致；`exec_metrics` 一致（应开仓 4269、丢弃 605、因最小下单额 258、净 −0.44640、夏普 −0.602611）。
    - `checks` 14 项与文档“未达标项 / 达标项”逐条对应（`shuffle_le_03`、`delay1_lt_base`、`beta_abs_le_030`、`exec_drop_ratio_le_020` 为 True，其余 False）。
- §8 质量命令（本次复跑，代码 `7a7de4f`、文档 `c037ee8`）：`ruff format --check .`（376 files）、`ruff check .` 通过；
  `pytest -q tests/research tests/strategies` → 71 passed。`mypy --strict src/trade/common src/trade/backtest src/trade/live`
  与 `mypy src/trade/dashboard` 的代码对象与 00:10 复核相同，该次已通过，本次未重复运行。
- 运行环境：R2 启动时服务器 `~/trade` HEAD `c037ee8b5829369bcbefcf8d6700df948c162c29` 与本地一致（`git rev-parse HEAD` 核对）。
  启动方式上的一个操作记录：`systemd-run --scope` 会把工作目录重置为用户家目录（首次启动因此找不到相对路径脚本），
  已改为显式 `--working-directory=/home/ubuntu/trade` 后正常启动；不影响任何计算结果。
- 结论：复核**全部符合**，未发现新缺陷；R1 判定按原始输出写为 FAILED，R2 已启动。


## 2026-11-25 23:20 UTC R4 重跑结果的核对与观察项

- R4（12 组）2026-11-25 14:09 UTC 启动、16:47:59 UTC 完成（`grid.json` 的 `generated_at`），运行时长约 2 小时 38 分；
  服务器 HEAD `dffecab7`。在服务器上用同一 `compute_hashes` 文件清单复算得 `code_hash 66cdbd12…`、`config_hash 32372077…`，
  与 `grid.json` 完全一致；`EXPERIMENTS.log` 的 `kind=tuning` 由 133 增至 145（+12），另新增 1 条 `kind=exec`。
- `rounds/R4.md` 的“重跑（迁移后）”逐项与原始输出一致：拼接年化 −0.5193249、日频 −0.0271827、净 −3321.885、
  最大回撤 0.476977、交易 6307、换手 547.729、成本 2738.644、成本占毛收益 4.8985、资金费 +24.167、
  多头净 −4702.932、空头净 +1381.047、实现 β 0.017043、alpha −0.546984、DSR 0.003749、
  bootstrap [−30.529, +12.532]、风险事件 8、强平 2、资金费估算 33 / 缺失 0、标记价格回退 432、丢弃 778 / 应开仓 6341；
  分折选中参数、训练夏普与折内净收益、七项情景、12 组自身拼接夏普均与 `grid.json` 对应字段一致。
- 观察项（不登记为缺陷）：`pipeline._executable_checks` 的 `exec_sharpe_ge_70pct` 实现为
  `exec_sharpe >= 0.7 × signal_sharpe`；信号夏普为负时该不等式恒松（R4：−0.308 ≥ −0.363 → True）。
  实现与 i 款“年化夏普 ≥ 信号口径的 70%”的字面表述一致，本轮 i 款仍因净收益 −23.70% 不达标，判定不受影响；
  在报告中按字面含义解释该检查项，不自行改动口径（要改成“只对信号夏普为正时比较”属使用者决定）。
- 结论：核对全部一致，R4 判定 FAILED。


## 2026-11-25 23:40 UTC 缺陷 D22（R5 无法运行）登记与修复

复核对象：`src/trade/research/pipeline.py`（`2efa95b` 之后未改动的版本）、`src/trade/strategies/ensemble.py`（`9c82edc`）。

发现方式：按 M7 顺序启动 R5（`configs/strategies/round_R5.yaml`，8 组）后进程立即退出，`~/trade/artifacts/reports/R5.log`：

```text
File "src/trade/research/pipeline.py", line 557, in ensure_groups -> _run_tasks -> run_param
File "src/trade/strategies/registry.py", line 60, in build_strategy
File "src/trade/strategies/ensemble.py", line 99, in build
ValueError: R5 的成分参数必须逐折给出（1 号第八部分 R5）
```

| 编号 | 状态 | 违反的规定 | 现状证据 | 影响 |
| :--- | :--- | :--- | :--- | :--- |
| D22 | CLOSED | 1 号第八部分 R5（第 k 折的训练与验证都用该折的成分参数）与第五部分 B 第 10 条 a、c 款（训练曲线与自身拼接曲线都必须能跑） | `ensure_groups` 的两类任务（全期训练曲线、自身拼接曲线）都不传 `components`，`Ensemble.build` 因此必然抛 `ValueError`；`_worker_task` 与串行分支也不传成分参数，R5 的任何网格都无法运行 | 组合方向 R5 无法运行，重跑顺序在 R5 处中断；R6~R10 依赖 R5 之后继续 |

修复（`src/trade/research/pipeline.py`、`tests/research/test_ensemble_fold_components.py`、`docs/13` §6）：
- `ensure_groups` 新增 `components_by_fold`：给出时每组参数改为“每折一条训练曲线（该折之前的数据 + 该折成分参数）”
  加“一条按折切换成分参数的自身拼接曲线”；`GroupResult` 新增 `train_by_fold` / `train_trades_by_fold` 并写入逐组缓存；
  未给出时（R1~R4、R6~R12）保持原有两个任务的结构不变。
- 新增 `run_path_param`（一组参数按折切换成分参数的连续路径）、`select_choices`（组合方向按折训练曲线选参）；
  `_execute_task` 统一串行与多进程两种执行方式；`evaluate_grid` 先算成分参数再跑组合的逐组结果，避免重复计算。
- `docs/13` §6 补两条规格：组合方向训练曲线按折运行、自身拼接曲线在折边界切换成分参数。

复现测试（修复前失败、修复后通过）：`tests/research/test_ensemble_fold_components.py` 4 项
（`test_ensure_groups为组合方向按折传成分参数`、`test_select_choices按折成分参数选参`、
`test_run_path_param拒绝折数不一致`、`test_按折训练曲线可落盘复用`）。在 `2efa95b` 的临时 worktree 上运行该文件
→ `ImportError: cannot import name 'run_path_param'`（旧代码没有逐折成分参数能力）；修复后 `4 passed`。

质量命令：`ruff format --check .`（378 files）、`ruff check .`、`mypy --strict`（56 files）、`mypy dashboard`（8 files）通过；
`pytest -q tests/research tests/strategies` → 75 passed；`pytest -q` → `1 failed, 872 passed, 3 skipped`
（唯一失败为本机无 CUDA 的既有测试，未修改任何既有测试断言）。

影响范围：R1~R4 的判定基于旧的 `ensure_groups` 路径（未传 `components_by_fold`，行为与修复后完全一致，
不涉及任何成分参数），其结果与报告不受影响；R5 的第一次启动未产生 `kind=tuning` 记录（崩溃在写入之前），
`trials_used` 仍为 145。修复后重新启动 R5。


## 2026-11-27 UTC 会话级一致性检查与 M2/M4/M5 补做

- 状态判断（第四部分）：`RESET_DONE.md` 第一行“结论：DONE”；ledger 有 `void_history`（153 条）且 `trials_used: 0`、
  全部轮次 pending、`candidates` 与 `qualified_pool` 为空；服务器无 `trade-runner*` 单元、看板 active、看门狗 inactive；
  服务器 `~/trade` HEAD 与本地 `db893cb` 一致。
- 复核发现：`progress_migration.md` 把 M2/M4/M5 标为完成，但第三批决定（0 号调度第六部分）对应的子项在代码中缺失：
  `bootstrap` 无 `block_days`、无 `shuffle` 节、风险档位只有三档且数值与 `docs/00` §2 不同；`data_hash` 只含 `manifest.json`；
  研究框架仍用 `trade.backtest.sanity.deflated_sharpe`、逐日 bootstrap、单种子 shuffle、旧达标阈值；
  引擎没有逐仓强平、反向目标不反手、中性策略一侧为空时单边建仓、`max_positions` 先排多头再截断、
  `View.listing_age_days` 用加载窗口第一根；R1 未执行打分正负过滤、R3 叠加 1/波动权重、半价差无 tick 下限、
  168h 调仓落在周四。按第六部分把这些步骤改回“进行中”，先补做子项。
- 本轮已修复并加测试（缺陷编号沿用 0 号调度第六部分：D14~D17、D20~D22）：逐仓强平、反向反手、中性约束
  （一侧为空不建仓 / 交替截断 / 上限后重检最小下单额 / 每日 β 检查 / 一侧清空即平另一侧 / 上市天数取快照）、
  R1 打分符号过滤、R3 权重为 1、半价差 tick 下限、周一锚定、代码闭包与完整数据哈希、DSR 基准均值不为负、
  7 天移动块 bootstrap、四档可执行性与 g/i/l 款。复现测试：`tests/research/test_metrics.py`（13 项）、
  `tests/research/test_engine.py::test_止损触发按止损价加滑点成交并进入冷却`、
  `tests/research/test_credibility.py::test_h6_中性策略的β调整在引擎中生效`、
  `tests/research/test_records.py::test_代码哈希覆盖共享风控与仓位模块` 等。
- 因使用者第三批决定改变了规格而同步修改的既有测试（红线 11 的授权范围）：`test_config.py` 的四档数值与
  `target_vol`；`test_metrics.py` 的达标项名称与阈值；`test_credibility.py::test_d`（中性策略被过滤成单边后按
  docs/13 §3 第 4 条保持空仓）；`test_engine.py` 的止损用例把跌幅从 20% 改为 10%（20% 已越过 5x 逐仓强平价，
  按 D22 应先强平）。未删除测试、未放宽其他断言。
- 仍未完成（记为 M4/M5 的未完成部分）：D19（R5 成分按 R5 组自身的仓位模式选择）、X0~X4 与 R11、R12 的策略
  与网格、`View` 的溢价指数与主动买入访问器、冻结时的四档选档、服务器最小规模运行与 `engine.md` 复核。
- 质量命令：`ruff format --check .`、`ruff check .`、`mypy --strict src/trade/common src/trade/backtest src/trade/live`、
  `mypy src/trade/dashboard` 通过；`pytest -q` = `1 failed, 883 passed, 3 skipped`，唯一失败为本机无 CUDA 的既有测试。

## 2026-11-27 13:37 UTC M4/M5 未完成子项（D19、新方向、View 访问器、截断）复核与修复

复核对象：`src/trade/research/`（`d891327`）、`src/trade/strategies/`（`d891327`）、
`configs/strategies/`（`d891327`）、`tests/research/`（`d891327`）、`docs/13-研究框架.md`。
逐项对照 1 号第五部分 B 第 1~15 条、第八部分 R11/R12 与 X0~X4、0 号调度第六部分 M4/M5：

- B1 数据层与 `View` 访问器 **符合（补做后）**：新增 `premium_mean`、`taker_buy_ratio`
  （窗口内 `klines_1h_flow` 与 `klines_1h` 时间轴不一致即抛错）、`daily_closes`、
  `daily_close_below_ma`；全部只用已收盘数据，缺数据返回 `None` 而不是 0。
- B2/B3/B4/B5/B6/B7 **符合**（D1~D7、D14~D17 修复保持不变；本轮未改动执行口径）。
- B15 k 款（D19）**不符合 → 已修复**：`_component_param_sets` 原先去掉 `sizing_mode` 并去重，
  模式 A 与模式 B 的 R5 组共用同一批成分参数。
- 第八部分 R11、R12、X0~X4 **不符合（缺失）→ 已补齐**：新增 7 个策略模块与 7 个网格文件，
  注册表追加条目（既有家族名与构造函数未改动）。
- 第八部分 R12 与 §3 第 6 条 **不符合（冲突）→ 已修复**（D23）。
- §3 第 2 条模式 B **不符合 → 已修复**（D24）：`_vol_target_positions` 忽略 `target.weight`，
  R8 的波动择时权重与 R12 的 BTC 对冲腿都失效。

| 编号 | 状态 | 违反的规定 | 现状证据 | 影响 |
| :--- | :--- | :--- | :--- | :--- |
| D19 | CLOSED | 1 号第五部分 B 第 15 条 k 款（R5 成分取与 R5 本组同模式的组） | `_component_param_sets` 删掉 `sizing_mode` 后去重，两种模式共用成分参数 | R5 的 A/B 两组会用同一批成分参数选参，与 k 款不一致 |
| D23 | CLOSED | 1 号第八部分 R12（N + 1 ≤ max_positions）与第五部分 B 第 15 条 d 款（不得先排满多头再截断空头） | `_truncate_alternating` 对每侧设 ⌊max_positions ÷ 2⌋ 上限，1 个 BTC + 9 个山寨被截成 1 + 5 | R12 的 N = 9 网格实际只持 5 个空头腿，网格与规格不符 |
| D24 | CLOSED | docs/13 §3 第 2 条与 §5（R8 权重、R12 BTC 腿）与 1 号第五部分 B 第 15 条 j 款 | `_vol_target_positions` 用 `1 ÷ σ`，完全不读 `Target.weight` | R8 的波动择时权重、R12 的 β 中性初始名义都不生效；R12 的 BTC 腿与山寨腿等权，β 中性只能靠截断 |

修复（提交见本次推送）：

- D19：`_component_param_sets(..., sizing_mode=...)` 按模式过滤；`component_params_by_fold` 增加
  `sizing_mode`；`ensure_groups` / `build_segments` / `select_choices` / `run_path_param`
  新增 `components_by_mode`，按各组/各折自身的 `sizing_mode` 取成分参数；`evaluate_grid`
  为 R5 网格出现的每个模式各算一套逐折成分参数。复现测试：
  `tests/research/test_component_mode.py::test_成分参数按仓位模式过滤`、
  `::test_缺少该模式的成分参数时抛出异常`、`tests/research/test_truncation_and_segments.py::test_分段按选中参数的仓位模式取成分`。
- D23：`_truncate_alternating` 改为按多空交替顺序取到 `max_positions` 个，不设每侧固定上限。
  复现测试：`tests/research/test_truncation_and_segments.py::test_一个多头腿加N个空头腿不会被截断成一侧`、
  `::test_截断按多空交替顺序而不先排满多头`。
- D24：模式 B 的相对权重改为 `max(0, weight) ÷ σ`，权重 ≤ 0 的目标丢弃并计数；
  R12 的 BTC 腿权重按 `σ_btc × Σ(β_i ÷ σ_i)` 计算（`docs/13` §5 已写公式），数据不足直接抛错。
  复现测试：`tests/research/test_vol_target_weight.py::test_模式B的名义与策略权重成正比`、
  `::test_权重为零的目标被丢弃并计数`、
  `tests/research/test_short_strategies.py::test_R12的BTC腿权重使事前β为0`。
- 新方向（X0~X4、R11、R12）：`configs/strategies/round_X0~X4.yaml`、`round_R11.yaml`、
  `round_R12.yaml`（组数 2 / 6 / 4 / 4 / 4 / 8 / 8，全部只用模式 B）；`trade.research.pipeline`
  按方向自动加载 `premium_1h`（X3）与 `klines_1h_flow`（X4），工作进程同样加载（原先只有主进程生效）。
  测试：`tests/research/test_short_strategies.py`（12 项）、`tests/research/test_view_accessors.py`（5 项）。

质量命令（本次）：`ruff format --check .`（382 files）、`ruff check .`、`mypy --strict src/trade/common
src/trade/backtest src/trade/live`（56 files）、`mypy src/trade/dashboard`（8 files）通过；
`pytest -q tests/research tests/strategies` → 110 passed。

结论：D19、D23、D24 已 CLOSED；新方向与访问器补齐后 M4/M5 的代码子项全部符合，
剩余“服务器最小规模运行”与 `engine.md` 复核在本次会话继续执行。

## 2026-11-27 15:30 UTC 会话级一致性检查与执行 1 号前的前置复核（X0 运行中）

- 会话前检查（0 号调度第二部分）：当前目录是 git 仓库（origin = `https://github.com/wumingze704-bit/bn-trade.git`），
  分支 `develop`，工作区干净，本地 HEAD `a0c536c`；`git pull --rebase origin develop` 因 GitHub 连接被重置
  （`Recv failure: Connection was reset`）失败，按第五部分第 5 条 d 款记“无法核实远端是否领先”，继续本地工作；
  `ssh tokyo` 可连通；服务器无 `trade-runner@*` 实例，只有 `portfolio_backtest.py --grid configs/strategies/round_X0.yaml`
  在运行（tmux `X0`，2026-11-27 13:52 UTC 启动，单进程 CPU 99%）。
- 会话级总账一致性（第五部分第 1 条）：`ledger.trials_used = 0` = Σ rounds[].trials 0 + 冻结仓位选择的试验 0
  **符合**；服务器 `artifacts/reports/EXPERIMENTS.log` 现有 2 条 `kind=tuning`（X0 的 2 组，`ts` 均为
  2026-11-27T14:27:10Z）与 0 条 `kind=exec`。这 2 条属于仍在运行的 X0（每完成一组即登记），按 1 号第三部分第 5 条
  ledger 由本地在轮次结束后按日志更新，因此记为“X0 结束后更新为 2”，不属于不一致。
- 复核对象与最新提交哈希（`git log -1 --format=%h -- <路径>`）：`src/trade/research/`（`64dc8f7`）、
  `src/trade/strategies/`（`64dc8f7`）、`tests/research/`（`64dc8f7`）、`scripts/portfolio_backtest.py`（`d5ed53e`）、
  `configs/research.yaml` 与 `configs/sizing_research.yaml`（`d891327`）、`src/trade/common/risk_rules.py`（`64a0dde`）、
  `src/trade/common/sizing.py`（`5381f16`）、`src/trade/live/`（`d891327`）。
- 逐项结论：
  - `SETUP_DONE.md` 与 `RESET_DONE.md` 第一行为“结论：DONE”；AGENTS.md §1.1 已是“服务器 `~/trade` 是 git 副本、
    只通过 bundle 同步、禁止 `git clean`”的规则 → **符合**。
  - 1 号第五部分 B 第 1~15 条：上述代码对象的最新提交与 2026-11-27 13:37 UTC 复核相同
    （`git diff 64dc8f7..HEAD -- src` 只有本轮已复核的 `portfolio_backtest.py`，见下一条）→ 未变化，
    沿用 13:37 UTC 的“B1~B15（含 a~n 款）符合”结论。
  - `scripts/portfolio_backtest.py` 的唯一变化（`d5ed53e`）：最小规模运行（`--smoke-months`）按方向加载
    `klines_1h_flow` / `premium_1h`；网格评估路径不受影响 → **符合**。
  - 判定实现逐条对照 1 号第七部分第 5 条（`src/trade/research/pipeline.py`）：`_MIN_ANNUALIZED_SHARPE = 0.8`、
    `_MIN_POSITIVE_FOLDS = 3`、bootstrap `lower_90 > 0`、`_MIN_DSR = 0.50`、cost2x 净收益 > 0、
    shuffle 全部种子 `< base`（不适用的方向视为通过）与 `delay1 ≤ base + 0.30`（`_MAX_DELAY1_EXCESS`）、
    中性 h 款用“多空价差毛收益”（`long_gross + short_gross`）逐折 >= 3 折、方向性 h 款看 long_only / short_only、
    i 款 `_EXEC_DROP_RATIO_MAX = 0.25` / 净收益 > 0 / `_EXEC_SHARPE_RATIO_MIN = 0.60`、j 款 `_MAX_BETA_ABS = 0.30`
    且 `_MIN_ALPHA_SHARPE = 0.6`、l 款 `_MIN_SHORT_EXCESS_SHARPE = 0.6` → **符合**。
  - B 第 14 条结果可信度测试：`python -m pytest -q tests/research tests/strategies` → **110 passed** → **符合**。
  - 服务器代码与本地一致：服务器 `git rev-parse HEAD` = `d5ed53e`；
    `git diff --name-only d5ed53e..HEAD -- src scripts configs tests deploy` 输出为空（本地此后只有 `.gitignore` 与
    `docs/research/` 的提交）→ 代码树一致 **符合**。
  - 已完成轮次数字核对：研究重置后尚无已判定轮次（X0 运行中，X0 尚无 `grid.json`；R 轮全部 pending），
    本轮无可核对项。
  - X0 网格与预登记一致：`configs/strategies/round_X0.yaml` 为 `basket_n ∈ {10, 20}`、`sizing_mode: vol_target`，
    与 `rounds/X0.md` 的假设与网格一节逐项相同 → **符合**。
- §8 质量命令（本次运行，代码 `64dc8f7`/`d5ed53e`）：`ruff format --check .` = 384 files already formatted；
  `ruff check .` = All checks passed；`mypy --strict src/trade/common src/trade/backtest src/trade/live` = 56 files 通过；
  `mypy src/trade/dashboard` = 8 files 通过；`pytest -q` = `1 failed, 907 passed, 3 skipped in 188.55s`
  （唯一失败为本机无 CUDA 的既有 `tests/models/test_dataset.py::test_pinned_cpu_placement`，未修改任何测试）。
- 未发现新缺陷；`review_log.md` 无 OPEN 项。结论：**前置复核全部符合**，按第四部分第 8 条 a 款执行 1 号
  （当前轮次 X0 运行中，等其结束再写判定）。

## 2026-11-27 16:45 UTC 缺陷 D25（X1 / R11 / R12 无法运行：预热段日线不足直接抛错）

发现方式：X0 判定后按顺序启动 X1（服务器 `HEAD = cccce68`），进程 12 秒内退出，
`artifacts/reports/X1.log`：

```text
File "src/trade/strategies/short_basket_btc_regime.py", line 46, in bearish
ValueError: 1612137600000 BTCUSDT 日线不足 50 根，无法判断 X1 的市场状态（docs/13 §10，红线 12）
```

| 编号 | 状态 | 违反的规定 | 现状证据 | 影响 |
| :-- | :-- | :-- | :-- | :-- |
| D25 | CLOSED | 1 号第五部分 B 第 10 条 a 款（选参用的训练曲线必须能从 `research_start` 起跑）与第八部分 X1、R11、R12 的市场状态过滤 | X1 的 `bearish`、R11 的 `bull_market`、R12 的 `alt_season` / `btc_hedge_weight` 在日线根数不足时直接抛 `ValueError`；训练曲线从 `research_start`（2021-02-01）起跑，那时 BTC 日线只有 1 根，X1 需要 50 根、R11 需要 200 根、R12 需要 120 根，因此三者在第一个决策点就退出（X1 实测见上） | X1~X4 与 R11、R12 六轮全部无法运行；X0 不使用日线，未受影响 |

修复：
- `View.daily_warmup(symbol, count)`：已收盘根数不足 **且** 最早一根日线晚于 `now − count` 天时视为预热段
  （数据尚未存在；不能用内存行数判断，加载时整段窗口一次性装入）；该币没有日线数据、或日线起始时间
  足够早但已收盘根数仍不足时返回 False（交给调用方按缺数据报错）。
- `short_basket_btc_regime.bearish`、`short_seasoned_listing.bull_market`、`alt_short_btc_long.alt_season`
  在预热段返回 None，`decide` 据此返回空目标（空仓）；窗口存在缺口或完全没有日线时仍抛带币种与时间的
  异常（红线 12 不变，`test_X1没有BTC日线时仍报错` 覆盖）。`btc_hedge_weight` 同理返回 None。
- `docs/13-研究框架.md` §5 增加“预热不足”规格一条（只写规格）。
- 复现测试（修复前失败、修复后通过）：`tests/research/test_short_strategies.py` 的
  `test_X1预热段日线不足时空仓`、`test_R11预热段日线不足时空仓`、`test_R12预热段日线不足时空仓`、
  `test_X1日线从决策时刻才开始时按预热处理`（最后一条对应服务器上的真实情形：日线整段窗口一次性装入、
  研究期第一根不早于决策时刻）；在 `cccce68` 的临时 worktree 上运行 → `3 failed, 1 passed`
  （失败均为 `ValueError: ... 日线不足 ...`）；修复后该文件 `16 passed`、`test_view.py` 通过。
- 测试改动说明（红线 11 授权范围）：`test_X1日线不足时抛出异常而不是当作牛市` 的断言把“预热段抛错”
  固定成规格，而该行为使 X1 无法运行；按新规格改名为 `test_X1预热段日线不足时空仓`，并新增
  `test_X1没有BTC日线时仍报错` 继续覆盖红线 12。未删除其他断言、未放宽容差。
- 影响范围：X0 的 `grid.json` 与判定不涉及日线窗口，不受影响；R1~R10 的策略在数据不足时本就跳过
  该币（`log_return` / `atr_daily` 返回 None），行为未变。
- 质量命令（修复后）：`ruff format --check .` = 385 files、`ruff check .` 通过、
  `mypy --strict`（56 files）、`mypy src/trade/dashboard`（8 files）通过；
  `pytest -q` = `1 failed, 910 passed, 3 skipped`（唯一失败为本机无 CUDA 的既有测试）。

## 2026-11-27 16:40 UTC 前置复核（执行 1 号之前，对象为 D25 修复与 X0 判定）

复核对象与最新提交（`git log -1 --format=%h -- <路径>`）：`src/trade/research`（`c62626e`）、
`src/trade/strategies`（`edcaafd`）、`scripts/portfolio_backtest.py`（`d5ed53e`）、
`configs/research.yaml`（`d891327`）、`configs/strategies`（`64dc8f7`）、`tests/research`（`c62626e`）、
`docs/13-研究框架.md`（`edcaafd`）。

方法：读 D25 修复代码（`View.daily_warmup` 与 X1 / R11 / R12 的调用点）、读 `docs/13` §5 的预热规格、
读服务器原始输出（`artifacts/reports/X0/grid.json`、`artifacts/reports/EXPERIMENTS.log`）；本地运行 §8 质量命令与
`tests/research tests/strategies`。未读取任何最终检验窗口数据，未读取密钥。

逐项结论：

- B 第 14 条结果可信度测试（含 h 款复现测试）：`python -m pytest -q tests/research tests/strategies` → **114 passed** → **符合**。
- D25 修复：`View.daily_warmup(symbol, count)` 用“已收盘根数不足 **且** 最早日线 open_time 晚于
  `now − count` 天”判定预热段；`short_basket_btc_regime`（X1）、`short_seasoned_listing`（R11）、
  `alt_short_btc_long`（R12 的山寨指数与对冲腿）在预热段返回空目标，缺数据时仍抛带币种与时间的异常
  （红线 12）；`docs/13` §5 有对应规格一条 → **符合** 1 号第五部分 B 第 10 条 a 款与红线 12。
- 1 号第五部分 B 第 15 条 a~n 款：`src/trade/research` 与 `src/trade/strategies` 自 13:37 UTC 复核
  （`64dc8f7`/`d5ed53e`）以来只有 `edcaafd`、`c62626e` 两个提交，内容仅为预热段判定与相应测试/文档 →
  沿用 13:37 UTC 的“符合”结论。
- 服务器代码与本地一致：`git diff --name-only c62626e..HEAD -- src scripts configs tests deploy` 输出为空
  （本地此后 3 个提交只改 `docs/research/`）；服务器 `git rev-parse HEAD` = `c62626e` → **符合**。
- 已完成轮次数字核对（X0）：`rounds/X0.md` 的选中参数（5 折全部 `basket_n=20`）、分折净收益
  +24.83% / +4.88% / −24.23% / …、base 年化夏普 0.1243、净 −10.50%、cost2x −22.29%、四档 500 USDT
  夏普 0.1179 / −0.2681 / −0.4938 / −0.1501 与丢弃比例 20.2% / 54.6% / 78.2% / 77.7%、`checks` 各项
  与 `qualified_exec_tiers = []` 均与 `artifacts/reports/X0/grid.json` 逐值一致 → **符合**。
- 试验登记一致性（会话开始的整体检查）：`ledger.trials_used = 2` = `Σ rounds[].trials`（X0 的 2 组）+ 冻结仓位
  选择试验 0；服务器 `artifacts/reports/EXPERIMENTS.log` 共 6 行，其中 `kind=tuning` 2 条（X0 的 `basket_n`
  10 / 20）、`kind=exec` 4 条（四档）→ **一致**。
- 1 号第七部分第 5 条判定实现：`pipeline.py` 的 a~l 各款阈值与 16:10 UTC 复核（`d5ed53e`）相同，
  之后无改动 → **符合**。

处理方式：未发现新缺陷，`review_log.md` 无新增 OPEN 项。结论：**前置复核全部符合**，
按 0 号调度第四部分第 8 条 a 款执行 1 号（当前 X1 在服务器运行中，`HEAD = c62626e`）。


## 2026-11-28 09:52 UTC 前置复核（执行 1 号之前，对象为 R3 判定与 X1~X4 结果）

复核对象与最新提交（`git log -1 --format=%h -- <路径>`）：`src/trade/research`（`c62626e`）、
`src/trade/strategies`（`edcaafd`）、`scripts/portfolio_backtest.py`（`d5ed53e`）、
`configs/research.yaml`（`d891327`）、`configs/strategies`（`64dc8f7`）、`tests/research`（`c62626e`）、
`docs/13-研究框架.md`（`edcaafd`）。

方法：读 `docs/research/ledger.yaml`、`progress_research.md`、`rounds/X0.md`~`X4.md`、`R3.md`；
读研究框架代码（`engine.py` 的净敞口与记录路径、`pipeline.py` 的 a~l 款判定与 i 款实现、
`portfolio.py` 的丢弃计数）；拉取服务器原始输出 `artifacts/reports/{X1,X2,X3,X4,R3}/grid.json`
与 `EXPERIMENTS.log` 逐值比对；本地运行 `pytest -q tests/research tests/strategies`。
未读取任何最终检验窗口数据，未读取或输出密钥。

逐项结论：

- 1 号第五部分 B 第 14 条结果可信度测试（含 h 款口径回归与第 15 条 a~n 款复现测试）：
  `pytest -q tests/research tests/strategies` → **114 passed** → **符合**。
- 第五部分 B 第 1~15 条代码实现：`src/trade/research`、`src/trade/strategies`、`scripts/portfolio_backtest.py`、
  `configs/research.yaml`、`tests/research` 自 2026-11-27 16:40 UTC 复核（`c62626e`/`edcaafd`/`d5ed53e`/
  `d891327`）以来没有代码改动（本地其后的提交只改 `docs/research/`）→ 沿用该次“符合”结论；
  本次另按第 9 条逐项核对指标清单，发现缺项 D26（见下表）。
- 服务器代码与本地一致：`git diff --name-only c62626e..HEAD -- src scripts configs tests deploy` 为空
  （`c62626e..HEAD` 只有 `docs/research/` 的 9 个文件）；服务器 `git rev-parse HEAD` = `c62626e` → **符合**。
- 已完成轮次数字核对（X1~X4，逐值对照 `grid.json`）：
  - X1：夏普 −0.1244、净 −38.62%、复合月化 −0.901%、最大回撤 59.29%、最长水下 1,506 天、
    最差月 −27.88%、最差单周 −15.83%、交易 1,078、换手 117.3、成本 586.61（占毛收益 0.178）、
    资金费 +6.11、空头毛 −3,291.89、β −0.3878、alpha 0.1588、DSR 0.00324、
    bootstrap [−0.000819, +0.000563]、分折 +3.23/−9.57/+3.78/−39.19/+4.19% → 与 `rounds/X1.md` 一致。
  - X2：夏普 +0.1522、净 +4.31%、回撤 37.60%、DSR 0.01345、成本 2,050.13（1.476）、资金费 −1,010.55、
    空头毛 +1,388.85、delay1 0.3292 / +23.84%、cost2x −12.80%、`exec_tiers = ['standard','progressive']`
    → 与 `rounds/X2.md` 一致。
  - X3：夏普 −0.0525、净 −13.23%、资金费 −1,080.67、shuffle 最高 +0.3186 > base、四档净收益均负 → 一致。
  - X4：夏普 +0.0325、净 −9.78%、成本 3,084.43（1.867）、资金费 −423.00、delay1 −0.7768 / −63.10%、
    shuffle 20 个种子最高 −0.2273 → 一致。
  - 一处标注不精确（不是数字错误）：`rounds/X1.md` 第 137、151、169 行与 `progress_research.md` 的 X1 段
    把网格里的 `dropped`（含缺资金费、缺价格、单边为空等全部丢弃原因）当作 i 款的“丢弃比例”；
    i 款代码（`pipeline._tier_passes`）用的是 `dropped_min_notional`（最小下单额与取整）。X1 标准档
    两个值分别为 1,100/1,836 = 59.9% 与 873/1,836 = 47.5%，都 > 25%，X1 的 i 款结论不变；
    X2 的 `dropped_min_notional` 为 0，也仍满足 ≤ 25%。已在 `rounds/X1.md` 与 R3 报告中同时列出两个数。
  - `progress_research.md` 的 X1 行把 delay1 写成“+3.87%”，原始输出是 delay1 年化夏普 0.0387、
    净 −21.27%；`rounds/X1.md` 第 123 行本身正确 → 已修正进度文件。
- 试验登记一致性（会话开始的整体检查）：服务器 `EXPERIMENTS.log` 60 行 = 36 条 `kind=tuning` +
  24 条 `kind=exec`；其中 R3 的 16 条 tuning 与 4 条 exec 已由 `portfolio_backtest.py` 登记，
  但 ledger 仍为 `trials_used: 20`（`progress_research.md` 已声明“结果未写、判定未做、trials_used 未加”）。
  本次补上 R3 判定后：20 + 16 = 36 = 服务器 tuning 条数，`Σ rounds[].trials` = 36、冻结选档试验 0 → **一致**。
- 1 号第七部分第 5 条判定实现：`pipeline._checks` 的 a~l 各款阈值（0.8 / 3 折 / DSR 0.50 / delay1 +0.30 /
  β 0.30 / alpha 0.6 / X0 超额 0.6）与 `docs/13` §7 第 1~11 条一致，h 款中性用 `spread_gross`（1 号 B 第 15 条 a 款）
  → **符合**。
- 新缺陷（本次登记并修复）：

| 编号 | 状态 | 违反的规定 | 现状证据 | 影响 |
| :-- | :-- | :-- | :-- | :-- |
| D26 | CLOSED | 1 号第五部分 B 第 9 条（指标须含净敞口分布） | `engine.py` 的 `self.net_exposure` 只在 `_reset_state` 初始化为空列表，`run_path` 每根 K 线只记录权益、从未 append，`RunResult.net_exposure` 恒为空 → `metrics.py` 的 `net_exposure_mean` / `net_exposure_abs_p95` 恒为 0（R3、X0~X4 的 `grid.json` 均为 0） | 报告缺“净敞口分布”，净敞口超限也无法从事后指标发现；不影响任何达标判定（判定不读这两个字段） |

处理方式：按 0 号调度第五部分第 5 条 b 款修复 D26 ——
`engine.py` 新增 `_net_exposure_at(ts, equity)`，每根 K 线收盘记录 `Σ 带方向名义 ÷ 权益`，
路径末尾全部平仓后最后一根记 0；`docs/13` §7 增加“净敞口分布”规格一条；
复现测试 `tests/research/test_engine.py::test_净敞口分布按每根K线收盘记录`
（在 `8eabd13` 的 `engine.py` 上运行 → 1 failed：`net_exposure` 长度与权益不等；修复后 5 passed）。
其余无新增缺陷。结论：**前置复核通过（D26 已修复）**，按 0 号调度第四部分第 8 条 a 款执行 1 号，
写 R3 判定后继续 R1。



## 2026-11-28 10:55 UTC 缺陷登记与修复：D27（R1 运行崩溃）

发现方式：R1 于 2026-11-28 08:59 UTC 在服务器启动，10:53 UTC 进程退出，
`artifacts/reports/R1.log`：

```text
File "/home/ubuntu/trade/src/trade/research/engine.py", line 647, in _check_stops
    self._close(position, ts, "stop", explicit_price=fill)
File "/home/ubuntu/trade/src/trade/research/engine.py", line 525, in _close
    del self.positions[position.symbol]
KeyError: 'YFIIUSDT'
```

| 编号 | 状态 | 违反的规定 | 现状证据 | 影响 |
| :-- | :-- | :-- | :-- | :-- |
| D27 | CLOSED | 1 号第五部分 B 第 15 条 d 款（一侧被止损清空时同一时刻平掉另一侧）与红线 12（不得以崩溃代替正确平仓） | `_check_stops` 遍历 `list(self.positions.values())` 的快照：第一笔止损触发 `_close` 后调用 `_flatten_neutral_other_side` 把另一侧平掉，循环继续到快照里的旧对象；若旧对象的止损同样在本根触发（`_close` 前没有“已平仓”判断），就会再平一次 → `del self.positions[symbol]` 抛 `KeyError` | 中性策略（R1、R2、R4、R5、R6、R7、R9、R12）在“两侧同一根 K 线都触发止损”时整轮崩溃。R1 因此中断，崩溃前 `ensure_groups` 未完成、`EXPERIMENTS.log` 未新增记录（仍 36 条 `kind=tuning`、60 行），试验次数不计；已完成的 X0~X4 与 R3 没有触发该情形（进程正常结束），数字不受影响 |

修复：`_check_stops` 的循环开头增加“该币不在 `self.positions` 时跳过”的判断（同一根 K 线已按中性规则平掉，
快照里的旧对象不再处理）。复现测试
`tests/research/test_engine.py::test_中性策略一止損另一侧被平掉时同一根K线不重复平仓`
（两侧漂移 −3%/h 与 +3%/h、止损 3%，两侧同一根 K 线都触发止损；在 `e29fd20` 的 `engine.py` 上运行
→ `1 failed`：`KeyError: 'BBBUSDT'`；修复后 `tests/research/test_engine.py` 6 passed）。
1 号第五部分 B 第 15 条 d 款的规格未变，`docs/13` 无需改动。
处理方式：按 0 号调度第五部分第 5 条 b 款修复；R1 在服务器以新提交重新启动（旧运行未产生任何结果）。


## 2026-11-28 14:50 UTC 前置复核（执行 1 号，R1 崩溃后）与 D28 修复

复核对象与最新提交：`src/trade/research/engine.py` `09a3747`、`src/trade/research/pipeline.py` `09a3747`、
`src/trade/research/metrics.py` `09a3747`、`src/trade/research/portfolio.py` `64dc8f7`、
`scripts/portfolio_backtest.py` `09a3747`、`configs/research.yaml` `d891327`、
`configs/sizing_research.yaml` `d891327`、`tests/research/test_credibility.py` `d891327`、
`src/trade/strategies/` `edcaafd`、`docs/13-研究框架.md` `09a3747`。

逐项结论：

- 1 号第五部分 B 第 1~15 条：未变化的文件沿用 2026-11-28 09:52 UTC 的“符合”结论；本次变化的
  `engine.py` / `pipeline.py` / `metrics.py` / `portfolio_backtest.py` 逐条复核（数据层、执行口径、
  止损与强平、中性调整、指标与试验登记、两种权益口径）→ **符合**（新增的跳过逻辑只作用于每日 β 调整中
  该时刻没有 K 线的仓位，不改变其它任何计算与既有判定）。
- 第五部分 B 第 14 条结果可信度测试：`pytest -q tests/research tests/strategies` = **117 passed** → 符合。
- 服务器 HEAD = `e90711e`；`git diff --name-only e90711e..09a3747 -- src scripts configs tests deploy`
  只有 D28 的 5 个代码 / 测试文件（`engine.py`、`metrics.py`、`pipeline.py`、
  `scripts/portfolio_backtest.py`、`tests/research/test_engine.py`）与 `docs/13`；代码同步到 `09a3747` 后一致。
- 已完成轮次数字核对：X1~X4 沿用 09:52 UTC 的逐值核对（与服务器 `grid.json` 一致）；本次另核对 R3：
  `artifacts/reports/R3/grid.json` 的 `checks` 为 `sharpe_ge_080 false`、`folds_positive_ge_3 false`、
  `bootstrap_lower_gt_0 false`、`dsr_ge_050 false`、`cost2x_positive false`、`shuffle_all_below_base true`、
  `delay1_le_base_plus_030 true`、`side_condition false`、`exec_tier_ok false`，第 1 折净收益 −52.52%，
  与 `rounds/R3.md` 和 ledger 的判定一致 → 符合。
- 试验一致性：服务器 `EXPERIMENTS.log` 36 条 `kind=tuning` + 24 条 `kind=exec`；`Σ rounds[].trials` = 36
  = `trials_used` = 36 → 一致。

新缺陷（本次登记并修复）：

| 编号 | 状态 | 违反的规定 | 现状证据 | 影响 |
| :-- | :-- | :-- | :-- | :-- |
| D28 | CLOSED | 1 号第五部分 B 第 6 条（持仓币断档强制平仓）与红线 12（不得以崩溃代替正确处理） | `engine.py` 的 `_adjust_neutral_positions` 每天 UTC 00:00 调用 `_shrink_side` → `_reduce`；`_reduce` 在 `bars.bar_index(ts)` 为 None 时抛 `ValueError`。服务器 R1 第二次运行 14:16 UTC 崩溃：`ValueError: 1645920000000 调整 ONEUSDT 仓位缺少该 K 线（红线 12）`；ONEUSDT 的 1h 数据止于 2022-02-25 23:00（合约下架），2022-02-27 00:00 断档 25 小时，本应由 `_handle_gaps`（同一根 K 线的第 7 步）强制平仓，但第 5 步的每日调整先执行并抛错 | R1 整轮中断；崩溃前 `ensure_groups` 未完成、`EXPERIMENTS.log` 未新增记录（仍 36 条 `kind=tuning`、24 条 `exec`），试验次数不计。X0~X4 与 R3 已正常结束（未触发该情形），判定与数字不受影响 |

处理方式：按 0 号调度第五部分第 5 条 b 款修复 D28 —— `_shrink_side` 对该时刻没有 K 线的仓位跳过并计数
`neutral_skipped`（写入 `RunResult`、指标汇总、试验元数据与回测脚本输出），断档 > 24 小时仍由
`_handle_gaps` 按 `docs/13` §4 用最后可用收盘价加强制平仓惩罚处理；`docs/13` §3 第 4 条与 §7 增加规格
（跳过原因与计数）。复现测试
`tests/research/test_engine.py::test_中性调整遇到无K线仓位时跳过并按断档强平`
（在 `e90711e` 的 `engine.py` 上运行 → `1 failed`：`ValueError: ... 调整 BBBUSDT 仓位缺少该 K 线`；
修复后通过）。提交 `09a3747`。修复的服务器验证：R1 全部 24 组 × 2021-02-01 ~ 2022-03-01（含 ONEUSDT
停牌断档）全部正常结束，无异常；第 20、22 组实际触发 `neutral_skipped`（2 / 1 次），ONEUSDT 等停牌币
由断档规则强制平仓（结果文件 `artifacts/reports/smoke/r1_gap_check_20261128*.json`，不写 `EXPERIMENTS.log`）。
其余对象未发现新缺陷，结论：**前置复核通过（D28 已修复）**，
按第四部分第 8 条 a 款执行 1 号，继续 R1。

## 2026-11-29 00:32 UTC 前置复核（执行 1 号之前，对象为 R1 结果与研究框架）

- 会话级一致性（第五部分第 1 条）：`ledger.trials_used = 36` = Σ rounds[].trials（X0 2 + X1 6 + X2 4 + X3 4 +
  X4 4 + R3 16）+ 冻结仓位选择的试验 0 = 36；服务器 `artifacts/reports/EXPERIMENTS.log` 现有 60 条 `kind=tuning`
  + 28 条 `kind=exec`。差额 24 条 `kind=tuning` 是 R1 在上一会话结束后才跑完并登记的（上一会话结束时 R1 仍在运行、
  `progress_research.md` 已写明“等进程结束再写判定”），不是总账错误；本次先按原始输出补写 R1 判定并把
  `trials_used` 改为 60（36 + 24），之后两者一致。
- 复核对象与最新提交哈希（`git log -1 --format=%h -- <路径>`）：`src/trade/research/` `09a3747`、
  `src/trade/strategies/` `edcaafd`、`scripts/portfolio_backtest.py` `09a3747`、`configs/research.yaml` `d891327`、
  `configs/sizing_research.yaml` `d891327`、`configs/strategies/` `64dc8f7`、`tests/research/` `09a3747`、
  `docs/13-研究框架.md` `09a3747`。
- 逐项结论：
  - 1 号第五部分 B 第 1~15 条（含 a~n 款）：上述对象的最新提交与 2026-11-28 14:50 UTC 复核相同
    （`git diff --name-only c62626e..HEAD -- src scripts configs tests deploy` 只有 D26/D27/D28 涉及的
    `engine.py`、`metrics.py`、`pipeline.py`、`portfolio_backtest.py`、`tests/research/test_engine.py`，
    均已在 10:55 与 14:50 UTC 两节逐条复核）→ **符合**，沿用该次结论。
  - 第五部分 B 第 14 条结果可信度测试（含 h 款口径回归与第 15 条 a~n 款复现测试）：
    `python -m pytest -q tests/research tests/strategies` = **117 passed** → **符合**。
  - 服务器代码与本地一致：服务器 `git rev-parse HEAD` = `d1404f5`；本地 `git diff --name-only d1404f5..HEAD`
    只有 `docs/research/progress_research.md`（R1 启动记录）→ 代码树一致 **符合**。R1 在服务器
    `HEAD = d1404f5` 上运行（2026-11-28 15:19 UTC 启动、22:02 UTC 结束）。
  - R1 数字与原始输出逐值核对（`artifacts/reports/R1/grid.json`、`EXPERIMENTS.log`）：选中参数 5 折为
    L7/K3/8h/B、L7/K3/8h/B、L7/K3/8h/B、L7/K3/24h/B、L14/K3/8h/B；拼接曲线年化夏普 −1.0573、净 −47.45%、
    复合月化 −1.186%、最大回撤 55.07%、最长水下 1,609 天、最差月 −7.47%、最差单周 −4.01%；交易 7,407、
    换手 389.7、成本 1,948.74（占毛收益 0.691）、资金费 +10.87、多头毛 −3,085.43、空头毛 +264.93、
    多空价差毛收益 −2,820.50、实现 β 0.0157、alpha 夏普 −1.0888、DSR 5.72e-06（含旧记录敏感性 9.37e-07）、
    bootstrap 90% [−0.000619, −0.000109]、分折净收益 −19.76% / −2.32% / −22.72% / −20.36% / +8.94%、
    cost2x −62.01%、delay1 夏普 −0.6783、shuffle 20 个种子 −4.6033 ~ −6.2456、四档 500 USDT 夏普
    −0.898 / −1.044 / −1.004 / −1.656 与 `dropped_min_notional` 1,310/9,521、1,005/9,257、1,250/9,461、
    3,501/11,365 → 与 `rounds/R1.md` 一致。
  - 1 号第七部分第 5 条判定实现：`grid.json` 的 `checks` 逐项与 `pipeline._checks` 的阈值
    （0.8 / 3 折 / bootstrap 下限 / DSR 0.50 / cost2x / delay1 +0.30 / i 款 25% 与 60% / j 款 β 0.30 与
    alpha 0.6）一致；`qualified_exec_tiers = []`、`shuffle_all_below_base = true`、
    `beta_abs_le_030 = true`，其余 9 项为 false → **符合**，判定 `failed`。
  - §8 质量命令（本次运行）：`ruff format --check .` = 394 files already formatted；`ruff check .` =
    All checks passed；`mypy --strict src/trade/common src/trade/backtest src/trade/live` = 56 files 通过；
    `mypy src/trade/dashboard` = 8 files 通过；`pytest -q` = `1 failed, 914 passed, 3 skipped`（唯一失败为
    本机无 CUDA 的既有 `tests/models/test_dataset.py::test_pinned_cpu_placement`，未修改任何测试）。
- 未发现新缺陷，`review_log.md` 无 OPEN 项。结论：**前置复核全部符合**，按第四部分第 8 条 a 款执行 1 号
  （先写 R1 判定，再按第八部分顺序启动 R2）。


## 2026-11-29 06:05 UTC 前置复核（执行 1 号之前，对象为 R2 结果）

- 复核对象与最新提交哈希：`src/trade/research/` `09a3747`、`src/trade/strategies/` `edcaafd`、
  `scripts/portfolio_backtest.py` `09a3747`、`configs/research.yaml` 与 `configs/sizing_research.yaml` `d891327`、
  `tests/research/` `09a3747` —— 与 2026-11-29 00:32 UTC 复核相同，期间无代码改动
  （`git diff --name-only 4ac8cd0..HEAD -- src scripts configs tests deploy` 为空）→ **未变化，沿用 00:32 UTC
  的复核结论**（1 号第五部分 B 第 1~15 条符合、判定实现符合）。
- 第五部分 B 第 14 条结果可信度测试：`python -m pytest -q tests/research tests/strategies` = **117 passed** → **符合**。
- 服务器代码：`HEAD = 4ac8cd0`，与本地代码树一致（本地此后只有文档提交 `0b0c185`、`721af01`）→ **符合**。
  R2 在 `HEAD = 4ac8cd0` 上运行（2026-11-29 00:33 UTC 启动，`grid.json` 生成于 05:25 UTC，文件写入 05:49 UTC）。
- R2 数字与 `artifacts/reports/R2/grid.json` 逐值核对：选中参数 5 折为 D3/K5/A、D1/K5/A、D1/K5/A、D3/K5/B、
  D3/K5/B；拼接曲线年化夏普 −0.7306、净 −40.10%、复合月化 −0.937%、最大回撤 42.92%、最长水下 1,140 天、
  最差月 −10.31%、最差周 −5.49%；交易 9,528、换手 473.8、成本 2,369.24（占毛收益 0.464）、资金费
  **−3,397.62**、多头毛 −5,641.35、空头毛 +540.14、多空价差毛收益 −5,101.22、实现 β 0.0207、alpha 夏普
  −0.7674、DSR 4.30e-05（含旧记录敏感性 1.82e-05）、bootstrap 90% [−0.000572, +0.0000127]、分折净收益
  −17.18% / +2.88% / −23.68% / +13.71% / −19.01%、cost2x −56.70%、delay1 夏普 −1.4245、shuffle 20 个种子
  −7.0602 ~ −5.7339、四档 500 USDT 夏普 −0.7625 / −1.0689 / −1.1617 / −0.9528 与 `dropped_min_notional`
  3,148/13,293、4,104/14,107、6,982/16,845、4,899/14,653 → 与 `rounds/R2.md` 一致。
- 试验登记一致性：服务器 `EXPERIMENTS.log` 72 条 `kind=tuning` + 32 条 `kind=exec`；ledger 的 60 是 R2 登记前
  的值，R2 的 12 条属新登记，本次补写判定后 72 = 72 → **一致**。
- 未发现新缺陷，`review_log.md` 无 OPEN 项。结论：**前置复核通过**，按第四部分第 8 条 a 款执行 1 号
  （写 R2 判定后启动 R4）。


## 2026-11-29 06:48 UTC 评审缺陷登记与修复：D29~D36（研究框架口径）

- 触发：使用者要求按评审结论修改。范围限于研究框架与指标（`src/trade/research/`、`tests/research/`、`docs/13`）；
  当前 `candidates` 为空，没有冻结文件被改动；未修改任何既有测试的断言。
- 复核对象与最新提交哈希（修复前）：`src/trade/research/` `eb08136`、`tests/research/` `eb08136`、
  `configs/research.yaml` 与 `configs/sizing_research.yaml` `227221a`、`docs/13-研究框架.md` `eb08136`。
- 复核方法：读代码与 `docs/13` 规格逐条对照；`ruff format --check .`、`ruff check .`、两组 `mypy`、`pytest -q`；
  另用最小复现脚本核对组合层（`tests/research/helpers.py` 造 20 个币）。

| 编号 | 状态 | 违反的条款 | 现象 | 影响 |
| :--- | :--- | :--- | :--- | :--- |
| D29 | CLOSED | `docs/13` §3 第 3、5、6 条与 `docs/00` §2（总名义 3 倍、净敞口 1.5 倍、保证金 0.95、持仓数 10，红线 5） | `plan_positions` 的上限只对本次新建仓位计算：`_valid_candidates` 把已同向持仓的目标跳过，`_truncate_alternating` 只截新建，`_apply_caps` 只统计 `planned`；引擎再把新仓加在已持仓之上。最小复现：已持仓 10 个（1.5 倍权益）+ 10 个新目标 → 20 个持仓、总名义 4.50 倍权益 | 所有轮次的组合可能越过使用者设定的风险包络；缓冲区的方向（R1/R4/R6~R10，`buffer_k = 2K`）最容易触发 |
| D30 | CLOSED | `docs/13` §3 第 2 条（整体缩放使事前组合年化波动 = `target_vol`） | `_vol_target_positions` 只用新仓集合求缩放系数，已持仓不参与协方差 | 换进 1 个币时该币按“自己就是整个组合”定名义（示例 0.21 倍权益 vs 满仓组合 0.047 倍），实现波动远高于 `target_vol`；X0~X4、R11、R12 与 R1~R10 的 B 组全部受影响 |
| D31 | CLOSED | 红线 1（t 时刻只用已收盘数据）与 `docs/13` §4 | `_apply_funding` 在计算 t 时刻已知权益之前扣资金费，结算价取 `_price_at(symbol, ts)` = `open_time == ts` 那根的收盘价（= t+1h 才产生的价格） | 仓位规模与 R5~R8 判定用到 1 小时未来价格；与实盘按标记价格结算的口径也不一致 |
| D32 | CLOSED | `docs/13` §3 第 1 条（止损亏损率里的滑点按 §4 的平方根冲击） | `_fixed_risk_positions` 的止损亏损率固定用 `slip_min_bp`（1bp） | 成交额小的币仓位偏大，单笔风险超过 `risk_per_trade` 预算 |
| D33 | CLOSED | `docs/13` §3 第 4 条（任一侧没有可成交目标时把另一侧按目标为空平掉） | 只有 `_apply_caps` 在新建仓位一侧为空时返回空列表，已持仓的同侧目标仍在 `keep` 里；策略目标只有一侧时也不触发 | 中性策略会留下单边敞口，直到次日 00:00 的 β 检查才纠正 |
| D34 | CLOSED | `docs/13` §7 选档条件 b、d 款 | `metrics.summarize` 与 `pipeline._block_metrics` 都没有实现年化波动与“1 年回撤 ≥ 80% 概率”字段 | 冻结时无法用运行输出评估选档条件，必须临时代码现算（无测试、无口径保证） |
| D35 | CLOSED | `docs/13` §7 第 11 条（同一口径比较） | `_x0_reference_daily` 直接 `json.loads` 组结果，不比对三个哈希（正常路径 `load_group` 会比对） | 代码或数据变化后 X1~X4、R11 会拿旧口径的 X0 曲线当基准，l 款失真 |
| D36 | CLOSED | 1 号第五部分 B 第 15 条 m 款（所有 bootstrap 都用 7 天移动块） | `metrics.bootstrap_trade_bp` 逐日独立重抽，不接收块长 | 单笔净期望的置信区间低估相关性（只影响诊断字段 `trade_bp`，不参与判定） |

处理方式（每个缺陷先写复现测试，修复前失败、修复后通过；新增 `tests/research/test_held_caps.py`）：

- D29：`plan_positions` 增加 `held_notional`（已持仓入场名义）；上限按“已持仓 + 新建”合计校验（净敞口、总名义、保证金），
  持仓数按 `max_positions − 已持仓数` 分配名额；已持仓自身越过上限时本次不开新仓（`held_at_cap` / `held_net_over_cap`）。
  另加 `RunResult.cap_breaches`：每小时按收盘盯市统计持仓数、总名义、保证金、净敞口的越界小时数并写入报告。
  复现测试：`test_已持仓占用最大持仓名额`、`test_总名义与保证金上限包含已持仓`、`test_已持仓已占满上限时不再开新仓`、
  `test_组合上限越界按小时计数`。
- D30：模式 B 的缩放系数改为按“已持仓（入场名义 ÷ 权益）+ 新建”的合计组合解一元二次方程取正根；
  已持仓单独达到 `target_vol` 时本次不开新仓（`held_exceeds_target`）；已持仓缺日线数据不计入并计 `held_vol_missing`。
  复现测试：`test_模式B的缩放系数包含已持仓`、`test_已持仓已超过目标波动时本次不开新仓`。
- D31：新增 `_price_known_at`，资金费结算价改取结算时刻已收盘的价格（`open_time < ts` 的最后一根，缺失时用已收盘标记价格）。
  复现测试：`test_资金费结算价不用决策时刻之后的价格`（第 8 根翻倍的 K 线上，资金费必须按第 7 根收盘价计）。
- D32：止损亏损率先用最小滑点估一次名义，再用该名义的平方根冲击重算亏损率。
  复现测试：`test_模式A止损亏损率用平方根冲击`。
- D33：`_apply_caps` 与 `_drop_unexecutable` 在“可成交目标只有一侧”时置 `neutral_one_side`；引擎在策略目标只有一侧时
  也置同一标志，并把现存仓位全部按目标为空平掉。复现测试：`test_中性策略一侧无可成交目标时平掉另一侧`。
- D34：`metrics.annualized_vol` 与 `metrics.drawdown_probability`（7 天移动块、`bootstrap` 的 iters/seed、365 天路径、阈值 80%）；
  `summarize` 与 `_block_metrics` 输出 `annualized_vol`、`drawdown_prob_80_1y`（可执行口径的四个档位各有一份）。
  复现测试：`test_选档指标含实现波动与一年回撤概率`、`test_指标块输出实现波动与一年回撤概率`。
- D35：`_x0_reference_daily` 改为 `compute_hashes` + `load_group`，哈希不一致时抛 `ValueError` 并要求重跑 X0。
  复现测试：`test_X0基准曲线哈希不一致时报错`。
- D36：`bootstrap_trade_bp` 增加 `block_days`，改为按日期排序的 7 天移动块；`summarize` 传入 `bootstrap.block_days`。
  复现测试：`test_单笔期望的bootstrap用7天移动块`（与手写同算法逐值一致）。
- 文档：`docs/13` §3（上限按已持仓 + 新建、模式 B 缩放含已持仓、模式 A 滑点取冲击估计、中性目标只有一侧时平掉另一侧）、
  §4（资金费结算价）、§7（实现年化波动、1 年回撤概率、`held_vol_missing`、`cap_breaches`、`trade_bp` 用同一块长、X0 哈希一致）。

质量命令（本地 Windows，Python 3.11.9）：
`ruff format --check .` = 395 files already formatted；`ruff check .` = All checks passed；
`mypy --strict src/trade/common src/trade/backtest src/trade/live` = 56 files 通过；
`mypy src/trade/dashboard` = 8 files 通过；
`pytest -q` = `1 failed, 927 passed, 3 skipped`（唯一失败为本机无 CUDA 的既有
`tests/models/test_dataset.py::test_pinned_cpu_placement`，未修改任何测试）；
`pytest -q tests/research tests/strategies` = 130 passed（含新增 13 项）。

后续影响（需要使用者决定，已记入 `decisions.md`）：`code_hash` 覆盖 `src/trade/research/**`，本次修改使
`artifacts/reports/*/groups/` 的缓存全部失效；按 0 号调度第五部分第 5 条 c 款，X0~X4、R3、R1、R2 的判定受影响，
重跑会把同一批网格再登记一次试验；R4 在服务器上以 `HEAD = 227221a`（旧代码）运行，其结果属旧口径。
- 修复提交：`da22f17`（研究框架代码、`tests/research/test_held_caps.py` 与 `docs/13` 的同一个提交）。


## 2026-11-29 07:13 UTC 追加缺陷 D37（已持仓名义改用盯市价）与修复前后对照

- 触发：D29~D36 修完后用同一场景做修复前后对照（16 个币、中性、24 小时调仓、20 天、最大持仓 10），
  发现修复后仍有 3.01 倍总名义（上限 3.0）。根因是已持仓名义按**入场名义**计入上限，
  两次调仓之间的盯市漂移不计入。
- 修复前（`eb08136`，用 `git worktree` 检出旧提交跑同一脚本）：实际最大持仓 **16**（上限 10）、
  最大总名义 **5.11 倍**权益（上限 3.0）、最大净敞口 1.50；`cap_breaches` 字段不存在。
- 修复后（`da22f17`）：实际最大持仓 **10**、最大总名义 **3.01 倍**、净敞口 1.50、
  `cap_breaches = {"total_notional": 456}`。

| 编号 | 状态 | 违反的条款 | 现象 | 影响 |
| :--- | :--- | :--- | :--- | :--- |
| D37 | CLOSED | `docs/13` §3 第 5、6 条（总名义 ≤ 权益 × 3、净敞口 ≤ 权益 × 1.5） | 已持仓按入场名义计入上限，价格变动后合计名义偏离盯市口径 | 修复后仍出现 3.01 倍的轻微超限；漂移幅度大时（例如持仓期间权益大幅下降）超限会更明显 |

处理方式：
- `engine._maybe_decide_and_execute` 改为按决策时刻已收盘的收盘价重估已持仓名义
  （`qty × open_time < ts` 的最后一根收盘价；取不到时退回该仓位入场名义并计入 `mark_fallback`）。
- `RunResult` 增加 `cap_peak`（同一批上限的“最大观测值 ÷ 上限”），`_block_metrics` 增加
  `cap_breach_max_ratio`；`metrics.summarize` 输出 `cap_peak`。`docs/13` §3、§7 同步。
- 复现测试：`test_已持仓按盯市名义计入上限`（AAAUSDT 翻倍后，第二次调仓的 `held_notional` 约为入场名义的 1.5 倍，
  入场名义口径会得到 1.0 倍）、`test_组合上限越界按小时计数`（新增 `cap_peak` 断言）。
- 质量命令（修复后重跑）：`ruff format --check .` = 395 files；`ruff check .` = All checks passed；
  两组 `mypy` 通过；`pytest -q` = `1 failed, 928 passed, 3 skipped`（唯一失败为既有
  `tests/models/test_dataset.py::test_pinned_cpu_placement`，本机无 CUDA）；`tests/research tests/strategies` = 131 passed。
- **残余（未改，需使用者决定）**：上限只在调仓时刻校验，两次调仓之间的盈亏漂移会让合计名义略高于上限
  （上例 3.01 倍、456 小时、超出 ≤ 0.5%），引擎不会因此自动减仓；是否增加“每个 UTC 日 00:00 按盯市比例
  强制减仓到上限以内”属于风控口径取舍，未由 Agent 自行决定。
- 修复提交：`f01114a`（研究框架代码、`tests/research/test_held_caps.py` 与 `docs/13` 的同一个提交）。


## 2026-11-29 07:57 UTC 执行层审计（D38~D43）与修复

- 触发：使用者要求对执行层做审计与实证测试。范围：研究侧 `src/trade/research/{engine,portfolio,metrics}.py`、`src/trade/common/{sizing,costs,risk_rules}.py`；实盘侧 `src/trade/live/{execution,orders,stops,engine,runner,reconcile,store}.py`；入口 `scripts/{portfolio_backtest,live_runner,kill_switch,live_watchdog}.py`。未修改风险包络数值，未读取任何未使用最终检验窗口的数据，未访问币安（本地无代理/隧道），未启动 shadow / paper / live。
- 复核对象（修复前）：`HEAD = 80a6ffe0cf492adb8d18cd2cea804dbf9f412dd0`；`src/trade/research/`、`src/trade/live/`、`scripts/`、`tests/research/`、`tests/live/`、`docs/07`、`docs/13` 均为 `80a6ffe`。
- 复核方法：逐文件读代码与 `docs/13` §3/§4/§7、`docs/07` 逐条对照；用 `tests/research/helpers.py` 的手工 fixture 复现；新增 3 个测试文件（研究 16 项、实盘执行 6 项、文档一致性 3 项）。修复前先运行，确认失败。

| 编号 | 状态 | 违反的条款 | 证据（修复前 file:line） | 影响 |
| :--- | :--- | :--- | :--- | :--- |
| D38 | CLOSED | `docs/07` §7（shadow 按 `docs/13` §4 成交与止损）、`docs/13` §4、红线 4 | `runner.py:1048` 把计划给出的**止损距离**（如 0.15）写入 `shadow_positions.sl`；`runner.py:1243` 把它当**止损价**与 low/high 比较（`runner.py:1274`） | 影子盘止损失效：价格 > 0.15 的币永不触发；价格 < 0.15 的币每小时都“止损”。影子盘收益与一致性数据不可用于上线评估 |
| D39 | CLOSED | 红线 7、`docs/07` §8（开仓成交后立即挂止损，无法确认则立即平仓） | `runner.py:805-816` 捕获 `ExecutionError` 后 `continue`，不查询实际持仓、不补挂止损（部分成交时已有仓位无止损）；`_wait` 抛出的 `ExchangeError` 不在捕获范围，会中断整轮 | 从成交到下一次巡检（最长 1 小时）存在“有仓位无止损”窗口；进程崩溃时该窗口持续到 systemd 重启 |
| D40 | CLOSED | `docs/13` §4、`docs/07` §7、红线 4 | 影子盘成交与止损另写了一份成本口径：半价差只用分层 bp、缺 `0.5 × tickSize ÷ 价格` 下限（`runner.py:967-971`、`1271-1275`）；成交滑点用 `View(open_time + 1h)`（含成交那根的收盘，`runner.py:954`）；止损滑点用 `View(hour_start)`（含触发根的收盘，`runner.py:1269`） | 与研究引擎的成交价、止损成交价系统性不一致（复现：同一止损 `94.94936` vs 研究 `94.93522`）；影子盘无法复核研究口径 |
| D41 | CLOSED | `docs/13` §4（逐仓保证金 = 入场名义 ÷ leverage） | `engine.py:852-853` 部分减仓后只缩小 `qty/notional`，`Position.margin`（`engine.py:735` 强平损失）仍按原始名义 | 中性策略每日 β/多空比调整减仓后，若之后被强平，损失按已释放的保证金计，权益被高估亏损 |
| D42 | CLOSED | `docs/13` §3 第 1 条（模式 A 权重固定为 1，不再叠加波动缩放） | `portfolio.py:407` `notional = result.notional × target.weight` | R8 的 `fixed_risk` 6 组被 `min(1, target_annual_vol/σ_hat)` 额外缩小，与预登记网格的“模式 A”定义不符；R1~R7/R9/R10 权重均为 1，不受影响；R8 尚未运行 |
| D43 | CLOSED | 红线 7、`docs/07` §8/§11/§12（文档与实现必须一致） | `docs/07:83` 写“触发价 = 持仓均价”而代码用决策时刻已收盘标记价格；`docs/07:122` 停机顺序把“撤全部条件单”写在“平仓”之前（照做会造成有仓位无止损）；`docs/07:130` 看门狗写“1 小时”而实现为 24 小时（`scripts/live_watchdog.py:29`） | 按文档操作会违反红线 7；看门狗冷却口径不一致 |
| D46 | CLOSED | `docs/13` §3 模式 B、红线 12 | `engine.py:930-940`（修复前）在“反向先平旧仓”之前计算 `held_book`：已平掉的币仍留在 `held_notional`，但 `held` 已无该币方向，`_solve_vol_scale` 抛 `ValueError: ... 已持仓 1000PEPEUSDT 缺少方向`（服务器 `--smoke-months 3 --smoke-sizing-mode vol_target` 实测） | 模式 B 在方向反转时整轮崩溃；`fixed_risk` 也会因 `held_notional` 多算已平仓币而过度缩小新建仓位（同一 3 个月 smoke：修复前 136/130 笔、修复后 152/139 笔）。已完成轮次都是旧代码产出，重跑会崩溃或得到不同数字 |


处理方式（每个缺陷先写复现测试，修复后通过）：

- D38：`_settle_shadow` 在成交时把止损距离换算成止损价（决策时刻已收盘标记价格 × (1 − side × sl)，缺标记价格退回上一根已收盘 K 线收盘价并计 `mark_fallback`），`_apply_shadow_fill` 保存止损价。复现测试：`test_影子盘把止损距离换算成止损价并触发`、`test_影子盘低价币不会把止损距离当价格误触发`。
- D39：`_execute_intents` 对单笔执行异常不再只 `continue`：开仓意图失败后调用 `_protect_after_failed_intent`，按实际持仓补挂止损；补挂失败立即市价平仓并告警；减仓意图保留原止损。复现测试：`test_开仓执行出错后立即补挂止损`（修复前 `_execute_intents` 不接受名义字典且不调用 `StopManager.ensure`）。
- D40：影子盘成交与止损改用与研究引擎同一函数：`half_spread_for`（含 tick 下限）、`View(open_time)` / `View(bar_ts)`、目标名义（`_pending_shadow` 增加名义字段，由组合层的 `planned.notional` 传入）。复现测试：`test_影子盘成交价与研究引擎逐值一致`、`test_影子盘止损成交价与研究引擎逐值一致`（修复前止损成交价 `94.94936` vs 研究 `94.93522`）。
- D41：`_reduce` 更新 `position.margin = position.notional ÷ leverage`。复现测试：`test_部分减仓后强平只损失剩余保证金`。
- D42：模式 A 不再乘 `target.weight`（仅保留“权重 ≤ 0 丢弃”）。复现测试：`test_模式A名义不乘策略权重`。
- D43：只改文档，使其描述当前真实行为且符合红线 7：`docs/07` §8 止损触发价改为“决策时刻已收盘的标记价格（缺标记价格退回持仓均价并告警）”；§11 停机顺序改为“写停机标志 → 停实例并确认 → 撤普通挂单 → 平仓到零 → 撤条件单 → 删心跳”；§12 冷却改为 24 小时。复现测试：`tests/live/test_docs_live_consistency.py`（3 项，修复前全部失败）。
- D46：`_maybe_decide_and_execute` 在“反向先平旧仓”之后重算 `held` 与 `held_book`（盯市名义），已平掉的币不再进入组合层；复现测试 `test_模式B方向反转时不因已平仓的旧持仓缺少方向而报错`（修复前同 `ValueError`，修复后 16 小时路径正常）。
- 测试文件改动说明（红线 11）：`tests/live/test_runner_alignment.py` 只把影子盘待成交元组从 3 项改为 4 项并补 `_mark_fallback=0` 初始化，断言未改；未删除、未跳过、未放宽任何测试。

质量命令（本地 Windows，Python 3.13）：

- `ruff format --check .` = `398 files already formatted`；`ruff check .` = `All checks passed!`
- `mypy --strict src/trade/common src/trade/backtest src/trade/live` = `Success: no issues found in 56 source files`；`mypy src/trade/dashboard` = `Success: no issues found in 8 source files`
- `pytest -q tests/research tests/strategies tests/live` = `344 passed, 2 skipped`
- `pytest -q` = `1 failed, 953 passed, 3 skipped`（唯一失败为本机无 CUDA 的既有 `tests/models/test_dataset.py::test_pinned_cpu_placement`，未修改任何测试）
- 服务器最小规模运行（东京临时 worktree `/tmp/audit_402797e`，HEAD `63c0947`，临时 ledger 2025-07-01~2026-07-31、`configs/strategies/round_R3.yaml`，3 个月）：`fixed_risk` 修复前 136/130 笔（信号/执行）、修复后 152/139 笔；`vol_target` 修复前因 D46 崩溃、修复后 148/124 笔。输出 `/tmp/audit_402797e/artifacts/reports/smoke/20261129T083334Z.json` 与 `20261129T083633Z.json`（服务器临时目录，未提交）。未访问币安、未改变服务器 `~/trade` 工作树与 R4 进程。

对既有结果的影响（需使用者决定）：

- `engine.py` 与 `portfolio.py` 在代码闭包内，`code_hash` 已变化：`artifacts/reports/*/groups/` 的断点缓存全部失效（`docs/13` §8）。已完成判定的 X0~X4、R3、R1、R2 与运行中的 R4 都是旧代码产出。
- D41（减仓后保证金）只在“每日中性调整减仓、之后又被强平”的路径上改变数字；D42（模式 A 权重）只影响 R8（尚未运行），对 X0~X4、R3、R1、R2 无影响。但按 0 号调度第五部分第 5 条 c 款，判定是否作废重跑由使用者决定；本次未重跑任何已判定轮次，也未读取任何未使用的最终检验窗口（红线 2）。
- D46 修复的是方向反转时 `held_book` 多算已平仓币（B 崩溃、A 仓位偏小）：已完成轮次（X0~X4、R3、R1、R2）都是旧代码产出；新代码重跑这些轮次会走修复后的分支，是否重跑仍由使用者决定。
- 服务器 R4 仍在旧 `code_hash` 上运行；同步新代码后其结果不能与新口径混用。

残余问题（未修复，登记为 OPEN，需使用者决定）：

- D44 OPEN：实盘/影子盘 `_rebalance` 调 `plan_positions` 时未传 `held` / `held_notional`（`runner.py:697-707`），把全部目标当新仓重新定名义；研究引擎保留已持仓入场名义、只对新建定名义（`docs/13` §3）。最终组合仍在上限内，但影子盘换手/成本与研究会系统性不同。修复有 A（实盘改为保留已持仓名义，需改实盘行为）与 B（研究改为每次重算名义并重跑受影响轮次）两种，属风控与结果口径取舍，未由 Agent 自行决定，也未留下失败用例。
- D45 OPEN：影子盘未计资金费、未模拟下架/断档 24 小时强平与 1% 惩罚、未模拟逐仓强平、未记录决策时刻盘口（`docs/07` §7、`docs/13` §4）；`shadow_positions` 无资金费结算标记，补做需要状态库字段与逐结算记账（`docs/07` §10、`docs/10` 查询）。在上线评估前是否作为前置条件由使用者决定。
- 遗留模块 `src/trade/live/orders.py` 的 `OrderManager`（SELL-only 止损、`CONTRACT_PRICE`、`newClientAlgoId`）与 `src/trade/live/engine.py` 的 `LiveEngine` 不在当前入口 `scripts/live_runner.py → trade.live.runner.Runner` 路径上（`decisions.md` 2026-11-24 已记录保留原因）；若将来复用需先按 `docs/07` §8 与 `docs/09` §3.2 修正。
- 实盘巡检 `_reconcile_stops`（`runner.py:566-588`）只检查该币是否存在条件单，未核对方向、数量与触发价；陈旧或反向的条件单会被当成“已有止损”。需要先确认币安 `openAlgoOrders` 返回字段后再加校验。


## 2026-11-29 10:05 UTC 执行层复核第二轮（D47~D53）与修复

- 触发：使用者要求对执行层做审计与实证测试。范围：研究侧 `src/trade/research/{engine,portfolio,metrics}.py`、`src/trade/common/{sizing,costs,risk_rules}.py`；实盘侧 `src/trade/live/{execution,orders,stops,engine,runner,reconcile,store}.py`、`scripts/{live_runner,kill_switch,live_watchdog,portfolio_backtest}.py`。未修改风险包络数值；未读取任何未使用最终检验窗口（`final_windows` 全部 `unused`）的数据；未访问币安（本地未实现代理 / 隧道）；未启动 shadow / paper / live。
- 复核对象：`HEAD = 9e2269a`（修复前）；`src/trade/research/`、`src/trade/live/`、`scripts/`、`tests/research/`、`tests/live/`、`docs/07`、`docs/13`。
- 方法：逐文件读代码与 `docs/13` §3/§4/§7、`docs/07` §6~§9 逐条对照；每个缺陷先写复现测试并确认修复前失败，再修复后通过（新增 `tests/live/test_execution_audit.py`，`tests/research/test_execution_layer.py` 追加 2 项）。

| 编号 | 状态 | 违反的条款 | 证据（修复前 file:line） | 影响 |
| :--- | :--- | :--- | :--- | :--- |
| D47 | CLOSED | 红线 7、`docs/07` §8 | `runner.py:964-979`（修复前）市价平仓后无条件 `self._stops.cancel_symbol(symbol)`，不查询持仓是否已清零 | 平仓单只部分成交或未生效时撤掉止损，形成“有仓位无止损”窗口 |
| D48 | CLOSED | `docs/07` §7、§9（状态库与日报的已实现盈亏）、红线 4 | `runner.py:888-890`（修复前）用下单方向乘价差：平多头是 SELL（方向 −1），入场 100、出场 110、2 个单位记为 −20 | paper / live 的 `fills.realized_pnl`、`risk_state.realized_pnl` 与日报的已实现盈亏正负颠倒；影子盘本身正确，两侧数字不可比 |
| D49 | CLOSED | 红线 7、`docs/07` §8 | `runner.py:960-962`（修复前）只捕获 `StopError`；`StopManager.ensure` 内 `place_algo_order` 抛 `ExchangeError`（超时 / 5xx）时异常冒到主循环，进程退出而仓位保留 | 止损挂不上的币要等 systemd 重启才处理，期间无止损 |
| D50 | CLOSED | `docs/07` §6、§9（R5~R8 保留） | `runner.py:1223-1278`（修复前）`_patrol` 只持久化风控状态，从不调用 `RiskGuard.on_equity`；`on_equity` 只在调仓整点调用（`runner.py:644`） | 24h 调仓的策略，R6 / R8 最迟一天后才发现；研究与影子盘都是按小时判定 |
| D52 | CLOSED | `docs/13` §4（下架 / 断档“单独统计次数与损失”） | `engine.py:880-892`（修复前）`_handle_gaps` 只 `self.forced += 1`，`RunResult` 没有损失字段 | 报告无法直接给出下架强平的损失，只能从 `trades` 手工过滤 |
| D53 | CLOSED | `docs/13` §3 第 4 条（超出范围时只调整现有仓位名义） | `engine.py:789-792`（修复前）缩放系数取 `beta_abs_max ÷ 净敞口`：多头 1.20 倍、空头 0.95 倍（权益 1000）时把多头缩到 0.40 倍，净敞口变成 **−0.47** | 每日 β 检查把轻微偏多头缩成明显偏空头，并多付一次减仓成本；R1、R2、R4~R8、R10、R12 与 X0~X4 的中性路径都受影响 |
| D51 | OPEN | `docs/07` §9（R7 连续止损暂停保留） | 只有影子盘调用 `record_exit`（`runner.py:1081`、`runner.py:1348`）；paper / live 的 `_persist_report` 不登记离场，也没有任何路径识别“止损已被触发” | paper / live 的 R7 连续止损暂停不会触发；补做需要保存每个持仓的 `clientAlgoId` 并在仓位消失时查询条件单状态，涉及状态库字段与 `docs/07` §10，是否在上线评估前补做由使用者决定 |

处理方式（每个缺陷先写复现测试，修复前失败、修复后通过）：

- D47：`_close_symbol` 下市价 `reduceOnly` 单后重新读取实际持仓，仍有持仓时保留条件单、写 error 事件并告警，只有确认清零才 `cancel_symbol`。复现测试：`test_平仓未确认清零前不撤止损`。
- D48：`_persist_report` 用 `position_side = −下单方向` 计算已实现盈亏（reduceOnly 单方向恒与持仓相反）。复现测试：`test_平掉多头后已实现盈亏为正`（修复前 recorded = −20，修复后 +20）。
- D49：`_sync_symbol_stop` 捕获 `Exception`（含 `ExchangeError` 与 `StopError`），告警后立即 `_close_symbol`。复现测试：`test_止损挂出抛交易所异常时立即平仓`（修复前异常冒到调用方、未平仓）。
- D50：新增 `_halt_and_flatten`（R6/R8 → 告警 → 平掉全部持仓 → 写停机标志），调仓整点与 `_patrol` 共用；`_patrol` 先算权益再调 `RiskGuard.on_equity`。复现测试：`test_巡检每小时推进风控并在回撤停机时全平`（修复前 `halt_flags` 无记录）。
- D52：`RunResult.forced_loss` 累加每笔 `delist` 交易的净盈亏，`metrics.summarize` 输出 `forced_loss`。复现测试：`test_下架强平同时统计次数与损失`（修复前 `AttributeError`）。
- D53：新增 `_shrink_beta`，按“另一侧 β 名义 + `beta_abs_max` × 权益”反解较重一侧的目标名义；名义比调整之后再按 β 复检一次。复现测试：`test_每日中性调整把β缩到上限内而不是翻转方向`（修复前净敞口 −0.47，修复后 0.10）。
- 文档：`docs/07` §6（巡检含推进 R5~R8）、§8（平仓确认清零后才撤止损；止损挂单异常即平仓）、§9（R5~R8 每个整点与调仓整点各判定一次）；`docs/13` §3 第 4 条（每日 β 缩小按目标名义反解、比率调整后复检）、§7（`forced_liquidations` / `forced_loss`）。
- 测试改动说明（红线 11）：未修改、未删除、未跳过任何既有断言；只在 `tests/research/test_execution_layer.py` 末尾追加 2 个用例并补一个导入（`EXPOSURE_NEUTRAL`），新增 `tests/live/test_execution_audit.py`。

质量命令（本地 Windows，Python 3.11.9）：

- `ruff format --check .` = `399 files already formatted`；`ruff check .` = `All checks passed!`
- `mypy --strict src/trade/common src/trade/backtest src/trade/live` = `Success: no issues found in 56 source files`；`mypy src/trade/dashboard` = `Success: no issues found in 8 source files`
- `python -m pytest -q tests/research tests/strategies tests/live` = `351 passed, 2 skipped`
- `python -m pytest -q` = `1 failed, 960 passed, 3 skipped`（唯一失败为本机无 CUDA 的既有 `tests/models/test_dataset.py::test_pinned_cpu_placement`，未修改任何测试）
- 服务器最小规模运行（东京服务器，只读使用 `~/trade/data` 与 `~/trade/artifacts/exchange_info` 的符号链接，未改动 `~/trade` 工作树与运行中的 R4 进程）：临时 worktree `/tmp/audit2`（`HEAD = 6a357ac`）+ 临时总账 `research_start = 2025-07-01`、窗口 2026-05-01 ~ 2026-07-31（3 个月）、`configs/strategies/round_R4.yaml`（`xs_reversal_ls`，中性，`lookback_days=1, top_k=3`）：
  - `--smoke-sizing-mode fixed_risk`：信号口径交易 525、应开仓 457、最小下单额丢弃 0、资金费估算 2 / 中位数 0、标记价退回 104、中性调整跳过 0、成本 193.48、资金费 −15.22、年化夏普 −2.797；执行口径交易 487、应开仓 462、丢弃 25、成本 9.36、年化夏普 −2.911。输出 `/tmp/audit2/artifacts/reports/smoke/20261129T100251Z.json`（服务器临时目录，未提交）。
  - `--smoke-sizing-mode vol_target`：信号口径交易 511、应开仓 456、丢弃 4、资金费估算 26 / 中位数 0、标记价退回 100、中性调整跳过 0、实现 β 0.022、alpha 夏普 −0.006；执行口径交易 369、应开仓 492、丢弃 155、成本 9.35、年化夏普 −2.516。输出 `/tmp/audit2/artifacts/reports/smoke/20261129T100603Z.json`。
  - 两个模式都正常跑完（D53 的每日 β 复检路径每次 UTC 日 00:00 执行，`neutral_skipped = 0` 表示窗口内没有停牌 / 断档仓位）；这些数字只验证“新代码能跑通且字段齐全”，不是轮次结论（未登记试验、未写 ledger）。
- 本地不得访问币安：本地 `data/klines_1h` 为空目录（0 个币），研究数据只在服务器上读取（红线 9）。

对既有结果的影响（需使用者决定）：

- `engine.py` 与 `runner.py` 都在 `code_hash` 闭包内，`artifacts/reports/*/groups/` 的断点缓存已失效（`docs/13` §8）。
- D53 只改变“持仓期间每日 00:00 的减仓路径”：不做每日调整的场景（空仓、单边、目标当日即平）不变；含中性持仓跨 UTC 日 00:00 的路径会得到不同仓位与成本。已完成判定的 X0~X4、R3、R1、R2 与运行中的 R4 都是旧代码产出；是否作废重跑按 0 号调度第五部分第 5 条 c 款由使用者决定，本次未重跑任何已判定轮次，也未读取任何未使用的最终检验窗口（红线 2）。
- D47~D50 只影响 paper / live / shadow 的运行期行为与状态库数字，不影响研究期回测数字。
- 修复提交：`9c5308e`（研究框架、实盘执行、`tests/`、`docs/07`、`docs/13` 的同一个提交）。

仍为 OPEN（本次复核确认仍未修复，需使用者决定）：

- D44：`runner.py:681-692` 调 `plan_positions` 仍未传 `held` / `held_notional`，实盘 / 影子盘按“全部目标都是新仓”重算名义；最终组合仍在上限内，但换手与成本与研究会系统性不同。
- D45：影子盘未计资金费、未模拟下架 / 断档强平与 1% 惩罚、未模拟逐仓强平、未记录决策时刻盘口。
- D51：见上表。
- 观察项（未登记为缺陷）：`engine._book_state` 的保证金用“入场名义 ÷ 杠杆”，`docs/13` §3 第 6 条写“总名义 ÷ 杠杆”（盯市名义）；两者只在价格大幅上涨时不同，且只影响 `cap_breaches["margin"]` 这个诊断计数，实际开仓上限仍按盯市名义校验。


## 2026-11-29 12:05 UTC 收尾：D44 / D45 / D51 关闭与作废结果清理

- 触发：使用者要求“剩余的解决，按你推荐的来，并将已作废、需要重新跑的研究成果删除”。
- 复核对象（修复前）：`HEAD = 9c5308e`；`src/trade/live/{runner,store}.py`、`src/trade/research/engine.py`、`tests/live/`、`tests/research/`、`docs/07`、`docs/13`、`docs/research/ledger.yaml`。
- 未改风险包络数值；未读取任何未使用最终检验窗口；未访问币安；未启动 shadow / paper / live；未终止服务器上的 R4（它在 2026-11-29 10:12 UTC 自行跑完后，其作废结果一并按清单删除）。

| 编号 | 状态 | 违反的条款 | 证据（修复前） | 处理与复现测试 |
| :--- | :--- | :--- | :--- | :--- |
| D44 | CLOSED | 红线 4、`docs/13` §3（上限按“已持仓 + 新建”） | `runner.py:681-692` 调 `plan_positions` 未传 `held` / `held_notional`，全部目标当新仓重算 | 新增 `_held_notional`（按决策时刻已收盘价重估，取不到抛错），调仓传 `held` + 盯市名义 + `sizing_mode`。测试：`test_实盘调仓把已持仓盯市名义交给组合层` |
| D45 | CLOSED | `docs/07` §7、`docs/13` §4（影子盘按研究口径执行） | 影子盘未计资金费、未做逐仓强平 / 下架断档强平、未记录决策盘口 | 新增 `_shadow_funding` / `_shadow_liquidations` / `_shadow_gaps` / `_close_shadow_forced`、`_decision_books`（写 `rebalance_log.detail.book`）；`shadow_positions` 增 `entry_mark` / `liquidation_price` / `last_funding_ms` 并幂等补列。测试：`test_影子盘资金费按已收盘价格与方向结算`、`test_影子盘逐仓强平损失全部保证金`、`test_影子盘下架断档超过24小时按惩罚强平` |
| D51 | CLOSED | `docs/07` §9（R7 连续止损暂停保留） | 只有影子盘登记离场，paper / live 无止损出场识别 | `strategy_positions` 增 `client_algo_id`；巡检先 `_classify_missing_positions`：条件单状态含 `TRIGGER` 且能查到 `userTrades` 时，以 `realizedPnl − commission` 登记 `record_exit(hit_stop_type=True)`，查询失败 / 无成交记录只写事件不估算。测试：`test_仓位消失且条件单已触发时登记止损出场`、`test_仓位消失但成交明细查不到时不登记止损出场` |
| — | 顺带修正 | `docs/13` §3 第 6 条（总保证金 = 总名义 ÷ 杠杆） | `engine.py:437` 用入场名义计保证金诊断 | 改用盯市名义。测试：`test_保证金上限计数按盯市名义` |
| — | 顺带补强 | `docs/07` §8（陈旧 / 反向条件单不得当成已有止损） | `_reconcile_stops` 只判“是否存在条件单” | 新增 `_verify_stop`：核对方向、数量、触发价安全侧；字段缺失写事件并告警，不一致时按“先挂新、确认后撤旧”替换。测试：`test_止损单方向不符时按先新后旧重挂` |

- 测试改动说明（红线 11）：未修改、未删除、未跳过任何既有断言。只做两处机械适配——`tests/live/test_shadow_execution_audit.py` 的 `_assert_runner` 补 `_sizing` / `_algo_ids` / `_engine_closed` 与 `_apply_shadow_fill` 回调多一个可选参数；`tests/live/test_runner_alignment.py` 的回调同样补一个带默认值的参数。
- 质量命令（本地 Windows，Python 3.11.9）：`ruff format --check .` = 399 files already formatted；`ruff check .` = All checks passed；两组 `mypy` 通过（56 / 8 files）；`pytest -q tests/research tests/strategies tests/live` = 359 passed / 2 skipped；`pytest -q` = 1 failed / 968 passed / 3 skipped（唯一失败为本机无 CUDA 的既有 `test_pinned_cpu_placement`）。
- 修复提交：`b23000e`（`src/trade/live/{runner,store}.py`、`src/trade/research/engine.py`、`tests/live/`、`tests/research/`、`docs/07`、`docs/research/{review_log,progress_research,decisions,ledger}`）。

### 作废结果清理（红线 13 清单）

- 服务器 `~/trade/artifacts`（2026-11-29 10:12 UTC 盘点；用脚本逐项打印后 `rm -rf` 清单内路径）：
  - `reports/X0` 4 文件 / 506,490 B；`reports/X1` 8 / 1,166,799；`reports/X2` 6 / 996,003；`reports/X3` 6 / 904,199；`reports/X4` 6 / 1,162,197；
  - `reports/R1` 26 / 8,051,309；`reports/R2` 14 / 4,036,347；`reports/R3` 18 / 3,692,104；`reports/R4` 14 / 4,886,223（旧代码于 2026-11-29 10:12 UTC 跑完，确认进程退出后删除）；
  - `reports/smoke` 14 / 28,515。
  - 合计 **116 个文件、25,430,186 字节**。
- 本地 `artifacts/reports`：`R1_grid_local.json` 34,066 B、`R2_grid_local.json` 24,063 B（合计 2 文件 / 58,129 B）。
- 仓库内作废判定文档（`git rm`，历史可恢复）：`docs/research/rounds/{X0,X1,X2,X3,X4,R1,R2,R3}.md` 8 个文件 / 79,482 B；`docs/research/short_report.md` 1 个文件 / 6,506 B（X 轨报告，内容为 X0~X4 的作废结果）。
- **未删除**（并在总账 `void_after_audit` 中说明）：`reports/EXPERIMENTS.log`（试验登记）、`reports/_void_*`（研究重置前的作废历史）、各轮 `.log`（运行证据）、`rounds/{R4,R5}.md`（只有规格与网格、无结果）、`hypotheses_R1_R10.md`（预登记假设，重跑的契约）、总账各轮 `result`（数字保留）。
- 总账新增 `void_after_audit`：X0~X4、R3、R1、R2、R4 的判定作废、需用新代码重跑；`trials_used` 由 72 改为 **84**（`EXPERIMENTS.log` 的 `kind=tuning` 实测 84 条，其中 R4 12 条；R4 另有 4 条 `kind=exec`），R4 行 `trials` 由 0 改为 12。试验已消耗，不因删除结果而减少。

### 仍保留的残余风险（未自行决定）

- 调仓之间的盯市漂移不强制减仓（上轮实测 3.01 倍、≤0.5%、456 小时），需不需要加“每日按盯市强制减仓”属风控口径。
- paper / live 的 `_close_symbol` 主动平仓路径不写成交明细，其已实现盈亏仍不进入当日 `risk_state.realized_pnl`（本轮未扩大改动范围）。
- `_verify_stop` 依赖 `openAlgoOrders` 返回 `side` / `quantity` / `triggerPrice` 三个字段，字段名只在 `docs/09` §3.2 的实测路径上确认过，尚未在真实账户验证。
- R4 已在旧代码上跑完（12 次 tuning + 4 次 exec，`trials_used` 已计入 84），结果文件已删除，需在新代码上重跑后才能判定。

### 2026-11-29 11:02 UTC 状态重置（使用者决定，未运行）

- 把 `X0~X4`、`R3`、`R1`、`R2` 的 `status` 由 `reported_fail` / `failed` 改回 `pending`，`result` 前缀改为“【已作废·待重跑】”；`trials` 保留，`trials_used` 仍为 84（各轮之和 = 84，`yaml.safe_load` 校验通过）。
- 目的：让 0 号调度按 ledger 顺序重新执行这批轮次（否则它会跳过它们、直接从 R4 开始）。
- 未启动任何研究进程、未改动服务器、未读取任何未使用的最终检验窗口；重跑预计累计至多 168 次试验（预算 400）。



## 2026-11-29 11:22 UTC 执行层复核第三轮（D54~D57）与修复

- 触发：使用者要求对执行层做审计与实证测试（闭环到“本轮不再发现不符合”）。范围：研究侧 `src/trade/research/{engine,portfolio,metrics,view,data}.py`、`src/trade/common/{sizing,costs,risk_rules}.py`；实盘侧 `src/trade/live/{execution,orders,stops,engine,runner,reconcile,store,riskguard,killswitch,targets}.py`、`scripts/{live_runner,kill_switch,live_watchdog,portfolio_backtest}.py`；逐条核对 `docs/13` §3/§4/§7、`docs/07` §2/§6~§10 与既有 D29~D53 的复现测试。
- 复核对象（修复前）：`HEAD = 0b442a0`；`src/trade/research/`、`src/trade/live/`、`scripts/`、`tests/research/`、`tests/live/`、`docs/07`、`docs/13`。
- 未修改风险包络数值；未读取任何未使用最终检验窗口（`final_windows` 全部 `unused`）的数据；未访问币安（本地无代理 / 隧道）；未启动 shadow / paper / live。

| 编号 | 状态 | 违反的条款 | 证据（修复前 file:line） | 影响 |
| :--- | :--- | :--- | :--- | :--- |
| D54 | CLOSED | 红线 4、`docs/07` §6（调仓只执行“目标 − 实际”的差额）、`docs/13` §3 | `runner.py:842-849`（修复前）只把 `plan_positions` 返回的**新建**仓位写进 `targets`；`portfolio.py:312-316` 把已同向持有的目标跳过（`kept_symbols`），`targets.py:91-95` 因此按“目标为零”平掉该仓位 | 影子盘 / paper / live 每个调仓周期都把策略仍要求持有的仓位平掉、下一个周期再开：实盘与研究口径不一致（红线 4），换手与成本翻倍、持有期被截断一半；影子盘的收益与一致性数据不能用于上线评估 |
| D55 | CLOSED | `docs/13` §3 第 4 条（每日 00:00 检查事前 β 敞口 ≤ `beta_abs_max` 与多空名义比） | `engine.py:787-788`、`806-815`（修复前）用 `Position.notional`（入场名义）计算两侧名义；该字段只在开仓与减仓时更新（`engine.py:495`、`876`） | 持仓期间价格漂移后（一条腿涨 50% 时实际 β 敞口 0.333 倍权益），每日检查仍判定“平衡”而不调整；中性路径（R1、R2、R4~R8、R10、R12、X0~X4）的 β 上限失效 |
| D56 | CLOSED | `docs/07` §2 第 5 条（重启恢复当日风控状态）、§9（R5~R8 每小时判定） | `store.py:90-97`（修复前 `risk_state` 无 `day_start_equity` 列）+ `runner.py:573-588`（`_restore_risk` 读该字段）+ `riskguard.py:82-85`（读到 0 时把当日基准重设为当前权益） | 同一 UTC 日内重启后，R5 / R6 的当日亏损基准变成重启时刻权益：重启前已发生的 7% 日亏损不再计入，8% 熔断可能永不触发 |
| D57 | CLOSED | `docs/13` §7 情景 `cost2x`（成本 × 2）、§4（成交价 = 开盘 ±（半价差 + 滑点）） | `engine.py:506-509`（修复前 `_half_spread` 不乘 `cost_mult`）而滑点与手续费乘（`engine.py:383`、`485`、`545`） | cost2x 只把滑点与手续费翻倍，半价差（1~3bp）未翻倍：达标条件 5（cost2x 净收益 > 0）的压力低估了约 15%~20% 的成本项 |

处理方式（每个缺陷先写复现测试，运行并记录修复前失败，再修复后通过）：

- D54：`_rebalance` 把 `plan_stats.kept_symbols` 里的现有仓位按**实际数量**写入 `targets`（目标组合 = 新建 + 保留的同向持仓）；同时按 `docs/13` §3 第 4 条，`plan_stats.neutral_one_side` 或“中性目标只有一侧”时 `targets` 为空、把全部持仓平掉。复现测试：`test_调仓目标是完整组合_保留同向持仓且中性单侧清仓`（修复前情形 1 产生 `TradeIntent(AAAUSDT, -10, reduce_only=True)`，即把持仓平掉；修复后无订单；情形 2 仍全部平掉）。
- D55：新增 `_mark_notionals`（数量 × `open_time < ts` 的最后一根收盘价，取不到退回入场名义并计 `mark_fallback`）；每日中性调整的 β 与多空名义比都改用它；`_shrink_side` 把盯市名义作为缩小基准传给 `_reduce`（新增 `basis_notional` 参数），缩小后的**剩余**数量按 `stepSize` 向下取整，保证缩完的名义 ≤ 目标。复现测试：`test_每日中性调整按盯市名义检查β`（修复前 β 敞口 0.3333 未调整，修复后 0.1000）。
- D56：`risk_state` 增加 `day_start_equity`（建表 + `_COLUMN_MIGRATIONS` 幂等加列），`_save_risk_state` 写入、`_restore_risk` 恢复。复现测试：`test_重启后按状态库恢复当日亏损基准`（修复前恢复值 0.0、10% 日亏损不触发 R6；修复后 1000.0 且触发 R6）。
- D57：`_half_spread` 乘 `cost_mult`，使 cost2x 对半价差、滑点与手续费同时生效。复现测试：`test_成本翻倍时半价差也翻倍`（修复前成交价 = 开盘 × (1 + 半价差 + 2 × 滑点)，修复后 = 2 × base 成交价 − 开盘价）。
- 文档：`docs/13` §3 第 4 条（每日检查按盯市名义、剩余数量向下取整）、§7（cost2x 明确为半价差 / 滑点 / 手续费全部 × 2）；`docs/07` §6（目标组合 = 新建 + 保留的同向持仓、中性单侧清仓）、§10（`risk_state` 字段与重启恢复）。
- 测试改动说明（红线 11）：未修改、未删除、未跳过任何既有断言；只在 `tests/research/test_execution_layer.py` 末尾追加 2 个用例、`tests/live/test_execution_audit.py` 追加 2 个用例与一个构造辅助函数。


本轮对照表摘要（逐条给代码位置；“符合”项均已按当前代码复核，D29~D53 的复现测试全部通过）：

- 决策时刻只用 `open_time + 1h ≤ t` 的 K 线、成交在 `open_time = t` 的开盘价、仓位权益用 t 时刻已知权益：符合（`engine.py:264-271`、`372-374`、`922-930`；`view.py:25-33`）。
- 止损按 `mark_1h` 触发、成交价含 `stop_slip_mult`（=2）倍滑点 + 半价差、冷却期内不开新仓：符合（`engine.py:686-724`、`992`；`runner.py:1817-1893`）。
- 逐仓强平价与“强平先于止损成交”、平仓取不到价格抛错：符合（`engine.py:701-722`、`527-537`、`922-930`）。
- 资金费结算价不用结算时刻之后的价格、缺失不按 0：符合（`engine.py:574-671`；`runner.py:1629-1676`）。
- 总名义 / 净敞口 / 保证金 / 持仓数按“已持仓（盯市）+ 新建”合计且只缩不放：符合（`portfolio.py:224-235`、`711-779`；`engine.py:984-1009`；`runner.py:820-839`）。
- 模式 B 缩放含已持仓、中性目标只有一侧时清仓、每日 β 只缩不放且不翻转：符合（`portfolio.py:555-623`、`731-734`；`engine.py:772-940`；D53 与 D55 的复现测试）。
- 下架 / 断档 24 小时强平（滑点 + 1% 惩罚、次数与损失）、路径结束按最后收盘价平仓：符合（`engine.py:903-920`、`288-294`）。
- 实盘：有仓位必须有交易所止损、调止损先新后旧、平仓确认清零后才撤条件单、订单状态未知先查询、巡检核对止损方向 / 数量 / 触发价、巡检推进 R5~R8、kill_switch 顺序：符合（`runner.py:998-1243`、`1503-1572`；`stops.py:96-179`；`execution.py:447-498`；`killswitch.py:84-205`）。
- 影子盘资金费 / 逐仓强平 / 下架断档 / 决策时刻盘口与研究同一口径：符合（`runner.py:961-980`、`1245-1304`、`1629-1893`）。
- R7 止损出场识别（`clientAlgoId` + `userTrades`）与“查不到就不登记”：符合（`runner.py:683-729`）。
- 单一实现（研究 / 最终检验 / 影子盘 / 实盘共用组合层与执行口径）：修正 D54 后符合；遗留 `src/trade/live/orders.py` 的 `OrderManager`（SELL-only、`CONTRACT_PRICE`）与 `src/trade/live/engine.py` 的 `LiveEngine` 不在入口路径上（`scripts/live_runner.py` 只装配 `trade.live.runner.Runner`），保留原因见 `decisions.md` 2026-11-24。
- 无法核实：`docs/13` §4 “有盘口录制时按录制点差中位数只向上校准”——仓库内没有盘口录制管线（无录制数据、无相关配置项），该条件分支从未被触发，无法实证；`docs/07` §8 `_verify_stop` 依赖的 `openAlgoOrders` 字段（`side` / `quantity` / `triggerPrice`）只在 `docs/09` §3.2 的实测路径上确认过，本地无法连接币安复核（红线 9）。

质量命令（本地 Windows，Python 3.11.9）：

- `ruff format --check .` = `390 files already formatted`；`ruff check .` = `All checks passed!`
- `mypy --strict src/trade/common src/trade/backtest src/trade/live` = `Success: no issues found in 56 source files`；`mypy src/trade/dashboard` = `Success: no issues found in 8 source files`
- `python -m pytest -q tests/research tests/strategies tests/live` = `363 passed, 2 skipped`
- `python -m pytest -q` = 记录在 `progress_research.md` 同名小节（唯一既存失败为本机无 CUDA 的 `tests/models/test_dataset.py::test_pinned_cpu_placement`；另观察到 `tests/live/test_notifier_dispatcher.py::test_alert_dedup_merges` 在整套并发运行时偶发失败、单独运行与重跑均通过，属该用例自身的 0.05 秒计时假设，未修改该测试）。

对既有结果的影响（需使用者决定）：

- `engine.py`、`runner.py`、`store.py` 都在 `code_hash` 闭包内，`artifacts/reports/*/groups/` 的断点缓存已失效。
- D54 只影响影子盘 / paper / live 的调仓行为（研究侧一直保留持仓），不改变研究期回测数字；D56 只影响实盘 / 影子盘重启后的当日风控基准；D57 改变所有轮次 `cost2x` 情景的净收益（更保守），base 情景不变。
- D55 改变所有中性路径“持仓跨 UTC 日 00:00 且价格漂移”的分支；已作废 / 待重跑的 X0~X4、R1~R4 本来就要重跑，本次未重跑任何已判定轮次、未读取任何未使用的最终检验窗口（红线 2）。
- 修复提交：见 `progress_research.md` 同名小节。

仍为 OPEN：无（需使用者决定的事项列入下方报告）。


### 2026-11-29 11:35 UTC 第二轮复核：D58（docs/07 §9 R13 与入口路径不一致）→ CLOSED

- 复核对象：修复 D54~D57 后的代码（提交 `2c3afd9`），重新逐条读 `docs/07` §2/§4~§12 与实盘入口 `scripts/live_runner.py → trade.live.runner.Runner`。

| 编号 | 状态 | 违反的条款 | 证据（修复前） | 影响 |
| :--- | :--- | :--- | :--- | :--- |
| D58 | CLOSED | 红线 7 相邻的一致性要求：`docs/07` §9 必须描述当前真实行为（AGENTS.md §5） | `docs/07:107` 写“R13 价差异常｜保留（简化）｜下单时价差 > 该币 24 小时中位数 × `engine.spread_median_mult` → 该币本次跳过（由执行器盘口检查保证）”；实际 `trade.live.risk.check_spread` 只被旧的 `trade.live.engine.LiveEngine` 使用（`live/engine.py:16`、`64`），入口 `Runner` 从不计算价差中位数，`ExchangeExecutor` 只做 `bid > 0 / ask ≥ bid` 的合法性检查（`execution.py:517-524`） | 文档声称存在价差异常过滤而入口路径没有：运维按文档判断风控覆盖范围会高估；没有价差历史的存储，无法按规格实现 |

- 处理：只改文档，使其描述当前真实行为——`docs/07` §9 R13 行改为“未实现”，写明入口只用最优买卖价、价差成本体现在研究口径的半价差模型，`engine.spread_median_mult` 只由旧模块使用。是否实现价差硬阈值过滤（需要新增逐币价差历史与状态库字段）属交易规则取舍，列入需使用者决定项，未由 Agent 自行实现。
- 复现：本条是文档与实现的对照差异，没有可执行断言可写（`tests/live/test_docs_live_consistency.py` 只覆盖 D43 的三条文档口径）；以 `grep` 结果（`check_spread` 的唯一调用点 `live/risk.py:152` 属于旧引擎）与上述 file:line 为证据。未修改任何测试。
- 第二轮结论：除 D58（已 CLOSED）外未再发现“不符合”；“无法核实”项与上节相同（盘口录制分支、`openAlgoOrders` 字段）。
- 修复提交：见 `progress_research.md` 第二轮小节。


## 2026-11-29 14:20 UTC 会话级一致性检查与 X0 判定前复核（0 号调度第四、五部分）

- 会话前检查：当前目录是 git 仓库（origin = `https://github.com/wumingze704-bit/bn-trade.git`），分支 `develop`，
  `git pull --rebase origin develop` → Already up to date（HEAD `1c2d9ec`）；`ssh tokyo` 可连通；服务器无 `trade-runner@*` 实例。
- 前置标记：`SETUP_DONE.md` 与 `RESET_DONE.md` 第一行均为“结论：DONE”；`ledger.yaml` 有 `void_history`；
  `progress_migration.md` 中 M1~M7 全部完成；`review_log.md` 无 OPEN 缺陷。
- 会话级一致性（第五部分第 1 条）：`trials_used = 86` = Σ rounds[].trials
  （X0 4 + X1 6 + X2 4 + X3 4 + X4 4 + R3 16 + R1 24 + R2 12 + R4 12 = 86）+ 冻结仓位选择的试验 0 = 86 **符合**；
  服务器 `artifacts/reports/EXPERIMENTS.log` 解析 `kind=tuning = 86`、`kind=exec = 40`（逐轮 X0 4、X1 6、X2 4、X3 4、X4 4、R3 16、R1 24、R2 12、R4 12）**符合**。
- 复核对象与最新提交哈希：`src/trade/research/`、`src/trade/strategies/`、`scripts/portfolio_backtest.py`、
  `configs/research.yaml`、`configs/strategies/round_X0.yaml` 均为 `2c3afd9`（`git log -1 --format=%h -- <路径>`），
  与 2026-11-29 11:38 UTC 复核相同 → 未变化，沿用该次的“B1~B15（含 a~n 款）符合、可信度测试 43 passed”结论。
  服务器 `~/trade` 运行前 `git rev-parse HEAD` = `6b5e3061ae5161e1f2aaaa52b6a177b059b5a34c`（本地代码提交 `2c3afd9` 之后只有文档提交）**符合**。
- X0（`rounds/X0.md`）数字与原始输出逐项核对：`artifacts/reports/X0/grid.json`（`generated_at` 2026-11-29T12:32:26Z；
  `code_hash f405f885…`、`config_hash 32a9a2d2…`、`data_hash c847434d…`、`equity_basis {signal: 10000, exec: 500}`）：
  `selected_params` 5 折全部 `basket_n = 20`、`selected_metrics` 的年化夏普 0.443538、净收益 1347.631、
  最大回撤 0.128916、bootstrap 下限 −5.8528e−05、DSR 0.026949、成本 49.714、资金费 −257.013（成本为正记）、
  空头毛 1140.332、丢弃 43 / 应开仓 2798、`checks` 九项与 `rounds/X0.md` 的判定表一致；`exec_tiers` 四档与
  `fold_stats` 五折逐项一致；`dsr_sensitivity` 与主口径同值（X 轨主口径含 `_void_*`，`trial_sharpes_for` 对该轨两个口径都加旧记录）。
  `_void_20261127T120139Z/EXPERIMENTS.log` 的 `kind=tuning` 153 条（与 `void_history.trials` 一致）**符合**。
- 结论：**符合**；本次会话按 1 号继续执行 X1~X4（X0 判定 `reported_fail`）。


## 2026-11-29 19:40 UTC X1~X4 判定前的数字核对（0 号调度第五部分第 2 条）

- 复核对象：`docs/research/rounds/X1.md`~`X4.md` 与服务端原始输出 `artifacts/reports/X1..X4/grid.json`；
  代码对象（`src/trade/research/`、`src/trade/strategies/`、`scripts/portfolio_backtest.py`、`configs/research.yaml`、
  `configs/strategies/round_X*.yaml`）最新提交仍为 `2c3afd9` → 未变化，沿用 2026-11-29 11:38 UTC 的 B1~B15“符合”结论。
- 服务器运行版本：X1 `HEAD = 445bc28`、X2 `HEAD = 153f641`、X3 `HEAD = 7f7db0e`、X4 `HEAD = 6d26f0a`，
  每次运行前 `git rev-parse HEAD` 与本地提交一致（均只含本轮文档提交，代码树相同）。
- 逐轮核对（`selected_metrics` / `fold_stats` / `scenarios` / `exec_tiers` / `checks` 与文档逐项一致）：
  - X1：年化夏普 0.356208、净 953.173、最大回撤 0.101883、bootstrap 下限 −5.3659e−05、DSR 0.014850、
    相对 X0 超额夏普 0.115936、`qualified_exec_tiers = [progressive, aggressive, extreme]`；
    `checks` 与 `rounds/X1.md` 判定表一致（a/c/d/l 为 False）。
  - X2：夏普 −0.156021、净 −1,381.548、成本 1,132.309、资金费 −606.926（成本为正记）、
    `checks` 中 `shuffle_all_below_base`、`side_condition`、`exec_tier_ok` 均为 False，与文档一致。
  - X3：夏普 −0.566690、净 −2,946.110、`delay1` 与 `shuffle` 两项均 False，`short_excess_sharpe −1.018384`。
  - X4：夏普 −0.230670、净 −1,792.843、成本 1,571.345、`short_excess_sharpe −0.848502`、`qualified_exec_tiers = []`。
- 试验与总账：服务器 `EXPERIMENTS.log` 解析 `kind=tuning = 104`、`kind=exec = 56`；
  `ledger.trials_used = 104` = Σ rounds[].trials（X0 4 + X1 12 + X2 8 + X3 8 + X4 8 + R3 16 + R1 24 + R2 12 + R4 12）
  + 冻结仓位试验 0 → **符合**。
- `docs/research/short_report.md` 的汇总表与五轮文档逐项核对（夏普、复合月化、回撤与天数、最差月/周、分年、
  资金费、成本、丢弃比例、与 X0 的相关系数与 β、超额收益与超额夏普）**符合**。
- 结论：**符合**，X 轨五轮全部 `reported_fail`，按 1 号第十二部分第 5 条停一次（使用者先看纯做空结果）。


## 2026-11-29 11:38 UTC 执行 1 号之前的前置复核（对象：研究框架与 X0 网格）

- 复核对象与提交哈希：`src/trade/research/`、`src/trade/strategies/`、`scripts/portfolio_backtest.py`、`configs/research.yaml`、`configs/strategies/round_X0.yaml` 均为 `6b5e306`（`git log -1 --format=%h -- <路径>`）；服务器 `~/trade` 运行前 `git rev-parse HEAD` = `6b5e3061ae5161e1f2aaaa52b6a177b059b5a34c`（bundle → fetch → `checkout -f --detach`，工作树无本地改动）。
- 前置标记：`docs/research/SETUP_DONE.md` 与 `docs/research/RESET_DONE.md` 第一行均为“结论：DONE”；`ledger.yaml` 有 `void_history`，`trials_used = 84`。
- 1 号第五部分 B 第 1~15 条逐条核对（结论、证据）：
  - 第 1 条数据层与资金费缺失处理：符合（`src/trade/research/data.py` 的 `FundingSeries.settlements_between / mean_between / typical_gap_hours`；`engine.py:574-671` 估算与计数，不按 0 计；`portfolio.py:323-327` 无资金费不允许开仓）。
  - 第 2 条策略接口与防未来函数：符合（`interface.py`、`view.py:25-33` 的 `require_closed / closed_count`）。
  - 第 3 条组合层：符合（`portfolio.py:143-236`、`711-779`，上限按“已持仓盯市 + 新建”只缩不放）。
  - 第 4 条执行模拟：符合（`engine.py:264-271`、`458-504`；`portfolio.py:82-112` 半价差与平方根冲击；本轮 D57 使 `cost2x` 同时放大半价差）。
  - 第 5 条止损（标记价格触发、2 倍滑点 + 半价差、冷却 24 小时、强平先于止损）：符合（`engine.py:686-724`、`992`）。
  - 第 6 条下架 / 断档：符合（`engine.py:903-920`，次数与损失 `forced_liquidations / forced_loss`）。
  - 第 7 条 R5~R8：符合（`common/risk_rules.py`，`engine.py:932-944`）。
  - 第 8 条情景与 shuffle 种子：符合（`pipeline.py:272`、`engine.py:1027-1040`；X0 的 shuffle 在 `pipeline._SHUFFLE_NOT_APPLICABLE` 记“不适用”）。
  - 第 9 条指标（含 Deflated Sharpe 主口径、7 天块 bootstrap、复合月化、最差周）：符合（`metrics.py:246-292`、`341-422`；`pipeline._block_metrics`）。
  - 第 10 条滚动验证与拼接：符合（`engine.run_path` 连续路径、`pipeline` 逐折选参；`tests/research/test_rolling_stage.py` 通过）。
  - 第 11 条守卫：符合（`stage.py:38-85`）。
  - 第 12 条测试：符合（`tests/research/` 与 `tests/strategies/` 全部通过）。
  - 第 13 条缓存与断点续跑：符合（`pipeline.py:383-435` 的 `code_hash / data_hash / config_hash`，`tests/research/test_held_caps.py::test_X0基准曲线哈希不一致时报错`）。
  - 第 14 条结果可信度测试 a~h：全部实现并通过（`tests/research/test_credibility.py` 等 7 个文件共 `43 passed in 115.90s`，2026-11-29 11:33 UTC 本地）。
  - 第 15 条 a~n 口径修正：逐款有实现与复现测试（a `metrics.summarize` 多空分项；b `risk_rules.risk_step` reset 恢复重设峰值；c `engine.py:972-980` 反向先平后开；d `portfolio.py:291-297`、`engine.py:1014-1021`；e `view.py:115-127`；f `portfolio.py:407-411`；g `portfolio.py:82-92`；h `interface.rebalance_due`；i `pipeline.py:383-435`；j `portfolio.py:199-236`；k `pipeline` 成分按模式取参；l `dsr.py`；m `metrics.block_bootstrap_mean` 等；n `engine.py:701-722`）。本轮 D55 补齐了“每日中性调整按盯市名义”的缺口。
- 试验登记一致性：服务器 `artifacts/reports/EXPERIMENTS.log` 解析结果 `{'tuning': 84, 'exec': 36}`，与 `ledger.trials_used = 84` 一致；作废轮次的结果文件已按上轮清单删除，没有“已完成轮次的 rounds 数字”可对照（X0~X4、R1~R4 均待重跑）。
- 1 号第七部分第 5 条判定项与 `pipeline._checks` 逐项对照：a~e、g~j、l 均实现（f 只报告），i 款四档 500 USDT 与丢弃比例 25% / 夏普 60% 判定一致（`pipeline.py:1334-1407`）。
- 结论：**符合**，可以执行 1 号并启动 X0（服务器 HEAD 已与本提交一致）。


## 2026-11-30 23:15 UTC 执行 1 号之前的前置复核（对象：研究框架与 R2 网格）

- 会话一致性：`ledger.trials_used = 144` = Σ `rounds[].trials`（X0 4 + X1 12 + X2 8 + X3 8 + X4 8 + R3 32 +
  R1 48 + R2 12 + R4 12）+ 冻结仓位选择的试验 0；服务器 `EXPERIMENTS.log` 解析 `kind=tuning = 144`、
  `kind=exec = 64` → **符合**。
- 复核对象与提交哈希：`src/trade/research/` = `2c3afd9`、`src/trade/strategies/` = `edcaafd`、
  `scripts/portfolio_backtest.py` = `09a3747`、`configs/research.yaml` = `d891327`、
  `configs/strategies/round_R2.yaml` = `5c3b674`、`src/trade/strategies/funding_carry_ls.py` = `d891327`
  → 与 2026-11-29 11:38 UTC 的 B 第 1~15 条“符合”复核对象相同，**未变化，沿用该次结论**。
- R2 专项：打分 = 过去 D 天平均小时化资金费率（`View.funding_hourly_mean(lookback_days × 24)`，只用已结算结算点）；
  `high_side_long=False` → 做空最高费率 K 个、做多最低费率 K 个；`rebalance_hours = 8`（引擎按 UTC 00/08/16 锚定）；
  止损 `atr_stop(bucket_hours=4, period=14, mult=3, max=0.15)`；缓冲区 `2 × top_k`；资金费缺失返回 None 不参与
  → 与 1 号第八部分 R2 **符合**。
- B 第 14 条可信度测试：`python -m pytest -q tests/research tests/strategies` → `152 passed`（本轮开始前，含
  `test_credibility.py`）→ **全部通过**。
- 已判定轮次：X0~X4、R3、R1 的数字已在本会话逐项与 `grid.json` 核对（R1 见 `rounds/R1.md`），相关文件此后未变化。
- 服务器 `~/trade` HEAD = `fb422fd889ead89b70d1de6e0f1dbc13a90f26bf`，与本地代码树一致；工作区干净；
  无 `trade-runner*` 单元、无研究进程。
- 结论：**符合**，按第四部分第 8 条 a 款执行 1 号并启动 R2。



## 2026-11-30 16:05 UTC 执行 1 号之前的前置复核（对象：研究框架与 R1 网格，R1 重跑）


- 会话开始一致性检查：`ledger.trials_used = 120` = Σ `rounds[].trials`（X0 4 + X1 12 + X2 8 + X3 8 + X4 8 +
  R3 32 + R1 24 + R2 12 + R4 12）+ 冻结仓位选择的试验 0；服务器 `artifacts/reports/EXPERIMENTS.log` 180 行，
  解析 `kind=tuning = 120`、`kind=exec = 60` → **符合**（`void_history.trials = 153` 只记录，不计入 `trials_used`）。
- 复核对象与最新提交哈希：`src/trade/research/` = `2c3afd9`、`src/trade/strategies/` = `edcaafd`、
  `scripts/portfolio_backtest.py` = `09a3747`、`configs/research.yaml` = `d891327`、`configs/sizing_research.yaml` = `d891327`、
  `src/trade/common/` = `64a0dde`、`configs/strategies/round_R1.yaml` = `5c3b674`、
  `src/trade/strategies/xs_momentum_ls.py` = `d891327`；全部与 2026-11-29 11:38 UTC 的 B 第 1~15 条“符合”复核对象相同
  → **未变化，沿用 2026-11-29 11:38 UTC 的复核结论**。
- R1 专项：`xs_momentum_ls.py` 对照 1 号第八部分 R1 与第五部分 B 第 15 条 a、d、f、j 款：打分 = L 天对数收益
  （`end_offset = score_lag_hours = 4`，不用决策时刻未收盘 K 线）÷ 同窗口 1h 波动；资金费双侧分位过滤
  （`funding_quantiles`，低于 10% 分位且为负不做空、高于 90% 分位且为正不做多）；做空候选上线 ≥ `min_listing_days = 90`
  （`view.listing_age_days` 取 `first_listing_ms`）；`select_extremes` 的 `require_long_positive / require_short_negative`
  = 做多只取打分 > 0、做空只取 < 0（f 款）；缓冲区 `2 × top_k`；止损 `atr_stop(bucket_hours=4, period=14, mult=3, max=0.15)`
  → **符合**。
- B 第 14 条结果可信度测试：`python -m pytest -q tests/research tests/strategies` → `152 passed in 100.34s`
  （含 `tests/research/test_credibility.py`）→ **全部通过**。
- 服务器：`~/trade` 的 `git rev-parse HEAD` = `fb422fd889ead89b70d1de6e0f1dbc13a90f26bf`，与本地的代码树一致
  （本地 `5bcb5fc` 只增加 `docs/research/` 文档）；工作区干净；无 `trade-runner*` 单元、无研究进程。
- 已判定轮次的数字：X0~X4 与 R3 的 `rounds/*.md` 与服务器 `artifacts/reports/*/grid.json` 已于 2026-11-29 逐项核对，
  相关文件此后未变化 → 沿用；`rounds/R1.md` 假设部分照抄 `hypotheses_R1_R10.md` §R1，结果仍写“未运行”。
- 运行异常（非缺陷）：上一会话 2026-11-30 14:22 UTC 启动的 R1（服务器 tmux `R1`）留下 0 字节的 `artifacts/reports/R1.log`、
  没有 `artifacts/reports/R1/` 目录、没有残留进程与 tmux 命令输出（pane 为空 shell），说明该进程在数据加载阶段被终止、
  未写出任何结果与 `kind=tuning` 记录（`EXPERIMENTS.log` 仍为 120 条 tuning）。本次按同一命令、同一 HEAD 重新启动 R1，
  不改网格、不改代码。
- 结论：**符合**，按第四部分第 8 条 a 款执行 1 号并从 R1 继续。

## 2026-11-29 23:19 UTC 执行 1 号之前的前置复核（对象：研究框架与 R3 网格）

- 会话开始一致性检查：`ledger.trials_used = 104` = Σ `rounds[].trials`（X0 4 + X1 12 + X2 8 + X3 8 + X4 8 + R3 16 + R1 24 + R2 12 + R4 12）+ 冻结仓位选择的试验 0；服务器 `artifacts/reports/EXPERIMENTS.log` 160 行、`kind=tuning = 104`、`kind=exec = 56` → **符合**（`void_history.trials = 153` 只记录，不计入 `trials_used`）。
- 复核对象与最新提交哈希：`src/trade/research/` = `2c3afd9`、`src/trade/strategies/` = `edcaafd`、`scripts/portfolio_backtest.py` = `09a3747`、`configs/research.yaml` = `d891327`、`configs/strategies/round_R3.yaml` = `5c3b674`；与 2026-11-29 11:38 UTC 的 B 第 1~15 条“符合”复核对象相同 → **未变化，沿用 2026-11-29 11:38 UTC 的复核结论**。
- R3 专项核对（`src/trade/strategies/ts_trend.py` 对 1 号第八部分 R3 与第五部分 B 第 15 条 f、h 款）：可交易集合 = BTCUSDT + ETHUSDT + 当月 U(R) 成交额前 8（`top_volume_universe`）；过去 L 天收益 > 0 做多、< 0 做空；BTC 过滤为“与 BTC 收益同号才开仓”；`weight = 1.0`（模式 A 不叠加 1/波动）；`rebalance_hours = 24`（锚定 UTC 00 点）；止损 `min(3 × ATR14(1d) ÷ 价格, 0.15)` → **符合**。
- 网格：`configs/strategies/round_R3.yaml` 16 组 = 预登记 8 组（L ∈ {10, 20, 40, 80} × BTC 过滤 {1, 0}）× `sizing_mode ∈ {fixed_risk, vol_target}`，未增删参数、方向与规则 → **符合**（0 号调度第六部分 M7 第 3 条）。
- B 第 14 条结果可信度测试：`python -m pytest -q tests/research tests/strategies` → `152 passed in 111.94s`（含 `tests/research/test_credibility.py`）→ **全部通过**。
- 服务器：`~/trade` HEAD 同步至 `fb422fd`（`git rev-parse HEAD` = `fb422fd889ead89b70d1de6e0f1dbc13a90f26bf`，与本地一致），工作区干净；同步前后 `data/history/manifest.json` SHA256 均为 `bcb2dca3…`；同步方式为 `git bundle create develop` → scp → `git fetch` → `git checkout -f --detach fb422fd`，未执行 `git clean`。
- 已完成轮次的数字：X0~X4 的 `rounds/X*.md` 与服务器 `artifacts/reports/X*/grid.json` 已在 2026-11-29（X1~X4 一节）逐项核对且相关文件未变化 → 沿用；`rounds/R3.md` 本轮新建（假设照抄 `hypotheses_R1_R10.md` §R3）。
- 结论：**符合**，按第四部分第 8 条 a 款执行 1 号并从 R3 开始（1 号第十二部分第 5 条“再次发送本指令时从 R3 继续”）。

