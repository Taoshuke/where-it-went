"""MCP 服务：让 Agent 替用户放文件、归类、生成网页和查账。

只往账本文件夹里写，不删用户的文件。每次改动后都重新核对，通不过就把改动全部撤回。
"""
import csv
import functools
import inspect
import re
import shutil
import tempfile
import threading
from collections import defaultdict
from decimal import Decimal as D
from pathlib import Path
from typing import Any, Literal

import tomlkit
from mcp.server import MCPServer
from mcp.server.mcpserver.exceptions import ToolError
from mcp.types import ToolAnnotations
from pydantic import BaseModel

from . import page
from .lang import CHINESE, L, items, nm
from .importers import FORMATS, generic_csv
from .ledger import BookError, create
from .rules import HERE, PERSON, UNKNOWN, chinese_keys, toml

NOT_COUNTED = "不计入"
GUIDE = """这是用户的个人支出账本。用户给你账单文件时，按这个次序做：
1. status 看有哪些账户，没有对应的就用 add_account 新建。
2. CSV 和 PDF 先用 preview_file 看能不能直接读。不认得的 CSV，根据表头写出 options。能直接读的用 add_file 收进账本。
3. 其他文件，包括没有内置读法的 PDF、截图、照片和表格，都由你自己打开读出每一笔，用 add_transactions 收进账本。账单上有期初和期末余额就一定要填，程序靠它发现读错和读漏的。对不上就回去重读，不要改数字凑平。
4. 结果里有 unclassified 时，用 add_rule 逐个归类。商家名或文件自带的类别说得清是什么店，就直接归类，并把依据告诉用户。两样都看不出来的才问，不要猜。现有类别都不合适时新增一个，例如水电燃气，不要硬塞进不相干的类别。
5. 用两三句话告诉用户结果：净支出多少，减掉了哪些退款，哪些没有算以及原因，自己判断归类的商家和依据，网页在哪里。不要逐笔罗列，用户问了再说。
账户分美元和人民币，用 add_account 的 currency 写明，两种各自统计，这里返回的数字从不折算相加。账本文件夹里有 rates.csv（表头 date,cny_per_usd，每日汇率）时，网页最上面另写两种货币的合计，折成美元和折成人民币的各一个。别的币种还不支持，先告诉用户，不要直接收。微信支付账单的 Excel 和支付宝账单的 CSV 可以直接读。
查账用 spending，数字以它返回的为准，不要自己估算。
收款人是不是用户本人、一笔转账算不算支出，由用户决定，先问再用 ignore_payee。"""
GUIDE_EN = """This is the user's personal spending book. When they give you a statement file:
1. status lists the accounts. If there is none for this file, create it with add_account.
2. For CSV and PDF, preview_file shows whether the file can be read as is. If a CSV is not recognised, work out options from its header. Add readable files with add_file.
3. Anything else, including PDFs without a built-in reader, screenshots, photos and spreadsheets: open it yourself, read every transaction and add them with add_transactions. Always give the opening and closing balance when the statement shows them; that is how misread and missing rows are caught. If they do not add up, read the file again. Never adjust numbers to fit.
4. If the result has unclassified merchants, sort each with add_rule. If the merchant name or the category in the file makes clear what it is, sort it and tell the user what you based it on. Ask only when neither does. Do not guess. If no category fits, add one, such as Utilities, rather than forcing a poor match.
5. Tell the user the result in two or three sentences: net spending, which refunds were subtracted, what was not counted and why, which merchants you sorted yourself and on what basis, and where the page is. Do not list every transaction unless asked.
Accounts are in US dollars or Chinese yuan, set by currency in add_account. The two are totalled separately, and the figures returned here are never converted or added. If the book folder has a rates.csv (header date,cny_per_usd, one daily rate per row), the page also shows the combined total, once in dollars and once in yuan. Other currencies are not supported; tell the user and do not add the file. WeChat Pay Excel bills and Alipay CSV bills can be read as is.
Answer questions about spending with the spending tool and use its numbers as they are.
Whether a payee is the user themselves, or a transfer counts as spending, is the user's decision. Ask before using ignore_payee."""


class Transaction(BaseModel):
    date: str
    desc: str
    amount: float


class Book:
    def __init__(self, path, lang):
        self.path, self.lang, self.stamp, self.made = path, lang, None, None

    def files(self):
        return [p for p in self.path.rglob("*") if p.is_file() and self.path / "output" not in p.parents]

    def make(self):
        """生成网页。文件没有变过就用上次的结果。"""
        stamp = sorted((str(p), p.stat().st_mtime_ns, p.stat().st_size) for p in self.files())
        if stamp != self.stamp:
            self.made = page.make(self.path, self.lang)
            self.stamp = stamp
        return self.made

    def edit(self, name, change):
        """改一份设置，保留里面的注释。返回撤回用的函数。"""
        path = self.path / name
        before = path.read_bytes()
        doc = tomlkit.parse(before.decode("utf-8"))
        change(doc)
        path.write_text(tomlkit.dumps(doc), encoding="utf-8", newline="\n")
        return lambda: path.write_bytes(before)


def quoted(s):
    return tomlkit.string(s, literal="'" not in s)


def add_to(table, name, value):
    if name not in table:
        table[name] = tomlkit.array()
    if value not in table[name]:
        table[name].append(quoted(value))


def table_in(doc, name):
    if name not in doc:
        doc[name] = tomlkit.table()
    return doc[name]


def summary(made, limit=40):
    unknown = defaultdict(lambda: [0, 0])
    for r in made["todo"]:
        unknown[r["desc"]][0] += 1
        unknown[r["desc"]][1] += -r["amount"]
    sums = {c: {"total": x["total"] / 100, "count": x["count"], "by_year": {y: v / 100 for y, v in sorted(x["by_year"].items())}} for c, x in page.totals(made["data"]).items()}
    # 只有一种货币时直接写，多种时按货币分开写，免得被加在一起
    one = next(iter(sums.values()), {"total": 0, "count": 0, "by_year": {}}) if len(sums) < 2 else {"by_currency": sums}
    return {
        "page": str(made["page"]),
        **one,
        "statements_reconciled": made["checked"],
        "notices": made["notices"],
        "unclassified": [{"desc": d, "count": n, "amount": float(a)} for d, (n, a) in sorted(unknown.items(), key=lambda x: -abs(x[1][1]))[:limit]],
        "unclassified_total": len(unknown),
    }


def readers(path):
    """按扩展名找得到的导入程序，通用的 csv 排在最后。"""
    kind = path.suffix.lower().lstrip(".")
    found = [f for f in FORMATS if f.rsplit("-", 1)[-1] == kind]
    if not found:
        raise ToolError(L("这种文件没有内置读法。请你自己打开读出每一笔，用 add_transactions 收进账本", "There is no built-in reader for this file. Open it yourself, read every transaction and add them with add_transactions"))
    return sorted(found, key=lambda f: f == "csv")


def source_file(path):
    p = Path(path).expanduser()
    if not p.is_file():
        raise ToolError(L(f"找不到文件 {p}", f"File not found: {p}"))
    return p


def recognise(path, account, owner):
    """逐个试导入程序，返回（格式，结果），都读不了就返回空。"""
    for fmt in readers(path):
        try:
            result = FORMATS[fmt](path, account, owner)
        except Exception:  # 不是这种格式，换下一个；真正的错误在 add_file 指定格式时会报出来
            continue
        if result["rows"] or "open" in result:
            return fmt, result
    return None, None


def last_day(result):
    return result["end"].isoformat() if "end" in result else max(r["date"] for r in result["rows"])


def create_server(path, lang=None):
    book, lock = Book(path, lang), threading.Lock()
    page.pick_language(path, lang)
    mcp = MCPServer("where-it-went", instructions=L(GUIDE, GUIDE_EN))

    def tool(english, read_only=False):
        def wrap(f):
            @functools.wraps(f)
            def run(*args, **kwargs):
                with lock:
                    try:
                        page.pick_language(path, lang)
                        return f(*args, **kwargs)
                    except (BookError, ValueError, OSError) as e:
                        raise ToolError(str(e)) from None
            return mcp.tool(description=L(inspect.cleandoc(f.__doc__), english), annotations=ToolAnnotations(read_only_hint=read_only, destructive_hint=False, open_world_hint=False))(run)
        return wrap

    def config():
        if not (path / "accounts.toml").exists():
            raise ToolError(L("还没有账本，先用 add_account 新建一个账户", "No book yet. Create an account with add_account first"))
        return toml(path / "accounts.toml")

    def categories():
        """每个类别和它的子类，个人规则里新加的也算。"""
        common, mine = toml(HERE / "common_rules.toml"), chinese_keys(toml(path / "rules.toml"))
        return {c: list({**common["subcategories"].get(c, {}), **mine.get("subcategories", {}).get(c, {})}) for c in {**common["categories"], **mine.get("categories", {})}}

    def shown():
        return {nm(c): [nm(s) for s in subs] for c, subs in categories().items()}

    def attempt(undo):
        """改动之后重新生成，失败就撤回。"""
        try:
            return book.make()
        except BaseException:
            for f in reversed(undo):
                f()
            raise

    def collect(src, account, options=None, full_history=False):
        """放进账本并核对，失败就全部撤回。"""
        conf = config()
        if account not in {a["id"] for a in conf.get("accounts", [])}:
            raise ToolError(L(f"没有账户 {account}，先用 add_account 新建", f"No account {account}. Create it with add_account first"))
        mine = [s for s in conf.get("sources", []) if s.get("account") == account]
        owner = conf.get("owner", [])
        fmt, result = (None, None) if options else recognise(src, account, owner)
        if not fmt:
            if "csv" not in readers(src):
                raise ToolError(L("没有这家银行的内置读法。请你自己打开这份 PDF 读出每一笔，用 add_transactions 收进账本", "There is no built-in reader for this bank. Open the PDF yourself, read every transaction and add them with add_transactions"))
            fmt = "csv"
            if options is None:
                options = next((s["options"] for s in mine if s["format"] == fmt and "options" in s), {})
            result = FORMATS[fmt](src, account, owner, **options)
        if not result["rows"] and "open" not in result:
            raise ToolError(L("文件里没有交易", "No transactions in this file"))

        options, end = options or {}, last_day(result)
        source = next((s for s in mine if s["format"] == fmt and s.get("options", {}) == options), None)
        undo, name = [], f"{account}_{end}{src.suffix.lower()}"
        if source:
            pattern = Path(source["files"])
        else:
            n, folder = 1, Path("statements") / account
            while (book.path / folder).exists():
                n += 1
                folder = Path("statements") / f"{account}-{n}"
            pattern = folder / f"{account}_*{src.suffix.lower()}"
        name = next((n for n in (name, src.name) if Path(n).match(pattern.name)), None)
        if not name:
            raise ToolError(L(f"文件名和这个来源的写法 {source['files']} 对不上，请让用户改好名字再试", f"The file name does not match {source['files']}. Ask the user to rename it"))
        target = book.path / pattern.parent / name
        same = [p for p in target.parent.glob("*") if p.is_file() and p.read_bytes() == src.read_bytes()]
        if same:
            raise ToolError(L("这份文件已经在账本里了：", "This file is already in the book: ") + same[0].name)
        if target.exists():
            raise ToolError(L(f"账本里已经有一份截止到 {end} 的文件 {name}，内容不同，请用户确认用哪一份", f"The book already has a different file ending {end}, {name}. Ask the user which one to use"))

        new_folder = not target.parent.exists()
        target.parent.mkdir(parents=True, exist_ok=True)
        shutil.copyfile(src, target)
        if new_folder:
            undo.append(target.parent.rmdir)
        undo.append(target.unlink)
        if not source:
            def change(doc):
                if "sources" not in doc:
                    doc["sources"] = tomlkit.aot()
                t = tomlkit.table()
                t.update({"format": fmt, "account": account, "files": pattern.as_posix()})
                if full_history:
                    t["latest"] = True
                elif "open" not in result:
                    # 分段导出的流水首尾可能重叠，重叠的只算一次
                    t["overlap"] = True
                if options:
                    t["options"] = options
                doc["sources"].append(t)
            undo.append(book.edit("accounts.toml", change))
        made = attempt(undo)
        return {"saved_as": target.relative_to(book.path).as_posix(), "format": fmt, "read": len(result["rows"]), "to": end} | summary(made)

    @tool("What the book holds: accounts, how many files each has, and the categories and subcategories you can use.", read_only=True)
    def status() -> dict[str, Any]:
        """账本现在的样子：有哪些账户、各收了几个文件，以及可用的类别和子类。"""
        if not (path / "accounts.toml").exists():
            return {"ready": False, "next": L("用 add_account 新建第一个账户", "Create the first account with add_account"), "categories": shown()}
        conf, names = config(), page.names(path)
        return {
            "ready": bool(conf.get("sources")),
            "accounts": [{"id": a["id"], "name": L(a["name"], names.get(a["name"], a["name"]))} for a in conf.get("accounts", [])],
            "sources": [{"account": s.get("account", L("写在文件里", "named in the file")), "format": s["format"], "files": len(list(path.glob(s["files"])))} for s in conf.get("sources", [])],
            "categories": shown(),
        }

    @tool("Create an account, and the book itself if there is none yet.\n\nid uses lowercase letters, digits and hyphens, e.g. chase-credit. name is shown on the page. last4 is the last four digits of the card, optional. Never enter the full number. currency is USD or CNY.")
    def add_account(id: str, name: str, last4: str = "", currency: Literal["USD", "CNY"] = "USD") -> dict[str, Any]:
        """新建一个账户，还没有账本时会一并建好。

        id 用小写英文、数字和连字符，例如 chase-credit。name 是页面上显示的名字。last4 是卡号末四位，可以不填，不要填完整卡号。currency 是 USD 或 CNY。
        """
        if not re.fullmatch(r"[a-z0-9]+(-[a-z0-9]+)*", id):
            raise ToolError(L("id 只能用小写英文、数字和连字符", "id may only use lowercase letters, digits and hyphens"))
        if last4 and not re.fullmatch(r"\d{4}", last4):
            raise ToolError(L("last4 只填卡号末四位", "last4 is only the last four digits"))
        if not (path / "accounts.toml").exists():
            create(path)
        if any(a["id"] == id for a in config().get("accounts", [])):
            raise ToolError(L(f"已经有账户 {id}", f"Account {id} already exists"))

        def change(doc):
            if "accounts" not in doc:
                doc["accounts"] = tomlkit.aot()
            t = tomlkit.table()
            t.update({"id": id, "name": name} | ({"last4": last4} if last4 else {}) | ({"currency": currency} if currency != "USD" else {}))
            doc["accounts"].append(t)
        book.edit("accounts.toml", change)
        return {"added": id, "next": L("用 add_file 收进这个账户的账单", "Add this account's statements with add_file")}

    @tool("See whether a statement file can be read as is, without adding it.\n\nA known format returns the count and date range. An unknown CSV returns its first lines, for writing the options of add_file.", read_only=True)
    def preview_file(path: str) -> dict[str, Any]:
        """看一个账单文件能不能直接读，不会收进账本。

        认得的格式返回笔数和起止日期。不认得的 CSV 返回开头几行，用来写 add_file 的 options。
        """
        p = source_file(path)
        fmt, result = recognise(p, "preview", [])
        if fmt:
            days = [r["date"] for r in result["rows"]]
            return {"format": fmt, "count": len(days), "from": min(days, default=None), "to": last_day(result), "next": L("直接用 add_file，不用写 options", "Use add_file as is, no options needed")}
        if p.suffix.lower() != ".csv":
            return {"format": None, "next": L("没有这家银行的内置读法。请你自己打开这份 PDF 读出每一笔，用 add_transactions 收进账本", "There is no built-in reader for this bank. Open the PDF yourself, read every transaction and add them with add_transactions")}
        head = generic_csv.decode(p.read_bytes()).splitlines()[:30]
        return {"format": None, "head": [re.sub(r"\d{9,}", L("（长号码）", "(long number)"), line)[:300] for line in head], "options_help": L(generic_csv.__doc__, generic_csv.HELP_EN), "next": L("根据表头写出 options，再用 add_file", "Write options from the header, then use add_file")}

    @tool("Add a statement or export to the book, check the balances and rebuild the page. The original file is not touched, and the book is restored if anything does not add up.\n\noptions is only for a CSV that is not recognised; see options_help from preview_file. Later files of the same account reuse it.\nfull_history: true when every export of this kind holds the full history, so only the newest is used.")
    def add_file(path: str, account: str, options: dict[str, Any] | None = None, full_history: bool = False) -> dict[str, Any]:
        """把一份月结单或流水收进账本，核对余额并重新生成网页。原文件不动，对不上时账本恢复原样。

        options 只有不认得的 CSV 才要写，写法见 preview_file 返回的 options_help，同一账户以后的文件会沿用。
        full_history：这种文件每次导出都含全部历史时写 true，以后只用最新的一份。
        """
        return collect(source_file(path), account, options, full_history)

    @tool("Add transactions you read yourself from a file with no built-in reader: another bank's PDF, a screenshot, a photo, a spreadsheet. Checks the balances and rebuilds the page.\n\ntransactions keeps the order of the statement. date is YYYY-MM-DD, desc is the text as printed, amount is negative for spending and positive for refunds and money in.\nGive opening_balance and closing_balance whenever the statement shows them. For a credit card, the amount owed is negative. Nothing is saved if they do not add up.")
    def add_transactions(account: str, transactions: list[Transaction], opening_balance: float | None = None, closing_balance: float | None = None) -> dict[str, Any]:
        """把你自己从文件里读出的交易收进账本，核对余额并重新生成网页。用于没有内置读法的文件，例如别家银行的 PDF、截图、照片、表格。

        transactions 按账单上的次序写。date 写成 YYYY-MM-DD，desc 照抄账单上的描述，amount 支出为负，退款和转入为正。
        账单上有期初和期末余额就要填 opening_balance 和 closing_balance。信用卡的欠款写成负数。对不上时什么都不会保存。
        """
        if not transactions:
            raise ToolError(L("没有交易", "No transactions"))
        if (opening_balance is None) != (closing_balance is None):
            raise ToolError(L("期初和期末余额要一起填", "Give both the opening and the closing balance"))
        def money(x): return D(str(x)).quantize(D("0.01"))
        checked = opening_balance is not None
        balance, rows = money(opening_balance or 0), []
        for t in transactions:
            balance += money(t.amount)
            rows.append([generic_csv.day(t.date, None), t.desc, money(t.amount)] + ([balance] if checked else []))
        if checked and balance != money(closing_balance):
            gap = balance - money(closing_balance)
            raise ToolError(L(f"期初加交易是 {balance}，账单期末是 {money(closing_balance)}，差 {gap}。请重读文件，看有没有漏掉、读错或正负写反的", f"Opening balance plus transactions is {balance}, but the statement closes at {money(closing_balance)}, off by {gap}. Read the file again for missing or misread rows and wrong signs"))
        with tempfile.TemporaryDirectory() as folder:
            src = Path(folder) / "read.csv"
            with open(src, "w", encoding="utf-8", newline="") as f:
                csv.writer(f).writerows([["date", "desc", "amount"] + (["balance"] if checked else []), *rows])
            return {"balance_checked": checked} | collect(src, account)

    @tool("Sort a merchant, for past and future transactions. Returns what changed; check that no other merchant was caught.\n\nmatch is part of the transaction description, case-insensitive, not a regular expression. Pick the words that best identify the merchant.\ncategory and subcategory come from status. Use \"Not counted\" for what is not spending.\nshow_as is the merchant name shown on the page, optional.\nnew_category: true when no existing category fits; category is then the new name, without a subcategory.")
    def add_rule(match: str, category: str, subcategory: str = "", show_as: str = "", new_category: bool = False) -> dict[str, Any]:
        """给商家归类，对以前和以后的交易都有效。返回受影响的交易，要看一眼有没有误伤别的商家。

        match 是交易描述里的一段文字，不分大小写，不是正则表达式，取最能认出这个商家的几个词。
        category 和 subcategory 从 status 列出的里面选。不该算支出的写「不计入」。
        show_as 是页面上显示的商家名称，可以不写。
        new_category：现有类别都不合适时写 true，category 写新类别的名称，不写 subcategory。
        """
        config()
        text, known = " ".join(match.lower().split()), categories()
        category, subcategory = CHINESE.get(category, category), CHINESE.get(subcategory, subcategory)
        if len(text) < 3:
            raise ToolError(L("match 太短，容易误伤，至少写三个字符", "match is too short and could catch other merchants. Use at least three characters"))
        if not category.strip() or (category != NOT_COUNTED and category not in known and not new_category):
            raise ToolError(L(f"没有类别「{category}」。都不合适就写 new_category 新增，现有的是 ", f"No category {category}. If none fits, add it with new_category. Existing: ") + items(map(nm, [*known, NOT_COUNTED])))
        if subcategory and subcategory not in known.get(category, []):
            raise ToolError(L(f"「{category}」没有子类「{subcategory}」，可用的有 ", f"{nm(category)} has no subcategory {subcategory}. Use one of ") + (items(map(nm, known.get(category, []))) or "-"))
        pattern = re.sub(r"([\\.*+?()\[\]{}|^$])", r"\\\1", text)

        def view(made):
            rules = made["rules"]
            return [(r["kind"], r["why"], rules.sub(r["why"], r["desc"]), rules.merchant(r["desc"])) for r in made["rows"]]

        def place(v):
            return nm(v[1]) if v[2] == v[1] else f"{nm(v[1])} / {nm(v[2])}"

        def change(doc):
            # 改主意时，先把同一条从原来的地方拿掉。空的一项会匹配所有交易，所以整项删掉
            old = [table_in(doc, "exclude"), table_in(doc, "categories"), *doc.get("subcategories", {}).values()]
            for t in old + ([table_in(doc, "merchants")] if show_as else []):
                for k in [k for k, ps in t.items() if pattern in ps]:
                    t[k].remove(pattern)
                    if not t[k]:
                        del t[k]
            if category == NOT_COUNTED:
                add_to(doc["exclude"], nm("指定不计入"), pattern)
            else:
                add_to(doc["categories"], nm(category), pattern)
            if subcategory:
                if "subcategories" not in doc:
                    doc["subcategories"] = tomlkit.table(is_super_table=True)
                add_to(table_in(doc["subcategories"], nm(category)), nm(subcategory), pattern)
            if show_as:
                add_to(doc["merchants"], show_as, pattern)

        before = view(book.make())
        undo = [book.edit("rules.toml", change)]
        made = attempt(undo)
        changed = [{"date": r["date"], "desc": r["desc"], "amount": float(r["amount"]), "from": place(a), "to": place(b)} for r, a, b in zip(made["rows"], before, view(made)) if a != b]
        if not changed:
            undo[0]()
            raise ToolError(L("没有交易受影响，规则没有保存。请核对 match 是否真的出现在描述里。Zelle 收款人要用 ignore_payee", "Nothing changed, so the rule was not saved. Check that match really appears in a description. For Zelle payees use ignore_payee"))
        return {"changed": len(changed), "examples": changed[:20]} | summary(made)

    @tool("Zelle payments to this person are not counted as spending. Ask the user first. is_me: this is the user's own name, so it is a transfer to themselves.")
    def ignore_payee(name: str, is_me: bool = False) -> dict[str, Any]:
        """转给这个人的 Zelle 不算支出。先问过用户再用。is_me：这是用户本人的名字，属于转给自己。"""
        config()
        who = " ".join(name.split())
        if len(who) < 3:
            raise ToolError(L("名字太短，容易误伤别人", "The name is too short and could catch other people"))
        before = summary(book.make())["total"]
        undo = [book.edit("accounts.toml" if is_me else "rules.toml", lambda doc: add_to(doc, "owner" if is_me else "ignore_payees", who if is_me else who.lower()))]
        after = summary(attempt(undo))
        return {"spending_before": before} | after

    @tool("Check and rebuild after the user has edited files in the book.")
    def build() -> dict[str, Any]:
        """用户自己改过账本里的文件之后，重新核对并生成网页。"""
        config()
        book.stamp = None
        return summary(book.make())

    @tool("Look up spending, with refunds subtracted. Each call covers one currency: currency is USD or CNY, by default that of account, or the book's first. other_currencies lists what else the book holds.\n\nperiod is 2026 or 2026-07, empty for all. category takes a category or subcategory. account is an account id.\ntext searches merchant names and descriptions. limit is how many of the largest transactions to list, at most 100.", read_only=True)
    def spending(period: str = "", category: str = "", account: str = "", text: str = "",
                 group_by: Literal["year", "month", "category", "subcategory", "merchant", "account"] = "category", limit: int = 10, currency: Literal["", "USD", "CNY"] = "") -> dict[str, Any]:
        """查支出，退款已经冲减。

        一次只查一种货币。currency 写 USD 或 CNY，不写时跟着 account 走，都没写就用账本里的第一种。other_currencies 是账本里另外还有的货币。

        period 写 2026 或 2026-07，不写就是全部。category 可以写类别或子类。account 写账户 id。
        text 在商家名和描述里查找。limit 是另外列出金额最大的几笔，最多 100。
        """
        accounts = [a["id"] for a in config().get("accounts", [])]
        category = CHINESE.get(category, category)
        if account and account not in accounts:
            raise ToolError(L(f"没有账户 {account}，可用的有 ", f"No account {account}. Use one of ") + items(accounts))
        if period and not re.fullmatch(r"\d{4}(-\d\d)?", period):
            raise ToolError(L("period 写成 2026 或 2026-07", "Write period as 2026 or 2026-07"))
        known = categories()
        if category and category not in {*known, *(s for ss in known.values() for s in ss), PERSON, UNKNOWN}:
            raise ToolError(L(f"没有类别「{category}」，可用的有 ", f"No category {category}. Use one of ") + items(map(nm, [*known, PERSON, UNKNOWN])))
        data = book.make()["data"]
        # 给用户看的是卡名和末四位，不是代号
        cards = [" ".join(filter(None, (a["name"], a["no"]))) for a in data["accts"]]
        held = list(page.totals(data))
        cur = currency or (data["accts"][accounts.index(account)]["cur"] if account else held[0] if held else "USD")
        groups, hits = defaultdict(lambda: [0, 0]), []
        for t in data["tx"]:
            day, acct, sub, name, desc, cents = t[:6]
            cat = data["subs"].get(sub, sub)
            if page.spent_in(data, t) != cur or not day.startswith(period) or (category and category not in (cat, sub)) or (account and accounts[acct] != account) or text.lower() not in f"{name} {desc}".lower():
                continue
            hits.append({"date": day, "merchant": name, "amount": cents / 100, "category": nm(cat), "subcategory": nm(sub), "account": cards[acct]})
            g = groups[{"year": day[:4], "month": day[:7], "category": nm(cat), "subcategory": nm(sub), "merchant": name, "account": cards[acct]}[group_by]]
            g[0] += cents
            g[1] += 1
        order = sorted(groups.items()) if group_by in ("year", "month") else sorted(groups.items(), key=lambda x: -x[1][0])
        return {
            "currency": cur, "other_currencies": [c for c in held if c != cur],
            "total": sum(c for c, _ in groups.values()) / 100, "count": len(hits), "data_until": data["asof"],
            "groups": [{"name": k, "amount": c / 100, "count": n} for k, (c, n) in order[:60]], "groups_total": len(groups),
            "largest": sorted(hits, key=lambda h: -h["amount"])[:max(0, min(limit, 100))],
        }

    return mcp
