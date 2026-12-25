"""把账本文件夹里的原始文件变成一份核对过、分好类的流水。"""
import re
import shutil
from collections import Counter
from concurrent.futures import ProcessPoolExecutor
from datetime import date
from decimal import Decimal as D
from itertools import combinations
from pathlib import Path

from . import lang
from .importers import FORMATS
from .lang import L, items
from .rules import WALLET, ZELLE_IN, Rules, payee, peer, toml

DATED = re.compile(r"(\d{4}-\d\d-\d\d)$")


SYMBOLS = {"USD": "$", "CNY": "¥"}


class BookError(Exception):
    """账本本身的问题，直接把说明给用户看。"""


def currency(account):
    c = account.get("currency", "USD")
    if c not in SYMBOLS:
        raise BookError(L(f"accounts.toml：账户 {account['id']} 的 currency 只能是 ", f"accounts.toml: currency of {account['id']} must be one of ") + items(SYMBOLS))
    return c


def create(book):
    if (book / "accounts.toml").exists():
        raise BookError(L(f"{book} 已经是一个账本，没有改动", f"{book} is already a book. Nothing was changed"))
    (book / "statements").mkdir(parents=True, exist_ok=True)
    for name in ("accounts.toml", "rules.toml"):
        shutil.copy(Path(__file__).parent / "starter" / L("", "en") / name, book / name)


def read_one(job):
    fmt, path, account, owner, options = job
    try:
        return FORMATS[fmt](path, account, owner, **options)
    except Exception as e:
        raise BookError(L(f"读不了 {path.name}：", f"Cannot read {path.name}: ") + f"{type(e).__name__} {e}") from None


def files_of(book, source):
    found = sorted(book.glob(source["files"]))
    # 导出的流水每次都含全部历史，只用日期最新的一份，旧的留着不影响
    return found[-1:] if source.get("latest") else found


def check_statements(statements):
    """每份月结单期初加交易要等于期末，相邻两份的余额和日期要接得上。"""
    problems, notices, last = [], [], {}
    # 文件名不一定按时间排，以月结单上的日期为准
    for path, account, s in sorted(statements, key=lambda x: x[2]["start"]):
        gap = s["open"] + sum(r["amount"] for r in s["rows"]) - s["close"]
        if gap:
            problems.append(L(f"{path.name}：期初加交易与期末差 {gap}", f"{path.name}: opening balance plus transactions is off from the closing balance by {gap}"))
        if account in last:
            before = last[account]
            if before["close"] != s["open"]:
                problems.append(L(f"{path.name}：期初 {s['open']} 与上一份期末 {before['close']} 不一致", f"{path.name}: opens at {s['open']} but the previous statement closed at {before['close']}"))
            if (s["start"] - before["end"]).days not in (0, 1):
                gap = L(f"{account}：{before['end']} 到 {s['start']} 之间没有月结单", f"{account}: no statement between {before['end']} and {s['start']}")
                # 信用卡没有欠款也没有动账的月份，银行不出账单；余额不为零就一定是漏了
                if before["close"] == s["open"] == 0:
                    notices.append(gap + L("，前后余额都是 0，请确认这段时间没有用过", ". The balance is 0 on both sides; please confirm the card was not used"))
                else:
                    problems.append(gap)
        last[account] = s
    return problems, notices


def load(book):
    """读入全部来源，返回（配置、流水、核对过的月结单份数、提示、数据截止日期）。"""
    conf = toml(book / "accounts.toml")
    if not conf.get("accounts") or not conf.get("sources"):
        raise BookError(L(f"{book / 'accounts.toml'} 里还没有填写账户和来源", f"No accounts or sources yet in {book / 'accounts.toml'}"))
    ids, owner = {a["id"] for a in conf["accounts"]}, conf.get("owner", [])
    jobs, plan = [], []
    for source in conf["sources"]:
        if source["format"] not in FORMATS:
            raise BookError(L(f"不认识的格式 {source['format']}，可用的有 ", f"Unknown format {source['format']}. Use one of ") + items(FORMATS))
        paths = files_of(book, source)
        if not paths:
            raise BookError(L("没有找到 ", "No files match ") + source["files"])
        for p in paths:
            jobs.append((source["format"], p, source.get("account"), owner, source.get("options", {})))
            plan.append(source)
    if len(jobs) > 12:
        with ProcessPoolExecutor(6, initializer=lang.use, initargs=(lang.now(),)) as pool:
            results = list(pool.map(read_one, jobs))
    else:
        results = [read_one(j) for j in jobs]

    checked = [(j[1], j[2], r) for j, r in zip(jobs, results) if "open" in r]
    problems, notices = check_statements(checked)
    if problems:
        raise BookError(L("月结单没有对上：\n", "Statements do not reconcile:\n") + "\n".join(problems))

    rows, seen, cutoffs = [], Counter(), []
    def key(r): return r["account"], r["date"], r["amount"]
    for source, job, result in zip(plan, jobs, results):
        # 和前面来源重叠的部分只算一次，例如网页流水里已经出了月结单的那些
        before = Counter(seen) if source.get("overlap") else None
        for r in result["rows"]:
            if r["account"] not in ids:
                raise BookError(L(f"{job[1].name} 里的账户 {r['account']} 没有写在 accounts.toml", f"Account {r['account']} in {job[1].name} is not in accounts.toml"))
            if before and before[key(r)] > 0:
                before[key(r)] -= 1
                continue
            seen[key(r)] += 1
            rows.append(r)
        if source.get("latest") and (m := DATED.search(job[1].stem)):
            cutoffs.append(m[1])
    if not rows:
        raise BookError(L("来源文件里没有交易", "No transactions in the source files"))
    rows.sort(key=lambda r: r["date"])
    return conf, rows, len(checked), notices, min(cutoffs) if cutoffs else rows[-1]["date"]


def drop_returned(rows, returned):
    """转出去又退回来的 Zelle 不算支出。"""
    def day(r): return date.fromisoformat(r["date"])
    incoming, used = [r for r in rows if r["why"] == ZELLE_IN], set()
    for r in [r for r in rows if r["kind"] == "支出" and peer(r["desc"])]:
        # 三天内（容得下一个周末）同一个人把同样的金额退回，可以分两笔退，视为转错
        near = [q for q in incoming if id(q) not in used and peer(q["desc"]) == peer(r["desc"]) and 0 <= (day(q) - day(r)).days <= 3]
        back = next((c for n in (1, 2) for c in combinations(near, n) if sum(q["amount"] for q in c) == -r["amount"]), None)
        if back:
            used |= {id(q) for q in back}
            r["kind"], r["why"] = "排除", "转错退回"
    # 隔得更久才还的看不出来，由用户逐笔写在 rules.toml 的 returned 里
    for item in returned:
        sent = D(str(item["sent"]))
        hit = next((r for r in rows if r["kind"] == "支出" and r["date"] == str(item["date"]) and peer(r["desc"]) == item["payee"].lower() and -r["amount"] == sent), None)
        if not hit:
            raise BookError(L("rules.toml 里的 returned 没有对应的转账：", "No transfer matches this returned entry in rules.toml: ") + f"{item['date']} {item['payee']} {sent}")
        hit["kind"], hit["why"] = "排除", "借还"


def drop_exchanged(rows, exchanged):
    """换汇：对方给了美元，这边转出人民币。由用户逐笔确认后写在 rules.toml 的 exchanged 里。替人转交的钱也写在这里，用 why 注明。"""
    for item in exchanged:
        hit = next((r for r in rows if r["kind"] == "支出" and payee(r["desc"]) == item["payee"].lower() and r["date"] == str(item["date"]) and -r["amount"] == D(str(item["amount"]))), None)
        if not hit:
            raise BookError(L("rules.toml 里的 exchanged 没有对应的转账：", "No transfer matches this exchanged entry in rules.toml: ") + f"{item['date']} {item['payee']} {item['amount']}")
        hit["kind"], hit["why"] = "排除", item.get("why", "换汇")


def same_person(rows, people):
    """同一个人在微信和支付宝各有名字、账号，由用户在 rules.toml 的 people 里写明，统一换成一个昵称。"""
    known = {k.lower(): nick for nick, keys in people.items() for k in keys}
    for r in rows:
        if r["section"] not in ("person", "code", "received"):
            continue
        out = r["section"] != "received"
        who = r["desc"].split(" · ")[0] if r["section"] == "code" else payee(r["desc"]) if out else r["desc"].split(" · ", 1)[-1]
        if nick := known.get(r.get("id", "").lower()) or known.get(who.lower()):
            r["desc"] = (f"{m[0]}{nick}" if (m := WALLET.match(r["desc"])) else f"支付宝转账给 {nick}") if out else f"转账 · {nick}"
            r["section"] = "person" if out else "received"


def loans(moves):
    """从和一个人的来往里找出借还，返回属于借还的那些笔。钱从哪一方先出去都算。

    借还的特征是还清：一笔等额还回，或者分几笔还，加起来等于借的数，允许多还一点。
    还没还完的，要已经分几次还过、还了三分之一以上才算。只转回来一点零头不算。
    """
    hit = set()
    for i, a in enumerate(moves):
        if i not in hit:
            j = next((j for j in range(i + 1, len(moves)) if j not in hit and moves[j] == -a), None)
            if j is not None:
                hit |= {i, j}
    rest = [i for i in range(len(moves)) if i not in hit]
    while rest:
        first, lent, repaid, times, end = moves[rest[0]], D(0), D(0), 0, None
        for n, i in enumerate(rest):
            if (moves[i] > 0) == (first > 0):
                lent += abs(moves[i])
            else:
                repaid, times = repaid + abs(moves[i]), times + 1
            if repaid >= lent * D("0.98"):
                end = n + 1 if repaid <= lent * D("1.15") else 0
                break
        if end is None and times > 1 and repaid * 3 >= lent:
            end = len(rest)
        if end:
            hit |= set(rest[:end])
        rest = rest[end or 1:]
    return hit


def drop_loans(rows):
    """借还不算支出，整笔不算；不是借还的一分不减。换汇和代转已经排除，不参与。"""
    people = {}
    for r in sorted(rows, key=lambda r: (r["date"], r.get("time", ""))):
        # 几块钱的红包不是借还
        if abs(r["amount"]) >= 10:
            if r["section"] == "received":
                people.setdefault(r["desc"].split(" · ", 1)[-1].lower(), []).append(r)
            elif r["section"] == "person" and r["kind"] == "支出":
                people.setdefault(payee(r["desc"]), []).append(r)
    for moves in people.values():
        for i in loans([r["amount"] for r in moves]):
            if moves[i]["section"] == "person":
                moves[i]["kind"], moves[i]["why"] = "排除", "借还"


def drop_remitted(rows):
    """汇款在汇出的银行卡上已经算过支出。到账后从零钱付出去的钱先用它抵，免得算两次。只抵整笔，不把一笔拆开。"""
    left = Counter()
    for r in rows:
        if r["section"] == "remittance":
            left[r["account"]] += r["amount"]
        elif r.get("wallet") and r["section"] != "returned" and r["amount"] < 0 and -r["amount"] <= left[r["account"]]:
            left[r["account"]] += r["amount"]
            if r["kind"] == "支出":
                r["kind"], r["why"] = "排除", "汇款已计入"


def build(book):
    conf, rows, checked, notices, asof = load(book)
    rules = Rules(book, conf.get("owner", []))
    same_person(rows, rules.people_names)
    for r in rows:
        r["kind"], r["why"] = rules.classify(r["desc"], r["amount"], r["section"])
    drop_returned(rows, rules.returned)
    drop_exchanged(rows, rules.exchanged)
    if rules.loans_offset:
        drop_loans(rows)
    if rules.remittances_counted:
        drop_remitted(rows)
    # 早于这一天的只用来判断借还，不进账单
    if since := conf.get("since"):
        rows = [r for r in rows if r["date"] >= str(since)]
    return conf, rules, rows, checked, notices, asof
