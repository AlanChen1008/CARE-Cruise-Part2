# CARE Cruise Part II · Member 3

Ruobing Chen (rc6079) · CS-GY 6083, Section B · Fall 2026

## 1. 解压并应用代码

交付 ZIP 内的 `member3.patch` 包含完整变更，`new-files/` 可用于直接阅读新增源代码。测试基准是已上传的 `CARE-Cruise-Part2-customer-portal.zip`。这个基准已经包含相同版本的 Member 2 数据库、认证及预订事务文件。

在 Mac 的 Terminal 运行以下命令。若 Git 不可用，先运行 `xcode-select --install`，安装完成后重新打开 Terminal。命令假定两个 ZIP 在 Downloads。文件另存于其他目录时修改路径。

```bash
mkdir -p "$HOME/Documents/CARE-Member3"
cd "$HOME/Documents/CARE-Member3"
ditto -x -k "$HOME/Downloads/CARE-Cruise-Part2-customer-portal.zip" .
ditto -x -k "$HOME/Downloads/CARE-Cruise-Part2-Member3-rc6079.zip" .
cd CARE-Cruise-Part2-customer-portal
member3_patch=../CARE-Cruise-Part2-Member3-rc6079/member3.patch
git apply --check "$member3_patch"
git apply "$member3_patch"
```

`git apply --check` 成功时不输出内容。若它报告冲突，先查看 [集成说明](MEMBER3_INTEGRATION_NOTES.md) 中的三个公共文件改动。GitHub 分支上的操作见第 6 节。

## 2. 安装 Python 和 MySQL

先检查 `brew --version`。若未安装 Homebrew，请在其官网按 Mac 安装步骤完成安装并执行安装器给出的 PATH 设置。 [Homebrew](https://brew.sh/)

```bash
brew install python@3.12 mysql@8.4
export PATH="$(brew --prefix mysql@8.4)/bin:$(brew --prefix python@3.12)/bin:$PATH"
brew services start mysql@8.4
python3.12 -m venv .venv
source .venv/bin/activate
python -m pip install -r requirements.txt
mysql --version
```

若 Mac 已运行另一套 MySQL，请使用现有 MySQL 8.4 实例的端口，或为新实例选择独立端口。下列本地示例用 3306。

## 3. 初始化新数据库及账户

运行一次初始化。SQL 使用一个新库名，复用组员脚本和数据，保留所有 FK，并在引用这些主键前为其设置 AUTO_INCREMENT。在新库中安装 Part I 的 13 条 CHECK。完整变更见集成说明。

```bash
mkdir -p instance
python scripts/prepare_member3_mysql.py --database RSY_CARE_M3_DEV > instance/member3-dev.sql
mysql -u root -p < instance/member3-dev.sql
```

首次使用空 root 密码的 Homebrew 安装时，在提示处按 Enter。现有实例使用自己的管理员账号和密码。

然后运行 `mysql -u root -p`。把下面的 `REPLACE_WITH_A_LOCAL_PASSWORD` 改为一个新生成的本地数据库密码。应用账号只需下列数据库权限。新建开发库和测试库时可使用同一个本地应用账号。

```sql
CREATE USER 'care_m3_app'@'127.0.0.1' IDENTIFIED BY 'REPLACE_WITH_A_LOCAL_PASSWORD';
GRANT SELECT, INSERT, UPDATE, DELETE, EXECUTE
    ON RSY_CARE_M3_DEV.* TO 'care_m3_app'@'127.0.0.1';
EXIT;
```

首次配置时执行 `cp .env.example .env`，然后编辑项目根目录的 `.env`。已有 `.env` 时在编辑器中更新相应项。用 `python -c 'import secrets; print(secrets.token_hex(32))'` 生成 `SECRET_KEY`。

```dotenv
DB_HOST=127.0.0.1
DB_PORT=3306
DB_USER=care_m3_app
DB_PASSWORD=your_local_database_password
DB_NAME=RSY_CARE_M3_DEV
SECRET_KEY=your_generated_secret
```

```bash
python db.py
python -m scripts.create_member3_employee care_staff care-staff@example.test
python app.py
```

创建员工时 Terminal 会提示输入两次新密码。浏览器打开 [登录页](http://127.0.0.1:5001/login)，用 `care_staff` 登录后会进入 `/employee/dashboard`。

## 4. 在浏览器验证顾客和员工流程

1. 用 **Register here** 注册一个 Customer，登录后从 **Cruises** 打开一个尚未出发且有带价空房的航次。上传样本里可先试 Voyage 4。样本是 2027 年航次，时间过后可由员工创建未来航次、客舱和对应费率。
2. 选择客舱，创建 Travel Group，加入 21 岁和 4 岁两名旅客。确认客舱容量能容纳两人。预订报价只对 21 岁的旅客计费。
3. 从 **My bookings → Open booking → Cruise packages** 选择 21 岁旅客和 Unlimited Bar，点 **Review cost**，确认后查看 **Purchase history**。在有五晚、套餐单价为 USD 80 的航次上，该笔套餐为 USD 400。
4. 点 **View payment balance**。核对客舱费、套餐费、总额、已付和余额。选择模拟方式，可填写分次金额或留空付清。点 **Review payment** 再点 **Confirm payment**，确认历史记录与余额更新。
5. 切换员工账号，从 **Bookings**、**Payments** 和 **Package purchases** 核对新记录。员工首页的统计及三个图表反映数据库当前数据。

## 5. 复测

为测试单独创建一个空库。测试会添加、更新及清理合成记录。初始化命令可在新终端运行，也可先停止 Flask。

```bash
source .venv/bin/activate
python scripts/prepare_member3_mysql.py --database RSY_CARE_M3_TEST > instance/member3-test.sql
mysql -u root -p < instance/member3-test.sql
mysql -u root -p -e "GRANT SELECT, INSERT, UPDATE, DELETE, EXECUTE ON RSY_CARE_M3_TEST.* TO 'care_m3_app'@'127.0.0.1';"
DB_NAME=RSY_CARE_M3_TEST CARE_RUN_MEMBER3_DB_TESTS=1 \
    python -m unittest discover -s tests -p 'test_member3.py' -v
```

仅运行纯逻辑测试时，可省略 `DB_NAME` 和 `CARE_RUN_MEMBER3_DB_TESTS`。测试覆盖与环境实测见 [Member 3 测试报告](MEMBER3_TEST_REPORT.md)。

## 6. 提交到自己的 `employee` 分支

用于 GitHub 的操作在**正式仓库的 clone** 里执行。用于本地测试的 Customer Portal ZIP 目录独立保留。

```bash
git clone https://github.com/AlanChen1008/CARE-Cruise-Part2.git
cd CARE-Cruise-Part2
git fetch origin
git switch employee
git status --short
```

已有 clone 时，从 `git fetch origin` 开始。若 `employee` 只存在于远端，`git switch employee` 通常会创建 tracking 分支，也可明确运行 `git switch --track origin/employee`。先处理工作树里自己的未提交修改。若 `employee` 尚未有 Customer Portal 基准，先确认 `origin/customer-portal` 是团队约定的基准，且 `git merge-base --is-ancestor HEAD origin/customer-portal` 返回成功，再在 **employee** 上执行 `git merge --ff-only origin/customer-portal`。若两个分支已经各自有提交，保留两边历史，并按集成说明在现存基准上核对补丁冲突。

```bash
member3_patch="$HOME/Documents/CARE-Member3/CARE-Cruise-Part2-Member3-rc6079/member3.patch"
git apply --check "$member3_patch"
git apply "$member3_patch"
git diff --check
git status --short
git add app.py auth/routes.py templates/customer/booking.html \
    member3_common.py employee customer_extras templates/employee templates/customer_extras \
    static/employee database/migrations/member3_*.sql \
    scripts/prepare_member3_mysql.py scripts/create_member3_employee.py tests/test_member3.py \
    docs/MEMBER3_README.md docs/MEMBER3_INTEGRATION_NOTES.md docs/MEMBER3_TEST_REPORT.md
git diff --cached --stat
git branch --show-current
git commit -m "Build employee operations and customer booking checkout"
git push origin employee
```

推送前确认输出的分支是 `employee`，暂存区只有上述文件。将 `.env`、密码、Secret Key、`.venv/`、`instance/`、缓存、课程附件和交付 ZIP 留在本地。若 GitHub 拒绝非快进推送，先拉取并核对远端提交，再处理分支差异。团队之后可单独合并。
