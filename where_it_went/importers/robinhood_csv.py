"""Robinhood 信用卡：手机应用里导出的 CSV，从开卡起逐笔带余额。"""
import csv
from decimal import Decimal as D

from ..lang import L


def read(path, account, owner):
    with open(path, encoding="utf-8-sig", newline="") as f:
        raw = [r for r in csv.DictReader(f) if r["Status"] != "Declined"]
    rows, balance = [], D(0)
    # 文件里新的在前，倒过来按日期排，同一天的次序不变
    for r in sorted(reversed(raw), key=lambda r: r["Date"]):
        amount, pending = D(r["Amount"]), r["Status"] != "Posted"
        if not pending:
            balance += amount
            if balance != D(r["Balance"]):
                raise ValueError(L(f"{path.name} 在 {r['Date']} 余额对不上：算得 {balance}，文件写 {r['Balance']}", f"{path.name}: balance is off on {r['Date']}. Expected {balance}, the file says {r['Balance']}"))
        rows.append(dict(account=account, date=r["Date"], desc=r["Description"], amount=-amount, section="pending" if pending else r["Type"].lower()))
    return dict(rows=rows)
