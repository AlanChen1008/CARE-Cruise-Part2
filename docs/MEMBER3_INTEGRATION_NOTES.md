# Member 3 变更与集成说明

## 开发基准

| 来源 | 核对结果 |
| --- | --- |
| 教授 Part II 要求 pp. 1–3 | 浏览器业务操作、不同角色、数据库、安全、事务和死锁处理。评分说明将图表列为 Extra Credit 示例。它要求业务 CRUD，具体实体范围由案例和数据库决定。 |
| Part I 最终报告 pp. 7–17、39–54 | 核对案例、逻辑／关系模型、20 项设计假设、最终 13 条 CHECK 和 DDL。保留七种客舱分类、五种套餐和每团多笔付款。 |
| database-security ZIP | 数据库脚本、`db.py`、`auth/security.py`、`transactions.py`、`procedures.py`、依赖及共同测试与 Customer Portal ZIP 一致。 |
| customer-portal ZIP | `app.py` 注册 Customer Blueprint，认证将客户导向 `customer.dashboard`，`auth/__init__.py` 已采用正常文件名。选作本地应用和补丁基准。 |
| Part I 独立 SQL | 创建表和样本数据与两个 ZIP 中的相应文件哈希一致。独立 CHECK SQL 与最终报告一致，两份 Part II ZIP 的初始化链尚未部署这 13 条约束。 |

应用版本基于上传快照。Customer Portal ZIP 的 SHA-256 为 `bb68af31654f7cb04023d6ba733f8a1a75dd715e9e1bac534d856c11db2f2d8c`。Database Security ZIP 的 SHA-256 为 `bd5e4ff2ff4052f75bf34d761af4d42d533964ee796eb4283a99efafbf256bc7`。

## 修改的公共文件

| 文件 | 变更理由 |
| --- | --- |
| `app.py` | 注册 `employee_bp` 和 `extras_bp`。两者由既有全局 CSRF 机制处理。 |
| `auth/routes.py` | 员工成功登录指向 `employee.dashboard`。移除旧员工占位路由，保持 `/employee/dashboard` 唯一路由。 |
| `templates/customer/booking.html` | 将预订详情中的占位文字替换为 **Cruise packages** 和 **Payments and balance** 两个链接。**My bookings** 原有详情入口继续可用。 |

已更新的分支如果与上传 ZIP 不同，先用 `git apply --check` 核对补丁；冲突时在当前公共文件合入这三项改动。两个 Blueprint、模板、静态资源、SQL、工具及测试可从 ZIP 的 `new-files/` 按相同路径合入。

## 新增文件

| 文件 | 用途 |
| --- | --- |
| `employee/__init__.py` | 员工 Python 包。 |
| `employee/routes.py` | EMPLOYEE 权限、导航、管理路由、确认页和错误提示。 |
| `employee/catalog.py` | 员工管理模块、字段、搜索、筛选和排序的固定白名单。 |
| `employee/services.py` | 带绑定参数的查询、分页、记录详情及关联记录。 |
| `employee/mutations.py` | 员工输入验证、事务 CRUD、停靠和价格规则。 |
| `employee/analytics.py` | Dashboard 统计、近期记录和图表 SQL。 |
| `customer_extras/__init__.py` | 客户预订附加服务包。 |
| `customer_extras/routes.py` | CUSTOMER 权限、金额预览、签名确认和历史页面。 |
| `customer_extras/services.py` | 账务查询、共享报价调用、交易锁和实际写入。 |
| `member3_common.py` | 精确金额验证、绑定查询辅助、错误信息和死锁重试。 |
| `templates/employee/base.html` | 员工布局、导航、会话退出及提示。 |
| `templates/employee/_components.html` | 可复用记录表格、金额、链接和 CSRF 字段。 |
| `templates/employee/dashboard.html` | 指标、图表、可展开的 SQL 数据表和近期业务。 |
| `templates/employee/list.html` | 搜索、筛选、排序、分页和空记录。 |
| `templates/employee/detail.html` | 指定记录、关联资料和财务余额。 |
| `templates/employee/form.html` | 新增和编辑表单，以及逐字段错误。 |
| `templates/employee/confirm.html` | 删除和预订取消确认。 |
| `templates/employee/error.html` | 员工操作的友好报错。 |
| `templates/customer_extras/_shared.html` | 客户金额、返回链接和 CSRF 字段。 |
| `templates/customer_extras/packages.html` | 套餐目录、确认购买及历史。 |
| `templates/customer_extras/payment.html` | 账单、付款方式、分次金额及历史。 |
| `templates/customer_extras/review_payment.html` | 付款金额、付款后余额、签名确认。 |
| `static/employee/portal.css` | 与现有 Bootstrap 5.3.3 配套的响应式员工界面。 |
| `static/employee/dashboard.js` | Chart.js 配置及从安全 JSON 读取图表数据。 |
| `static/employee/vendor/chartjs/chart.umd.min.js` | 随包提供 Chart.js 4.5.1 的官方 UMD 构建。 |
| `static/employee/vendor/chartjs/LICENSE.md` | Chart.js MIT 许可证。 |
| `database/migrations/member3_auto_ids.sql` | 员工新增记录所需七个 AUTO_INCREMENT。 |
| `database/migrations/member3_local_part1_checks.sql` | 干净开发／测试库的样本修正和 Part I 约束。 |
| `database/migrations/member3_package_uniqueness_proposal.sql` | 请 Member 2 审核的购买唯一键建议，含重复数据核对 SQL。 |
| `scripts/prepare_member3_mysql.py` | 为上传版本生成保持外键的初始化 SQL。 |
| `scripts/create_member3_employee.py` | 用同样的密码散列方法建立本地 Employee。 |
| `tests/test_member3.py` | 单元与 MySQL / Flask 集成测试。 |
| `docs/MEMBER3_README.md` | macOS 运行、复测和 GitHub 操作。 |
| `docs/MEMBER3_INTEGRATION_NOTES.md` | 本清单、路由、公共依赖和风险边界。 |
| `docs/MEMBER3_TEST_REPORT.md` | 实测结果与教授要求对照。 |

## 路由

所有表单变更用 POST，GET 用于读取或打开确认页。

| Blueprint endpoint | 方法 | URL |
| --- | --- | --- |
| `employee.index` | GET | `/employee/` |
| `employee.dashboard` | GET | `/employee/dashboard` |
| `employee.records` | GET | `/employee/<slug>` |
| `employee.detail` | GET | `/employee/<slug>/<id>` |
| `employee.edit` | GET, POST | `/employee/<slug>/new` 或 `/employee/<slug>/<id>/edit` |
| `employee.delete` | GET, POST | `/employee/<slug>/<id>/delete` |
| `employee.edit_child` | GET, POST | `/employee/trips/<trip_id>/<stops-or-rates>/new` 或 `…/<id>/edit` |
| `employee.delete_child` | GET, POST | `/employee/trips/<trip_id>/<stops-or-rates>/<id>/delete` |
| `employee.cancel_booking` | GET, POST | `/employee/bookings/<id>/cancel` |
| `customer_extras.packages` | GET, POST | `/customer/bookings/<id>/packages` |
| `customer_extras.payment` | GET, POST | `/customer/bookings/<id>/payment` |
| `customer_extras.review_payment` | POST | `/customer/bookings/<id>/payment/review` |

员工模块的 `slug` 包括 `ships`、`ports`、`trips`、`staterooms`、`room-types`、`restaurants`、`activities`、`passengers`、`travel-groups`、`bookings`、`packages`、`purchases`、`payments`。

## 公共依赖和业务决定

- 沿用 `db.get_db_connection`、`auth.security.role_required`、共享 Session 和 Flask-WTF。Customer 预订仍由 Member 1 调用 Member 2 的 `create_booking(group_id, trip_id, room_id, user_id)`。
- 账务复用 `customer.data.estimate`、`group_passengers`、`owned_group` 和 `owned_booking`。5 岁起计客舱费，当前自助预订由 Member 1 将所有人计入容量。Part I 使用启航时年龄，当前表只存 `age`，按登记的启航年龄使用。
- 保留案例固定的五种套餐。员工可调价，历史总额来自已写入的 `total_amount`。套餐资格遵从数据库设置且至少 5 岁，Unlimited Bar 至少 21 岁并按夜计费。整趟销售在启航时截止。同一乘客、航次、套餐组合只能购买一次。
- Part I 允许一个团多间客舱，但当前数据未记录乘客分配到哪间房。历史多房团可显示已有账务及套餐，客舱合计和线上付款需人工核对。单房团支持多笔付款，以及显示旧付款造成的贷方余额。
- 单房报价以当前费率及航次晚数计算。Member 3 员工端锁定已预订费率、影响报价的启航及到达时间和已预订客舱类型。旅客年龄在预订或有财务记录时锁定。客舱号和联系信息可按权限维护。同航次同类型客舱的价格按 Forward、Aft、Port、Starboard 非递减，定价后先移除未预订费率才可调整客舱分类。不同客舱类型独立定价。
- 套餐购买与付款取得 Customer Portal 同一按旅行团的命名锁，再锁活跃账号、所属组、乘客并对预订做当前读。读取账务及插入在同一事务内。取消也走原有按组锁、FK 父行锁、账务检查和删除事务。员工只可取消归属明确、未启航且符合原规则的单房预订。
- 付款可选择分次金额或当前余额。确认页将用户、预订、方式、金额及账务状态绑定在时效签名中。服务端从活动预订重算可付余额，对照签名状态再提交。成功后相同确认失效，用户可为新余额重新发起付款。
- 图表是**已记录付款**，含样本账簿内已存在的日期。金额直接按 `rsy_payment.payment_amount` 求和，每行一次。月度覆盖账簿最近有记录的 12 个月，套餐图按购买件数，方式图按交易笔数。三张图均可展开对应数字表。

## 组员交接

| 对接 | 需核对 |
| --- | --- |
| Member 1 · Sheng Tao | 保留 Booking Details 的两个链接及 `customer.data.estimate`、命名锁和现有取消规则。若自助规则调整容量或多房分配，需要同步账单口径。 |
| Member 2 · Yueyang Yang | 两个 ZIP 的 `schema_update.sql` 在 MySQL 8.4 为被引用主键增加 AUTO_INCREMENT 时出现 1833。干净库初始化脚本在声明原 FK 前设置六个既有和七个新增自动编号主键。存量库请由 Member 2 确认升级方案，核对七个员工主键和最终恢复的 CHECK，继续保留 FK。 |
| Member 2 · Yueyang Yang | 评估 SQL 购买唯一键。应用的同组命名锁和重复检查覆盖现有网页。若添加外部数据写入，先核对历史重复购买再考虑执行建议 SQL。 |
| Members 1 & 2 | 共享 `create_booking` 接口当前不持久化已确认费率，也不接收 expected quote 或容量。预订确认检查和独立连接提交之间仍有窗口。采用任何新的费率、容量或取消政策时，在共享预订事务上统一校验并考虑持久化报价。 |
| 小组账务规则 | 确认历史多房旅客分配、已付款预订退款和存量价锁策略。已付款／购包预订在当前门户保留记录并显示取消限制。 |

上传的样本需将 `Port Side` 规范为 `PORT`，将全天营业的 `00:00–24:00` 规范为 `00:00–00:00` 才能启用最终 CHECK。独立初始化器只对新开发／测试库做这两项处理，上传的组员 SQL 保持原样。
