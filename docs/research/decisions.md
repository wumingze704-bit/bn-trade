# 决策记录（共用，只追加）

## 2026-11-27 研究重置

- 使用者决定：研究重置（00_研究重置_单独发送.txt）。
- 重置时间：2026-11-27 12:01:39 UTC（本地与服务器本地时间 20:01 CST）。
- 原因：已有的研究轮次（R1~R10）由一个有口径缺陷的研究框架跑出，缺陷影响每一轮的数字与判定，旧结论不能作为
  “方向无效”的证据。缺陷编号与内容：
  - D1 拼接曲线把训练期的风控状态（停机、回撤、连续亏损）带进验证折；
  - D2 R5 的成分参数用全研究期选参，早期各折用到了之后的数据；
  - D3 决策时刻 t 的订单晚一小时成交，仓位所用权益含 t 之后的价格；
  - D4 止损成交只算 2 × 1bp 滑点，没有半价差与冲击成本；
  - D5 持仓币没有资金费序列时静默按 0 计；
  - D6 止损按成交价而不是标记价格触发；
  - D7 平仓取不到价格时静默保留仓位；
  - D12 中性策略“多空毛收益差”判定写反，要求多头比空头赚得多；
  - D13 reset 停机恢复时峰值不重设，回撤停机恢复当刻就再次停机，等于 strict；
  - D14 方向相反的目标被当作继续持有，不会反手；
  - D15 中性策略一侧为空时变成单边敞口、持仓数截断先截空头、止损后周内不再配平、上线天数按加载窗口起点计算；
  - D16 R1 未执行打分符号条件、R3 波动被缩放两次、半价差缺 tick 下限、168 小时调仓落在周四而不是周一。
- 旧记录：`docs/research/decisions.md` 重置前最后一次提交为 `2efa95b`；被删除的 `docs/research/rounds/`（R1~R10
  共 10 个文件）与 `docs/research/progress_research.md` 全文见 git 历史。
- 本任务只清研究结果，不修代码，也不运行任何研究；代码修复与重跑由后续任务负责。

### 1. 预登记内容的摘出（删除之前完成）

- 新建 `docs/research/hypotheses_R1_R10.md`：逐轮原样复制 `docs/research/rounds/<轮次>.md` 的“假设（先写后跑）”
  一节，并附 `configs/strategies/round_<轮次>.yaml` 的参数列表；文件开头写明“R1~R10 的预登记假设与网格；
  不含任何运行结果”。
- 逐行检查后删除 3 处由结果得出的措辞（其余保留的都是事先写下的参数、阈值与选参规则）：
  - R5 成分说明的括号“（各自首轮网格在全研究期按年化夏普、交易数 ≥ 30 选出的参数）”；
  - R6 预期收益来源的“周频调仓把换手与成本压到 R1 的约 1/20”；
  - R9 经济机制的“（R1 的多头端 −39.9、空头端 +18.3 就是这种混合的结果）”。
- R1 数据行引用旧 `docs/research/decisions.md` 的数据缺口记录，补注“（重置前的记录，只在 git 历史中）”，
  避免指向已重写的文件。

### 2. 删除（`git rm`，历史可恢复）

| 路径 | 内容 |
| :--- | :--- |
| `docs/research/rounds/` | R1~R10 共 10 个轮次记录（`R1.md`~`R10.md`） |
| `docs/research/progress_research.md` | 研究进度记录 |

不存在的路径（按指令“不存在的跳过”处理，未做任何操作）：`docs/research/short_report.md`、
`docs/research/candidates/`、`docs/research/final/`、`docs/research/shadow/`、`docs/research/live/`；
本地与服务器 `~/trade/docs/research/` 下均无这五项。

### 3. 清空与重写

- `docs/research/ledger.yaml`：按研究重置指令第五部分第 2 条的模板重写。`trials_used` 归零；
  `research_start`/`research_end`（2021-02-01 / 2026-07-31）与 `final_windows`（W1~W3）沿用重置前的值，窗口未改动、
  未读取；`rounds` 改为 X0~X4 与 R1~R12 共 17 条 `pending`，顺序为 X 轨 → R3 → R1、R2、R4、R5 → R6~R10 →
  R11、R12；`qualified_pool`、`candidates`、`live_candidates` 置空。
- `void_history.trials = 153`：服务器旧 `artifacts/reports/EXPERIMENTS.log` 共 164 条记录，其中 `kind=tuning`
  153 条、`kind=exec` 6 条、无 `kind` 字段 5 条（按 Python 逐行解析统计，无坏行）。
- `void_history.log = artifacts/reports/_void_20261127T120139Z/EXPERIMENTS.log`：移动后的实际路径。
- 本文件（`docs/research/decisions.md`）重写为三部分：研究重置（本节）、一次性准备的事实（分支名、服务器代码
  同步方式、指令文件位置、归档清单、数据目录清理，原文照抄）、实盘工程与看板（P5 / P6）（原文照抄）。原文件中
  关于研究轮次结果、诊断与研究运行的段落不再保留。

### 4. artifacts 移动与删除（只移动不删除，清单内）

服务器 `~/trade/artifacts/reports/` → `~/trade/artifacts/reports/_void_20261127T120139Z/`：

| 目录/文件 | 文件数 | 大小 | 修改时间（服务器本地） |
| :--- | ---: | ---: | :--- |
| `EXPERIMENTS.log` | 1 | 74 786 B | 2026-11-26 15:49:26 |
| `R1/` | 28 | 6.9 M | 2026-11-25 11:37:25 |
| `R2/` | 14 | 3.3 M | 2026-11-25 20:58:34 |
| `R3/` | 19 | 3.5 M | 2026-11-25 01:16:48 |
| `R4/` | 14 | 4.2 M | 2026-11-26 00:19:10 |
| `R5/` | 34 | 11 M | 2026-11-26 12:21:19 |
| `R6/` | 2 | 72 K | 2026-11-23 21:40:32 |
| `R7/` | 2 | 80 K | 2026-11-23 21:46:09 |
| `R8/` | 2 | 68 K | 2026-11-23 21:48:40 |
| `R9/` | 2 | 72 K | 2026-11-23 21:54:31 |
| `R10/` | 2 | 72 K | 2026-11-23 21:56:52 |
| 合计 | 120 | 29 M（`du -sh`） | 移动完成 2026-11-27 12:01:39 UTC |

- 移动前确认无进程在用：`ps -ef` 无 `portfolio_backtest.py`/`fetch_history.py` 等研究进程，`lsof +D` 无打开文件。
- `R6`~`R10` 目录属主为 root，用 `sudo -n mv` 移动（移动，不删除）。

本地 `artifacts/reports/` → `artifacts/reports/_void_20261127T120139Z/`：`EXPERIMENTS.log` 83 370 B
（修改时间 2026-11-19 23:10:34 本地）。本地 `artifacts/reports/` 下无大写 `R`/`X` 后接数字的轮次目录。

- `artifacts/research_cache/`：服务器与本地都不存在，未删除任何内容。
- 未动：`artifacts/reports/FINAL_RUNS.log`（服务器上不存在）、`artifacts/reports/research_final/`（服务器上不存在）、
  `artifacts/live/`（含 `book/`）、`artifacts/exchange_info/`、`artifacts/costs/`、`artifacts/server_backup/`
  以及未列出的文件（含 `artifacts/reports/R*.log` 各轮日志与 `EXPERIMENTS.log.before_*` 备份）。

### 5. 自行决定的记录

- 依据研究重置指令授权自行决定：第二部分第 1 条要求的“重置前快照”把当时工作区里已有的 `docs/00-当前目标.md`、
  `docs/07-实盘与风控.md`、`docs/13-研究框架.md`、`docs/design.md` 修改与未跟踪的 `docs/records.md` 单独提交为
  `eee523f`（排除 `指令/`）；本任务未修改这些设计书的内容。
- 依据研究重置指令授权自行决定：重置前 `ledger.yaml` 中 R5 的 `status` 为 `researching`，但检查显示没有任何
  在流程中的候选或运行中的实例——`candidates` 为空，`systemctl list-units 'trade-runner*'` 为 0 个单元，
  `ps -ef` 无研究进程，tmux 会话 `m3`、`trade` 只有空闲 bash，`artifacts/reports/R5.log` 以判定输出（未达标项与
  拼接夏普、可执行口径）结束，因此继续重置。
- 依据研究重置指令授权自行决定：本地 `artifacts/reports/` 下的小写旧目录（`r0_full_nohalt`、`r3` 等，迁移前旧
  项目产物）与 `artifacts/` 根下的 `r6_report` 等目录不匹配“名字为 R 或 X 后接数字”的清单口径（清单写的是大写
  `R`/`X`），未移动、未删除。
- 依据研究重置指令授权自行决定：删除 `docs/research/` 文件后，若 `scripts/check_docs_sections.py` 或
  `docs/research/` 下的交接文件出现失效引用，只修改交接文件或检查脚本的数据目录配置，不改测试断言与设计书。
- 使用者后续指示（2026-11-27，重置完成报告第 8 点）：要求解决两处遗留引用，已按此执行，覆盖研究重置指令的
  第三部分第 2 条（不改设计书）与第 6 条（`review_log.md`、`progress_migration.md` 保留不动）：
  - `docs/00-当前目标.md` §4 把交接文件拆成两行：常驻文件（`ledger.yaml`、`hypotheses_R1_R10.md`、`engine.md`、
    `decisions.md`、`review_log.md`、`RESET_DONE.md`、`progress_*.md`）与产出物（`rounds/<轮次>.md`、
    `short_report.md`、`candidates/`、`final/`、`shadow/`、`live/`，由对应阶段按需创建）；
  - `docs/10-可视化看板.md` §2 写明 `docs/research/rounds/*.md` 目录存在时读取、不存在时轮次结论列为空（与
    `src/trade/dashboard/app.py` 的 `is_dir()` 判断一致）；
  - `docs/13-研究框架.md` §10 注明 `docs/research/short_report.md` 由 X 轨运行时创建；
  - `docs/research/review_log.md`、`docs/research/progress_migration.md` 在开头各加一段说明：文中对 `rounds/` 与
    `progress_research.md` 的引用属于重置前记录，对应文件已删除，全文只在 git 历史中可查。历史正文一行未改。

## 2026-11-23 一次性准备（00_一次性准备_最先发这个.txt）

（保留与分支名、服务器代码同步方式、指令文件位置、归档清单、数据目录清理有关的第 1、2、3、5 小节与分支改名说明；原第 4、6 小节是代码文件删除与仓库规范改写记录，只在 git 历史中。）

### 1. 分支与 git

- 依据一次性准备任务指令授权自行决定：仓库实际开发分支名是 `devlop`（`origin/devlop`），远端不存在
  `develop`。指令中的“develop 分支”按实际分支 `devlop` 执行，不新建 `develop`，避免出现两条并行开发线。
- 准备前的未提交改动（`docs/rotation/decisions.md` 的修改与 `docs/rotation/progress_round2.md`、
  `docs/rotation/round2.md`、`scripts/rotation_grid_scan.py` 三个新文件）单独提交为 `chore: 准备前快照`，
  提交时排除 `指令/`（未跟踪）。`git pull --rebase origin devlop` 成功，没有需要合并的远端提交。
- 服务器 `~/trade` 不是 git 仓库（`git status` 报 `fatal: not a git repository`），因此无法 `git pull`；
  服务器代码同步按指令的备选方案用 `scripts/sync.ps1`（rsync/scp），并在完成报告中说明。

### 2. 指令文件

- 依据指令授权：`指令/` 下 7 个指令文件原为连字符文件名、放在 `指令/` 根下；`0-自动调度` 与本次任务都按
  `指令/自动多轮/` 加下划线文件名引用它们。已移动到 `指令/自动多轮/` 并改成指令中引用的名字
  （`00_一次性准备_最先发这个.txt`、`1_自动研究循环.txt`、`2_最终检验.txt`、`3_实盘工程与看板.txt`、
  `4_影子盘与上线评估.txt`、`5_实盘监控.txt`、`0_自动调度_每次发这个.txt`）。文件内容未改动。
- `指令/` 下没有其他旧指令文件夹（如第一轮、第二轮）或文件，无需删除。

### 3. 归档（全部用 `git mv`，保留历史）

移到 `docs/archive/`：

| 原路径 | 新路径 | 理由 |
| :--- | :--- | :--- |
| `docs/01-需求与范围.md` | `docs/archive/01-需求与范围.md` | 旧范围写的是只做多与分钟级模型 |
| `docs/04-特征与标签.md` | `docs/archive/04-特征与标签.md` | 分钟级特征与三重障碍标签，旧策略专用 |
| `docs/05-模型与训练.md` | `docs/archive/05-模型与训练.md` | PyTorch 分钟级模型，旧策略专用 |
| `docs/06-回测引擎.md` | `docs/archive/06-回测引擎.md` | 分钟级回测口径，与 1h 研究框架不同 |
| `docs/08-开发计划与验收.md` | `docs/archive/08-开发计划与验收.md` | 旧阶段 P0~P8 与闸门 G1~G6 |
| `docs/11-轮动策略.md` | `docs/archive/11-轮动策略.md` | 只做多轮动策略，已结束 |
| `docs/records.md` | `docs/archive/records.md` | 旧策略过程记录 |
| `docs/回测结果.md` | `docs/archive/回测结果.md` | 旧策略回测结果 |
| `docs/tasks.md` | `docs/archive/tasks.md` | 旧任务清单（先摘出 P5/P6 到 `docs/research/p5p6_backlog.md`） |
| `docs/rotation/`（9 个文件） | `docs/archive/rotation/` | 轮动策略的全部阶段与进度记录 |
| `universe_report.md`（仓库根） | `docs/archive/universe_report.md` | 旧选币快照报告 |

不存在的文件（指令中列为“若存在”）：`docs/12-*.md`、`docs/review.txt`、`docs/qa.txt`，无需处理。

### 5. data/ 与 artifacts/ 删除（按指令第 4.10 条清单）

删除条件：服务器剩余空间 8.4 GB < 15 GB，必须删除；本地剩余 44.2 GB ≥ 30 GB，仍按清单删除
`data/features/`、`data/labels/`（这两项目的是减少噪音；本地没有 `data/raw/`）。

服务器（`~/trade`，删除时无进程使用：`ps -ef` 无 python 交易/下载进程，`systemctl list-units` 只有系统服务，
tmux 会话 `trade` 只有一个空闲 bash）：

| 目录 | 文件数 | 大小 | 删除时间（UTC） |
| :--- | ---: | ---: | :--- |
| `data/bars/` | 2149 | 8.7 G | 2026-11-23 11:30 UTC 前后 |
| `data/bars_r0_15/` | 1904 | 7.7 G | 2026-11-23 11:35 UTC 前后 |
| `data/features/` | 238 | 4.9 G | 2026-11-23 11:30 UTC 前后 |
| `data/labels/` | 2372 | 256 M | 2026-11-23 11:30 UTC 前后 |
| `data/raw/` | 61324 | 4.3 G | 2026-11-23 11:30 UTC 前后 |
| `data/raw_r0_15/` | 0 | 8.0 K | 2026-11-23 11:30 UTC 前后 |
| `artifacts/cache/` | 1641 | 3.1 G | 2026-11-23 11:35 UTC 前后 |
| `artifacts/bench/` | 38 | 2.2 M | 2026-11-23 11:30 UTC 前后 |
| `artifacts/signals/` | 716 | 164 M | 2026-11-23 11:30 UTC 前后 |

- `artifacts/models/`、`artifacts/quality/` 在服务器上不存在。
- `data/bars_r0_15/` 与 `artifacts/cache/` 首次 `rm -rf` 遇到 `Permission denied`：这些文件属主是 `root`
  （此前用 `sudo systemd-run --scope` 运行过），改用 `sudo rm -rf` 后删除。服务器剩余空间 8.4 G → 38 G。
- 保留：`data/universe/`（440 K）、`data/daily/`（55 M）、`data/raw_ioc/`（81 M，不在指令清单内，未删）、
  `artifacts/live/`（5.9 G，其中 `book/` 盘口录制用于校准点差）、`artifacts/reports/`、`artifacts/costs/`、
  `artifacts/exchange_info/`、`artifacts/symbols_*.txt`。

本地：

| 目录 | 文件数 | 大小 | 删除时间（本地） |
| :--- | ---: | ---: | :--- |
| `data/features/` | 2142 | 48.85 G | 2026-11-23 19:33 CST |
| `data/labels/` | 2133 | 2.42 G | 2026-11-23 19:33 CST |

- 本地 `data/bars/`（8.29 G）按指令“空间充足时可保留”保留；本地没有 `data/raw/`、`data/bars_r0_15/`、
  `data/raw_r0_15/`，`artifacts/` 为空目录。本地剩余空间 44.2 G → 94 G。

依据使用者指示自行决定（2026-11-23，准备完成之后）：
分支名 `devlop` 是 `develop` 的拼写错误。已执行 `git branch -m devlop develop`，把本地分支改名为
`develop`、推送到 `origin/develop`，并删除远端拼写错误的分支 `origin/devlop`（`develop` 与 `devlop`
指向同一个提交，历史未改写）。AGENTS.md §2/§9、`.clinerules/00-core.md`、`docs/research/` 里的分支名
同步改为 `develop`；README 重写为当前体系的使用说明（调度用法、目录结构、文档入口、质量检查、数据与制品、
服务器与网络、分支与提交、安全与已知状态）。`docs/archive/tasks.md` 里的旧记录保持原样（归档文档不随代码改动更新）。


## 2026-11-23 实盘工程与看板（P5 / P6）

- 依据实盘工程任务指令授权自行决定：旧版 `src/trade/live/` 的分钟级模块（`engine.py`、`market_data.py`、`orders.py`、`reconcile.py`、`risk.py`、`bar_builder.py`）与现有测试保留不删，新增低频路径模块（`candidate` / `feed` / `targets` / `execution` / `stops` / `riskguard` / `killswitch`）。理由：删除旧模块必须同时删除 `tests/live/` 下大量既有测试，与 AGENTS.md §6 红线 11 冲突；新模块名与职责清晰，旧模块不再被新入口引用。代价是仓库保留一份历史实现，已在 engine.md 记录。
- 依据实盘工程任务指令授权自行决定：状态库沿用旧表（`orders` / `fills` / `positions` / `equity_snapshots` / `risk_state` / `events` / `scan_cycles` / `scan_state`）并新增引擎表。理由：看板旧接口与测试继续可用，引擎写入同一份数据，避免两套状态库。
- 依据实盘工程任务指令授权自行决定：paper 模式端点改为 `https://demo-fapi.binance.com`（服务器实测 ping 返回 200），保留 `endpoints_for("testnet")` 兼容旧测试；`credentials.build_client` 对 shadow 使用公开端点与假签名材料，并由 `ReadOnlyMarketClient` 拦截一切交易调用。
- 依据实盘工程任务指令授权自行决定：systemd 用两个模板区分内存上限（shadow / paper 400M，live 500M），live 实例名不带模式后缀（`trade-runner-live@<候选ID>`）；`trade.live.units.unit_name` 统一命名，kill_switch 与看门狗共用。
- 依据实盘工程任务指令授权自行决定：`LiveConfig` 新增 `engine` 节，全部字段带默认值，旧 `configs/live.yaml` 与 `tests/live/test_config.py` 不受影响；`configs/live.yaml` 保留 `model_dir` / `sizing` / `exits` 兼容字段但低频引擎不读取。
- 依据实盘工程任务指令授权自行决定：`load_universe_history` 只读取 `YYYY-MM.json`，忽略同目录的 `aliases.json` / `summary.json`（服务器目录实测包含这两个文件，按快照解析会抛错）。
- 发现但未修改：服务器 `data/universe_hist` 只到 `2026-07.json`，当前月份没有选币快照；引擎 `View.universe_symbols()` 会抛带上下文的 `KeyError`（符合红线 12），启动 shadow 前需补齐当月快照。
- 部署：服务器 `sudo -n` 可用，已安装单元并启动看板与看门狗；未创建任何交易实例（总账无候选）。看板 `curl` 返回 200，`/api/status` 显示 `live_available=false`。

## 2026-11-27 第三批补做的两项取舍

- 使用者决定：R1~R10 的 `max_positions` 截断按 docs/13 §3 第 6 条执行（多空交替、每侧至多 ⌊max/2⌋）。该规则对单边
  方向性策略同样生效，因此 R3 一次最多 5 个同向仓位；按文档执行，未另设例外（0 号调度第六部分 M4）。
- 使用者决定：中性策略被情景过滤成单边（`long_only` / `short_only`）时按 docs/13 §3 第 4 条“任一侧没有可成交目标
  时本次不开新仓”，两个情景对中性方向都保持空仓；方向性策略的 long_only / short_only 判定不受影响。

## 2026-11-27 X0 完成与 max_positions 截断记录的更正

- X0（`short_basket_baseline`，2 组，模式 B）已完成并判定 `reported_fail`：信号口径夏普 0.1243、
  净 −10.50%、复合月化 −0.2056%、最大回撤 48.86%、5 折 2 折为正、delay1 夏普 0.4317（> base + 0.30）、
  四档 500 USDT 净收益全为负。结论：无条件做空山寨篮子本身不赚钱（毛亏损 −1,005.52、资金费 +443.49、
  成本 488.09），且对执行时点高度敏感。数字与诊断见 `rounds/X0.md`。
- 复核发现本文件 2026-11-27“第三批补做的两项取舍”一节里 `max_positions` 的括注“每侧至多 ⌊max/2⌋”
  与当前规格不一致：`docs/13-研究框架.md` §3 第 6 条已写明“按多空交替顺序取到 `max_positions` 个，
  不先排满一侧，也不对每侧设固定对称上限”，代码 `trade.research.portfolio._truncate_alternating` 与
  该规格一致（D23 修复，`review_log.md` 2026-11-27 13:37 UTC 一节）。以 `docs/13` 与代码为准，
  该括注只作历史记录，不再作为规格引用；单边方向性策略因此可以持有到 `max_positions` 个同向仓位，
  R1~R10 重跑按当前规格执行。`max_positions` 的取值（10）未改，仍属使用者决定的风险包络。



## 2026-11-29 R1 判定（研究重置后第 4 轮）

- R1（`xs_momentum_ls`，中性，24 组 = 12 组参数 × {A, B}）在服务器 `HEAD = d1404f5` 上跑完
  （2026-11-28 15:19 ~ 22:02 UTC），结果与判定见 `rounds/R1.md`：信号口径年化夏普 −1.0573、净 −47.45%、
  5 折 1 折为正、四档 500 USDT 净收益均 < 0 → `failed`；`trials_used` 36 → 60。
- 依据自动研究循环指令授权自行决定：R1 不做第七部分第 6 条的一次修订。理由：与 a 款差 1.86 个夏普，
  多空两侧价差毛收益为负（−2,820.50）、h 款 2/5 折为正、4 个训练折的夏普为负，单一规则或单过滤条件
  无法翻转 9 项未通过项；把 6 组试验预算留给 R2 及后续方向。
- 会话开始的一致性检查：服务器 `EXPERIMENTS.log` 已有 R1 的 24 条 `kind=tuning`，而 `ledger.trials_used`
  仍为 36（上一会话在 R1 运行中结束）。按“以原始输出为准”补写判定并更新 `trials_used`，不属缺陷。
- 前置复核见 `review_log.md` 2026-11-29 00:32 UTC；§8 质量命令全部通过（唯一失败为本机无 CUDA 的既有
  `tests/models/test_dataset.py::test_pinned_cpu_placement`，未修改测试）。



- 前置复核（0 号调度第五部分）记录见 `review_log.md` 2026-11-28 09:52 UTC。新缺陷 D26（净敞口分布恒为 0）
  已登记并修复：`Engine.run_path` 每根 1h K 线收盘记录 `Σ 带方向名义 ÷ 权益`，路径末尾全部平仓后记 0；
  `docs/13` §7 增加“净敞口分布”规格一条；复现测试
  `tests/research/test_engine.py::test_净敞口分布按每根K线收盘记录`（修复前 failed、修复后 passed）。
  D26 只改记录型指标，不改交易、收益与判定数字，X0~X4 与 R3 的判定不受影响，R3 不因此重跑。
- 文档与原始输出不一致的两处（按第五部分第 5 条 a 款以原始输出为准修正）：`rounds/X1.md` 与
  `progress_research.md` 把网格的 `dropped`（含缺资金费、缺价格、单边为空等全部丢弃原因）当作 i 款的
  丢弃比例，i 款口径为 `dropped_min_notional`（X1 标准档 47.5%，全部原因 59.9%，两者都 > 25%，结论不变），
- R1 第一次运行（2026-11-28 08:59 UTC，服务器 `HEAD = b243098`）在 10:53 UTC 崩溃于
  `KeyError: 'YFIIUSDT'`：已登记并修复缺陷 D27（`review_log.md` 2026-11-28 10:55 UTC），
  R1 以 `HEAD = e90711e` 重新启动。崩溃前没有任何试验登记，`trials_used` 仍为 36。
  崩溃日志保留为 `artifacts/reports/R1_crash_20261128T1053Z.log`（移动，不删除）。

  两处已同时列出两个数；`progress_research.md` 的 X1 段原写“delay1 +3.87%”，原始输出为 delay1 年化夏普
  0.0387、净 −21.27%，已更正。
- 依据自动研究循环指令授权自行决定：R3 不做第七部分第 6 条的一次修订。理由：与 a 款差 0.98 个夏普，
  且 h 款 long_only（−18.75%）与 short_only（−36.76%）都亏、多空两侧毛收益同亏（−989.04 / −3,096.49），
  是信号方向本身不成立，不是换手、成本或单一过滤条件可解释的偏差；把试验预算留给后续方向。
- R3 判定 `failed`（仅 g 款通过），`trials_used` 20 → 36；数字来自服务器
  `artifacts/reports/R3/grid.json` 与 `EXPERIMENTS.log`，详见 `rounds/R3.md`。


- 依据自动研究循环指令授权自行决定：中性每日 β 调整遇到该时刻没有 K 线的仓位（停牌 / 断档）时跳过该仓位并计数 neutral_skipped，不回退价格、不换币；断档超过 24 小时仍由下架 / 断档规则按最后收盘价加惩罚强平（D28）。理由：1 号第五部分 B 第 6 条要求断档强制平仓，且不允许以崩溃代替处理；该仓位在该时刻无法成交，跳过不改变其它仓位与任何已作出的判定。

## 2026-11-29 R2 判定（研究重置后第 5 轮）

- R2（`funding_carry_ls`，中性，12 组 = 6 组参数 × {A, B}）在服务器 `HEAD = 4ac8cd0` 上跑完
  （2026-11-29 00:33 ~ 05:49 UTC），结果与判定见 `rounds/R2.md`：信号口径年化夏普 −0.7306、净 −40.10%、
  5 折 2 折为正、资金费净支出 −3,397.62、四档 500 USDT 净收益 −40.70% ~ −86.22% → `failed`；
  `trials_used` 60 → 72。
- 依据自动研究循环指令授权自行决定：R2 不做第七部分第 6 条的一次修订。理由：亏损主要来自多头腿
  （−5,641.35）与资金费反向支出（−3,397.62），都是方向定义本身的结果；改成只做空等价于 R11/R12 已登记的
  方向，不属于“改一条规则或加一个过滤条件”，单一过滤也无法同时修复两侧，故不消耗 6 组试验预算。
- 诊断细节（多头腿在下跌市承接刀口、每日配平导致 4,039 笔 `neutral_adjust` 出场、delay1 与 shuffle 都比 base
  更差）写入 `rounds/R2.md`，供后续方向设计参考（只引用全研究期结论）。
- 前置复核见 `review_log.md` 2026-11-29 06:05 UTC：代码未变化（沿用结论）、117 项可信度测试通过、
  服务器 `HEAD = 4ac8cd0` 与本地代码树一致、R2 数字逐值与 `R2/grid.json` 核对一致、试验登记 72 = 72。


## 2026-11-29 评审取舍：D29~D36 的修法与影响（使用者要求按评审结论修改）

- 为什么按“已持仓 + 新建”合计校验上限：`docs/13` §3 第 5、6 条与 `docs/00` §2 的限额描述的是组合整体，
  旧实现只统计本次新建仓位，20 个持仓、4.50 倍权益的最小复现已越过 3 倍总名义与 10 个持仓数。上限用已持仓的
  **入场名义**（与引擎的 `used_margin` 同一口径），只缩不放；已持仓自身越界时本次不开新仓，避免因一次调仓触发大额平仓。
- 为什么模式 B 的缩放要解一元二次方程：目标是把“已持仓 + 新建”的合计组合波动压到 `target_vol`，已持仓不可加，
  所以只能解出新建仓位的缩放系数；已持仓单独已达标时系数取 0（不开新仓）。方差沿用既有实现的**名义绝对值**口径
  （不区分多空符号），偏保守但避免在同一次修改里改变仓位的多空相关性处理。已持仓缺日线数据（停牌、刚下架）时不计入
  协方差并计入 `held_vol_missing`：抛出会让整轮崩溃（与 D28 同类），计数后写入报告符合红线 12 的“不得静默”。
- 为什么资金费只改结算价、不改扣减时点：扣减时点（决策前结算）与实盘一致；问题在价格取到 `ts` 那根的收盘价。
  改用 `open_time < ts` 的最后一根收盘价后，权益与风险判定只用已收盘数据，且与实盘按结算时刻价格结算的口径一致。
- 为什么模式 A 的止损亏损率改成两遍：平方根冲击依赖名义、名义又依赖亏损率，无法一次求解；先用最小滑点估名义、
  再用该名义重算亏损率与名义，两遍后误差小于 1e-4 量级，且不再只用 1bp。
- 为什么中性“目标只有一侧”要平掉另一侧：`docs/13` §3 第 4 条要求不得留下单边敞口；旧实现只在新仓一侧为空时返回空列表，
  已持仓的同侧目标仍在保留集合里，单边敞口会留到次日 00:00 的 β 检查。
- 为什么补选档指标：`docs/13` §7 选档条件 b、d 款直接读“1 年回撤 ≥ 80% 概率”和“实现年化波动”，
  旧输出里没有这两个字段，冻结时只能临时写脚本，违反“数字来自实际运行输出、同一口径”的要求。
- 为什么 X0 基准曲线要校验哈希：l 款要求与 X0 同一口径；旧实现手工读 JSON，代码或数据变化后会静默比较两条不同口径的曲线，
  现在改为哈希不一致即报错并提示重跑 X0。
- 影响与需使用者决定的事项：`code_hash` 覆盖 `src/trade/research/**`，本次修改后 `artifacts/reports/*/groups/` 的缓存
  全部失效（X0~X4、R3、R1、R2 共 72 次试验的组结果需要重跑才能复用）。按 0 号调度第五部分第 5 条 c 款，这六轮的
  `failed` 判定受口径影响；是否作废重跑由使用者决定——重跑会把同一批网格再登记一次试验（`trials_used` 从 72 起再增），
  并使后续 Deflated Sharpe 的试验基数变大。R4 在服务器上以 `HEAD = 227221a`（旧代码）运行，其结果属旧口径，
  不能与新代码的结果混用。以上均未由 Agent 自行作废判定。


## 2026-11-29 07:13 UTC 追加取舍：已持仓名义改用盯市价（D37）

- 为什么改：D29 修完后做修复前后对照（16 币中性、24h 调仓、20 天）仍出现 3.01 倍总名义，
  原因是已持仓按入场名义计入上限，调仓之间的盯市漂移不计入。改为按决策时刻已收盘价格重估
  （`open_time < ts` 的最后一根收盘价，红线 1），取不到价格时退回入场名义并计入 `mark_fallback`。
- 对照数据：修复前（`eb08136`）最大持仓 16、最大总名义 5.11 倍；修复后（`da22f17` + 本项）
  最大持仓 10、最大总名义 3.01 倍、`cap_breaches = {"total_notional": 456}`。
- 为什么保留轻微漂移而不加“每日强制减仓”：上限只在调仓时刻校验，两次调仓之间的盈亏会让比值
  略高于上限（上例 0.5%）。增加“每个 UTC 日按盯市比例减仓到上限以内”会改变所有策略的持仓路径，
  属于风控口径取舍（与红线 5 的包络语义相关），本次只把它变成可观测指标（`cap_breaches` /
  `cap_peak`）并写入报告，是否加这条规则由使用者决定。


## 2026-11-29 执行层审计（D38~D43）的取舍

- 为什么影子盘止损改为保存“止损价”而不是“距离”：研究引擎的 `Position.stop_price` 是价格，影子盘若保存距离，`_shadow_stop_checks` 无法区分“0.05 元的币”和“0.05 的止损距离”。修复点放在成交处（`_settle_shadow` 按决策时刻已收盘标记价格换算），`shadow_positions.sl` 的语义统一为“止损价”，与 `strategy_positions.sl` 及 `docs/07` §8 一致。
- 为什么影子盘成交/止损改用 `half_spread_for` 与 `View(open_time)`：红线 4 要求研究、影子盘、实盘共用同一执行口径；影子盘另写一份 bp 口径会系统性低估 tickSize 大的币（例如 tick 0.1、价格 100 时半价差 5bp 被写成 1bp），并用到成交后一根的波动/成交额（含未来 1 小时收益）。`_pending_shadow` 因此增加“目标名义”字段，滑点与 `planned.notional` 对齐。
- 为什么执行异常后补挂止损而不是直接放弃本笔：`ExecutionError` 可能发生在部分成交之后（post-only 已成交、IOC/市价失败），直接 `continue` 会留下无止损仓位，违反红线 7。补挂失败时立即平仓，且不吞异常（写事件、发告警）。
- 为什么 `_reduce` 要按剩余名义重估保证金：逐仓保证金随持仓数量变化，部分减仓会释放保证金；不重估会让后续强平把已释放部分计成损失，高估亏损。
- 为什么模式 A 不乘 `weight`：`docs/13` §3 第 1 条明确“权重固定为 1，不再叠加波动缩放”；只有 R8 会在模式 A 下给出 <1 的权重，而 R8 尚未运行，修改不影响既有判定。
- 为什么 `docs/07` 的停机顺序、止损基准、看门狗冷却改文档而不是改代码：代码（`killswitch.py` 与现有测试）已经符合红线 7 与研究口径；按原文档顺序（先撤条件单再平仓）会直接造成“有仓位无止损”。看门狗 24 小时冷却比文档的 1 小时更保守，保留实现并改文档。
- 未自行决定的事项：`D44`（实盘/影子盘是否改为保留已持仓名义）与 `D45`（影子盘是否补资金费、下架/断档强平与盘口记录）都会改变结果口径或状态库结构，列入 `review_log.md` 与完成报告，由使用者决定。

- D46：`_maybe_decide_and_execute` 在“反向先平旧仓”之后重算 `held` 与 `held_book`（盯市名义），已平掉的币不再进入组合层；复现测试 `test_模式B方向反转时不因已平仓的旧持仓缺少方向而报错`（修复前同 `ValueError`，修复后 16 小时路径正常）。


## 2026-11-29 执行层复核第二轮（D47~D53）的取舍

- 为什么平仓要先确认清零再撤止损：状态库与事件都无法证明市价单一定全部成交（薄盘、部分成交、拒单未生效），而“有仓位无止损”是红线 7 明确禁止的窗口；多一次持仓查询的代价远小于一次裸露持仓。代价是该币在残留持仓时会每小时重复告警与重试，由人工在币安 App 处理。
- 为什么已实现盈亏改成 `−下单方向`：reduceOnly 单的方向恒与持仓相反，用下单方向会让 paper / live 的已实现盈亏整体反号，而影子盘（`_apply_shadow_fill` 用持仓方向）是对的；两侧口径不一致会让影子盘 / 实盘一致性数据失去意义（红线 4）。
- 为什么把“挂止损异常”从 StopError 扩大到 Exception：`StopManager.ensure` 内部会先调 `place_algo_order`（网络超时抛 `ExchangeError`），只捕获 `StopError` 会让异常冒到主循环、进程退出，仓位在 systemd 重启前一直无止损。异常类型不同但处置相同（立即平仓并告警），因此统一捕获。
- 为什么让巡检也推进 R5~R8：研究引擎每小时 `risk_step`，影子盘与 paper / live 若只在调仓整点判定，24h 策略的回撤熔断最迟一天后才触发，等于把 R6 / R8 的阈值放大到“隔天”。`_patrol` 与 `_rebalance` 共用同一个 `_halt_and_flatten`，避免两处口径分叉。
- 为什么 D53 用“反解目标名义”而不是继续用 `上限 ÷ 净敞口`：后者只对“两侧等比缩小”成立；当日检查只能缩较重一侧，用该系数会把多头从 1.20 倍缩到 0.40 倍、净敞口从 +0.25 翻成 −0.47，比不调整更偏离中性并多付成本。反解式 `目标 = 另一侧 β 名义 + 上限 × 权益` 一步就落到上限上；比率调整会再推动 β，所以在比率步骤后再复检一次（两次都只缩不放，符合 §3 第 4 条）。
- 为什么 D50 的复现测试断言 `reason ∈ {R6, R8}`：同一权益同时越过日亏损熔断（8%）与峰值回撤（20%）时，`RiskGuard.on_equity` 按 R6 → R8 的顺序先触发 R6；断言两者之一即可验证“巡检推进了风控”，不把实现顺序写死成口径。
- 未自行决定的事项：D44（实盘 / 影子盘是否改为保留已持仓名义）、D45（影子盘是否补资金费、下架强平、逐仓强平）、D51（paper / live 的 R7 是否在上线评估前补做，需状态库字段与 docs/07 §10 变更）、D37 的“调仓之间盯市漂移不强制减仓”，以及既有判定是否作废重跑。

## 2026-11-29 收尾取舍：D44 / D45 / D51 与作废结果清理

- 为什么 D44 选“实盘改为保留已持仓名义”而不是“研究改成每次重算”：后者会改变所有已完成轮次的仓位路径，等于再作废一批试验；实盘侧只改组合层入参，研究数字不动，且与 `docs/13` §3 的“已持仓 + 新建”表述一致。已持仓名义按决策时刻已收盘价重估，取不到价格时抛错而不是用入场名义顶替（红线 12）。
- 为什么影子盘要补资金费与强平而不是继续当近似收益：上线评估看的是影子盘与研究的一致性（`docs/07` §7），缺资金费会系统性高估多头、低估空头的收益；逐仓强平与下架 / 断档强平决定尾部亏损，缺了会把最坏情况美化。资金费缺失沿用研究口径（7 天均值 → U(R) 中位数），两者都没有时只写事件、不按 0 计。
- 为什么 R7 用 `userTrades` 的 `realizedPnl - commission` 而不是用止损触发价估算：R7 判的是“连续亏损出场”，估算值可能把一个亏损出场算成盈利（滑点、部分成交），从而错误地重置计数；交易所成交明细是唯一可信来源，查不到时宁可只告警。
- 为什么 `_verify_stop` 字段缺失时只告警不擅自平仓：`openAlgoOrders` 的字段名只在 `docs/09` §3.2 的实测路径上确认过，尚未覆盖全部账户类型；字段缺失时平仓会造成真实损失，保留止损并告警是更小的风险。
- 为什么保留 `EXPERIMENTS.log`：它是 `trials_used` 与 Deflated Sharpe 的试验基数，删掉等于篡改多重检验负担；删除的只是可重算的结果文件（`groups/`、轮次 `grid.json`、`rounds/<轮次>.md` 等），重跑后由脚本与运行记录重新生成。
- 为什么连 `rounds/` 的判定文档也删（使用者要求）：它们记录的是已作废的判定（旧代码产出），留着会被当成当前口径的结论；数字已保留在总账 `result` 与 `EXPERIMENTS.log`，`git rm` 后历史仍可 `git show` 恢复。保留 `hypotheses_R1_R10.md`（预登记假设，是重跑的契约）、`rounds/{R4,R5}.md`（只有规格与网格、无结果）与 `progress_*.md`（过程记录）。
- 为什么先在 R4 运行时不删、等它跑完再删：删除正在写入的结果目录会破坏在跑任务（也可能留下半截文件），所以先只删除已停的 X0~X4、R1~R3 与 smoke；确认 R4 已在 2026-11-29 10:12 UTC 结束、进程退出后，按同一清单补删 `reports/R4`，并在总账把它的 12 次 `kind=tuning` 试验计入 `trials_used`（84）。
- 为什么 `_book_state` 的保证金诊断改成盯市：`docs/13` §3 第 6 条写的是“总名义 ÷ 杠杆”，且实际开仓上限本来就按盯市名义校验，两处不一致会让越界计数低估。
- 为什么把作废轮次改回 `pending` 而不把 `trials` 归零：状态只表示“待跑”，试验已经消耗过；归零会让 `trials_used` 与 Deflated Sharpe 的试验基数失真（红线 3）。改回 `pending` 只是让 0 号能按 ledger 顺序重新执行，重跑会继续累加（至多 168 次）。
- 为什么这次只改状态、不启动运行：使用者选择先只改状态、稍后自己发送 0 号；重跑会消耗试验预算并占用服务器数小时，属于使用者决定范围，不代为启动。
