<div align="center">

<picture>
  <source media="(prefers-color-scheme: dark)" srcset="docs/logo/logo-dark.svg">
  <img src="docs/logo/logo.svg" alt="钱去哪儿了" height="88">
</picture>

# where-it-went

**把银行账单丢给 Agent，换回一页看得懂的支出账单。**

[开始用](#开始用) · [看效果](#看效果) · [数字为什么对得上](#数字为什么对得上) · [支持哪些账单](#支持哪些账单) · [你的数据](#你的数据) · [更新记录](CHANGELOG.md) · [English](README.en.md)

</div>

![账单首页，按年、按月、按卡、按类别列出全部支出，右下是长期订阅](docs/screenshot.png)

想知道一年花了多少，把几张卡的账单加起来是不对的。刷卡记一次，还信用卡又记一次，转给自己的钱也像是花掉了，退款还混在里面。

where-it-went 把所有账单合成一份，每笔消费只算一次，余额核对到分，归好类，写成一个网页。

## 开始用

把这句话发给你的 Agent：

```text
帮我用 https://github.com/Taoshuke/where-it-went 看看今年钱都花哪了。
```

它会自己装好，问你平时用哪几张卡，再告诉你账单去哪里下载。你只要登录银行，把文件下载下来。

Agent 要能在你的电脑上运行命令，并且支持 MCP，例如 Claude Code。不用 Agent 也可以[自己运行](#自己运行)。

## 看效果

**点开任何一个数字，都能看到它由哪些支出组成。** 这是 2026 年的超市与餐饮，往下翻是每一笔。

![2026 年超市与餐饮的明细，包括每月金额、子类和最大的几笔](docs/category.png)

**每个月固定要扣多少，首页就有。** 长期订阅按月付和按年付分开列，写明每项多少钱、下次哪天扣。停掉的收在明细里。

**钱花在哪些城市，地图上看得到。** 点一座城市，列出在那里的每一笔。

![标出消费城市的世界地图](docs/map.png)

**之后有新账单，或者想查一笔账，直接跟 Agent 说。**

> **你**　把下载文件夹里的 freedom-card-december.csv 收进账本，这是我的 Freedom 信用卡。
>
> **Agent**　Freedom 信用卡的 12 月账单已经收进账本。
>
> - **净支出 $165.41**：里面已经减掉了 12/17 那笔 $23.99 的 Amazon 退款。
> - **没有算支出**：12/15 的 $310.00 还款（Payment Thank You）是你在还这张卡，所以没算进去。
> - **我自己归的类**：SQ *BLUE LANTERN 原来认不出是什么店。账单上它的类别是 Food & Drink，所以我把它归到「餐饮 / 餐馆与外卖」。
>
> **你**　今年吃饭一共花了多少？
>
> **Agent**　2026 年到现在，吃饭一共花了 **$444.76**，共 30 笔。最贵的一顿是 10/25 的本地餐馆，$41.91。

## 数字为什么对得上

读账单可以交给 Agent，算账和核对都由程序来做。左边是银行账单上的原文，右边是程序的处理。

| 账单原文 | 金额 | 处理 |
|---|--:|---|
| `CHECKCARD 0105 WAL-MART HOUSTON TX` | -52.10 | **计入**，Walmart，综合超市，Houston |
| `AMAZON MKTPLACE REFUND` | +23.99 | **冲减**，从网购支出里减掉 |
| `Online payment to CRD 0002` | -800.00 | **不算**，这是还信用卡，刷卡时已经算过 |
| `Zelle payment to ALEX SAMPLE` | -300.00 | **不算**，收款人是你自己 |
| `SQ *QWXYZ LLC` | -18.00 | **待归类**，先计入，再列出来问你 |

- **差一分钱就停。** 账单上有余额的，期初加上全部交易必须等于期末
- **少一份也能发现。** 程序直接读的 PDF 月结单，相邻两份的日期和余额要接得上，接不上就指出缺在哪里
- **读错了收不进来。** Agent 读漏或读错一笔，余额就对不上，这份账单不会保存，原有的数据不变
- **归类由你说了算。** 你定的规则排在自带的规则前面，一家店归一次类，以后都照办

## 支持哪些账单

| 账单 | 谁来读 | 怎么核对 |
|---|---|---|
| 美国银行（Bank of America）PDF 月结单 | 程序 | 期初和期末余额，前后两份衔接 |
| Robinhood 信用卡 CSV | 程序 | 每一笔之后的余额 |
| 微信支付账单 Excel | 程序 | 文件里写明的笔数和金额 |
| 支付宝账单 CSV | 程序 | 文件里写明的笔数，收入另核对金额 |
| 其他银行的 CSV | 程序，先[写明每一列是什么](where_it_went/importers/generic_csv.py) | 有余额那一列就逐笔核对 |
| 其他 PDF、截图、照片 | Agent | 账单上的期初和期末余额 |

账单上没有余额的，没法核对，Agent 会告诉你。

- **货币**　美元和人民币，各自统计。两种都有时，在账本文件夹里放一份每日汇率 `rates.csv`，表头是 `date,cny_per_usd`，网页会按付款当天的汇率多写一个合计
- **类别**　自带的不够用，Agent 会新增，比如水电燃气
- **语言**　中文和英文，在网页右上角切换

## 自己运行

先装好 [uv](https://docs.astral.sh/uv/getting-started/installation/)，它会处理 Python 和依赖，不用下载仓库。

看一眼示例，运行后会在浏览器里打开：

```sh
uvx --from https://github.com/Taoshuke/where-it-went/archive/refs/heads/main.zip where-it-went demo
```

换成你自己的账单，先安装，再建一个放账单的文件夹：

```sh
uv tool install https://github.com/Taoshuke/where-it-went/archive/refs/heads/main.zip
where-it-went init
```

1. 把账单放进用户主目录下的 `where-it-went/statements`
2. 打开 `where-it-went/accounts.toml`，照里面的说明写上有哪些账户
3. 运行 `where-it-went build`，网页在 `where-it-went/output/bills.html`
4. 认不出的商家列在 `output/unclassified.csv`，在 `rules.toml` 里给它们归类，再运行一次 `build`

以后每月放入新账单，运行 `build` 就行。要升级，给安装命令加上 `--reinstall`。

## 你的数据

- **程序不联网。** 除了安装时下载，账单、规则和网页都只在你电脑上的 `where-it-went` 文件夹里，删掉它就全部清除
- **Agent 会看到账单。** 交给 Agent 做时，它读到的内容会发给你所用的模型服务商。不想这样，就[自己运行](#自己运行)
- **想公开自己改过的版本**，把账本放在仓库的 `data` 文件夹，它不会进入版本库。公开前运行 `python -m where_it_went check-private`，查其他文件里有没有漏出你的姓名、卡号和收款人

## 给 Agent 的说明

<details>
<summary>用户让你用这个项目时，照这里做</summary>

<br>

用户多半不懂命令行，也不一定有账单，能自己做的就自己做。

**安装**

1. 已经有 where-it-went 的工具，就跳过安装。
2. 运行 `uvx --version`。没有 uv 就告诉用户要装它，同意后再装。
   - Windows：`powershell -ExecutionPolicy ByPass -c "irm https://astral.sh/uv/install.ps1 | iex"`
   - macOS 和 Linux：`curl -LsSf https://astral.sh/uv/install.sh | sh`
3. 把下面的服务加进你自己的 MCP 配置，对所有项目生效。刚装好 uv 时，`command` 写 uvx 的完整路径，它在用户主目录的 `.local/bin` 里。

   ```json
   {
     "mcpServers": {
       "where-it-went": {
         "command": "uvx",
         "args": ["--from", "https://github.com/Taoshuke/where-it-went/archive/refs/heads/main.zip", "where-it-went", "mcp"]
       }
     }
   }
   ```

   Claude Code 用这一条：

   ```sh
   claude mcp add --scope user where-it-went -- uvx --from https://github.com/Taoshuke/where-it-went/archive/refs/heads/main.zip where-it-went mcp
   ```

4. 工具没有马上出现，就请用户重开会话，把刚才那句话再发一遍。

**拿到账单**

1. 问用户平时用哪几张卡、哪些钱包付钱，只要名字，不要完整卡号。支持美元和人民币。
2. 从最常用的一张开始，有了结果再做下一张。
3. 先看下载文件夹里有没有这张卡的账单。没有就查这家银行现在的下载办法，告诉用户点哪里、选什么日期。能导出 CSV 就用 CSV，不能就下载 PDF 月结单，再不行就截图。
4. 登录和下载由用户自己做，不要向用户要密码和验证码。
5. 用户说下好了，你就去下载文件夹里找，不用让用户报文件名。

**收进来**

按工具自带的说明做。收完告诉用户花了多少、网页在哪、还缺哪几张卡。没有余额可以核对的，也要说明。

</details>

## 许可证

[MIT](LICENSE)
