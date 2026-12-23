"""把分好类的流水写成一个不依赖网络的网页。"""
import csv
import json
import re
from pathlib import Path
from urllib.parse import quote

from . import lang
from .lang import NAMES, nm
from .ledger import BookError, build
from .places import MAP, STATES, Places
from .rules import UNKNOWN, ZELLE, toml

FIELDS = ["date", "account", "desc", "amount", "kind", "why"]
WEB = Path(__file__).parent / "web"
# 这些类别的描述里写的是公司所在地，不代表去过
ONLINE = {"软件与订阅", "汇款", ZELLE, "保险", "通讯与网络", "税费与政府收费", "银行手续费与利息", "法律服务"}
COLORS = ["#14296b", "#1d46b8", "#2f6de0", "#067a50", "#0a7594", "#5b21a6", "#8443d0"]


def clean(d):
    """去掉银行加在描述前后的编号和格式词。"""
    d = re.sub(r"^(CHECKCARD|PMNT SENT|PURCHASE) \d{4} |^Zelle payment to ", "", d)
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


def names(book):
    """显示用的英文名，账本里可以自己补充。"""
    return NAMES | toml(book / "english.toml").get("names", {})


def english(book, data):
    """把要显示的名称换成英文。类别仍用中文名做键，网页显示时再查 names。"""
    shown = names(book)
    codes = {name: code for code, name in STATES.items()}
    starts = sorted(shown, key=len, reverse=True)
    for t in data["tx"]:
        start = next((n for n in starts if t[4].startswith(n)), "")
        t[3], t[4] = shown.get(t[3], t[3]), shown.get(start, "") + t[4][len(start):]
    data["accts"] = [{**a, "name": shown.get(a["name"], a["name"])} for a in data["accts"]]
    data["cities"] = [{**c, "s": codes[c["s"]]} for c in data["cities"]]
    return {**data, "lang": "en", "names": shown}


def payload(book, conf, rules, rows, asof):
    places, cities, index = Places(book), [], {}
    order = {a["id"]: i for i, a in enumerate(conf["accounts"])}
    tx = []
    for r in rows:
        if r["kind"] != "支出":
            continue
        desc, at = clean(r["desc"]), -1
        city, _ = (None, None) if r["why"] in ONLINE or rules.no_place.search(desc.lower()) else places.find(desc)
        if city:
            at = index.setdefault((city["n"], city["s"]), len(cities))
            if at == len(cities):
                cities.append(city)
        tx.append([r["date"], order[r["account"]], rules.sub(r["why"], r["desc"]), merchant(desc, rules, places), desc + r.get("note", ""), cents(-r["amount"]), at])
    accounts = [{"name": a["name"], "no": a.get("last4", ""), "color": a.get("color") or COLORS[i % len(COLORS)]} for i, a in enumerate(conf["accounts"])]
    subs = {n: cat for cat, names in rules.subs.items() for n, _ in names}
    return {"years": sorted({r["date"][:4] for r in rows}), "subs": subs, "accts": accounts, "tx": tx, "asof": asof, "map": MAP, "cities": cities, "lang": "zh", "names": {}}


def pick_language(book, chosen=None):
    """命令里指定的语言优先，其次是账本里写的，都没有就是中文。"""
    lang.use(chosen or toml(book / "accounts.toml").get("language", "zh"))
    if lang.now() not in ("zh", "en"):
        raise BookError(f"accounts.toml: language 只能是 zh 或 en / must be zh or en ({lang.now()})")


def write(book, conf, rules, rows, asof):
    data = payload(book, conf, rules, rows, asof)
    if lang.now() == "en":
        data = english(book, data)
    text = json.dumps(data, ensure_ascii=False, separators=(",", ":")).replace("<", "\\u003c")
    html = (WEB / "template.html").read_text(encoding="utf-8")
    for mark, value in (("/*STYLE*/", (WEB / "style.css").read_text(encoding="utf-8")), ("/*SCRIPT*/", (WEB / "app.js").read_text(encoding="utf-8")), ("__LOGO__", (WEB / "logo.svg").read_text(encoding="utf-8").strip()), ("__ICON__", quote((WEB / "icon.svg").read_text(encoding="utf-8").strip())), ("__DATA__", text)):
        html = html.replace(mark, value)
    out = book / "output" / "bills.html"
    out.parent.mkdir(exist_ok=True)
    out.write_text(html, encoding="utf-8")
    return out, data


def save(path, rows):
    with open(path, "w", encoding="utf-8-sig", newline="") as f:
        w = csv.DictWriter(f, FIELDS, extrasaction="ignore")
        w.writeheader()
        w.writerows({**r, "kind": nm(r["kind"]), "why": nm(r["why"])} for r in rows)


def make(book, chosen=None):
    """核对、分类并写出网页和清单。"""
    pick_language(book, chosen)
    conf, rules, rows, checked, notices, asof = build(book)
    out, data = write(book, conf, rules, rows, asof)
    todo = [r for r in rows if r["why"] == UNKNOWN]
    save(out.parent / "transactions.csv", rows)
    save(out.parent / "unclassified.csv", todo)
    return dict(page=out, data=data, rules=rules, rows=rows, todo=todo, checked=checked, notices=notices)
