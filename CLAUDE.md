# where-it-went

个人记账系统。把银行月结单和流水核对、分类，生成一页支出账单。用法和结构见 README.md。

**个人数据**

所有个人数据只放在 `data\`，包括月结单、卡号、姓名、收款人、个人规则、对账单的说明和生成的网页。本文件、程序、测试和 README 里一律不写。`example\` 是账本主人同意公开的真实账单，已隐去姓名、卡号、收款人、具体城市和敏感支出。`data\` 不上传，不进版本库。

开始工作前先读 `data\NOTES.md`，那里记着账本主人确认过的事。新确认的事也写到那里。

**Git**

版本库建在本目录，只放框架、示例和测试。`data\` 由 `.gitignore` 排除，不用 `git add -f` 加进来。
`data\` 没有别的副本，不运行带 `-x` 或 `-X` 的 `git clean`，那会把它删掉。
提交和推送前运行 `check-private` 和 `python -m unittest`，都通过才继续。

**命令**

- `python -m where_it_went build` 生成 `data\output\bills.html`
- `python -m where_it_went build example` 生成示例
- `python data\make_example.py` 用真实账单更新 `example\`。金额和日期照实，隐私内容隐去。脚本只留在 `data\`
- `python -m where_it_went mcp` 启动 MCP 服务，工具写在 `where_it_went\server.py`
- `python -m unittest` 运行测试
- 依赖和打包写在 `pyproject.toml`，用户用 `uvx` 安装。装成命令后账本在用户主目录的 `where-it-went`，在仓库里运行仍用 `data\`
- `python -m where_it_went check-private` 检查 `data\` 以外有没有个人信息，公开前必须通过

**规则写在哪里**

- 全国性商家和常见银行用语写 `where_it_went\common_rules.toml`
- 只对账本主人成立的规则写 `data\rules.toml`，先于通用规则匹配
- 新增类别、子类或中文商家名时，同时在 `where_it_went\english.toml` 写上英文名，测试会查有没有漏
- 八个大类由哪些类别组成，写在 `where_it_went\web\app.js` 的 `GROUPS`。次序固定，不随金额变，每一年八类都显示

**计入支出**

借记卡和信用卡的消费、订阅、税款、保险、银行手续费与利息、汇给别人的钱、ATM 取现、转出去的 Zelle。消费退款冲减支出。

**不计入**

Zelle 转入、三天内原数退回的 Zelle、与券商之间的转账、自有账户之间的划转、汇到自己微信和支付宝的钱、信用卡还款、退税。

**完整性**

每份月结单用期初、期末余额核对，相邻两份的日期和余额要衔接。改动导入程序或规则后，对比改动前后的笔数和总额，有变化要逐笔说明原因。
