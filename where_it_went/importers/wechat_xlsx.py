"""微信支付账单：在微信里申请导出、解压得到的 Excel，最长一年一份，首尾可以重叠。"""
import re
from decimal import Decimal as D

from openpyxl import load_workbook

from ..lang import L

COLUMNS = ("交易时间", "交易类型", "交易对方", "商品", "收/支", "金额(元)", "支付方式", "当前状态", "备注")
PERSON = {"转账", "扫二维码付款", "赞赏码"}
UNDONE = ("对方已退还", "已全额退款")


def money(x):
    return D(re.sub(r"[¥￥,\s]", "", str(x))).quantize(D("0.01"))


def name(who):
    """微信写成“备注名 (昵称)”，没有备注时只有昵称，红包前面还有“发给”。备注常是真名，所以只取昵称。"""
    who = who.removeprefix("发给")
    return (m[1] if (m := re.search(r"\s\((.+)\)$", who)) else who).strip()


def check_totals(notes, found):
    """文件开头写着收入、支出和中性交易各多少笔多少元，和逐笔相加的核对。"""
    for label, way in (("收入", "收入"), ("支出", "支出"), ("中性交易", "/")):
        m = re.search(rf"^{label}：(\d+)笔 ([\d.]+)元", notes, re.M)
        if not m:
            raise ValueError(L(f"没有找到{label}合计", f"No total for {label}"))
        mine = [money(r["金额(元)"]) for r in found if r["收/支"] == way]
        if (len(mine), sum(mine, D(0))) != (int(m[1]), D(m[2])):
            raise ValueError(L(f"{label}对不上：文件写 {m[1]} 笔 {m[2]} 元，读到 {len(mine)} 笔 {sum(mine, D(0))} 元", f"{label} is off: the file says {m[1]} rows, {m[2]}; read {len(mine)} rows, {sum(mine, D(0))}"))


def read(path, account, owner):
    book = load_workbook(path, read_only=True, data_only=True)
    try:
        cells = [["" if c is None else c for c in r] for r in book.worksheets[0].iter_rows(values_only=True)]
    finally:
        book.close()
    top = next((i for i, r in enumerate(cells) if set(COLUMNS) <= set(r)), None)
    if top is None:
        raise ValueError(L("不是微信支付账单，没有找到表头", "Not a WeChat Pay bill: header row not found"))
    found = [dict(zip(cells[top], r)) for r in cells[top + 1:] if r[0]]
    check_totals("\n".join(str(r[0]) for r in cells[:top]), found)

    rows = []
    # 文件里新的在前，倒过来，同一天的先后才对
    for r in reversed(found):
        kind, who, item, way, state, note = (str(r[k]).strip() for k in ("交易类型", "交易对方", "商品", "收/支", "当前状态", "备注"))
        amount, day = money(r["金额(元)"]), str(r["交易时间"])[:10]
        person = kind in PERSON or kind.startswith("微信红包")
        item = "" if item in ("/", who) else re.sub(r"^(转账备注:|收款方备注:)(微信转账|二维码收款)?", "", item)
        # 从零钱付出去的钱要标出来，用来判断花的是不是汇款
        row = dict(account=account, date=day, time=str(r["交易时间"])[11:19], wallet=r["支付方式"] == "零钱" or kind == "零钱提现")
        if way == "支出":
            desc = f"微信{'红包' if '红包' in kind else '转账'}给 {name(who)}" if person else who
            section = "returned" if person and state in UNDONE else "person" if person else "purchases"
            rows.append(row | dict(desc=" · ".join(filter(None, (desc, item))), amount=-amount, section=section))
        elif way == "收入":
            # 退款写成“商户名-退款”，转账和红包的退款抵掉原来那一笔
            undone = kind.startswith(("转账-退款", "微信红包-退款"))
            section = "returned" if undone else "refund" if kind.endswith("-退款") else "remittance" if who.startswith("跨境汇款") else "received"
            rows.append(row | dict(desc=f"{kind} · {name(who)}" if section in ("returned", "received") else who, amount=amount, section=section, wallet=False))
        else:
            out = kind == "零钱提现"
            fee = money(m[1]) if (m := re.search(r"服务费¥([\d.]+)", note)) else D(0)
            rows.append(row | dict(desc=f"{kind} · {who}", amount=fee - amount if out else amount, section="wallet transfer"))
            if fee:
                rows.append(row | dict(desc=f"微信提现服务费 · {who}", amount=-fee, section="fees"))
    return dict(rows=rows)
