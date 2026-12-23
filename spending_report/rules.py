"""读取规则并给每笔交易归类。个人规则排在通用规则前面，先匹配到的算数。"""
import re
import tomllib
from pathlib import Path

HERE = Path(__file__).parent
UNKNOWN = "未分类"
ZELLE = "Zelle 转账"
ZELLE_IN = "Zelle 转入"
OWN = "自有账户划转"
PEER = re.compile(r"^zelle (?:payment |transfer )?(to|from) ")
# 存款类里这些是收入，即使描述里带着商家名也不当作退款
INCOME = re.compile(r"payroll|salary|direct dep|interest (earned|paid)|mobile deposit|counter credit|dividend")


def peer(desc):
    """Zelle 对方的名字，不是 Zelle 就返回空。"""
    d = desc.lower()
    return re.sub(r"( for \".*| conf# .*)", "", PEER.sub("", d)).strip() if PEER.match(d) else ""


def toml(path):
    if not path.exists():
        return {}
    with open(path, "rb") as f:
        return tomllib.load(f)


def compile_table(tables):
    """把几份规则按先后接起来，同一个名称可以在几份里都出现。"""
    return [(name, re.compile("|".join(patterns))) for t in tables for name, patterns in t.items()]


class Rules:
    def __init__(self, book, owner):
        mine, common = toml(book / "rules.toml"), toml(HERE / "common_rules.toml")
        both = [mine, common]
        self.exclude = compile_table([t.get("exclude", {}) for t in both])
        self.categories = compile_table([t.get("categories", {}) for t in both])
        # Zelle 的对方可能和商家重名，所以只看专为 Zelle 写的规则
        self.zelle = compile_table([{n: z for n, ps in t.get("categories", {}).items() if (z := [p for p in ps if p.startswith("zelle")])} for t in both])
        self.merchants = compile_table([t.get("merchants", {}) for t in both])
        self.no_place = re.compile("|".join(mine.get("no_place", []) + common["no_place"]))
        self.owner = [n.lower() for n in owner]
        self.ignored = [n.lower() for n in mine.get("ignore_payees", [])]
        self.returned = mine.get("returned", [])
        # 子类：次序以通用规则为准，页面按它分配颜色；每类最后一项没有条件，接住其余的
        self.subs = {}
        for cat, names in common.get("subcategories", {}).items():
            extra = mine.get("subcategories", {}).get(cat, {})
            unknown = set(extra) - set(names)
            if unknown:
                raise ValueError(f"rules.toml 的子类 {'、'.join(sorted(unknown))} 不在「{cat}」里，可用的有 {'、'.join(names)}")
            self.subs[cat] = [(n, re.compile("|".join(extra.get(n, []) + p)) if extra.get(n, []) + p else None) for n, p in names.items()]
        for cat, names in mine.get("subcategories", {}).items():
            if cat not in self.subs:
                self.subs[cat] = [(n, re.compile("|".join(p)) if p else None) for n, p in names.items()]

    @staticmethod
    def category(t, table):
        return next((name for name, p in table if p.search(t)), None)

    def classify(self, desc, amount, section):
        """返回（归属，说明）。归属是支出、排除、待确认三种之一。"""
        t = desc.lower()
        if section in ("service fees", "fees"):
            return "支出", "银行手续费与利息"
        if section.endswith("transfer"):
            return "排除", OWN
        if section == "pending":
            return "待确认", "尚未过账"
        if PEER.match(t):
            who = peer(desc)
            if PEER.match(t)[1] == "from":
                return "排除", ZELLE_IN
            if any(n in who for n in self.owner):
                return "排除", OWN
            if any(n in who for n in self.ignored):
                return "排除", "指定不计入"
            return "支出", self.category(t, self.zelle) or ZELLE
        for why, p in self.exclude:
            if p.search(t):
                return "排除", why
        deposit = section.startswith("deposits")
        if deposit and INCOME.search(t):
            return "排除", "收入与存款"
        cat = self.category(t, self.categories)
        if cat:
            return "支出", cat
        if deposit:
            return "排除", "收入与存款"
        return ("支出", UNKNOWN) if amount < 0 else ("待确认", UNKNOWN)

    def sub(self, cat, desc):
        t = desc.lower()
        return next((n for n, p in self.subs.get(cat, []) if p is None or p.search(t)), cat)

    def merchant(self, desc):
        t = desc.lower()
        return next((n for n, p in self.merchants if p.search(t)), None)
