# CS2202 · P3 设计存储层次

2026 秋季第 1 组。固定芯片面积和访存轨迹后，L1 用 BIP、L2 用 MFU，能比两级都用 LRU 少等多久？

[项目报告](report.pdf) · [答辩幻灯片](CS2202_P3_Slides.pdf) · [可编辑 PPT](CS2202_P3_Slides.pptx) · [交互演示](Demo.html) · [逐页讲稿](docs/逐页讲稿.md) · [模型参数](experiments/model.json)

演示可离线运行。下载 `Demo.html`，用浏览器打开，选「L2 淘汰」并点击「下一步」，观察同一条访存序列在两套规则下换出哪个块。GitHub 文件页只显示源码。

## 同一硬件上的实测结果

| 样本 | 两级 LRU 平均 AMAT | BIP + MFU 平均 AMAT | 平均降幅 | 胜 / 平 / 负 |
| --- | ---: | ---: | ---: | ---: |
| [主测 8 例](experiments/validation/paired-training.csv) | 0.285601 ns | 0.280234 ns | 1.879% | 4 / 1 / 3 |
| [新增 60 例](experiments/validation/paired-new60.csv) | 0.384230 ns | 0.379163 ns | 1.319% | 33 / 6 / 21 |

主测包括 GEMM、ATAX、Jacobi-2D 和 Nussinov 的 MINI、SMALL 两档。按主测等权 AMAT，BIP + MFU 是已测试经典配置中表现最好的方案。选定参数后，另用 30 个 PolyBench 内核各两档新规模检验。按内核成组重采样 20,000 次，新增样本的 [95% 区间](experiments/validation/uncertainty.csv) 为 −0.720% 至 +3.124%，包含零。部分程序会变慢，平均优势能否推广到其他负载仍不确定。

| 层次 | 容量 | 组 × 路 × 块大小 | 规则 | CACTI 访问延迟 |
| --- | ---: | --- | --- | ---: |
| L1 数据缓存 | 2 KiB | 16 × 2 × 64 B | BIP，148/1024 的概率将新行置于最近使用端，其余置于最久未使用端 | 0.209934 ns |
| L2 数据缓存 | 128 KiB | 16 × 2 × 4 KiB | MFU，优先换出计数最高的行，同频时按 LRU | 0.613210 ns |

两级各有 2 个 bank，写分配，非强制包含。两级 LRU 复用相同的容量、路数、块大小、阵列时延和输入顺序。CACTI 以 45 nm 建模，参考面积上限为 1.343251 mm²，所选两级阵列为 0.517855 mm²。课程要求的增强采用受害者缓存，2、4、8、16、32 行均计入查询延迟和面积，在主测中都增加了 AMAT，最终关闭。

主表的时间单位为 ns。每次一级访问的平均代价为

```text
AMAT = t1 + (Nv × tv + N2 × t2 + M2 × Tmem) / N1
```

`N1` 是一级访问数，`Nv` 是受害者缓存查询数，`N2` 和 `M2` 是二级实际访问数和未命中数。关闭增强时 `Nv = 0`。主存额外等待取 100 ns，另测 50 和 150 ns。随机策略先对三个种子求均值，再对实例等权平均。降幅为 `100% × (1 − 设计均值 / LRU 均值)`。主表只计阵列和主存时间。[控制器成本估算](experiments/cost.csv) 另列，尚未验证两套策略在独立布线后的相对收益。

## 在 Linux 上复现

在仓库根目录执行。已验证的环境为 Linux x86-64、Python 3.10.4 和 GCC 11.2。需要 Python 3.10 或更新版（含标准库 `lzma`）、支持 C11 与 pthread 的 C 编译器、POSIX shell 和 `sha256sum`。主测和扩展均可离线运行。默认使用 gcc，可通过环境变量 CC 指定其他兼容的 C 编译器。仅单独重建课程提供的 CACTI 工具需要 g++。

```sh
sha256sum -c SHA256SUMS
sh experiments/run.sh
```

主测先编译 4 个 C11 程序，运行 16 项测试和策略手算检查，再解压校验 8 条轨迹并逐字段核对 144 条记录。输出包括两级 3C 分解、驱逐、交换，以及 6 种受害者缓存配置与 3 种主存延迟组成的 18 个 AMAT 点。

```sh
sh experiments/run.sh --extended
```

扩展命令包含主测。它会核对全部 68 条轨迹、1,020 条新增计数、同硬件逐例对照和 526 个实验实例的统计结果。解压后的轨迹约 629 MiB，存放在各自的 `results/**/traces/` 目录。可用 `JOBS=1 sh experiments/run.sh --extended` 限制并行度。新生成的程序和表格放在 `reproductions/`，不会覆盖归档 CSV。若同名轨迹散列不一致，脚本会停止并指出文件。

```sh
python3 tests/verify_cachelab.py --short
python3 tests/verify_cachelab.py
```

上面两条命令任选一条。第一条对拍 320 组，第二条包含 `long.trace` 的 80 组，共 400 组。程序将仓库已有的 `csim-ref` 复制到临时目录执行，比较参考程序、Python 模拟器和归档计数。可从 [yi.trace 手算](docs/getting-started.md) 入手。

## C11 源码与测试

[共享规则](src/cache_model.h) 实现轨迹读取、每组独立的随机数状态以及 BIP、MFU 和 LRU。[主测程序](src/classic.c) 统计两级 3C 未命中并模拟受害者缓存。[配对程序](src/compare.c) 用相同地址流计算两种策略的 AMAT。[扩展程序](src/classic_check.c) 使用 pthread 并行运行独立轨迹，按清单顺序输出。[采样程序](src/trace.c) 提取内核访存并核对全程事件。

[回放测试](tests/test_replays.py) 覆盖跨行、修改操作、替换顺序、受害者缓存、单线程与多线程一致性。[采样测试](tests/test_trace.py) 检查标记、全程统计和无效输入。[Linux 复跑日志](results/repository-check/c11-extended.log) 记录本次转换后的结果。

采样锁、原始运行日志及早期演示稿记录实验当时的实现。原文件名中的 .cpp 对应现在的 .c，策略函数集中在 cache_model.h。复现当前版本请使用上面的命令和仓库根目录的校验清单。

## 核验课程要求

| 内容 | 代码与数据 |
| --- | --- |
| 可配置 LRU、写分配、逐级 3C | [Python 模拟器](src/cache.py)、[边界测试](tests/test_cache.py)、[400 组对拍](results/reference/comparison.csv)、[Cachegrind 全程交叉验证](results/cachegrind-comparison.csv) |
| 两级设计与增强 | [主模拟器](src/classic.c)、[主测原始计数](experiments/results.csv)、[按程序的 3C 分解](experiments/final-3c.csv)、[受害者缓存](experiments/victim.csv) |
| 面积与延迟 | [阵列参数及日志位置](experiments/arrays.csv)、[容量与路数](experiments/geometry.csv)、[筛选记录与下界](experiments/screen/)、[CACTI 复核](experiments/verify_cacti.py) |
| 同硬件比较与敏感性 | [配对模拟器](src/compare.c)、[扩展模拟器](src/classic_check.c)、[历史计数](experiments/historical.csv)、[新增计数](experiments/new.csv)、[分组汇总](experiments/validation/summary.csv)、[反例与逐例结果](experiments/validation/programs.csv) |
| 数据来源与复核 | [冻结验证方案](docs/classic-holdout.md)、[轨迹清单](experiments/traces.csv)、[课程原包散列](experiments/materials-sha256.json)、[独立复跑日志](results/repository-check/)、[可选采样与物理建模](docs/reproduction.md) |

归档包含 466 个历史实例和 60 个新增实例，共 526 行实例、514 个不同的轨迹散列。提供主测 8 条和新增 60 条的无损压缩原轨迹。其余历史实例从已存计数复算。复现脚本不重新遍历早期全部候选，也不把历史实例当作新的独立检验。完整的筛选、反例和限制见报告第 12–17 页。

## 课程说明与署名

OpenAI Codex 参与了代码编写、C11 移植、测试、实验、分析和展示材料整理。报告第 3–6 页列出七条关键提示词及验证记录，末页列明工具与参考资料。课程答辩问答环节禁用 AI。

公开版为第 1 组研究稿。真实姓名、学号、贡献百分比与本人确认、章节主笔、原计划日期及阶段负责人待成员据实核实。按[本地生成说明](docs/reproduction.md#生成含贡献声明的本地报告)填写，不要把个人学号和确认信息推送到公开仓库。仓库记录本次整理和上传，早期本机实验的时间线见报告第 2 页。
