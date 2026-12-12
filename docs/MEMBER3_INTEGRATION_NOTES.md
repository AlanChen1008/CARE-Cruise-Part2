# Member 3 最终集成说明

## GitHub 基准和提交历史

| 远端分支 | 检查时的提交 | 在本分支中的用途 |
| --- | --- | --- |
| `employee` | `cd8a019291c4a5032a12527c87f5b67a64e09b5a` | 工作分支和 PR 基准 |
| `database-security` | `7189b53c48804a3856b1afbfe175e082eb13f150` | 按原 Git 历史合入订舱快照、存储过程及测试 |
| `customer-portal` | `c19cd2fa5d9e1784d3dd949bdaa3cf006f3c66f2` | 已是 `employee` 的祖先，仍使用旧四参数接口 |
| `main` | `151111639dc8973dbda5f81790327cffa0bf1d49` | 小组最终整合目标 |

唯一 Git 合并冲突为 `scripts/prepare_member3_mysql.py` 的两个新增版本。合并后的脚本保留外键前设置自增、用新库名保护已有库，以及 **13 条 CHECK → 快照 Migration → 4 个 Stored Procedures** 的顺序。

## 账务和并发

- 两个门户共用 `transactions.create_booking`。顾客传入已确认的 `expected_total_amount`，事务持锁重算并核对。若返回 `PRICE_CHANGED`，旧请求回滚，界面重新读取价格供再次确认。
- 员工使用原会话中的实际员工 ID，并由共享事务锁定、验证活跃 `EMPLOYEE`。员工选择已有活跃客户拥有的旅行团。顾客路径继续要求旅行团归于当前登录的顾客。权限由会话、数据库账号和服务端提供的操作角色确定。
- 新预订保存单价、晚数、计费人数、总金额。客户 Booking Details、My Bookings、员工与客户账单均读取已保存的确认金额。已购买套餐和已付金额继续从各自账簿读取。Dashboard 收入统计保持已入账付款口径，六条 Business Analysis SQL 保持原业务定义。
- 历史 NULL 快照和多房旅行团在余额处显示 **Manual Review Required**，仍展示已支付、已购包及历史记录。完整快照金额 `0.00` 是合法的零元，和 NULL 区分。
- 员工可修改有确认快照的未来航次费率。活跃预订的费率删除、未确认历史价的已订客舱费率及已启航的已订费率继续受限。调价只写入费率表。
- 旅行团命名锁、数据库行锁、付款确认状态签名、重复检查与回滚机制继续协调订舱、旅客修改、购包、付款和取消。新增预订、购包、付款及取消的写 SQL 也检查 MySQL 时钟。

## 时间规则及团队待定项

| 场景 | 本分支规则 |
| --- | --- |
| 顾客或员工新增订舱 | 启航前，并使用共享事务 |
| 顾客自助取消、原员工取消流程、套餐购买 | 启航前，原有付款或套餐的取消限制继续适用 |
| 新增模拟付款 | **暂定**航次结束前。集中在 `customer_extras/services.py` 的 `PAYMENT_WINDOW` |
| 预订、套餐和付款的历史查询 | 全时段允许，沿用角色及所有权校验 |

Part I 允许多房旅行团。当前自助和员工辅助新增均沿用共享事务的一团一房限制，存量多房团单独人工核算。旧订单成交金额、已付款订单的取消或退款规则由团队确认。可选的套餐购买唯一键保持独立，采用该键需要先核对历史重复购买。

## 跨模块修改及文件职责

| 文件 | 内容 |
| --- | --- |
| `transactions.py` | 合入价格快照事务，增加经授权的 EMPLOYEE 调用及写入时的启航校验 |
| `customer/routes.py`、`customer/data.py` | 临时跨模块适配订舱报价重确认、可预订航次、存量详情及取消时间 |
| `templates/customer/booking.html`、`templates/customer/bookings.html` | 临时跨模块显示已确认快照与 LEGACY 提示 |
| `customer_extras/services.py`、`customer_extras/routes.py`、`templates/customer_extras/payment.html` | 结算使用快照、NULL 和多房人工核实、按截止时间校验 |
| `employee/routes.py`、`employee/services.py`、`employee/mutations.py`、`templates/employee/{list,detail,new_booking}.html` | 工作人员新增预订、确认报价及员工费率和账单规则 |
| `database/migrations/booking_price_snapshot.sql`、`database/stored_procedures.sql` | Member 2 的价格字段及存储过程改动 |
| `scripts/prepare_member3_mysql.py`、`scripts/upgrade_member3_mysql.py` | 干净建库与已有 Part II 库的分别部署 |
| `test_booking.py`、`test_concurrency.py`、`test_price_snapshot.py`、`test_retry.py`、`tests/test_member3.py` | Member 2 回归、共享写入校验、真实价格竞争和角色测试 |
| `docs/MEMBER3_*.md` | 运行、交接、测试与评分核对 |

Member 1 审核四处顾客文件的临时适配，并负责首页和确认页原有的两处 `pending integration` 文案。Member 2 审核员工事务入口与存量库结构，尤其是没有 14 列自增和 13 条 CHECK 的部署。团队确认支付截止政策后再切换共享环境。 [运行说明](MEMBER3_README.md)

## 教授要求

Part II 要求用浏览器完成有角色区分的操作，并验证数据库完整性、注入防护与并发处理。项目继续使用 Flask、MySQL、参数绑定、Jinja 转义和原有 Flask-WTF CSRF。三张 Chart.js 图仍使用 SQL 真实结果，可用于额外加分展示。最终小组报告和 Demo 仍需按教授要求准备。
