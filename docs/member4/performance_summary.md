# PostgreSQL 性能评估汇总

M5 在 2026 年 12 月 1 日的记录中使用 PostgreSQL 19.0 和完整 Olist v2 数据，共 99,441 笔订单。每项查询在每种索引配置下预热 3 次，正式测量 20 次。六项查询共得到 360 份正式执行计划，三组的查询结果一致。下文的时间均为 `EXPLAIN ANALYZE` 记录的数据库执行时间中位数，单位为毫秒。 [M5 实验协议](../member5/experiment_protocol.md) · [原始汇总](../member5/results/benchmark_summary.csv)

- **E0** 保留 10 个主键索引和评论复合唯一约束的索引。
- **E1** 在 E0 上增加 M1 定义的 7 个二级索引，代表项目原有配置。
- **E2** 在 E1 上增加 `orders(order_purchase_timestamp)` 单列 B-tree 索引。测量后数据库恢复至 E1。 [实验结果及恢复记录](../member5/evaluation_results.md)

## 主要结果

- **定点查询收益最大。** E1 将指定买家的订单历史查询 B1 从 **4.6605 ms** 降至 **0.0110 ms**，共享缓冲块访问由 **3,283** 降至 **21**。指定卖家查询 B3 从 **2.2995 ms** 降至 **0.0160 ms**。两条查询在索引扫描后只需处理少量匹配记录。 [实验结果](../member5/evaluation_results.md)
- **全量聚合继续扫描明细。** 全类目排行 B4 的 E0、E1、E2 中位数分别为 **144.2135、140.8780 和 148.3165 ms**。三组均扫描全部 112,650 条订单项，使用相同的扫描和连接路径，共享缓冲块访问的中位数均为 **2,738**。 [B4 执行计划](../member5/results/plans/E1_B4.json)
- **时间索引对较窄的查询窗口收益更大。** 相比 E1，E2 将 2017 年第四季度查询 B5a 从 **6.3380 ms** 降至 **5.1155 ms**，即 **1.24×**。黑五周查询 B5b 从 **2.9690 ms** 降至 **1.0815 ms**，即 **2.75×**。黑五周匹配 3.46% 的订单，共享缓冲块访问由 1,809 降至 1,566。新增时间索引占 **2.14 MiB**。 [时间窗口结果](../member5/evaluation_results.md) · [黑五周执行计划](../member5/results/plans/E2_B5b.json)

这些测量来自单客户端和预热缓存。共享缓冲块统计反映逻辑访问。API 响应时间、物理磁盘读取收益及写入成本不在本次测量范围内。 [M5 实验协议](../member5/experiment_protocol.md)

## 报告和视频用图

**主图使用图 4。** 点表示执行时间中位数，误差线覆盖第 25 至第 75 百分位。B1 的现有索引收益、B4 的全表扫描、B5b 的时间索引收益可以用同一张图讲清楚。

![M5 图 4。六项工作负载在 E0、E1、E2 下的数据库执行时间中位数与四分位间距](../member5/figures/fig4_index_benchmark.png)

**补充使用图 6。** 图中速度比统一以 E0 为基线，所以 B5b 的 E2 点标为 **2.72×**。单独比较新增时间索引的增量收益时，用 `E1 ÷ E2` 得到 **2.75×**。

![M5 图 6。E1 和 E2 相对 E0 的执行速度比及共享缓冲块访问变化](../member5/figures/fig6_query_speedup.png)

## 可并入英文报告的摘要

On the full Olist snapshot, the seven schema indexes reduced median execution time for the selected buyer-history query from 4.6605 ms to 0.0110 ms. The all-category ranking continued to scan all 112,650 order lines under all three index configurations. Adding an index on `orders(order_purchase_timestamp)` reduced median execution for the Black Friday week from 2.9690 ms to 1.0815 ms, a 2.75-fold speedup over the seven-index configuration. The corresponding quarter-wide query achieved a 1.24-fold speedup. These medians summarize twenty warm, single-client PostgreSQL executions per query and configuration. [M5 evaluation and results](../member5/report_section.md)
