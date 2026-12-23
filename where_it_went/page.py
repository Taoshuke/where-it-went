"""把分好类的流水写成一个不依赖网络的网页。"""
import json
import re
from pathlib import Path

from .places import MAP, Places
from .rules import ZELLE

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
    return {"years": sorted({r["date"][:4] for r in rows}), "subs": subs, "accts": accounts, "tx": tx, "asof": asof, "map": MAP, "cities": cities}


def write(book, conf, rules, rows, asof):
    data = payload(book, conf, rules, rows, asof)
    text = json.dumps(data, ensure_ascii=False, separators=(",", ":")).replace("<", "\\u003c")
    html = (WEB / "template.html").read_text(encoding="utf-8")
    for mark, value in (("/*STYLE*/", (WEB / "style.css").read_text(encoding="utf-8")), ("/*SCRIPT*/", (WEB / "app.js").read_text(encoding="utf-8")), ("__DATA__", text)):
        html = html.replace(mark, value)
    out = book / "output" / "bills.html"
    out.parent.mkdir(exist_ok=True)
    out.write_text(html, encoding="utf-8")
    return out, data

