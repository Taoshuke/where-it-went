# where-it-went

[English](README.en.md)

把银行月结单和流水变成一页看得懂的支出账单。程序在你自己的电脑上运行，不联网，生成的网页是一个独立文件，双击就能看。

![账单首页](docs/screenshot.png)

- 按年、按月、按账户、按类别查看，点开任何一项都能看到逐笔明细
- 月结单逐份核对期初、期末余额，缺一份或差一分钱都会停下来告诉你
- 还信用卡、转给自己、转入券商、转错又退回的钱不算支出，退款冲减支出
- 认不出的商家会列成清单，不会悄悄漏掉

## 先看一份真实账单

需要 Python 3.11 或更新的版本。

```
git clone https://github.com/Taoshuke/where-it-went.git
cd where-it-went
pip install -r requirements.txt
python -m where_it_went build example
```

用浏览器打开 `example/output/bills.html`。这是一份真实账单，金额、日期、银行和类别都是真的。收款人写成 Anonymous，卡号换成了假的，城市只保留到州，本地小店不写店名，少数涉及隐私的支出只留金额。

## 建自己的账本

```
python -m where_it_went init
```

这会建一个 `data` 文件夹。**你的个人数据全部放在这里，也只放在这里**，它不会进入版本库。

```
data/
  accounts.toml   你的账户，以及每种原始文件放在哪里
  rules.toml      你自己的分类规则、不计入的收款人
  cities.csv      可选，补充地图上没有的小城市
  statements/     月结单和流水原件
  output/         生成的网页和清单
```

1. 把月结单或流水放进 `data/statements`
2. 照着文件里的说明填写 `data/accounts.toml`
3. 运行 `python -m where_it_went build`
4. 打开 `data/output/unclassified.csv`，把认不出的商家写进 `data/rules.toml`，再运行一次

以后每月放入新文件，重复第 3 步即可。

## 能读哪些文件

**能导出 CSV 的都可以接进来。** 银行、信用卡、电子钱包的流水，列名各不相同也没关系，在 `accounts.toml` 里写明哪一列是什么，不用写程序。

```toml
[[sources]]
format = "csv"
account = "wallet"
files = "statements/wallet_*.csv"

[sources.options]
columns = { date = "交易时间", desc = ["交易对方", "商品"], amount = "金额" }
out = { "收/支" = ["支出"] }
in = { "收/支" = ["收入"] }
skip = { "状态" = ["已关闭"] }
```

文件开头的说明文字会自动跳过，UTF-8 和 GBK 编码都能读。收支分成两列、支出写成正数、日期次序不同，也都有对应的写法，见 [`generic_csv.py`](where_it_went/importers/generic_csv.py) 开头的说明。遇到分不清收支的行会停下来，不会猜。

**月结单 PDF 和需要特别处理的文件，用专门的导入程序。** 现在有下面这些，以后会继续增加。

- 美国银行借记卡月结单，`boa-debit-pdf`
- 美国银行信用卡月结单，`boa-credit-pdf`
- Robinhood 信用卡流水，`robinhood-csv`

**想接入新的来源**，在 `where_it_went/importers` 里加一个模块，把文件转成统一格式的交易，再登记到 `FORMATS`。后面的核对、分类和网页都不用改。

## 程序怎么工作

```
原始文件 → 导入 → 核对余额 → 排除与分类 → 网页
```

| 文件 | 作用 |
|---|---|
| `importers/` | 每种来源一个，转成统一格式 |
| `ledger.py` | 合并、去重、核对余额、剔除退回的转账 |
| `rules.py`、`common_rules.toml` | 分类。个人规则优先于通用规则 |
| `places.py`、`us_cities.csv` | 从描述里认出城市 |
| `page.py`、`web/` | 生成网页 |

## 公开自己的改动之前

```
python -m where_it_went check-private
```

它从你的账本里取出姓名、卡号、收款人和只有你用到的商家与城市，逐个检查 `data` 以外的文件。有任何一处就会列出位置。

## 目前的限制

- 界面只有中文，金额只支持美元
- 地图只支持美国本土

## 许可证

MIT
