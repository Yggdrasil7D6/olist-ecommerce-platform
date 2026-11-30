# Member 1 操作指南

## 1 · 解压并找到文件

右键 ZIP → 全部解压。打开解压后的目录，直到同时看到 db 和 docs。db 中有两个 SQL 文件，docs/member1 中有 ERD、英文报告、实测记录和本指南。报告可直接交给负责整合的同学。

## 2 · 在 Windows 自己验证

打开 PostgreSQL 附带的 pgAdmin，连接本机服务器。右键 Databases → Create → Database，给新空库命名为 olist_m1_test。选中该库，右键 → Query Tool，通过打开文件按钮加载 db/schema.sql，执行整个文件。成功后右键 Schemas → public → Tables，选择 Refresh。应看到 10 张表。再次测试建库时用另一个新空库。

在同一数据库新开 Query Tool，加载 db/schema_tests.sql 并执行整个文件。切换到 Messages，核对 7 条 PASS 和最后的 ROLLBACK。6 条是反例，第 7 条汇总正例。回滚会清除测试行，自动编号允许有间隔。以下查询应分别得到 10、8、0：

~~~sql
SELECT count(*) FROM information_schema.tables
WHERE table_schema='public' AND table_type='BASE TABLE';
SELECT count(*) FROM public.order_statuses;
SELECT count(*) FROM public.orders WHERE order_id IN ('m1-o1','m1-o2');
~~~

也可以在已配置 PostgreSQL 命令行的 VS Code 终端，从项目根目录运行：

~~~powershell
createdb -U postgres olist_m1_test
psql -X -v ON_ERROR_STOP=1 -U postgres -d olist_m1_test -f db/schema.sql
psql -X -v ON_ERROR_STOP=1 -U postgres -d olist_m1_test -f db/schema_tests.sql
~~~

创建数据库只需一次。若 Windows 找不到 psql，可直接用上述 pgAdmin 步骤。ERD 在 https://app.diagrams.net 选择 Device → Open Existing Diagram，再打开 docs/member1/olist.drawio。双击表框可改字段；改动后同步更新 schema.sql。需要插入小组 PDF 时可在 File → Export as 中选择 PDF。

## 3 · 上传到已有的小组 GitHub 仓库

1. 接受组长发来的协作者邀请。在小组仓库页面点绿色 Code → HTTPS，复制地址。先确认页面显示的是本组仓库。
2. 打开 VS Code，按 Ctrl+Shift+P，输入 Git: Clone，粘贴仓库地址，选本机保存位置，克隆结束后点 Open。若提示找不到 Git，先安装 Git for Windows，重启 VS Code。若提示登录，按浏览器提示授权自己的 GitHub 账号。
3. 在 VS Code 菜单 Terminal → New Terminal 输入以下命令。成功后左下角应显示新分支名。

~~~powershell
git switch -c member1/database-design
~~~

4. 在文件资源管理器中把解压出的 db 和 docs 里面的文件合并到仓库的同名目录。最终位置应是仓库根目录下的 db/schema.sql 和 docs/member1/olist.drawio。若仓库已有同名 SQL，请先在 VS Code 查看差异并合并队友已有工作。
5. 在终端逐行执行。暂存清单应只有本包的 6 个文件。最后两行完成提交和推送。

~~~powershell
git status --short
git add -- db/schema.sql db/schema_tests.sql docs/member1/database_design.md docs/member1/olist.drawio docs/member1/schema_test_results.txt docs/member1/start_here_zh.md
git diff --cached --stat
git commit -m "Add Olist PostgreSQL schema, ERD and constraint tests"
git push -u origin member1/database-design
~~~

若 commit 提示 Author identity unknown，可在仓库终端运行 git config user.name "你的名字" 和 git config user.email "你的 GitHub 提交邮箱"，再执行 commit 和 push。若 push 显示 403，请核对登录账号、仓库地址和协作者邀请。

6. 回到 GitHub 页面点 Compare & pull request。若没有横幅，点 Pull requests → New pull request。base 选组长要求的整合分支，compare 选 member1/database-design。点 Files changed 检查文件路径，创建 PR，将 PR 链接交给组长。
7. PR 标题可用 “Member 1: PostgreSQL schema and ERD”。正文可写 “Adds the physical schema, editable ERD, normalization and index rationale, and PostgreSQL constraint tests. Verified on a fresh PostgreSQL 16.2 database. Please review the status lookup, import mapping and transaction contracts.” 若要在 PR 中核对改动，查看 Files changed 标签。

## 4 · 发给队友确认的事项

- M2：请确认使用报告中的 9 文件导入顺序、英文翻译缺失的处理方式、邮编字段映射及保留原始地理观测的方案；回复异常清单和导入结果。
- M3：请确认评论按 (review_id, order_id) 去重、支付编号按订单分配，以及并发时的订单行锁和失败返回。
- M5：请返回真实数据量、查询条件和有无索引的执行计划与耗时。英文报告的索引清单可直接作为比对基线。
- 组长：请确认用 order_statuses 满足 10 表口径，以及本轮功能以分工表为准。proposal 中更广的账户管理、建单和库存功能可在项目范围说明中单列。

GitHub 官方说明：https://docs.github.com/en/pull-requests/how-tos/create-pull-requests/creating-a-pull-request
