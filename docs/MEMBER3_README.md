# CARE Cruise Part II · Member 3 集成运行说明

Ruobing Chen (rc6079) · CS-GY 6083, Section B · Fall 2026

团队整合版本使用 `final-integration`，包含 Member 3 的 `member3-final-integration` 及后续数据库修复。

## 1. macOS 环境

在已有 GitHub 本地克隆目录中运行。已有本地改动时请先用 `git status` 检查。

```bash
git fetch origin
git switch final-integration
git merge --ff-only origin/final-integration
python3.12 -m venv .venv
source .venv/bin/activate
python -m pip install -r requirements.txt
mysql --version
```

以下命令使用 MySQL 8.4 和本地 TCP 端口 3306。实际实例用其他端口时统一调整命令及 `.env` 的 `DB_PORT`。通过 Homebrew 安装且 `mysql` 命令未进入 PATH 时，可执行 `export PATH="$(brew --prefix mysql@8.4)/bin:$PATH"`。

## 2. 全新数据库

使用尚不存在的数据库名。生成脚本先设置主键自增，再建立外键，最后按 CHECK、价格快照、存储过程的顺序完成。它会导入项目样本数据。

```bash
mkdir -p instance
python scripts/prepare_member3_mysql.py --database RSY_CARE_M3_DEV > instance/care-fresh.sql
mysql -h 127.0.0.1 -P 3306 -u root -p < instance/care-fresh.sql
```

完成后应有 16 张表、22 个外键、14 列 AUTO_INCREMENT、13 条启用的 CHECK、四个存储过程和四个可为 NULL 的订舱快照字段。

## 3. 升级已有 Part II 数据库

适用基准为此前 `employee` 的 Member 3 初始化结构，具备上述 16 张表、22 个外键、14 列 AUTO_INCREMENT 和 13 条 CHECK。升级脚本先核验基准，再添加价格快照列并更新四个存储过程。历史预订、付款、套餐购买和客户归属记录由原库保留。旧预订快照留空，金额由人工核实。

先在隔离的备份副本核验。切换共享库前，安排维护窗口暂停网页写入，使用管理员账号备份。升级完成后再启动此分支的应用。

```bash
mkdir -p instance
care_schema=RSY_CARE_M3_DEV
python -m scripts.upgrade_member3_mysql --database "$care_schema" \
  --host 127.0.0.1 --port 3306 --user root --prompt-password --check
backup="instance/care-before-snapshot-$(date +%Y%m%d-%H%M%S).sql"
mysqldump -h 127.0.0.1 -P 3306 -u root -p --single-transaction --routines \
  --triggers --no-tablespaces --databases "$care_schema" > "$backup"
test -s "$backup"
python -m scripts.upgrade_member3_mysql --database "$care_schema" \
  --host 127.0.0.1 --port 3306 --user root --prompt-password
python -m scripts.upgrade_member3_mysql --database "$care_schema" \
  --host 127.0.0.1 --port 3306 --user root --prompt-password --check
```

如用本地套接字认证，可将 `--host` 和 `--port` 换成 `--socket <MySQL socket 路径>`，按实际账号认证方式选用 `--prompt-password`。MySQL 会隐式提交 DDL。若过程中途退出，保持维护窗口并检查输出，有完整四列时可重新运行以安装全部存储过程。脚本会在基准不匹配或存在部分快照列时中止。此类数据库由 Member 2 先核对 DDL 和历史数据，再在副本上验证处理。已有库升级使用本节脚本。

## 4. 启动网页

首次配置时复制 `.env.example` 为 `.env`。按实际数据库填写 `DB_HOST`、`DB_PORT`、`DB_USER`、`DB_PASSWORD`、`DB_NAME`、`SECRET_KEY`。应用账号需要目标库上的 `SELECT, INSERT, UPDATE, DELETE, EXECUTE`。为新环境生成独立密钥可用 `python -c 'import secrets; print(secrets.token_hex(32))'`。

```bash
python -m scripts.create_member3_employee care_staff care-staff@example.test
python app.py
```

打开登录页。员工登录后进入 Operations Overview，顾客可从登录页注册。 [本地登录页](http://127.0.0.1:5001/login)

## 5. Demo 顺序

1. 顾客在未来航次创建一个旅行团，加入 21 岁及 4 岁旅客。两人计入房间容量，客舱费只计 21 岁旅客。
2. 顾客确认订舱，或由员工在 **Bookings → Add booking** 为已有客户旅行团确认。查看 **My bookings → Open booking** 的确认客舱价。
3. 在员工后台调整该未来航次的客舱费率，再查看已成交的 Booking 或 Payments。已确认金额仍来自快照。
4. 在 **Cruise packages** 为 21 岁旅客购买 Unlimited Bar，核对套餐记录中的保存金额。打开 **Payments and balance**，选择模拟方式和分次金额，确认后核对付款记录及余额。
5. 员工打开样本中的 `LEGACY` 预订，查看 **Manual Review Required** 和已有付款、套餐。打开 Dashboard 查看三张图表及各自的 SQL 数据表。
6. 时间规则可在隔离测试库演示。订舱、取消和套餐购买以启航为截止。在线付款暂定以航次结束为截止。历史记录仍可查看。

## 6. Member 3 回归命令

新建专用数据库 `RSY_CARE_FINAL_M3_TEST`，按照第 2 节初始化，并给本地测试账号授权该库的应用权限。开发库和测试库分开。

```bash
DB_HOST=127.0.0.1 DB_NAME=RSY_CARE_FINAL_M3_TEST CARE_RUN_MEMBER3_DB_TESTS=1 \
  python -m unittest discover -s tests -p test_member3.py -v
python test_booking.py
python test_price_snapshot.py
python test_retry.py
```

客户测试也使用独立的 `_M3_TEST` 库。先确认测试账号仅有测试库权限，且端口、账号和密码均指向该本机实例。将该实例 `SELECT @@datadir;` 返回的实际路径单独写入 `instance/care-db-path`。在同一终端中运行以下命令，端口和凭证从环境或本地 `.env` 读取。

```bash
DB_HOST=127.0.0.1 DB_NAME=RSY_CARE_FINAL_M3_TEST CARE_RUN_CUSTOMER_TESTS=1 \
  python -m unittest discover -s tests -p test_customer_portal.py -v
```

完整结果和队友验收事项见两份文档。 [实测报告](MEMBER3_TEST_REPORT.md) · [集成说明](MEMBER3_INTEGRATION_NOTES.md)
