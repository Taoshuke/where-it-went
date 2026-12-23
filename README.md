# spending-report

[English](README.en.md)

把银行月结单和流水变成一页看得懂的支出账单。程序在你自己的电脑上运行，不联网，生成的网页是一个独立文件，双击就能看。

![示例账单首页，数据均为虚构](docs/screenshot.png)

- 按年、按月、按账户、按类别查看，点开任何一项都能看到逐笔明细
- 月结单逐份核对期初、期末余额，缺一份或差一分钱都会停下来告诉你
- 还信用卡、转给自己、转入券商、转错又退回的钱不算支出，退款冲减支出
- 认不出的商家会列成清单，不会悄悄漏掉

## 先看示例

需要 Python 3.11 或更新的版本。

```
git clone https://github.com/Taoshuke/spending-report.git
cd spending-report
pip install -r requirements.txt
python -m spending_report build example
```

用浏览器打开 `example/output/bills.html`。示例里的人和交易都是虚构的。

## 建自己的账本

```
python -m spending_report init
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
3. 运行 `python -m spending_report build`
4. 打开 `data/output/unclassified.csv`，把认不出的商家写进 `data/rules.toml`，再运行一次

以后每月放入新文件，重复第 3 步即可。

## 支持的文件

| format | 文件 | 余额核对 |
|---|---|---|
| `boa-debit-pdf` | 美国银行借记卡月结单 PDF | 每份核对，相邻两份要衔接 |
| `boa-credit-pdf` | 美国银行信用卡月结单 PDF | 每份核对，相邻两份要衔接 |
| `robinhood-csv` | Robinhood 信用卡手机应用导出的 CSV | 逐笔核对 |
| `csv` | 其他银行，整理成 `date,desc,amount` 三列，支出为负 | 有 `balance` 列就逐笔核对 |

要支持新的银行，在 `spending_report/importers` 里加一个模块，返回同样格式的交易，再登记到 `FORMATS`。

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
python -m spending_report check-private
```

它从你的账本里取出姓名、卡号、收款人和只有你用到的商家与城市，逐个检查 `data` 以外的文件。有任何一处就会列出位置。

## 目前的限制

- 界面只有中文，金额只支持美元
- 地图只支持美国本土

## 许可证

MIT
