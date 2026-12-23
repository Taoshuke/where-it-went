<div align="center">

# where-it-went

**把银行账单丢给 Agent，换回一页看得懂的支出账单。**

[看效果](#看效果) · [怎么工作](#怎么工作) · [快速开始](#快速开始) · [什么账单都行](#什么账单都行) · [English](README.en.md)

</div>

![账单首页，按年、按月、按卡、按类别列出全部支出](docs/screenshot.png)

花销分散在几张卡和几个钱包里，还信用卡、转给自己、退款又混在一起，单看哪一份账单都算不出到底花了多少。

where-it-went 把它们合成一份，核对余额，去掉不是花销的钱，再归好类。

- **数字对得上**：月结单差一分钱、少一份，都会停下来告诉你是哪一份
- **不重复算**：刷卡算一次，还信用卡不再算，退款从支出里减掉
- **不用手工记**：丢给 Agent 就行，也可以自己用一行命令生成
- **留在你的电脑上**：程序不联网，成品是一个网页文件，双击就能打开

## 看效果

**点开任何一个数字，都能看到它由哪些支出组成。** 下图是 2026 年的超市与餐饮，往下翻是每一笔。

![2026 年超市与餐饮的明细，包括每月金额、子类和最大的几笔](docs/category.png)

**还能看到钱花在哪些城市。** 地图可以缩放，点一个城市就列出在那里的每一笔。

![标出消费城市的地图](docs/map.png)

这些图都来自仓库里的 [`example`](example)。它是一份真实账单，金额和日期没有改，人名和卡号已经隐去，城市换成了同一个州里的大城市。

## 怎么工作

银行账单上的原文是这样的，右边是 where-it-went 的处理：

| 账单原文 | 金额 | 处理 |
|---|--:|---|
| `CHECKCARD 0105 WAL-MART #1234 HOUSTON TX` | -52.10 | **Walmart**，综合超市，休斯敦 |
| `AMAZON MKTPLACE REFUND` | +23.99 | **退款**，从网购支出里减掉 |
| `Online payment to CRD 0002` | -800.00 | **不算**，这是还信用卡，刷卡时已经算过 |
| `Zelle payment to ALEX SAMPLE` | -300.00 | **不算**，收款人是你自己 |
| `SQ *QWXYZ LLC` | -18.00 | **待归类**，先算进支出，再列出来问你 |

每次生成都走这四步：

1. **读取**　不管账单是什么格式，都统一成日期、商家、金额，几份文件重叠的交易只算一次
2. **核对**　期初余额加上全部交易要等于期末余额，相邻两份月结单要接得上
3. **归类**　先看你自己定的规则，再看自带的常见商家规则。认不出的商家归一次类，以后都照办
4. **生成**　写出一个独立的网页文件

## 快速开始

先装好 [uv](https://docs.astral.sh/uv/getting-started/installation/)。不用下载仓库，Python 和依赖由它处理。

看一眼效果，运行后会在浏览器里打开上面那份账单：

```sh
uvx --from git+https://github.com/Taoshuke/where-it-went where-it-went demo
```

接下来换成你自己的账单，有两种做法。

### 交给 Agent

任何支持 MCP 的 Agent 都能用。把这一段加进它的 MCP 配置，或者直接发给它，让它自己接上：

```json
{
  "mcpServers": {
    "where-it-went": {
      "command": "uvx",
      "args": ["--from", "git+https://github.com/Taoshuke/where-it-went", "where-it-went", "mcp"]
    }
  }
}
```

然后把账单给它，直接说：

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

这是 Agent 的实际回答，有删节。账本用的是上面那份示例，这张 Freedom 卡的账单是为演示编的。

余额对不上的文件不会收进去，账本保持原样。

### 自己运行

```sh
uv tool install git+https://github.com/Taoshuke/where-it-went
where-it-went init     # 在用户主目录建一个 where-it-went 文件夹
where-it-went build    # 生成其中的 output/bills.html
```

运行 `build` 之前，把账单放进 `where-it-went/statements`，再照着 `accounts.toml` 里的说明写明有哪些账户。

生成之后，认不出的商家会列在 `output/unclassified.csv`。把它们写进 `rules.toml`，再运行一次 `build`。以后每月放入新账单，运行 `build` 即可。

## 什么账单都行

哪家银行、什么格式都不限。CSV、PDF 月结单、手机截图，只要你的 Agent 读得懂，就能收进来。

读账单靠 Agent，把关靠程序。账单上有期初和期末余额的，Agent 读完后由程序核对，读错或读漏一笔就对不上，对不上就不收。没有余额的无法核对，Agent 会告诉你。

类别也不限于自带的这些。没有合适的，Agent 会新增一个，比如水电燃气。

自己运行时没有 Agent 帮忙，要用 CSV，并写明哪一列是日期、商家、金额，[写法在这里](where_it_went/importers/generic_csv.py)。

目前金额只按美元计，地图只有美国本土。界面有中文和英文，在 `accounts.toml` 里把 `language` 写成 `en` 就换成英文。

## 你的数据

- 账单、卡号和规则都放在你自己电脑的 `where-it-went` 文件夹里，删掉它就全部清除
- 除了安装时下载，程序不联网。交给 Agent 做时，它读到的账单内容会发给你所用的模型服务商
- 想改代码并公开自己的版本，把账本放在仓库的 `data` 文件夹，它不会进入版本库。公开前运行 `python -m where_it_went check-private`，它会查其他文件里有没有漏出你的姓名、卡号和收款人

## 许可证

[MIT](LICENSE)
