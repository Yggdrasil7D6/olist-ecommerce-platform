# M4 读取接口与页面交接

M4 的商品目录、订单查询和 Analytics 共用 FastAPI 入口 `backend.main:app`。前端用 `/api/` 调用后端，由 Vite 在本地转发。启动 API 前，把 `PGDATABASE` 指向完成导入的数据库，并执行 `db/analytics_views.sql` 来启用分析页。 [启动说明](../../README.md#start-the-application)

## M3 写入联调

- M3 从本次 M4 PR 的代码开始适配写入模块。M4 PR 合并后，使用最新的 `main`。由 M3 在 `backend/main.py` 将自己的写入路由注册到现有 `app`。写入入口为 `POST /reviews` 与 `POST /orders/{order_id}/payments`，使用同一套 `PGHOST`、`PGPORT`、`PGUSER` 和 `PGDATABASE` 连接设置。
- 写入服务使用读写连接并管理自己的事务。M4 的 `backend.database.read_cursor()` 开启只读事务。写入提交后，重新查 `GET /orders/{order_id}` 应返回新增的历史记录。失败和回滚的测试使用专用演示库，保留原始分析基准库。
- M3 完成适配和写入验证后，在群里同步可联调的版本、成功写入的样例以及失败回滚的检查结果，供 M6 复验。

## M6 读取验收用例

- **商品目录。** 选择 `bed bath table`、关键词 `bed bath` 和 `50–100` BRL，检查返回商品的类目、价格和翻页。源数据核对得到 1,113 个匹配商品。试一次最低价大于最高价，页面应提示修正。
- **订单查询。** 买家 `0aadc1d26d1c8b88a52c39a533ccea93` 应返回两笔订单。选择 `ca0400dec2c292340c373e63b1c2c597` 后，应看到 4 条商品明细、2 笔支付和 1 条评论。未知买家返回空列表，未知订单返回 HTTP 404。接口参数名为 `customer_unique_id`。
- **分析页。** 完整快照应显示 99,441 笔订单和 BRL 16,008,872.12 的记录支付。将 Monthly trends 的 **Measure** 从 **Orders** 切换到 **Recorded payments**，选择 **Nov 2017**，核对月份与金额标签。再切换类目、卖家和买家排行，检查各榜单是否更新。

这些数值针对导入后尚未追加模拟写入的 Olist v2 完整快照。API 字段和查询参数可以从本地 OpenAPI 文档查看。 [API 文档](http://127.0.0.1:8000/docs) · [M5 分析口径](../member5/analytics_design.md)

M4 已用 Chromium 在完整快照上走查过这三条路径，验证了筛选、翻页、订单明细和分析图交互。分析页还通过了 375 像素视口的布局检查。M3 写入合并后，M6 可沿用这些用例做集成回归。
