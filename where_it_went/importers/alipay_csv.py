"""支付宝账单：在支付宝里按“用于个人对账”申请导出，解压得到的 CSV，最长一年一份，首尾可以重叠。"""
import csv
import re
from decimal import Decimal as D

from ..lang import L

COLUMNS = {"交易时间", "交易分类", "交易对方", "对方账号", "商品说明", "收/支", "金额", "收/付款方式", "交易状态", "交易订单号"}
PERSON = {"转账红包", "亲友代付"}


def name(who):
    """支付宝写成“昵称(真名)”，只取昵称。"""
    return re.sub(r"(?<=.)[(（][^()（）]*[)）]$", "", who).strip()


def check_totals(notes, found):
    """文件开头写着各有多少笔多少元，和逐笔相加的核对。支出那一项已扣掉退款，只核对笔数。"""
    for way in ("收入", "支出", "不计收支"):
        m = re.search(rf"^{way}：(\d+)笔 ([\d.]+)元", notes, re.M)
        if not m:
            raise ValueError(L(f"没有找到{way}合计", f"No total for {way}"))
        mine = [D(r["金额"]) for r in found if r["收/支"] == way]
        if len(mine) != int(m[1]) or way != "支出" and sum(mine, D(0)) != D(m[2]):
            raise ValueError(L(f"{way}对不上：文件写 {m[1]} 笔 {m[2]} 元，读到 {len(mine)} 笔 {sum(mine, D(0))} 元", f"{way} is off: the file says {m[1]} rows, {m[2]}; read {len(mine)} rows, {sum(mine, D(0))}"))


def read(path, account, owner):
    lines = path.read_bytes().decode("gb18030").splitlines()
    top = next((i for i, line in enumerate(lines) if COLUMNS <= set(line.split(","))), None)
    if top is None:
        raise ValueError(L("不是支付宝账单，没有找到表头", "Not an Alipay bill: header row not found"))
    found = [{k: (v or "").strip() for k, v in r.items() if k} for r in csv.DictReader(lines[top:], restval="")]
    check_totals("\n".join(lines[:top]), found)

    # 退款另成一行，订单号以原来那笔的订单号开头
    orders = {r["交易订单号"]: r for r in found}
    back = {}
    for r in found:
        if r["交易状态"] == "退款成功":
            r["原单"] = orders.get(re.split(r"[*_]", r["交易订单号"])[0])
            if r["原单"] is r:
                r["原单"] = None
            if r["原单"]:
                key = r["原单"]["交易订单号"]
                back[key] = back.get(key, D(0)) + D(r["金额"])

    def gone(r):
        """没有付成，或者已经全额退回。"""
        return r["交易状态"] == "交易关闭" or back.get(r["交易订单号"]) == D(r["金额"])

    rows = []
    # 文件里新的在前，倒过来，同一天的先后才对
    for r in reversed(found):
        kind, who, item, way, state = (r[k] for k in ("交易分类", "交易对方", "商品说明", "收/支", "交易状态"))
        amount, pay = D(r["金额"]), r["收/付款方式"]
        code = item in ("收钱码收款", "经营码交易")
        row = dict(account=account, date=r["交易时间"][:10], time=r["交易时间"][11:], id=r["对方账号"], wallet=False)

        def bought(o):
            """商家按“名称 · 支付宝给的分类”写，商品名太长又容易误中规则，不放进来。"""
            if o["交易分类"] in PERSON or o["交易对方"] == "支付宝红包":
                return f"支付宝转账给 {name(o['交易对方'])}"
            return f"{o['交易对方']} · " + ("收钱码" if o["商品说明"] in ("收钱码收款", "经营码交易") else o["交易分类"])

        if state == "退款成功":
            old = r["原单"]
            section = "returned" if way != "不计收支" or old and gone(old) else "refund"
            rows.append(row | dict(desc=bought(old or r), amount=-amount if way == "支出" else amount, section=section))
        elif way == "支出":
            section = "returned" if gone(r) else "wallet transfer" if who.startswith("支付宝小荷包") else "person" if kind in PERSON else "code" if code else "purchases"
            # 从余额和余额宝付出去的钱要标出来，用来判断花的是不是汇款
            rows.append(row | dict(desc=bought(r), amount=-amount, section=section, wallet=pay.startswith(("账户余额", "余额宝"))))
        elif way == "收入":
            section = "remittance" if item.startswith("跨境闪速收款") else "returned" if gone(r) else "received"
            rows.append(row | dict(desc=f"转账 · {name(who)}", amount=amount, section=section))
        elif state != "交易关闭":
            # 提现、余额宝、还信用卡和花呗：钱在自己名下转，或消费时已经算过
            out = item.startswith("提现") or "还款" in item or "转出到银行卡" in item
            rows.append(row | dict(desc=f"{item} · {name(who)}", amount=-amount if out else amount, section="wallet transfer", wallet=out))
    return dict(rows=rows)
