"""把分好类的流水写成一个不依赖网络的网页。"""
import csv
import json
import re
from datetime import date, timedelta
from decimal import ROUND_HALF_UP, Decimal
from pathlib import Path
from urllib.parse import quote

from . import lang
from .lang import L, NAMES, nm
from .ledger import SYMBOLS, BookError, build, currency
from .places import COUNTRIES, MAP, STATES, Places
from .rules import PERSON, UNKNOWN, WALLET, toml

FIELDS = ["date", "account", "desc", "amount", "currency", "kind", "why"]
WEB = Path(__file__).parent / "web"
# 这些类别的描述里写的是公司所在地，不代表去过
ONLINE = {"软件与订阅", "汇款", "保险", "通讯与网络", "税费与政府收费", "银行手续费与利息", "法律服务", PERSON}
# 中文账单里只有到店的这些类别才看城市，网购的店名写的是卖家所在地
VISITED = {"餐饮", "超市与食品", "旅行与出行", "休闲", "医疗与视力"}
COLORS = ["#14296b", "#1d46b8", "#2f6de0", "#067a50", "#0a7594", "#5b21a6", "#8443d0"]


def clean(d):
    """去掉银行加在描述前后的编号和格式词。"""
    d = re.sub(r"^(CHECKCARD|PMNT SENT|PURCHASE) \d{4} |^Zelle payment to ", "", d)
    d = WALLET.sub("", d)
    d = re.sub(r"\s(DES:|ID:|INDN:|CO ID:).*", "", d) if "DES:" in d else d
    d = re.sub(r" for \".*| Conf# .*", "", d)
    return re.sub(r"\s\d{15,}.*$|\s#\d{6,}", "", d).strip()


def merchant(d, rules, places):
    if name := rules.merchant(d):
        return name
    if " · " in d:
        return d.split(" · ")[0]
    # 去掉收款平台前缀和结尾的城市州名，全大写改成首字母大写
    s = re.sub(r"^(SQ|TST|UEP|CPI|PAYPAL) ?\*", "", d)
    _, m = places.find(s)
    if m:
        s = s.strip()[:m.start()].strip() or s
    s = " ".join(re.sub(r"[#\d*].*", "", s).split()[:3]) or d
    return re.sub(r"[A-Za-z]+('[A-Za-z]+)?", lambda w: w[0].capitalize(), s) if s.isupper() else s


def cents(x):
    return int((x * 100).to_integral_exact())


def exchange(book):
    """返回按日期查汇率的函数。周末和假日没有公布汇率，用前一个有的。"""
    path, known = book / "rates.csv", []
    if path.exists():
        with open(path, encoding="utf-8-sig", newline="") as f:
            known = sorted((c["date"], Decimal(c["cny_per_usd"])) for c in csv.DictReader(f))

    def rate(day):
        week = (date.fromisoformat(day) - timedelta(days=7)).isoformat()
        found = [r for d, r in known if week <= d <= day]
        if not found:
            raise BookError(L(f"rates.csv 里没有 {day} 前后的汇率", f"No exchange rate near {day} in rates.csv"))
        return found[-1]
    return rate


def daily(data, rate):
    """有支出的每一天的汇率，网页用它算两种货币的合计。只有一种货币就不需要，查不到时返回缺的那一天。"""
    days = sorted({t[0] for t in data["tx"]})
    if len({spent_in(data, t) for t in data["tx"]}) < 2:
        return {}, None
    found = {}
    for day in days:
        try:
            found[day] = float(rate(day))
        except BookError:
            return {}, day
    return found, None


def spent_in(data, t):
    """这一笔算哪种货币。按汇率算成美元的，末尾多一项原来的人民币金额。"""
    return "USD" if len(t) > 7 else data["accts"][t[1]]["cur"]


def names(book):
    """显示用的英文名，账本里可以自己补充。"""
    return NAMES | toml(book / "english.toml").get("names", {})


def english(book, data):
    """把要显示的名称换成英文。类别仍用中文名做键，网页显示时再查 names。"""
    shown = names(book)
    codes = {name: code for code, name in STATES.items()}
    starts = sorted(shown, key=len, reverse=True)
    tx = []
    for t in data["tx"]:
        start = next((n for n in starts if t[4].startswith(n)), "")
        tx.append([*t[:3], shown.get(t[3], t[3]), shown.get(start, "") + t[4][len(start):], *t[5:]])
    accts = [{**a, "name": shown.get(a["name"], a["name"])} for a in data["accts"]]
    cities = [{**c, "n": c.get("e", c["n"]), "s": codes[c["s"]] if c["c"] == "US" else COUNTRIES[c["c"]][2]} for c in data["cities"]]
    return {**data, "tx": tx, "accts": accts, "cities": cities, "lang": "en", "names": shown}


def plans(rules, tx, held, cur, asof):
    """长期订阅：按年付的，或者至少三个月扣过款的。到了日子又过了宽限期还没扣，就算停了。"""
    out = []
    for name, found in held.items():
        told = {k: v for s in reversed(rules.subscriptions) if s["name"] == name for k, v in s.items()}
        every, paid = told.get("every", "month"), [tx[i] for i in found if tx[i][5] > 0]
        if not paid or every == "month" and len({t[0][:7] for t in paid}) < 3:
            continue
        last = max(t[0] for t in paid)
        latest = [t for t in paid if t[0] == last]
        price = cents(Decimal(str(told["price"]))) if "price" in told else sum(t[5] for t in latest)
        late = (date.fromisoformat(asof) - date.fromisoformat(last)).days
        out.append({"name": name, "every": every, "price": price, "cur": "USD" if len(latest[0]) > 7 else cur[latest[0][1]], "last": last, "start": str(told.get("start", last)), "live": not told.get("ended") and late <= (395 if every == "year" else 41), "tx": found})
    return out


def payload(book, conf, rules, rows, asof):
    places, cities, index, rate = Places(book), [], {}, exchange(book)
    order = {a["id"]: i for i, a in enumerate(conf["accounts"])}
    cur = [currency(a) for a in conf["accounts"]]
    tx, held = [], {}
    for r in rows:
        if r["kind"] != "支出":
            continue
        desc = clean(r["desc"])
        told = rules.city(r["desc"], r["date"])
        if told is not None:
            went = [places.find(c)[0] for c in told]
            if None in went:
                lost = told[went.index(None)]
                raise BookError(L(f"rules.toml 的 visited 里的城市 {lost} 不在城市表里，先加到 cities.csv", f"City {lost} under visited in rules.toml is not listed. Add it to cities.csv first"))
        elif r["why"] in ONLINE or rules.no_place.search(desc.lower()):
            went = []
        elif cur[order[r["account"]]] == "USD":
            went = [places.find(desc)[0]]
        else:
            went = [places.named(desc)] if r["why"] in VISITED else []
        at = []
        for city in filter(None, went):
            at.append(index.setdefault((city["n"], city["s"]), len(cities)))
            if at[-1] == len(cities):
                cities.append(city)
        tx.append([r["date"], order[r["account"]], rules.sub(r["why"], r["desc"]), desc.split(" · ")[0] if WALLET.match(r["desc"]) else merchant(desc, rules, places), desc, cents(-r["amount"]), at])
        if cur[order[r["account"]]] == "CNY" and rules.in_dollars(r["desc"], r["date"]):
            paid = tx[-1][5]
            tx[-1][5] = int((paid / rate(r["date"])).to_integral_value(ROUND_HALF_UP))
            tx[-1].append(paid)
        if name := rules.subscription(r["desc"], r["date"]):
            held.setdefault(name, []).append(len(tx) - 1)
    accounts = [{"name": a["name"], "no": a.get("last4", ""), "color": a.get("color") or COLORS[i % len(COLORS)], "cur": cur[i], "sign": SYMBOLS[cur[i]]} for i, a in enumerate(conf["accounts"])]
    subs = {n: cat for cat, names in rules.subs.items() for n, _ in names}
    data = {"years": sorted({r["date"][:4] for r in rows}), "subs": subs, "accts": accounts, "tx": tx, "asof": asof, "map": MAP, "cities": cities, "lang": "zh", "names": {}, "plans": plans(rules, tx, held, cur, asof)}
    data["rates"], data["no_rate"] = daily(data, rate)
    return data


def totals(data):
    """每种货币各自的笔数、合计和分年金额。不同货币从不相加。"""
    out = {}
    for t in data["tx"]:
        cur = spent_in(data, t)
        one = out.setdefault(cur, {"sign": SYMBOLS[cur], "count": 0, "total": 0, "by_year": {}})
        one["count"] += 1
        one["total"] += t[5]
        one["by_year"][t[0][:4]] = one["by_year"].get(t[0][:4], 0) + t[5]
    return dict(sorted(out.items(), key=lambda x: list(SYMBOLS).index(x[0])))


def pick_language(book, chosen=None):
    """命令里指定的语言优先，其次是账本里写的，都没有就是中文。"""
    lang.use(chosen or toml(book / "accounts.toml").get("language", "zh"))
    if lang.now() not in ("zh", "en"):
        raise BookError(f"accounts.toml: language 只能是 zh 或 en / must be zh or en ({lang.now()})")


def write(book, conf, rules, rows, asof):
    data = payload(book, conf, rules, rows, asof)
    en = english(book, data)
    # 网页带着两种语言，右上角切换。英文只另存和中文不同的部分，lang 是第一次打开时的语言
    changed = {i: b[3:5] for i, (a, b) in enumerate(zip(data["tx"], en["tx"])) if a[3:5] != b[3:5]}
    both = {**data, "lang": lang.now(), "en": {"accts": en["accts"], "cities": en["cities"], "names": en["names"], "text": changed}}
    text = json.dumps(both, ensure_ascii=False, separators=(",", ":")).replace("<", "\\u003c")
    html = (WEB / "template.html").read_text(encoding="utf-8")
    for mark, value in (("/*STYLE*/", (WEB / "style.css").read_text(encoding="utf-8")), ("/*SCRIPT*/", (WEB / "app.js").read_text(encoding="utf-8")), ("__LOGO__", (WEB / "logo.svg").read_text(encoding="utf-8").strip()), ("__ICON__", quote((WEB / "icon.svg").read_text(encoding="utf-8").strip())), ("__DATA__", text)):
        html = html.replace(mark, value)
    out = book / "output" / "bills.html"
    out.parent.mkdir(exist_ok=True)
    out.write_text(html, encoding="utf-8")
    return out, en if lang.now() == "en" else data


def save(path, rows, cur):
    with open(path, "w", encoding="utf-8-sig", newline="") as f:
        w = csv.DictWriter(f, FIELDS, extrasaction="ignore")
        w.writeheader()
        w.writerows({**r, "currency": cur[r["account"]], "kind": nm(r["kind"]), "why": nm(r["why"])} for r in rows)


def make(book, chosen=None):
    """核对、分类并写出网页和清单。"""
    pick_language(book, chosen)
    conf, rules, rows, checked, notices, asof = build(book)
    out, data = write(book, conf, rules, rows, asof)
    if day := data["no_rate"]:
        notices.append(L(f"rates.csv 里没有 {day} 前后的汇率，网页上没有写美元和人民币的合计", f"No exchange rate near {day} in rates.csv, so the page has no combined total of dollars and yuan"))
    todo = [r for r in rows if r["why"] == UNKNOWN]
    cur = {a["id"]: currency(a) for a in conf["accounts"]}
    save(out.parent / "transactions.csv", rows, cur)
    save(out.parent / "unclassified.csv", todo, cur)
    return dict(page=out, data=data, rules=rules, rows=rows, todo=todo, checked=checked, notices=notices)
