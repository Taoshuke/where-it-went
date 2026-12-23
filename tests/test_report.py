"""全部用虚构数据，不读个人账本。运行：python -m unittest"""
import io
import json
import re
import shutil
import tempfile
import unittest
from contextlib import redirect_stdout
from datetime import date
from decimal import Decimal as D
from pathlib import Path
from unittest import mock

from where_it_went import page, privacy
from where_it_went.importers import boa_pdf, generic_csv, robinhood_csv
from where_it_went.ledger import BookError, build, check_statements, drop_returned
from where_it_went.places import Places
from where_it_went.rules import UNKNOWN, Rules

ROOT = Path(__file__).resolve().parent.parent
EXAMPLE = ROOT / "example"


def row(y, *cells):
    return [(x, y, w) for x, w in cells]


class Temp(unittest.TestCase):
    def setUp(self):
        self.dir = Path(tempfile.mkdtemp())
        self.addCleanup(shutil.rmtree, self.dir)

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
            ("Zelle payment to TARGET LEE", "-10", ""): ("支出", "Zelle 转账"),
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
        self.file("rules.toml", '[subcategories."餐饮"]\n"写错的名字" = [\'x\']\n')
        with self.assertRaisesRegex(ValueError, "写错的名字"):
            Rules(self.dir, [])

    def test_returned_zelle(self):
        def z(day, way, who, amount):
            why = "Zelle 转账" if way == "to" else "Zelle 转入"
            return dict(date=day, desc=f"Zelle payment {way} {who}", amount=D(amount), kind="支出" if way == "to" else "排除", why=why)
        rows = [z("2026-01-01", "to", "JO", "-50"), z("2026-01-03", "from", "JO", "50"), z("2026-02-01", "to", "JO", "-50"), z("2026-02-20", "from", "JO", "30")]
        drop_returned(rows, [dict(date="2026-02-01", payee="jo", sent=50, back=30)])
        self.assertEqual((rows[0]["kind"], rows[2]["kind"], rows[2]["amount"]), ("排除", "支出", D("-20")))
        with self.assertRaises(BookError):
            drop_returned(rows, [dict(date="2026-05-01", payee="jo", sent=1, back=1)])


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
        self.assertEqual(json.loads(re.search(r"const DATA=(\{.*?\});\n", html, re.S)[1]), data)
        self.assertNotRegex(html, r"__DATA__|/\*(STYLE|SCRIPT)\*/|https?://(?!www\.w3\.org)")

    def test_private_check_finds_leaks(self):
        self.file("data/accounts.toml", 'owner = ["Alex Example"]\n[[accounts]]\nid = "a"\nname = "a"\nlast4 = "9731"\n')
        self.file("app.py", "x = 1\n")
        with redirect_stdout(io.StringIO()):
            self.assertEqual(privacy.check(self.dir, self.dir / "data"), 0)
            self.file("app.py", "x = 1\ncard = '9731'\n")
            self.assertEqual(privacy.check(self.dir, self.dir / "data"), 1)


if __name__ == "__main__":
    unittest.main()
