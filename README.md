# CS2202 · P3 设计存储层次

[项目报告](report.pdf) · [答辩幻灯片](slides.pdf) · [主测原始数据](experiments/results.csv)

在相同容量和访问延迟下，将两级 LRU 与 L1 BIP、L2 MFU 组合进行比较。8 个主测实例的平均访问时间从 0.285601 ns 降至 0.280234 ns，降幅为 1.879%。新增 60 个实例的平均降幅为 1.319%，按内核重采样得到的 95% 区间为 −0.720% 至 +3.124%，包含零。

## 环境与构建

在 Linux x86-64 或 Windows 的 WSL Ubuntu 中使用 POSIX shell、Python 3.10 及以上版本（含标准库 lzma）和支持 C11、pthread 的 GCC。无需联网或安装第三方 Python 包。以下命令均从项目根目录运行。

## 一键复现

```sh
sh experiments/run.sh
```

脚本自动编译四个 C 程序、运行 16 项测试和策略检查、校验并回放 8 条压缩轨迹，然后与 experiments/results.csv 中的 144 条原始记录逐字段比较。可用 CC 指定其他兼容编译器。

运行完整实验时使用以下命令，已包含主测。

```sh
sh experiments/run.sh --extended
```

扩展模式另回放 60 条新轨迹，核对 1,020 条计数，再结合 466 个历史实例的存档计数复算统计结果。解压全部轨迹需要约 629 MiB 空间。默认使用两个工作线程，可在命令前加 JOBS=1。

所有生成文件都放在 reproductions/。recounters.csv 保存主测计数，scores.csv 给出 6 种受害者缓存配置在 3 种主存延迟下的平均访问时间，paired-training.csv 给出同硬件逐例对照。扩展结果另见 paired-new60.csv 和 validation/。再次运行会更新生成的表格，保留归档原始数据。

## 源码和测试

src/ 包含缓存模拟器、轨迹处理与统计分析程序。tests/ 包含正确性和边界测试。tests/data/ 保存压缩轨迹、硬件参数、预期结果和按原项目手算说明重建的 yi.trace。

单独运行 Python 缓存测试可执行以下命令。

```sh
python3 tests/test_cache.py
```

可选的 tests/verify_cachelab.py 需要另行在根目录放置课程提供的 cachelab-handout/（含 csim-ref 和 traces/）。主测与扩展实验均无需该课程包。

## 署名

OpenAI Codex 参与了代码编写、C11 移植、测试、实验、分析和展示材料整理。报告第 3–6 页列出关键提示词及验证记录。现有报告为第 1 组研究稿，成员身份、贡献及确认信息仍需团队核实。
