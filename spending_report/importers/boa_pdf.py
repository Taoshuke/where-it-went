"""美国银行月结单 PDF，分借记卡和信用卡两种版式。"""
import re
from datetime import date, datetime
from decimal import Decimal as D

import pypdfium2 as pdfium

MONEY = re.compile(r"^-?\$?-?[\d,]*\.\d\d$")
AMOUNT = r"(-?\$?-?[\d,]+\.\d\d)"


def money(s):
    return D(s.replace("$", "").replace(",", ""))


def words(page):
    """把一页的字符拼成词，每个词是（左边界，底边界，文字），坐标从页面左上角算起。"""
    tp, height = page.get_textpage(), page.get_height()
    out, cur, left, bottom, right = [], "", 0, 0, 0
    text = tp.get_text_range()
    for i in range(tp.count_chars()):
        ch = tp.get_text_range(i, 1)
        if not ch.strip():
            if cur:
                out.append((left, bottom, cur))
                cur = ""
            continue
        l, b, r, _ = tp.get_charbox(i, loose=True)
        # 换行或隔开较远时，PDF 里不一定有空格
        if cur and (abs(height - b - bottom) > 3 or l - right > 3 or l < left):
            out.append((left, bottom, cur))
            cur = ""
        if not cur:
            left, bottom = l, height - b
        cur, right = cur + ch, r
    if cur:
        out.append((left, bottom, cur))
    return out, text


def lines(pages):
    """同一行的金额基线比文字低约 2 点，所以按 4 点容差合并。"""
    for ws in pages:
        row, y = [], None
        for w in sorted(ws, key=lambda w: (w[1], w[0])):
            if y is not None and w[1] - y > 4:
                yield sorted(row, key=lambda w: w[0])
                row, y = [], None
            if y is None:
                y = w[1]
            row.append(w)
        if row:
            yield sorted(row, key=lambda w: w[0])


def load(path):
    doc = pdfium.PdfDocument(path)
    try:
        pages = [words(p) for p in doc]
    finally:
        doc.close()
    return [w for w, _ in pages], "\n".join(t for _, t in pages)


def text(row):
    return " ".join(w[2] for w in row)


def statement(account, start, end, opening, closing, tx):
    rows = [dict(account=account, date=x["date"].isoformat(), desc=x["desc"], amount=x["amount"], section=x["section"]) for x in tx]
    return dict(rows=rows, start=start, end=end, open=opening, close=closing)


def read_debit(path, account, owner):
    pages, _ = load(path)
    tx, section, cur, info = [], "", None, {}
    skip = ("total ", "page ", "note your", "daily ledger", "date ", *(n.lower() + " " for n in owner))
    sections = ("deposits and other additions", "withdrawals and other subtractions", "atm and debit card subtractions", "checks", "service fees")
    for row in lines(pages):
        t = text(row)
        m = re.search(rf"(Beginning|Ending) balance on (\w+ \d+, \d{{4}}) {AMOUNT}", t)
        if m:
            info.setdefault(m[1], (datetime.strptime(m[2], "%B %d, %Y").date(), money(m[3])))
            continue
        low, is_money = t.lower(), bool(MONEY.match(row[-1][2]))
        for s in sections:
            if low.startswith(s) and not is_money:
                section, cur = s, None
        if low.startswith(skip):
            cur = None
            continue
        if re.match(r"\d\d/\d\d/\d\d$", row[0][2]) and is_money and row[-1][0] > 480:
            d = datetime.strptime(row[0][2], "%m/%d/%y").date()
            cur = dict(date=d, desc=text(row[1:-1]), amount=money(row[-1][2]), section=section)
            tx.append(cur)
        elif cur is not None and 85 < row[0][0] < 120 and not is_money and section != "checks":
            # 描述太长时折到第二行
            cur["desc"] += " " + t
            cur = None
    (start, opening), (end, closing) = info["Beginning"], info["Ending"]
    return statement(account, start, end, opening, closing, tx)


def read_credit(path, account, owner):
    pages, full = load(path)
    m = re.search(r"([A-Z][a-z]+ \d+(?:, \d{4})?) - ([A-Z][a-z]+ \d+, \d{4})", full)
    end = datetime.strptime(m[2], "%B %d, %Y").date()
    start = datetime.strptime(m[1] if "," in m[1] else f"{m[1]}, {end.year}", "%B %d, %Y").date()
    if start > end:
        start = start.replace(year=end.year - 1)
    previous = new = None
    tx, section = [], ""
    for row in lines(pages):
        t = text(row)
        if previous is None and (a := re.search(rf"Previous Balance {AMOUNT}", t)):
            previous = money(a[1])
        if new is None and (a := re.search(rf"New Balance Total {AMOUNT}", t)):
            new = money(a[1])
        if t.startswith("Payments and Other Credits"):
            section = "credits"
        elif t.startswith("Purchases and Adjustments"):
            section = "purchases"
        elif t.startswith("Fees"):
            section = "fees"
        elif t.startswith("Interest Charged") and not MONEY.match(row[-1][2]):
            section = "interest"
        if len(row) > 3 and all(re.match(r"\d\d/\d\d$", w[2]) for w in row[:2]) and MONEY.match(row[-1][2]):
            amount = money(row[-1][2])
            if amount == 0:
                continue
            month, day = map(int, row[0][2].split("/"))
            year = end.year if (month, day) <= (end.month, end.day) else end.year - 1
            tx.append(dict(date=date(year, month, day), desc=text([w for w in row[2:-1] if w[0] < 350]), amount=-amount, section=section))
    # 信用卡余额是欠款，换成和借记卡一样的方向，花钱余额就减少
    return statement(account, start, end, -previous, -new, tx)
