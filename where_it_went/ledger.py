"""把账本文件夹里的原始文件变成一份核对过、分好类的流水。"""
import re
from collections import Counter
from concurrent.futures import ProcessPoolExecutor
from datetime import date
from decimal import Decimal as D
from itertools import combinations

from .importers import FORMATS
from .rules import OWN, ZELLE, ZELLE_IN, Rules, peer, toml

DATED = re.compile(r"(\d{4}-\d\d-\d\d)$")


class BookError(Exception):
    """账本本身的问题，直接把说明给用户看。"""


def read_one(job):
    fmt, path, account, owner, options = job
    try:
        return FORMATS[fmt](path, account, owner, **options)
    except Exception as e:
        raise BookError(f"读不了 {path.name}：{type(e).__name__} {e}") from None


def files_of(book, source):
    found = sorted(book.glob(source["files"]))
    # 导出的流水每次都含全部历史，只用日期最新的一份，旧的留着不影响
    return found[-1:] if source.get("latest") else found


def check_statements(statements):
    """每份月结单期初加交易要等于期末，相邻两份的余额和日期要接得上。"""
    problems, notices, last = [], [], {}
    for path, account, s in statements:
        gap = s["open"] + sum(r["amount"] for r in s["rows"]) - s["close"]
        if gap:
            problems.append(f"{path.name}：期初加交易与期末差 {gap}")
        if account in last:
            before = last[account]
            if before["close"] != s["open"]:
                problems.append(f"{path.name}：期初 {s['open']} 与上一份期末 {before['close']} 不一致")
            if (s["start"] - before["end"]).days not in (0, 1):
                gap = f"{account}：{before['end']} 到 {s['start']} 之间没有月结单"
                # 信用卡没有欠款也没有动账的月份，银行不出账单；余额不为零就一定是漏了
                if before["close"] == s["open"] == 0:
                    notices.append(gap + "，前后余额都是 0，请确认这段时间没有用过")
                else:
                    problems.append(gap)
        last[account] = s
    return problems, notices


def load(book):
    """读入全部来源，返回（配置、流水、核对过的月结单份数、提示、数据截止日期）。"""
    conf = toml(book / "accounts.toml")
    if not conf.get("accounts") or not conf.get("sources"):
        raise BookError(f"{book / 'accounts.toml'} 里还没有填写账户和来源")
    ids, owner = {a["id"] for a in conf["accounts"]}, conf.get("owner", [])
    jobs, plan = [], []
    for source in conf["sources"]:
        if source["format"] not in FORMATS:
            raise BookError(f"不认识的格式 {source['format']}，可用的有 {'、'.join(FORMATS)}")
        paths = files_of(book, source)
        if not paths:
            raise BookError(f"没有找到 {source['files']}")
        for p in paths:
            jobs.append((source["format"], p, source.get("account"), owner, source.get("options", {})))
            plan.append(source)
    if len(jobs) > 12:
        with ProcessPoolExecutor(6) as pool:
            results = list(pool.map(read_one, jobs))
    else:
        results = [read_one(j) for j in jobs]

    checked = [(j[1], j[2], r) for j, r in zip(jobs, results) if "open" in r]
    problems, notices = check_statements(checked)
    if problems:
        raise BookError("月结单没有对上：\n" + "\n".join(problems))

    rows, seen, cutoffs = [], Counter(), []
    def key(r): return r["account"], r["date"], r["amount"]
    for source, job, result in zip(plan, jobs, results):
        # 和前面来源重叠的部分只算一次，例如网页流水里已经出了月结单的那些
        before = Counter(seen) if source.get("overlap") else None
        for r in result["rows"]:
            if r["account"] not in ids:
                raise BookError(f"{job[1].name} 里的账户 {r['account']} 没有写在 accounts.toml")
            if before and before[key(r)] > 0:
                before[key(r)] -= 1
                continue
            seen[key(r)] += 1
            rows.append(r)
        if source.get("latest") and (m := DATED.search(job[1].stem)):
            cutoffs.append(m[1])
    if not rows:
        raise BookError("来源文件里没有交易")
    rows.sort(key=lambda r: r["date"])
    return conf, rows, len(checked), notices, min(cutoffs) if cutoffs else rows[-1]["date"]


def drop_returned(rows, returned):
    """转出去又退回来的 Zelle 不算支出。"""
    def day(r): return date.fromisoformat(r["date"])
    incoming, used = [r for r in rows if r["why"] == ZELLE_IN], set()
    for r in [r for r in rows if r["why"] == ZELLE]:
        # 三天内（容得下一个周末）同一个人把同样的金额退回，可以分两笔退，视为转错
        near = [q for q in incoming if id(q) not in used and peer(q["desc"]) == peer(r["desc"]) and 0 <= (day(q) - day(r)).days <= 3]
        back = next((c for n in (1, 2) for c in combinations(near, n) if sum(q["amount"] for q in c) == -r["amount"]), None)
        if back:
            used |= {id(q) for q in back}
            r["kind"], r["why"] = "排除", "转错退回"
    # 隔得更久才还的看不出来，由用户逐笔写在 rules.toml 的 returned 里
    for item in returned:
        sent, back = D(str(item["sent"])), D(str(item["back"]))
        hit = next((r for r in rows if r["why"] == ZELLE and r["date"] == str(item["date"]) and peer(r["desc"]) == item["payee"].lower() and -r["amount"] == sent), None)
        if not hit or not 0 < back <= sent:
            raise BookError(f"rules.toml 里的 returned 没有对应的转账：{item['date']} {item['payee']} {sent}")
        if back == sent:
            hit["kind"], hit["why"] = "排除", "已还回"
        else:
            hit["note"] = f"（转出 ${sent:,.2f}，已还回 ${back:,.2f}）"
            hit["amount"] += back


def build(book):
    conf, rows, checked, notices, asof = load(book)
    rules = Rules(book, conf.get("owner", []))
    for r in rows:
        r["kind"], r["why"] = rules.classify(r["desc"], r["amount"], r["section"])
    drop_returned(rows, rules.returned)
    return conf, rules, rows, checked, notices, asof
