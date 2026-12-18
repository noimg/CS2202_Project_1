# 参考模拟器与手算

## Cache Lab 的前五条数据操作

对 yi.trace 取 s = 4、E = 1、b = 4。地址从低到高分别取 4 位块偏移、4 位组号和其余标记。空缓存启动，忽略指令，M 按先读后写处理。完整计数可与 results/reference/comparison.csv 中的同参数记录核对。

| 数据操作 | 组号 | 标记 | 组内变化 | 结果 |
|---|---:|---:|---|---|
| L 0x10,1 | 1 | 0 | 组 1 首次装入 0 | 未命中 |
| M 0x20,1 | 2 | 0 | 组 2 首次装入 0，写入相同块 | 未命中、命中 |
| L 0x22,1 | 2 | 0 | 与 0x20 同块 | 命中 |
| S 0x18,1 | 1 | 0 | 与 0x10 同块 | 命中 |
| L 0x110,1 | 1 | 1 | 驱逐 0，装入 1 | 未命中、驱逐 |

前五条记录是六次访问，命中三次、未命中三次、驱逐一次。再处理 L 0x210 与 M 0x12 后，完整结果为 4、5、3。独立 Python 入口可核对单级或同块大小的两级 LRU。在仓库根目录运行以下命令。

~~~sh
python3 src/cache.py -s 4 -E 1 -b 4 -t cachelab-handout/traces/yi.trace
python3 experiments/unpack.py
python3 src/cache.py -s 6 -E 8 -b 6 --l2 512 8 64 --mode split --json -t results/traces/gemm-MINI.trace
~~~

## GEMM 的计数口径

入门指南的全程试跑保留装载、初始化与收尾。这里按实验所用带标记二进制取整段，结果见 results/polyref/check.csv。相同二进制的标记内核放在 results/traces/gemm-MINI.trace。对于 S=64、E=8、B=64，整段数据访问命中 104,588、未命中 2,429、驱逐 1,917，内核命中 60,769、未命中 233、驱逐 0。程序执行阶段和冷启动位置不同。搜索统一使用后者。

另有 results/cachegrind-comparison.csv，针对 *全程* 的九项 Cachegrind 事件逐一回放。Cachegrind 对修改与跨行引用的计数口径见 protocol.md。以 GEMM MINI 为例，按 Cachegrind 的事件口径，D1 未命中 2,430。单级 csim-ref 只用起始地址，两者差 1 次。二级对照还需让取指和数据访问共享末级。

## 测试边界

- tests/test_cache.py 包括 M、跨块、无效参数、全相联影子、随机 LRU 和小型预取正反例。预取单测为理想化逻辑，不用于 AMAT 排名。
- tests/verify_cachelab.py 逐组对比官方 csim-ref、Python LRU 与原始存档。加 --short 跳过 long.trace 的 80 组。
- tests/verify_replay.py 比较同硬件两种策略的逐例计数与 AMAT。扩展复跑还核对 526 个实例的统计、置信区间及敏感性结果。
- 早期独立实现覆盖了 121 个策略对和 80 个附加边界案例。修复前后的记录分别见 [oracle-before.csv](../results/diagnostics/oracle-before.csv) 和 [oracle.csv](../results/oracle.csv)。两套引擎对相同行长的核对结果见 [overlap.json](../results/overlap.json)。
- 代码、实验与本文由 AI 辅助完成。成员须能独立说明每项判断。
