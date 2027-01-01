"""全部用虚构数据，不读个人账本。运行：python -m unittest"""
import asyncio
import io
import json
import re
import shutil
import tempfile
import tomllib
import unittest
from contextlib import redirect_stdout
from datetime import date
from decimal import Decimal as D
from pathlib import Path
from unittest import mock

from mcp import Client
from openpyxl import Workbook

from where_it_went import lang, ledger, page, privacy
from where_it_went.importers import alipay_csv, boa_pdf, generic_csv, robinhood_csv, wechat_xlsx
from where_it_went.ledger import BookError, build, check_statements, create, drop_returned
from where_it_went.places import Places
from where_it_went.rules import HERE, UNKNOWN, Rules, toml
from where_it_went.server import create_server

ROOT = Path(__file__).resolve().parent.parent
EXAMPLE = ROOT / "example"


def row(y, *cells):
    return [(x, y, w) for x, w in cells]


class Temp(unittest.TestCase):
    def setUp(self):
        self.dir = Path(tempfile.mkdtemp())
        self.addCleanup(shutil.rmtree, self.dir)
        lang.use("zh")

    def file(self, name, text):
        p = self.dir / name
        p.parent.mkdir(parents=True, exist_ok=True)
        p.write_text(text, encoding="utf-8")
        return p


class Importers(Temp):
    def test_csv_checks_running_balance(self):
        good = self.file("a.csv", "date,desc,amount,balance\n2026-01-01,A,-5.00,95.00\n2026-01-02,B,-1.50,93.50\n")
        self.assertEqual([r["amount"] for r in generic_csv.read(good, "x", [])["rows"]], [D("-5.00"), D("-1.50")])
        bad = self.file("b.csv", "date,desc,amount,balance\n2026-01-01,A,-5.00,95.00\n2026-01-02,B,-1.50,93.00\n")
        with self.assertRaisesRegex(ValueError, "第 3 行余额对不上"):
            generic_csv.read(bad, "x", [])

    def test_csv_with_named_columns(self):
        p = self.dir / "w.csv"
        p.write_bytes("导出说明\n共 4 笔\n交易时间,交易对方,商品,收/支,金额,状态\n2026/1/5 12:30,小店,午饭,支出,￥12.50,成功\n2026/1/4 09:00,小店,退款,收入,\"￥1,002.00\",成功\n2026/1/3 09:00,别家,书,支出,￥9.00,已关闭\n".encode("gbk"))
        options = {"columns": {"date": "交易时间", "desc": ["交易对方", "商品"], "amount": "金额"}, "out": {"收/支": ["支出"]}, "in": {"收/支": ["收入"]}, "skip": {"状态": ["已关闭"]}}
        got = [(r["date"], r["desc"], r["amount"]) for r in generic_csv.read(p, "w", [], **options)["rows"]]
        self.assertEqual(got, [("2026-01-05", "小店 · 午饭", D("-12.50")), ("2026-01-04", "小店 · 退款", D("1002.00"))])
        with self.assertRaisesRegex(ValueError, "分不清是支出还是收入"):
            generic_csv.read(p, "w", [], **{**options, "in": {}})
        with self.assertRaisesRegex(ValueError, "没有找到含有这些列的表头"):
            generic_csv.read(p, "w", [], **{**options, "skip": {"写错的列": ["x"]}})

    def test_csv_paid_and_received_newest_first(self):
        p = self.file("b.csv", "Posted,Memo,Paid,Received,Left\n01/03/2026,B,,5.00,90.00\n01/02/2026,A,15.00,,85.00\n")
        columns = {"date": "Posted", "desc": "Memo", "paid": "Paid", "received": "Received", "balance": "Left"}
        rows = generic_csv.read(p, "b", [], columns=columns, date_format="%m/%d/%Y", newest_first=True)["rows"]
        self.assertEqual([(r["date"], r["amount"]) for r in rows], [("2026-01-02", D("-15.00")), ("2026-01-03", D("5.00"))])

    def test_robinhood_flips_sign_and_checks_balance(self):
        head = "Date,Amount,Balance,Status,Type,Description\n"
        p = self.file("r.csv", head + "2026-01-03,9.00,,Pending,Purchase,C\n2026-01-02,-20.00,0.00,Posted,Payment,Pay\n2026-01-01,20.00,20.00,Posted,Purchase,A\n2026-01-01,7.00,0.00,Declined,Purchase,B\n")
        got = [(r["desc"], r["amount"], r["section"]) for r in robinhood_csv.read(p, "x", [])["rows"]]
        self.assertEqual(got, [("A", D("-20.00"), "purchase"), ("Pay", D("20.00"), "payment"), ("C", D("-9.00"), "pending")])
        p = self.file("s.csv", head + "2026-01-01,20.00,21.00,Posted,Purchase,A\n")
        with self.assertRaisesRegex(ValueError, "余额对不上"):
            robinhood_csv.read(p, "x", [])

    def test_boa_debit_layout(self):
        words = (row(10, (40, "Beginning"), (90, "balance"), (130, "on"), (150, "January"), (190, "1,"), (210, "2026"), (500, "$100.00"))
                 + row(30, (40, "Ending"), (90, "balance"), (130, "on"), (150, "January"), (190, "31,"), (210, "2026"), (500, "$85.00"))
                 + row(50, (40, "ATM"), (70, "and"), (100, "debit"), (140, "card"), (170, "subtractions"))
                 + row(70, (40, "01/05/26"), (100, "WALMART"), (160, "STORE")) + [(500, 72, "-15.00")]
                 + row(90, (100, "MADISON"), (160, "WI")))
        with mock.patch.object(boa_pdf, "load", return_value=([words], "")):
            r = boa_pdf.read_debit(Path("x.pdf"), "d", [])
        self.assertEqual(r["rows"], [dict(account="d", date="2026-01-05", desc="WALMART STORE MADISON WI", amount=D("-15.00"), section="atm and debit card subtractions")])
        self.assertEqual((r["open"], r["close"]), (D("100.00"), D("85.00")))

    def test_boa_credit_crosses_new_year(self):
        words = (row(10, (40, "Previous"), (80, "Balance"), (500, "$0.00")) + row(30, (40, "New"), (60, "Balance"), (100, "Total"), (500, "$12.00"))
                 + row(50, (40, "Purchases"), (90, "and"), (110, "Adjustments"))
                 + row(70, (40, "12/30"), (80, "12/31"), (120, "TARGET"), (180, "MADISON"), (240, "WI"), (400, "1234"), (520, "12.00")))
        with mock.patch.object(boa_pdf, "load", return_value=([words], "December 24, 2025 - January 23, 2026")):
            r = boa_pdf.read_credit(Path("x.pdf"), "c", [])
        self.assertEqual((r["start"], r["end"]), (date(2025, 12, 24), date(2026, 1, 23)))
        self.assertEqual([(x["date"], x["desc"], x["amount"]) for x in r["rows"]], [("2025-12-30", "TARGET MADISON WI", D("-12.00"))])
        self.assertEqual(r["open"] + sum(x["amount"] for x in r["rows"]), r["close"])


class Wechat(Temp):
    HEAD = ["交易时间", "交易类型", "交易对方", "商品", "收/支", "金额(元)", "支付方式", "当前状态", "交易单号", "商户单号", "备注"]
    # 微信的次序是新的在前
    ROWS = [
        ("2026-01-09 10:00:00", "转账", "小明 (晴天)", "转账备注:微信转账", "支出", 700, "零钱", "对方已收钱", "/"),
        ("2026-01-08 10:00:00", "商户消费", "拼多多平台商户", "/", "支出", 50, "零钱", "支付成功", "/"),
        ("2026-01-07 10:00:00", "零钱提现", "某银行(0000)", "/", "/", 60.1, "某银行储蓄卡(0000)", "提现已到账", "服务费¥0.10"),
        ("2026-01-06 10:00:00", "商户消费", "必胜客", "/", "支出", 30, "零钱", "支付成功", "/"),
        ("2026-01-05 10:00:00", "其他", "跨境汇款-来自某汇款", "/", "收入", 100, "/", "已到账", "/"),
        ("2026-01-04 10:00:00", "淘宝平台-退款", "淘宝平台", "/", "收入", 5, "零钱", "已退款¥5.00", "/"),
        ("2026-01-03 10:00:00", "转账-退款", "/", "转账备注:微信转账", "收入", 9, "零钱", "已全额退款", "/"),
        ("2026-01-03 09:00:00", "转账", "小红", "转账备注:微信转账", "支出", 9, "零钱", "对方已退还", "/"),
        ("2026-01-02 10:00:00", "商户消费", "淘宝平台商户", "/", "支出", 20, "某银行储蓄卡(0000)", "支付成功", "/"),
    ]

    def bill(self, name="w.xlsx", spent="5笔 809.00元", got="3笔 114.00元"):
        wb = Workbook()
        for line in ("微信支付账单明细", f"收入：{got}", f"支出：{spent}", "中性交易：1笔 60.10元"):
            wb.active.append([line])
        wb.active.append(self.HEAD)
        for r in self.ROWS:
            wb.active.append([*r[:8], "1", "1", r[8]])
        p = self.dir / name
        p.parent.mkdir(parents=True, exist_ok=True)
        wb.save(p)
        return p

    def test_reads_and_checks_totals(self):
        rows = wechat_xlsx.read(self.bill(), "w", [])["rows"]
        self.assertEqual((rows[0]["desc"], rows[0]["amount"], rows[-1]["desc"]), ("淘宝平台商户", D("-20.00"), "微信转账给 晴天"))
        with self.assertRaisesRegex(ValueError, "支出对不上"):
            wechat_xlsx.read(self.bill(spent="5笔 810.00元"), "w", [])

    async def ask(self, book, tool, **args):
        async with Client(create_server(book)) as c:
            return (await c.call_tool(tool, args)).structured_content

    def test_two_currencies_stay_apart(self):
        book = self.dir / "book"
        self.bill("book/statements/w/a.xlsx")
        self.file("book/statements/b/b.csv", "date,desc,amount\n2026-01-02,Walmart,-7.00\n")
        self.file("book/accounts.toml", '''[[accounts]]
id = "b"
name = "Bank"
[[accounts]]
id = "w"
name = "微信支付"
currency = "CNY"
[[sources]]
format = "csv"
account = "b"
files = "statements/b/*.csv"
[[sources]]
format = "wechat-xlsx"
account = "w"
files = "statements/w/*.xlsx"
overlap = true
''')
        def yuan(rules):
            self.file("book/rules.toml", rules)
            made = page.make(book)
            got = page.totals(made["data"])
            self.assertEqual(got["USD"]["total"], 700)
            return got["CNY"]["total"], made["rows"]
        self.assertEqual(yuan("")[0], 79510)
        swap = '[[exchanged]]\ndate = "2026-01-09"\npayee = "晴天"\namount = 700\n'
        self.assertEqual(yuan(swap)[0], 9510)
        # 汇来的 100 先抵必胜客 30，再抵提现 60 和手续费 0.1，剩 9.9 不够抵拼多多，那笔照原数算
        total, rows = yuan("remittances_counted = true\n" + swap)
        self.assertEqual(total, 1500 + 5000)
        self.assertEqual([r["why"] for r in rows if r["desc"] == "必胜客"], ["汇款已计入"])
        # 对方只转来 300，没有还清，700 一分不减
        self.ROWS = [("2026-01-10 10:00:00", "转账", "小明 (晴天)", "转账备注:微信转账", "收入", 300, "/", "已存入零钱", "/"), *self.ROWS]
        self.bill("book/statements/w/a.xlsx", got="4笔 414.00元")
        self.assertEqual(yuan("loans_offset = true\n")[0], 79510)
        # 又转来 400，两笔正好还清，700 整笔不算
        self.ROWS = [("2026-01-11 10:00:00", "转账", "小明 (晴天)", "转账备注:微信转账", "收入", 400, "/", "已存入零钱", "/"), *self.ROWS]
        self.bill("book/statements/w/a.xlsx", got="5笔 814.00元")
        self.assertEqual(yuan("loans_offset = true\n")[0], 9510)
        self.assertEqual(yuan("loans_offset = true\n" + swap)[0], 9510)
        with self.assertRaisesRegex(BookError, "没有对应的转账"):
            yuan(swap.replace("700", "701"))
        # 写明按当天汇率算成美元的，从人民币里移到美元里。周末用前一个有的汇率，查不到就停下
        dinner = '[[in_dollars]]\nmatch = "拼多多"\n'
        with self.assertRaisesRegex(BookError, "汇率"):
            yuan(dinner)
        self.file("book/rates.csv", "date,cny_per_usd\n2026-01-01,8\n2026-01-03,7\n")
        self.file("book/rules.toml", dinner)
        data = page.make(book)["data"]
        moved = [t for t in data["tx"] if len(t) > 7]
        self.assertTrue(moved)
        self.assertEqual([page.spent_in(data, t) for t in moved], ["USD"] * len(moved))
        got = page.totals(data)
        self.assertEqual(got["CNY"]["total"], 79510 - sum(t[7] for t in moved))
        self.assertEqual(got["USD"]["total"], 700 + sum(t[5] for t in moved))
        self.assertTrue(all(t[5] in (round(t[7] / 7), round(t[7] / 8)) for t in moved))
        # 两种货币都有时，网页要有每一天的汇率才写合计。缺了只提示，不停下
        self.assertEqual(set(data["rates"]), {t[0] for t in data["tx"]})
        self.assertLessEqual(set(data["rates"].values()), {7.0, 8.0})
        self.file("book/rates.csv", "date,cny_per_usd\n2020-01-01,8\n")
        self.file("book/rules.toml", "")
        made = page.make(book)
        self.assertEqual(made["data"]["rates"], {})
        self.assertTrue(any("rates.csv" in n for n in made["notices"]))
        yuan("")
        got = asyncio.run(self.ask(book, "spending"))
        self.assertEqual((got["currency"], got["total"], got["other_currencies"]), ("USD", 7, ["CNY"]))
        self.assertEqual(asyncio.run(self.ask(book, "spending", account="w"))["currency"], "CNY")
        self.assertEqual(set(asyncio.run(self.ask(book, "build"))["by_currency"]), {"USD", "CNY"})


class Alipay(Temp):
    HEAD = "交易时间,交易分类,交易对方,对方账号,商品说明,收/支,金额,收/付款方式,交易状态,交易订单号,商家订单号,备注,"
    ROWS = [
        "2026-01-09 10:00:00,退款,某旗舰店,a***@x.com,退款-雨伞,不计收支,5.00,,退款成功,102_1,,,",
        "2026-01-08 10:00:00,转账红包,晴天(小明),b***@x.com,转账,支出,60.00,余额宝,交易成功,105,,,",
        "2026-01-07 10:00:00,投资理财,余额宝,/,余额宝-自动转入,不计收支,8.00,,交易成功,104,,,",
        "2026-01-06 10:00:00,餐饮美食,某人,c***@x.com,收钱码收款,支出,30.00,余额宝,交易成功,103,,,",
        "2026-01-05 10:00:00,日用百货,某旗舰店,a***@x.com,雨伞,支出,20.00,余额宝,交易成功,102,,,",
        "2026-01-04 10:00:00,日用百货,某旗舰店,a***@x.com,水杯,支出,9.00,余额宝,交易关闭,101,,,",
        "2026-01-03 10:00:00,餐饮美食,上海某面馆,d***@x.com,面,支出,15.00,余额宝,交易成功,100,,,",
    ]

    def bill(self, count=5):
        p = self.dir / "a.csv"
        p.write_bytes("\n".join(["支付宝", "收入：0笔 0.00元", f"支出：{count}笔 120.00元", "不计收支：2笔 13.00元", self.HEAD, *self.ROWS]).encode("gb18030"))
        return p

    def test_reads(self):
        rows = alipay_csv.read(self.bill(), "a", [])["rows"]
        got = [(r["desc"], str(r["amount"]), r["section"]) for r in rows]
        self.assertEqual(got, [("上海某面馆 · 餐饮美食", "-15.00", "purchases"), ("某旗舰店 · 日用百货", "-9.00", "returned"), ("某旗舰店 · 日用百货", "-20.00", "purchases"), ("某人 · 收钱码", "-30.00", "code"),
                               ("余额宝-自动转入 · 余额宝", "8.00", "wallet transfer"), ("支付宝转账给 晴天", "-60.00", "person"), ("某旗舰店 · 日用百货", "5.00", "refund")])
        with self.assertRaisesRegex(ValueError, "支出对不上"):
            alipay_csv.read(self.bill(count=6), "a", [])


class Loans(unittest.TestCase):
    def test_only_when_paid_back(self):
        def hit(*moves): return ledger.loans([D(m) for m in moves])
        self.assertEqual(hit(-500, 500), {0, 1})
        self.assertEqual(hit(-900, 300, 300, 300), {0, 1, 2, 3})
        self.assertEqual(hit(1000, -400, -600), {0, 1, 2})
        self.assertEqual(hit(-600, 650), {0, 1})
        # 只转回来一点，或者转回来的远多过转出去的，不是借还
        self.assertEqual(hit(-6000, 99), set())
        self.assertEqual(hit(1000, 99, -6000), set())
        # 还没还完，已经分几次还过一大半
        self.assertEqual(hit(-9000, 2000, 3000), {0, 1, 2})


class World(Temp):
    def test_cities_abroad(self):
        places = Places(self.dir)
        self.assertEqual(places.find("SOME HOTEL LONDON GB")[0]["n"], "伦敦")
        self.assertEqual(places.named("上海某面馆")["s"], "中国")
        self.assertIsNone(places.named("上海某网络科技有限公司"))

    def test_city_told_by_user(self):
        (self.dir / "rules.toml").write_text('[[visited]]\nmatch = "corner grocer"\ncity = "Austin TX"\nsince = "2030-01-01"\nuntil = "2030-03-31"\n', encoding="utf-8")
        rules = Rules(self.dir, [])
        self.assertEqual(rules.city("Corner Grocer · 日用百货", "2030-02-01"), ["Austin TX"])
        self.assertIsNone(rules.city("Corner Grocer · 日用百货", "2030-04-01"))
        (self.dir / "rules.toml").write_text('[[visited]]\nmatch = "corner grocer"\ncity = ""\n', encoding="utf-8")
        self.assertEqual(Rules(self.dir, []).city("Corner Grocer", "2030-02-01"), [])

    def test_ticket_covers_every_stop(self):
        (self.dir / "rules.toml").write_text('[[visited]]\nmatch = "night bus"\ncity = ["Austin TX", "Dallas TX"]\n', encoding="utf-8")
        rules = Rules(self.dir, [])
        self.assertEqual(rules.city("Night Bus", "2030-02-01"), ["Austin TX", "Dallas TX"])
        rows = [{"date": "2030-02-01", "account": "card", "desc": "Night Bus", "amount": D("-20"), "currency": "USD", "kind": "支出", "why": "旅行与出行"}]
        data = page.payload(self.dir, {"accounts": [{"id": "card", "name": "Card"}]}, rules, rows, "2030-02-01")
        self.assertEqual([data["cities"][i]["n"] for i in data["tx"][0][6]], ["Austin", "Dallas"])
        self.assertEqual(page.totals(data)["USD"]["total"], 2000)


class Checks(unittest.TestCase):
    def statement(self, start, end, opening, closing, *amounts):
        return dict(rows=[dict(amount=D(a)) for a in amounts], start=date.fromisoformat(start), end=date.fromisoformat(end), open=D(opening), close=D(closing))

    def test_gap_and_difference(self):
        p = Path("a.pdf")
        first = self.statement("2026-01-01", "2026-01-31", "0", "-10", "-10")
        self.assertEqual(check_statements([(p, "a", first)]), ([], []))
        problems, _ = check_statements([(p, "a", self.statement("2026-01-01", "2026-01-31", "0", "-10", "-9"))])
        self.assertIn("差 1", problems[0])
        problems, _ = check_statements([(p, "a", first), (p, "a", self.statement("2026-03-01", "2026-03-31", "-10", "-10"))])
        self.assertIn("之间没有月结单", problems[0])

    def test_gap_at_zero_is_only_a_notice(self):
        p = Path("a.pdf")
        problems, notices = check_statements([(p, "a", self.statement("2026-01-01", "2026-01-31", "5", "0", "-5")), (p, "a", self.statement("2026-03-01", "2026-03-31", "0", "0"))])
        self.assertEqual(problems, [])
        self.assertEqual(len(notices), 1)


class Classifying(Temp):
    def setUp(self):
        super().setUp()
        self.file("rules.toml", 'ignore_payees = ["sam example"]\n[categories]\n"餐饮" = [\'harbor books\']\n[subcategories."餐饮"]\n"快餐与售货机" = [\'harbor\']\n')
        self.rules = Rules(self.dir, ["Alex Example"])

    def kind(self, desc, amount="-10", section=""):
        return self.rules.classify(desc, D(amount), section)

    def test_rules(self):
        cases = {
            ("WALMART.COM", "-10", ""): ("支出", "超市与食品"),
            ("BANK OF AMERICA CREDIT CARD Bill Payment DES:PAYMNT", "-10", ""): ("排除", "信用卡还款"),
            ("Zelle payment to ALEX EXAMPLE", "-10", ""): ("排除", "自有账户划转"),
            ("Zelle payment to SAM EXAMPLE", "-10", ""): ("排除", "指定不计入"),
            ("Zelle payment to TARGET LEE", "-10", ""): ("支出", "私人转账"),
            ("Zelle payment from TARGET LEE", "10", "deposits"): ("排除", "Zelle 转入"),
            ("ACME PAYROLL", "900", "deposits"): ("排除", "收入与存款"),
            ("NY STATE NYSTTAXRFD", "50", "deposits"): ("排除", "退税"),
            ("AMAZON REFUND", "10", "deposits"): ("支出", "网购与购物"),
            ("CLOUDFLARE（其余由 OnePay 付）", "-10", ""): ("支出", "软件与订阅"),
            ("HARBOR BOOKS", "-10", ""): ("支出", "餐饮"),
            ("QWXYZ", "-10", ""): ("支出", UNKNOWN),
            ("QWXYZ", "-10", "pending"): ("待确认", "尚未过账"),
        }
        for args, want in cases.items():
            with self.subTest(args[0]):
                self.assertEqual(self.kind(*args), want)

    def test_personal_subcategory_and_typo(self):
        self.assertEqual(self.rules.sub("餐饮", "HARBOR BOOKS"), "快餐与售货机")
        self.assertEqual(self.rules.sub("餐饮", "SOME CAFE"), "餐馆与外卖")
        # 给接住其余的那个子类加规则，别的商家不能受影响
        self.file("rules.toml", '[subcategories."餐饮"]\n"餐馆与外卖" = [\'blue lantern\']\n')
        mine = Rules(self.dir, [])
        self.assertEqual([mine.sub("餐饮", d) for d in ("BLUE LANTERN", "SOME CAFE", "KFC")], ["餐馆与外卖", "餐馆与外卖", "快餐与售货机"])
        self.file("rules.toml", '[subcategories."餐饮"]\n"写错的名字" = [\'x\']\n')
        with self.assertRaisesRegex(ValueError, "写错的名字"):
            Rules(self.dir, [])

    def test_returned_zelle(self):
        def z(day, way, who, amount):
            why = "私人转账" if way == "to" else "Zelle 转入"
            return dict(date=day, desc=f"Zelle payment {way} {who}", amount=D(amount), kind="支出" if way == "to" else "排除", why=why)
        rows = [z("2026-01-01", "to", "JO", "-50"), z("2026-01-03", "from", "JO", "50"), z("2026-02-01", "to", "JO", "-50"), z("2026-02-20", "from", "JO", "30")]
        drop_returned(rows, [dict(date="2026-02-01", payee="jo", sent=50)])
        self.assertEqual((rows[0]["kind"], rows[2]["kind"], rows[2]["amount"]), ("排除", "排除", D("-50")))
        with self.assertRaises(BookError):
            drop_returned(rows, [dict(date="2026-05-01", payee="jo", sent=1)])


class Page(Temp):
    def test_names_and_places(self):
        rules, places = Rules(self.dir, []), Places(self.dir)
        self.assertEqual(page.merchant("CORNER BAKERY MADISON WI", rules, places), "Corner Bakery")
        self.assertEqual(places.find("CORNER BAKERY MADISON WI")[0]["n"], "Madison")
        self.assertIsNone(places.find("SHOP 510-555-0100 CA")[0])

    def test_example_book(self):
        book = self.dir / "book"
        shutil.copytree(EXAMPLE, book, ignore=shutil.ignore_patterns("output"))
        conf, rules, rows, checked, notices, asof = build(book)
        out, data = page.write(book, conf, rules, rows, asof)
        self.assertEqual(sum(t[5] for t in data["tx"]), sum(-r["amount"] for r in rows if r["kind"] == "支出") * 100)
        html = out.read_text(encoding="utf-8")
        shown = json.loads(re.search(r"const DATA=(\{.*?\});\n", html, re.S)[1])
        # 同一个网页带两种语言，切到英文时换上另存的那部分
        en = shown.pop("en")
        self.assertEqual(shown, data)
        self.assertEqual([a["name"] for a in en["accts"]], [page.names(book).get(a["name"], a["name"]) for a in data["accts"]])
        self.assertEqual(len(en["cities"]), len(data["cities"]))
        self.assertNotRegex(html, r"__DATA__|/\*(STYLE|SCRIPT)\*/|https?://(?!www\.w3\.org)")

    def test_subscriptions(self):
        (self.dir / "rules.toml").write_text('[[subscriptions]]\nname = "Gym"\nmatch = "^gym"\n[[subscriptions]]\nname = "Domain"\nmatch = "^domain"\nevery = "year"\nended = true\n', encoding="utf-8")
        rules = Rules(self.dir, [])
        rows = [("2026-09-05", "GYM", 900), ("2026-10-05", "GYM", 900), ("2026-11-05", "GYM", 1000), ("2026-11-05", "GYM", 200), ("2026-11-08", "GYM", -200),
                ("2026-06-01", "DOMAIN", 1500), ("2026-11-01", "NETFLIX.COM", 1799), ("2026-02-01", "GOLD ANNUAL SUB", 5000)]
        held = {}
        for i, (day, desc, _) in enumerate(rows):
            held.setdefault(rules.subscription(desc, day), []).append(i)
        tx = [[day, 0, "", "", desc, v, []] for day, desc, v in rows]
        seen = lambda asof: {p["name"]: (p["price"], p["live"], len(p["tx"])) for p in page.plans(rules, tx, held, ["USD"], asof)}
        self.assertEqual(seen("2026-12-10"), {"Gym": (1200, True, 5), "Domain": (1500, False, 1), "Robinhood Gold": (5000, True, 1)})
        self.assertFalse(seen("2027-01-10")["Gym"][1])

    def test_english_page_has_no_chinese_left(self):
        book = self.dir / "book"
        shutil.copytree(ROOT / "example", book, ignore=shutil.ignore_patterns("output"))
        zh = page.make(book)["data"]
        en = page.make(book, "en")["data"]
        self.assertEqual([(t[0], t[2], t[5]) for t in zh["tx"]], [(t[0], t[2], t[5]) for t in en["tx"]])
        shown = [t[3] + t[4] for t in en["tx"]] + [en["names"].get(t[2], t[2]) for t in en["tx"]] + [a["name"] for a in en["accts"]] + [c["n"] + c["s"] for c in en["cities"]]
        self.assertFalse([x for x in shown if re.search(r"[\u3000-\u9fff\uff00-\uffef]", x)])

    def test_every_built_in_name_has_its_own_english(self):
        common, names = toml(HERE / "common_rules.toml"), toml(HERE / "english.toml")["names"]
        used = [*common["categories"], *common["merchants"], *(n for t in common["subcategories"].values() for n in t)]
        self.assertFalse([n for n in used if re.search(r"[\u4e00-\u9fff]", n) and n not in names])
        self.assertEqual(len(names), len(set(names.values())))

    def test_every_currency_has_a_rate_for_ranking(self):
        app = (HERE / "web" / "app.js").read_text(encoding="utf-8")
        rates = re.search(r"PER_USD=\{([^}]+)\}", app)[1]
        self.assertEqual({r.split(":")[0] for r in rates.split(",")}, set(ledger.SYMBOLS))

    def test_every_category_belongs_to_one_of_the_eight_groups(self):
        app = (HERE / "web" / "app.js").read_text(encoding="utf-8")
        groups = re.findall(r"\['([^']+)','[^']+',\d+,([^\]]+)\]", app[app.index("const GROUPS="):app.index("const has=")])
        self.assertEqual(len(groups), 8)
        held = [c for _, members in groups for c in re.findall(r"'([^']+)'", members)]
        self.assertEqual(len(held), len(set(held)))
        self.assertFalse(set(toml(HERE / "common_rules.toml")["categories"]) - set(held))
        self.assertFalse({name for name, _ in groups} - set(toml(HERE / "english.toml")["names"]))

    def test_english_book_and_rule_names(self):
        book = self.dir / "book"
        lang.use("en")
        create(book)
        self.assertEqual(toml(book / "accounts.toml")["language"], "en")
        (book / "rules.toml").write_text('''[categories]
"Dining" = ['joe']
"餐饮" = ['ann']
[subcategories."Dining"]
"Fast food and vending" = ['joe']
''', encoding="utf-8")
        rules = Rules(book, [])
        self.assertEqual([rules.classify(d, D(-1), "")[1] for d in ("JOE", "ANN")], ["餐饮", "餐饮"])
        self.assertEqual(rules.sub("餐饮", "JOE"), "快餐与售货机")

    def test_private_check_finds_leaks(self):
        self.file("data/accounts.toml", 'owner = ["Alex Example"]\n[[accounts]]\nid = "a"\nname = "a"\nlast4 = "9731"\n')
        self.file("app.py", "x = 1\n")
        with redirect_stdout(io.StringIO()):
            self.assertEqual(privacy.check(self.dir, self.dir / "data"), 0)
            self.file("app.py", "x = 1\ncard = '9731'\n")
            self.assertEqual(privacy.check(self.dir, self.dir / "data"), 1)



class Packaging(unittest.TestCase):
    def test_package_never_takes_the_data_folder(self):
        with open(ROOT / "pyproject.toml", "rb") as f:
            targets = tomllib.load(f)["tool"]["hatch"]["build"]["targets"]
        packed = targets["sdist"]["only-include"] + targets["wheel"]["packages"] + list(targets["wheel"]["force-include"])
        self.assertFalse([p for p in packed if p.split("/")[0] == "data" or "output" in p or not (ROOT / p).exists()])


class Agent(Temp, unittest.IsolatedAsyncioTestCase):
    async def test_from_file_to_answer(self):
        book = self.dir / "book"
        good = self.file("good.csv", "Posted,Shop,Paid,Left\n2026-01-01,Qwxyz Hall,5.00,95.00\n2026-02-02,Walmart,1.50,93.50\n")
        bad = self.file("bad.csv", "Posted,Shop,Paid,Left\n2026-03-01,Qwxyz Hall,5.00,88.50\n2026-03-02,Walmart,1.00,80.00\n")
        options = {"columns": {"date": "Posted", "desc": "Shop", "paid": "Paid", "balance": "Left"}}
        async with Client(create_server(book)) as client:
            async def call(tool, fails=False, /, **args):
                r = await client.call_tool(tool, args)
                self.assertEqual(r.is_error, fails, r.content)
                return r.content[0].text if fails else r.structured_content

            await call("add_account", id="bank", name="Bank")
            self.assertIn("Posted,Shop,Paid,Left", (await call("preview_file", path=str(good)))["head"])
            added = await call("add_file", path=str(good), account="bank", options=options)
            self.assertEqual((added["total"], [u["desc"] for u in added["unclassified"]]), (6.5, ["Qwxyz Hall"]))

            def state(): return {p: p.read_bytes() for p in book.rglob("*") if p.is_file() and "output" not in p.parts}
            before = state()
            self.assertIn("余额对不上", await call("add_file", True, path=str(bad), account="bank"))
            self.assertIn("已经在账本里", await call("add_file", True, path=str(good), account="bank"))
            self.assertIn("没有交易受影响", await call("add_rule", True, match="nowhere", category="餐饮"))
            self.assertEqual(state(), before)

            self.assertEqual((await call("add_rule", match="Qwxyz", category="餐饮"))["unclassified"], [])
            await call("add_rule", match="Qwxyz", category="超市与食品")
            got = await call("spending", period="2026-01", category="超市与食品")
            self.assertEqual((got["total"], got["count"]), (5.0, 1))
            self.assertEqual((await call("add_rule", match="Qwxyz", category="不计入"))["total"], 1.5)


    async def test_english_service_answers_in_english(self):
        chinese = re.compile(r"[\u3000-\u9fff\uff00-\uffef]")
        src = self.file("in/card.csv", "Date,What,Amount\n12/19/2026,SQ *BLUE LANTERN CHICAGO IL,-38.50\n12/15/2026,Payment Thank You-Mobile,310.00\n")
        async with Client(create_server(self.dir / "book", "en")) as c:
            said = [t.description for t in (await c.list_tools()).tools]
            for tool, args in [
                ("status", {}), ("preview_file", {"path": str(src)}), ("add_account", {"id": "card", "name": "Card", "last4": "0007"}),
                ("add_file", {"path": str(src), "account": "card"}),
                ("add_file", {"path": str(src), "account": "card", "options": {"columns": {"date": "Date", "desc": "What", "amount": "Amount"}, "date_format": "%m/%d/%Y"}}),
                ("add_rule", {"match": "blue lantern", "category": "Food"}),
                ("add_rule", {"match": "blue lantern", "category": "Dining", "subcategory": "Restaurants and takeout"}),
                ("spending", {"category": "Dining", "group_by": "account"}), ("status", {}),
            ]:
                said.append(str((await c.call_tool(tool, args)).content))
        self.assertFalse([x for x in said if chinese.search(x)])
        self.assertIn("Card 0007", said[-2])
        self.assertIn('"Dining"', (self.dir / "book/rules.toml").read_text(encoding="utf-8"))
        self.assertFalse(chinese.search((self.dir / "book/output/transactions.csv").read_text(encoding="utf-8-sig")))

    async def test_agent_reads_a_file_without_a_reader(self):
        shot = self.file("in/wallet.png", "x")
        rows = [{"date": "2026-12-02", "desc": "WAL-MART #1 HOUSTON TX", "amount": -20.10}, {"date": "2026-12-05", "desc": "AMAZON MKTPLACE", "amount": 5.05}]
        async with Client(create_server(self.dir / "book")) as c:
            async def call(tool, fails=False, /, **args):
                r = await c.call_tool(tool, args)
                self.assertEqual(r.is_error, fails, r.content)
                return r.content[0].text if fails else r.structured_content
            await call("add_account", id="wallet", name="Wallet")
            self.assertIn("add_transactions", await call("preview_file", True, path=str(shot)))
            self.assertIn("差 1.00", await call("add_transactions", True, account="wallet", transactions=rows, opening_balance=100, closing_balance=83.95))
            self.assertFalse(list((self.dir / "book/statements").rglob("*.csv")))
            made = await call("add_transactions", account="wallet", transactions=rows, opening_balance=100, closing_balance=84.95)
            self.assertEqual((made["total"], made["balance_checked"]), (15.05, True))
            await call("add_transactions", True, account="wallet", transactions=rows, opening_balance=100, closing_balance=84.95)
            # 和已经收进来的有重叠时，重叠的只算一次
            more = await call("add_transactions", account="wallet", transactions=[*rows[1:], {"date": "2026-12-09", "desc": "SHELL OIL", "amount": -30}])
            self.assertEqual((more["total"], more["balance_checked"]), (45.05, False))
            await call("add_rule", True, match="shell oil", category="水电燃气")
            await call("add_rule", match="shell oil", category="水电燃气", new_category=True)
            self.assertEqual((await call("spending", category="水电燃气"))["total"], 30)
            self.assertIn("水电燃气", (await call("status"))["categories"])


if __name__ == "__main__":
    unittest.main()
