# 6. Evaluation and Results

## 6.1 Accuracy of the analytical views

The full Olist snapshot contains 99,441 orders from 96,096 distinct buyers. Grouping by the persistent buyer identifier identified 2,997 buyers with repeat orders. The financial views retain all orders, including 775 with no item lines and one with no payment record. Across the snapshot, merchandise value was BRL 13,591,643.70 and freight was BRL 2,251,909.54. Their sum was BRL 15,843,553.24. Recorded payments, calculated independently from payment components, totalled BRL 16,008,872.12.

Of the orders, 2,961 had multiple payment components. On an order with two items and three payments, joining the two child tables on order ID would count each item three times and each payment twice. We quantified this effect on the 98,665 orders containing both kinds of record. Table 6.1 holds the order population constant. The direct-join equivalent was calculated from each order's observed item and payment counts. Aggregating the two child tables separately before joining them reconciled the views to their single-table baselines.

**Table 6.1. Effect of join multiplicity on matched orders (BRL).**

| Measure | Correct total | Direct-join equivalent | Overstatement |
|---|---:|---:|---:|
| Item prices plus freight | 15,843,409.78 | 16,566,543.85 | 4.56% |
| Recorded payments | 15,846,280.17 | 20,308,134.71 | 28.16% |

Health and beauty ranked first by merchandise value (BRL 1,258,681.34). Among complete months, November 2017 had the most orders (7,544), with 7,430 distinct buyers and BRL 1,179,143.77 in item prices plus freight. September 2016 and October 2018 cover partial months. [Figure 6.1. Category sales](figures/fig1_sales_ranking.png) · [Figure 6.2. Monthly trends](figures/fig2_monthly_trends.png)

Among 96,478 delivered orders, 96,470 had valid dates for punctuality and 89,936 arrived by the promised calendar day (93.23%). Purchase-to-delivery time averaged 12.56 days, with a median of 10.22. Handoff-to-delivery took the longest of the three component stages, averaging 9.33 days among 96,446 valid pairs. The approval-to-handoff mean used 95,112 pairs after excluding 16 missing and 1,350 reversed intervals. Of the 99,224 review–order associations, 57,328 received five stars. Reviewed on-time deliveries averaged 4.29 stars across 89,944 reviews; reviewed late deliveries averaged 2.27 across 6,409. These are descriptive differences between the reviewed groups. [Figure 6.3. Reviews and punctuality](figures/fig3_review_distribution.png) · [Figure 6.5. Delivery intervals](figures/fig5_delivery_duration.png)

## 6.2 Experimental design

We compared constraint indexes alone (E0), the seven additional schema indexes (E1), and E1 with a purchase-timestamp B-tree (E2). PostgreSQL 19.0 ran locally on an Apple M5 with 16 GB of memory. We refreshed table statistics after every configuration change. Six workloads each received three warmups and twenty timed executions per configuration, yielding 360 measured JSON plans. Ordered result hashes matched across all configurations. Table 6.2 reports median server execution time; planning time was measured separately. Quartiles and buffer counts appear in the [detailed results](evaluation_results.md).

**Table 6.2. Median execution time in milliseconds. Speedup uses E0 as the baseline.**

| Workload | E0 | E1 | E2 | E1 speedup | E2 speedup |
|---|---:|---:|---:|---:|---:|
| B1 · Buyer history | 4.6605 | 0.0110 | 0.0110 | 423.68× | 423.68× |
| B2 · Category sales | 6.1040 | 5.5155 | 5.5275 | 1.11× | 1.10× |
| B3 · Seller sales | 2.2995 | 0.0160 | 0.0170 | 143.72× | 135.26× |
| B4 · All-category ranking | 144.2135 | 140.8780 | 148.3165 | 1.02× | 0.97× |
| B5a · 2017 Q4 | 6.2175 | 6.3380 | 5.1155 | 0.98× | 1.22× |
| B5b · Black Friday week | 2.9370 | 2.9690 | 1.0815 | 0.99× | 2.72× |

## 6.3 RQ1. Effect of secondary indexes

The largest gains occurred when an index removed most of the work early in the plan. For the selected two-order buyer, PostgreSQL used the buyer-identity index, the customer–purchase index and then the payment primary key. Shared block accesses fell from 3,283 to 21. For the selected seller, a bitmap scan identified twelve item lines and reduced accesses from 2,303 to 16. These large ratios refer to warm, server-side execution. For B1 under E1, median planning alone took 0.0420 ms, compared with 0.0110 ms for execution.

B2 shows why a selective predicate on a single table need not accelerate the whole join substantially. The category index found 289 of 32,951 products, but PostgreSQL still scanned all 112,650 item lines for a hash join. B4 required every item line to rank 74 category groups. All configurations used sequential scans and two hash joins. Each recorded 2,738 shared accesses and an external merge sort with 1,184 temporary blocks read and 1,187 written at the median. The timestamp index played no part in this query. Its small timing differences across configurations provide no evidence of a better access path. [Figure 6.4. Query medians and interquartile ranges](figures/fig4_index_benchmark.png)

## 6.4 RQ2. Leading keys, qualifying rows and page accesses

In the composite B-tree on `(customer_id, order_purchase_timestamp)`, entries are ordered first by customer. B1 supplies that leading key. B5 filters dates across customers, so the requested dates span many separate customer ranges. E1 chose a sequential scan for both windows. E2 made the timestamps adjacent in index-key order, enabling a B+ tree range lookup across ordered leaf entries. PostgreSQL collected matching tuple locations in a bitmap and visited their heap pages to retrieve the delivery fields. Both windows used this plan in all twenty E2 measurements. [PostgreSQL documentation on multicolumn B-trees](https://www.postgresql.org/docs/19/indexes-multicolumn.html) · [Bitmap heap access](https://www.postgresql.org/docs/19/indexes-bitmap-scans.html)

The quarter matched 17,848 orders (17.95%). Its bitmap reached 1,808 heap pages and accessed 51 index blocks. Total shared accesses rose from 1,809 to 1,859, even as median time fell from 6.3380 to 5.1155 ms relative to E1. The week matched 3,439 orders (3.46%) across 1,555 heap pages. Including eleven index-block accesses, its total was 1,566, down 13.43%. Execution fell from 2.9690 to 1.0815 ms. The E2 gain over E1 was therefore 1.24× for the quarter and 2.75× for the week. Identifying fewer candidate rows can reduce predicate evaluation even when those rows occupy much of the heap. The narrower range also avoided more heap pages. Shared reads were zero in every measured execution, so Figure 6.6 describes logical accesses under warm caching. [Figure 6.6. Speedup and shared buffer accesses](figures/fig6_query_speedup.png)

## 6.5 Storage, maintenance and limits

Index storage across the ten tables rose from 67.05 MiB in E0 to 104.53 MiB in E1. The timestamp index added 2.14 MiB, bringing E2 to 106.67 MiB. It also adds an index entry for each new order and requires maintenance when an indexed purchase timestamp changes. Write latency was outside the measured workload. The timing evidence comes from one client, a fixed configuration order and two specified date ranges. It supports the timestamp index for repeated narrow-range reporting on this snapshot; it does not establish a universal selectivity threshold. After the experiment, the database returned to its original E1 index definitions and object identifiers, and all fourteen analytics tests passed.
