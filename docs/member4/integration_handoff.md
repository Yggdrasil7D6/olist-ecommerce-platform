# M4 读取接口与页面交接

M4 的商品目录、订单查询和 Analytics 共用 FastAPI 入口 `backend.main:app`。前端用 `/api/` 调用后端，由 Vite 在本地转发。启动 API 前，把 `PGDATABASE` 指向完成导入的数据库，并执行 `db/analytics_views.sql` 来启用分析页。 [启动说明](../../README.md#start-the-application)

## 后端接入方式

- 应用入口是 `backend.main:app`。其他 FastAPI 路由可以在 `backend/main.py` 中通过 `app.include_router(router)` 接入。开发环境下，Vite 转发请求时会去掉 `/api` 前缀。
- 各模块共用 `PGHOST`、`PGPORT`、`PGUSER` 和 `PGDATABASE`。M4 的 `backend.database.read_cursor()` 提供只读事务，写入模块使用自己的读写连接。
- `GET /orders/{order_id}` 从当前数据库读取该订单的商品明细、支付和评论。支付或评论写入提交后，重新查询即可看到新增记录。

## M6 读取验收用例

- **商品目录。** 选择 `bed bath table`、关键词 `bed bath` 和 `50–100` BRL，检查返回商品的类目、价格和翻页。源数据核对得到 1,113 个匹配商品。试一次最低价大于最高价，页面应提示修正。
- **订单查询。** 买家 `0aadc1d26d1c8b88a52c39a533ccea93` 应返回两笔订单。选择 `ca0400dec2c292340c373e63b1c2c597` 后，应看到 4 条商品明细、2 笔支付和 1 条评论。未知买家返回空列表，未知订单返回 HTTP 404。接口参数名为 `customer_unique_id`。
- **分析页。** 完整快照应显示 99,441 笔订单和 BRL 16,008,872.12 的记录支付。将 Monthly trends 的 **Measure** 从 **Orders** 切换到 **Recorded payments**，选择 **Nov 2017**，核对月份与金额标签。再切换类目、卖家和买家排行，检查各榜单是否更新。

这些数值针对导入后尚未追加模拟写入的 Olist v2 完整快照。API 字段和查询参数可以从本地 OpenAPI 文档查看。 [API 文档](http://127.0.0.1:8000/docs) · [M5 分析口径](../member5/analytics_design.md)

M4 已用 Chromium 在完整快照上走查过这三条路径，验证了筛选、翻页、订单明细和分析图交互。分析页还通过了 375 像素视口的布局检查。M3 写入合并后，M6 可沿用这些用例做集成回归。
