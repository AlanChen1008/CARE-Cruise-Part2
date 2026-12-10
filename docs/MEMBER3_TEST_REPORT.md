# Member 3 实测报告

测试日期 2026-12-10。环境为 Cloud Linux、Python 3.12、Flask 3.1.3、MySQL Community Server 8.4.13、MySQL Connector/Python 26.10、Bootstrap 5.3.3、Chart.js 4.5.1 和 Chromium。使用应用账号的数据库权限运行网页及测试，数据库服务仅监听本地。测试数据来自上传脚本和合成旅客，各项成绩以以下实际结果为准。

## 测试结果

| 测试 | 状态 | 实际检查 |
| --- | --- | --- |
| 初始化和完整性 | PASSED | 干净 MySQL 库保留 16 张表、22 个 FK、14 列 AUTO_INCREMENT、13 条 CHECK、4 个存储过程。各表为 InnoDB。13 个反例逐条触发 MySQL 3819。 |
| Member 3 单元测试 | PASSED | 3 项。Decimal 输入范围、两种套餐计价、最低年龄和余额校验。 |
| 员工权限和读取 | PASSED | 员工登录到唯一 Dashboard 路由。匿名重定向，客户禁止进入，员工禁止用客户服务，停用账号失效。13 个模块的列表和至少一个详情均通过。 |
| 员工写入 | PASSED | 船、港口、航次、停靠、客舱、价格、餐厅、活动增改删。搜索、筛选、排序、空结果、CSRF、外键和唯一键拒绝。日期重叠、停靠顺序、位置价格顺序和餐厅营业时间校验通过。套餐调价和旅客联系信息更新通过。 |
| 预订与账务保护 | PASSED | 员工成功取消符合规则且未付款、未购包的预订。已预订客舱的费率和类型受保护。更改已预订旅客年龄、删除付款和有付款预订的取消受限制。 |
| 套餐 | PASSED | My Bookings 进入详情，按夜及按趟金额正确。20 岁被拒、21 岁可购 Unlimited Bar。4 岁被拒、5 岁可购买普通套餐。验证外组乘客、其他账号、失效或跨航次预订、无效套餐、离港、重复、并发和改价。 |
| 付款 | PASSED | 复用 Member 1 的 Decimal 客舱估价，合并套餐和旧付款。分次、尾款、历史、员工账务查询通过。负数、0、科学计数、超额、非法方式、确认篡改、越权、重复和并发提交均被拦截。 |
| 并发和回滚 | PASSED | 并发重复购包／付款各只写入一条。取消与购包、取消与付款均验证两种先后。购包先提交后，等待中的付款因余额版本变更被拒绝。注入提交失败时，真实 MySQL 中两类插入均回滚。注入 1213 后真实写入重试成功。Member 2 原死锁脚本在 MySQL 上独立产生真实 1213，观察到一边回滚、一边提交。 |
| Browser 桌面及手机 | PASSED | 1440 × 960 和 390 × 844 上操作真实应用。员工筛选、港口新增／编辑／确认删除，手机注册／订舱／购包／分次付款和历史，员工查账，三个本地 Chart.js 实例及数据表通过。页面无整体横向溢出，浏览器未记录页面异常或失败的 HTTP 资源。 |
| 图表 SQL | PASSED | Dashboard 统计与付款表独立汇总吻合，Chart.js 使用按月 USD、套餐件数、付款笔数，记录明细可追溯。 |
| Member 1 兼容回归 | PASSED | 原有 9 项 Customer Portal 测试在独立库运行通过，覆盖认证、目录、并发订舱、容量、所有权、修改与取消。 |
| Member 2 公共接口 | PASSED | 4 个存储过程通过连接器实际调用。未启用可选购买唯一键时，Member 3 交易并发测试已通过。唯一键提议在另一份样本库验证可创建。 |
| 原始 Part II 文件逐个按原顺序导入 MySQL 8.4 | FAILED | 原 `schema_update.sql` 修改 `rsy_passenger.passenger_id` 时返回 1833。已验证独立的新库初始化顺序。 |
| macOS Homebrew 实机运行 | NOT RUN | 交付命令已按 Cloud 上实测的 Python/MySQL 版本编写，需在 Mac 上用新开发库复测。 |
| 小组共享存量 DB 和最终整合 | NOT RUN | 测试目标是两个上传 ZIP 的本地兼容快照。需要最终基准及存量数据库的升级方案。 |

Member 3 测试命令报告 **20 PASSED**，其中 17 项依赖真实 MySQL，3 项为纯逻辑。上表的并发子场景分别通过实际 HTTP 请求和数据库查证。数据库故障注入用于观察回滚及异常提示，真实死锁由独立测试触发。

## 发现并处理的问题

- MySQL 8.4 拒绝在已有 FK 依赖的主键上增加 AUTO_INCREMENT。新库初始化器先建立主键和必要的自动编号，再应用全量原 FK。
- 上传样本有 10 条 `Port Side` 和 2 条全天设施的 `24:00`。只在本地样本导入中规范化这两类值，随后启用全部 13 条 CHECK。
- 手机浏览测试发现套餐价格和表头挤压。目录改用窄屏可折行的 Bootstrap 列表布局，金额保持整段显示。
- MySQL Connector/Python 对组员原有的 `stored_results()` 发出弃用提醒。测试时四个过程仍成功返回。组员现有 `procedures.py` 保持原样。

## 教授要求核对

| Professor Requirement | Member 3 Implementation | Implementation File | Completion Status | Test Status |
| --- | --- | --- | --- | --- |
| Browser-based business operations and CRUD（p. 1） | 响应式员工操作台、客户购包与付款、搜索筛选排序、确认删除 | `employee/routes.py`、`employee/mutations.py`、`customer_extras/routes.py`、对应模板 | COMPLETE | PASSED |
| Customer and employee login and different authorization（p. 1） | 复用散列登录及员工/客户权限，购包付款按 owner→group→trip→booking 校验 | `auth/routes.py`、两个 Blueprint、`customer_extras/services.py` | COMPLETE · shared auth reused | PASSED |
| Relational database and appropriate procedures or queries（p. 1） | MySQL 原模型和共享事务，使用参数化 CRUD、SQL 图表和实际账务持久化 | `employee/services.py`、`employee/analytics.py`、`customer_extras/services.py`、`database/migrations/` | COMPLETE | PASSED |
| SQL injection and XSS defense（p. 1） | 参数绑定、固定列白名单、字面搜索、Jinja 转义、Chart 数据用 `tojson` | `employee/catalog.py`、`employee/services.py`、模板及查询服务 | COMPLETE | PASSED |
| Transactions, concurrency and deadlock handling（p. 1） | 同组命名锁和 FK 父行锁、锁后重新校验、账务事务、回滚与重试 | `member3_common.py`、`customer_extras/services.py`、`employee/mutations.py` | COMPLETE | PASSED |
| Appropriate architecture and attractive, usable demo UI（p. 2） | 隔离的 Blueprint、复用组员入口、响应式视图、MySQL 演示路径 | `templates/employee/`、`templates/customer_extras/`、`docs/MEMBER3_README.md` | COMPLETE for Member 3 | PASSED |
| Interesting data visualization（Extra Credit, p. 3） | 月度实收、最常购买套餐、付款方式占比，附数字表 | `employee/analytics.py`、`templates/employee/dashboard.html`、`static/employee/dashboard.js` | COMPLETE | PASSED |
| Six business analysis queries and final team documentation/demo（pp. 2–3） | Member 2 的查询与小组报告、演示属于小组交接范围 | `database/business_analysis.sql`（共享）；`docs/MEMBER3_INTEGRATION_NOTES.md` | TEAM SCOPE | NOT RUN |

最终整合需要核对存量 MySQL 的 AUTO_INCREMENT 和 CHECK 部署、共享事务的报价快照方案、多房团的旅客分配及有财务记录的取消退款政策。Member 3 的业务限制及交接内容见 [集成说明](MEMBER3_INTEGRATION_NOTES.md)。
