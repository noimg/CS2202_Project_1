# 数据来源与可选复现步骤

从仓库根目录运行。主测和扩展回放只需 [README 中的命令](../README.md#在-linux-上复现)。下面的两项额外实验适用于持有课程原包的组员。课程材料的版本可通过 [SHA-256 清单](../experiments/materials-sha256.json) 核实。请在本地解压到仓库外的独立目录，保留原件。

## 复核面积和时间

Linux x86-64 需安装 make、g++ 和 Python 3.10 以上版本。将最后一个参数替换为课程 CACTI 解压后含 `cache.cfg` 的目录。

```sh
python3 experiments/verify_cacti.py /path/to/cacti-master
```

脚本验证课程 `cache.cfg` 的散列，在临时副本中编译 CACTI，保持原目录只读。配置、构建日志、每个点的输出及 `points.csv` 写入 `reproductions/cacti/`。比较时允许绝对误差 0.000001 ns 或 0.000001 mm²。

- 面积基准采用 45 nm、64 B 行和 8 路，L1d 为 32 KiB，L2 为 256 KiB。面积为 0.135041 + 1.208210 = 1.343251 mm²。可查阅 [L1d 日志](../results/repository-check/reference-L1.log) 和 [L2 日志](../results/repository-check/reference-L2.log)。
- 两个候选阵列共用 128 位端口。L1 使用 fast 模式，优化目标为延迟。L2 使用 normal 模式，沿用原模板 ED² 目标。各自的阵列参数见 [arrays.csv](../experiments/arrays.csv)。
- 全相联受害者缓存使用一个搜索端口，行长 64 B。CACTI 以相联度 0 表示全相联。面积和延迟见 [victim.csv](../experiments/victim.csv)。
- [九点复算结果](../results/repository-check/points.csv) 与 [运行日志](../results/repository-check/cacti.log) 来自本次 Linux 复核。控制器、传输和写回的额外开销另见报告第 16 页。此步骤不重新综合或布线。

## 重新采集主测轨迹

此步骤需要课程 PolyBench/C 4.2.1 beta、GCC、g++、nm、Valgrind 的 Lackey 和 Cachegrind。原始全程日志比压缩轨迹大得多。下面先采一个 GEMM MINI，在独立目录保留原始文件。将 `PB` 改成含 `utilities/` 的绝对路径。

```sh
set -eu
root="$PWD"
PB=/path/to/polybench-c-4.2.1-beta
test -f "$PB/utilities/polybench.c"
mkdir -p reproductions
sample=$(mktemp -d "$root/reproductions/collect.XXXXXX")
ln -s "$PB" "$sample/pb"
head -n 1 experiments/suite.txt > "$sample/suite.txt"
g++ -O2 -std=c++17 src/trace.cpp -o "$sample/trace"
(
  cd "$sample"
  OUT="$sample/raw" sh "$root/experiments/collect.sh"
  while read -r scale rel; do
    key="$(basename "$rel")-$scale"
    ./trace "raw/$key" "$key.trace" > "$key.events.csv"
    sha256sum "$key.trace"
  done < suite.txt
)
```

要采全 8 例，把上面带 `head` 的一行换成 `cp experiments/suite.txt "$sample/suite.txt"`。原实验分批采集。不同的工具链、可执行文件布局和栈地址会改变轨迹，另采的文件仅供检查，主表以锁定输入为准。

1. [采集脚本](../experiments/collect.sh) 在计时边界写入两个标记，编译前后各导出数组并用 `cmp` 核对。编译主参数为 GCC 11.2、`-O2 -g -fno-pie -no-pie`。
2. [轨迹提取程序](../src/trace.cpp) 仅把标记之间的数据流写入 `.trace`，另用整个进程的指令和数据流复核 Cachegrind。它要求原始日志带有正常退出标记。
3. `.events.csv` 依次给出内核数据记录、内核指令、跨块事件、修改事件，接着是 `Ir, I1mr, ILmr, Dr, D1mr, DLmr, Dw, D1mw, DLmw`，最后是仅处理数据时的末级未命中。核对同一运行的 `raw/<程序-规模>/cg.out` 中的事件名及汇总行。原始对照见 [全程记录](../results/cachegrind-comparison.csv)。
4. 新增两档使用预先固定的规模，具体参数、命令及采样摘要见 [V2](../results/classic-v2/collection.lock.json)、[V7](../results/classic-v7/collection.lock.json)。上述主测采集示例不生成 V2、V7 的自定义输入。

## 生成含贡献声明的本地报告

公开 `report.pdf` 已标明第 1 组。第 1 页为真实贡献声明的待填表，第 2 页保留实际实验时间线，第 3–6 页为 AI 使用记录。按课程要求，三位成员需要分别核实姓名、学号、负责范围、具体工作、百分比、本人确认、各章主笔与各阶段的计划日期和负责人。

1. 在本地把 `docs/team.template.json` 复制成 `docs/team.json`。填写 `members`、`authors`、`phases` 和 `planned_dates`。贡献百分比使用数值，合计 100。计划日期使用月/日格式。只有当事人已确认时才将其 `confirmed` 改成 `true`。
2. 生成报告需 Python、[列出的依赖](requirements.txt) 以及中文和等宽字体。默认使用 Windows 的微软雅黑和 Consolas。其他环境可将 `P3_FONT_R`、`P3_FONT_B`、`P3_FONT_M`、`P3_FONT_MB` 分别指向中文常规、中文粗体、等宽常规、等宽粗体的本地 TrueType 文件。已有 PDF 的阅读和实验复现不需要这些依赖。

```sh
python -m pip install -r docs/requirements.txt
python docs/build_report.py
```

3. 核对 `reproductions/report.pdf` 中的分工、数据、布局和签名。脚本不会覆盖根目录的公开版。Git 默认忽略个人填写版 `docs/team.json` 和生成目录 `reproductions/`。请保留这种设置，避免学号等个人信息进入公开历史。
