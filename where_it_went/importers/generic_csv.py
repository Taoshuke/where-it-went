"""通用 CSV：在 accounts.toml 里写明哪一列是什么，就能读各家导出的流水，不用写程序。

不写 options 时，文件要有 date、desc、amount 三列，支出为负，退款和转入为正。
可选列 account（一个文件含多个账户时用）、section、balance（这笔之后的余额，填了就逐笔核对）。

options 可用的项：
  columns       各项对应的列名。desc 可以写多列，第一列当作商家名。
                支出和收入分成两列时，用 paid 和 received 代替 amount
  negate        文件里支出是正数时写 true
  out、in       收支方向写在单独一列时用，例如 out = { "收/支" = ["支出"] }
  skip          不要的行，例如 skip = { "状态" = ["已关闭"] }
  date_format   日期不是年月日次序时写，例如 "%m/%d/%Y"
  newest_first  文件里新的在前时写 true，核对余额要用
"""
import csv
import io
import re
from datetime import datetime
from decimal import Decimal as D
from decimal import InvalidOperation

from ..lang import L, items

HELP_EN = """\
Reads any bank's CSV export once you say which column is which.

Without options the file needs date, desc and amount columns, with spending negative and refunds or money in positive.
Optional columns: account (several accounts in one file), section, balance (balance after the row; checked row by row).

options:
  columns       column names for each field. desc may list several; the first is taken as the merchant.
                If money out and money in are separate columns, use paid and received instead of amount
  negate        true when spending is positive in the file
  out, in       when direction is in its own column, e.g. out = { "Type" = ["Debit"] }
  skip          rows to leave out, e.g. skip = { "Status" = ["Declined"] }
  date_format   when dates are not year-month-day, e.g. "%m/%d/%Y"
  newest_first  true when the newest rows come first; needed to check balances
"""
NAMES = ("date", "desc", "amount", "paid", "received", "account", "section", "balance")
YMD = re.compile(r"(\d{4})[-/.年](\d{1,2})[-/.月](\d{1,2})(?!\d)")


def decode(raw):
    # 国内的导出文件常用 GBK
    try:
        return raw.decode("utf-8-sig")
    except UnicodeDecodeError:
        return raw.decode("gb18030")


def table(path, needed):
    """跳过文件开头的说明文字，从含有全部所需列名的那一行读起，返回（行号，这一行）。"""
    with open(path, "rb") as f:
        reader, head = csv.reader(io.StringIO(decode(f.read()), newline="")), None
        for cells in reader:
            cells = [c.strip() for c in cells]
            if head is None:
                head = cells if needed <= set(cells) else None
            elif any(cells):
                yield reader.line_num, dict(zip(head, cells))
    if head is None:
        raise ValueError(L("没有找到含有这些列的表头：", "No header row has these columns: ") + items(sorted(needed)))


def number(s):
    try:
        return D(re.sub(r"[¥￥$,\s]", "", s))
    except InvalidOperation:
        raise ValueError(L("金额看不懂：", "Cannot read this amount: ") + repr(s)) from None


def day(s, date_format):
    if date_format:
        return datetime.strptime(s, date_format).date().isoformat()
    if not (m := YMD.match(s)):
        raise ValueError(L(f"日期看不懂：{s!r}，请在 options 里写 date_format", f"Cannot read this date: {s!r}. Set date_format in options"))
    return datetime(*map(int, m.groups())).date().isoformat()


def hit(row, rule):
    return any(row.get(col) in values for col, values in rule.items())


def read(path, account, owner, columns=None, negate=False, skip=None, date_format=None, newest_first=False, **direction):
    columns = columns or {}
    if unknown := (set(columns) - set(NAMES)) | (set(direction) - {"out", "in"}):
        raise ValueError(L("options 里不认识的项：", "Unknown options: ") + items(sorted(unknown)))
    split = "paid" in columns or "received" in columns
    out, into = direction.get("out"), direction.get("in", {})
    desc = columns.get("desc", "desc")
    desc = [desc] if isinstance(desc, str) else desc
    main = {columns.get("date", "date"), *desc} | ({columns[k] for k in ("paid", "received") if k in columns} if split else {columns.get("amount", "amount")})
    # 写进 options 的列都必须真的存在，免得列名写错却不报错
    named = {c for k, c in columns.items() if k != "desc"} | {c for rule in (out or {}, into, skip or {}) for c in rule}
    found = list(table(path, main | named))
    if newest_first:
        found.reverse()

    rows, last = [], {}
    for n, r in found:
        def cell(name): return r.get(columns.get(name, name)) or ""
        try:
            if skip and hit(r, skip):
                continue
            if split:
                amount = (number(cell("received")) if cell("received") else D(0)) - (abs(number(cell("paid"))) if cell("paid") else D(0))
            else:
                amount = -number(cell("amount")) if negate else number(cell("amount"))
            if out:
                if hit(r, out) == hit(r, into):
                    raise ValueError(L("分不清是支出还是收入，请把这种写法加进 out、in 或 skip", "Cannot tell money out from money in. Add this value to out, in or skip"))
                amount = -abs(amount) if hit(r, out) else abs(amount)
            who = cell("account") or account
            if not who:
                raise ValueError(L("没有写明账户", "No account given"))
            if cell("balance"):
                balance = number(cell("balance"))
                if who in last and last[who] + amount != balance:
                    raise ValueError(L(f"余额对不上：{last[who]} 加 {amount} 不等于 {balance}", f"Balance is off: {last[who]} plus {amount} is not {balance}"))
                last[who] = balance
            text = " · ".join(r[c] for c in desc if r.get(c))
            rows.append(dict(account=who, date=day(cell("date"), date_format), desc=text, amount=amount, section=cell("section").lower()))
        except ValueError as e:
            raise ValueError(L(f"{path.name} 第 {n} 行{e}", f"{path.name} line {n}: {e}")) from None
    return dict(rows=rows)
