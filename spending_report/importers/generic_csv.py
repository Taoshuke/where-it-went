"""通用 CSV：没有专用导入程序的银行，把流水整理成这种格式即可。

必填列 date、desc、amount（支出为负，退款和转入为正）。
可选列 account（一个文件含多个账户时用）、section、balance（这笔之后的余额，填了就逐笔核对）。
"""
import csv
from decimal import Decimal as D


def read(path, account, owner):
    rows, last = [], {}
    with open(path, encoding="utf-8-sig", newline="") as f:
        for n, r in enumerate(csv.DictReader(f), 2):
            who, amount = r.get("account") or account, D(r["amount"])
            if not who:
                raise ValueError(f"{path.name} 第 {n} 行没有写明账户")
            if r.get("balance"):
                balance = D(r["balance"])
                if who in last and last[who] + amount != balance:
                    raise ValueError(f"{path.name} 第 {n} 行余额对不上：{last[who]} 加 {amount} 不等于 {balance}")
                last[who] = balance
            rows.append(dict(account=who, date=r["date"], desc=r["desc"], amount=amount, section=(r.get("section") or "").lower()))
    return dict(rows=rows)
