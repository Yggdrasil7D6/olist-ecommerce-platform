# M4 个人演示稿 · 55 秒

录制前启动 PostgreSQL、FastAPI 和 Vite，并把三个页面各走一遍。在浏览器中提前打开商品目录，准备好买家 ID `0aadc1d26d1c8b88a52c39a533ccea93`。订单 ID `ca0400dec2c292340c373e63b1c2c597` 用于镜头核对。 [应用启动说明](../../README.md#start-the-application)

## 00:00–00:12 · 商品目录

**画面**　打开 Products，选择 `bed bath table`，填入最低价 `50`、最高价 `100`，点击 **Apply filters**，停留在商品和价格列。

**中文**　“商品目录支持类目、关键词和价格筛选。这里选择床浴家居，价格设为 50 到 100 雷亚尔。页面显示最低历史成交价，运费另计。”

**English**　“The catalog filters by category, keyword and price. Here I select bed bath table and enter fifty to one hundred reais. Prices show the lowest recorded item price, excluding freight.”

## 00:12–00:32 · 订单查询和详情

**画面**　点击 Orders，粘贴买家 ID 后点击 **Find orders**。先停留在两笔订单上，再打开预选订单，依次滚动到 Items、Payments、Reviews。

**中文**　“用同一个买家 ID 可以找到这位客户的两笔订单。打开其中一笔，我们看到四条商品明细、两笔支付和一条评论。接口分别读取这三组记录，保留每组原有的条数。”

**English**　“One buyer ID retrieves both orders for this customer. This order contains four items, two payments and one review. The API reads each collection separately, preserving its original row count.”

## 00:32–00:50 · 分析页

**画面**　点击 Analytics，停留在 99,441 笔订单的汇总。找到 Monthly trends，把 Measure 从 **Orders** 切到 **Recorded payments**，再点一个月份查看数值。若录制前的走查发现交互异常，先修复并重新验收。

**中文**　“分析页通过 M5 的数据库视图读取完整快照，共 99,441 笔订单。我可以把同一个月度图从订单数切换成记录支付金额，再点击某个月查看具体数值。”

**English**　“The dashboard reads M5’s database views for all 99,441 orders. I can switch the monthly chart from order counts to recorded payments, then select a month to see its value.”

## 00:50–00:55 · 收尾

**画面**　停留在 Analytics，结束录制。

**中文**　“以上是我的 M4 演示，谢谢。”

**English**　“That concludes my M4 demo. Thank you.”
