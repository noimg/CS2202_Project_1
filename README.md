# CS2202 P3 · 面积约束下的两级缓存设计

[项目报告（PDF）](report.pdf) · [报告原文](docs/report.md) · [答辩幻灯片](docs/CS2202_P3_Slides.pdf) · [交互演示](docs/Demo.html)

在 1.343251 mm² 的面积预算内，怎样搭配两级缓存，才能降低平均访存时间（AMAT）？本项目用 CACTI 估算缓存面积和查询延迟，再用模拟器回放程序的访存轨迹，比较不同配置。

主测选出的方案是 **2 KiB 的 L1 使用 BIP，128 KiB 的 L2 使用 MFU**。与两级都使用 LRU 相比，平均访存时间在主测中降低了 1.879%，在扩展测试中降低了 1.319%。

## 设计方案

两级缓存都采用两路组相联，关闭独立的受害者缓存。对照实验保持容量、行大小和查询延迟相同，只改变缓存如何保留和淘汰数据。

| 层级 | 容量 | 行大小 | 查询延迟 | 策略 |
| --- | ---: | ---: | ---: | --- |
| L1 | 2 KiB | 64 B | 0.209934 ns | BIP（双峰插入） |
| L2 | 128 KiB | 4096 B | 0.613210 ns | MFU（淘汰访问次数最多的行） |

- **基准 LRU** 在组满时淘汰最久没有访问的行。
- **L1 的 BIP** 在组内已有数据时，以 148/1024（约 14.45%）的概率优先保留新行。其余新行会优先被淘汰，除非再次命中。这样，连续读入一次性数据时，常用数据更容易留在缓存里。
- **L2 的 MFU** 只统计 L1 未命中后到达 L2 的访问。组满时淘汰访问次数最多的行，次数相同则按 LRU 处理。顺序扫描可能让一个大块在短时间内被多次访问。扫描结束后，淘汰它可以腾出空间，但如果程序还会反复访问它，性能就会下降。

## 实验结果

先用 8 个实例选择参数，再固定配置，用 30 个程序各两种输入规模做扩展测试。下表采用 100 ns 的主存延迟，各实例权重相同。AMAT 越低越好，降幅按两组 AMAT 均值计算。

| 测试集 | 双 LRU | BIP + MFU | 平均降幅 | 变快 / 持平 / 变慢 |
| --- | ---: | ---: | ---: | ---: |
| [主测（8 例）](tests/data/validation/paired-training.csv) | 0.285601 ns | 0.280234 ns | 1.879% | 4 / 1 / 3 |
| [扩展（60 例）](tests/data/validation/paired-new60.csv) | 0.384230 ns | 0.379163 ns | 1.319% | 33 / 6 / 21 |

扩展测试中有 21 例变慢。按程序分组重采样后，降幅的 [95% 区间](tests/data/validation/uncertainty.csv)为 −0.720% 至 +3.124%，包含零。因此，现有结果还不足以说明这套方案在其他程序上也能稳定提速。

[分层对照](tests/data/validation/summary.csv)还显示，固定 L1 的 BIP 参数后，把 L2 从 LRU 换成 MFU，主测 AMAT 从 0.281768 ns 降至 0.280234 ns，扩展测试却从 0.376072 ns 升至 0.379163 ns。可见，L2 使用 MFU 的收益取决于程序的访问方式。

## 复现实验

在 Linux x86-64 或 Windows 的 WSL Ubuntu 中准备 POSIX shell、Python 3.10 或更高版本（含标准库 lzma），以及支持 C11 和 pthread 的 GCC。仓库已包含压缩轨迹和硬件参数，运行时无需联网或安装第三方 Python 包。

从仓库根目录执行以下任一命令。

**只跑主测**

```sh
sh experiments/run.sh
```

脚本会编译 4 个 C 程序，运行 16 项测试和缓存策略检查，回放 8 条轨迹，并核对[主测原始数据](experiments/results.csv)中的 144 条记录。看到 `PASS training` 表示主测通过。

**跑主测和扩展测试**

```sh
sh experiments/run.sh --extended
```

扩展模式还会回放 60 条轨迹，核对 [1,020 条计数](tests/data/new.csv)，再结合 [466 个历史实例的存档计数](tests/data/historical.csv)复算统计结果。全部通过时，末尾会显示 `PASS new60` 和 `PASS all 526 program conditions`。

解压全部轨迹约需 629 MiB 空间。扩展测试默认使用两个工作线程，可在命令前加 `JOBS=1` 改为单线程。也可以用 `CC` 指定其他兼容编译器。

### 查看输出

脚本将生成文件写入 `reproductions/`。再次运行会更新生成的表格，保留仓库中的原始数据。

| 文件或目录 | 内容 |
| --- | --- |
| `paired-training.csv`、`paired-new60.csv` | 主测和扩展测试的逐例对比，最后一行为均值 |
| `recounters.csv`、`new.csv` | 主测和扩展测试重新回放得到的计数 |
| `scores.csv` | 6 种受害者缓存配置在 3 种主存延迟下的 AMAT |
| `validation/` | 扩展模式生成的分组汇总、重采样区间和参数敏感性分析 |

## 代码与测试

- [缓存策略](src/cache_model.h)实现 BIP、MFU 和 LRU。[对照程序](src/compare.c)在同一条轨迹上比较两种方案。
- [评分程序](src/score.py)根据回放计数计算 AMAT。[统计分析程序](src/classic_analysis.py)汇总各组结果并估计降幅区间。
- [测试目录](tests/)包含缓存、轨迹处理和回放测试。[实验数据](tests/data/)包含压缩轨迹、硬件参数和预期结果。

只检查基础缓存行为时，运行以下命令即可。

```sh
python3 tests/test_cache.py
```

如需用课程参考模拟器交叉检查，请将课程提供的 `cachelab-handout/` 放在仓库根目录，确保其中有 `csim-ref` 和 `traces/`，再运行 `python3 tests/verify_cachelab.py`。主测和扩展测试均无需课程包。

## 项目分工与 AI 使用说明

OpenAI Codex 参与了代码编写、C11 移植、测试、实验、分析和展示材料整理。成员分工、关键提示词和验证过程见[项目报告](docs/report.md)。
