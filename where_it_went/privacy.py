"""公开前的检查：账本里的个人信息有没有出现在账本以外的文件里。"""
import csv
import re
from pathlib import Path

from .ledger import BookError
from .rules import peer, toml

SKIP = {".git", "output", "__pycache__", ".venv", "node_modules"}


def secrets(book):
    """从账本自身收集要找的词，这样检查程序里不必写任何个人信息。"""
    conf, mine = toml(book / "accounts.toml"), toml(book / "rules.toml")
    if not conf:
        raise BookError(f"{book} 里没有账本，没有可对照的个人信息")
    words = {"姓名": set(conf.get("owner", [])), "卡号": {a["last4"] for a in conf["accounts"] if a.get("last4")}}
    words["收款人"] = set(mine.get("ignore_payees", [])) | {r["payee"] for r in mine.get("returned", [])}
    tx = book / "output" / "transactions.csv"
    if tx.exists():
        with open(tx, encoding="utf-8-sig", newline="") as f:
            words["收款人"] |= {peer(r["desc"]) for r in csv.DictReader(f)}
    common = toml(Path(__file__).parent / "common_rules.toml")
    words["商家"] = set(mine.get("merchants", {})) - set(common["merchants"])
    cities = book / "cities.csv"
    if cities.exists():
        with open(cities, encoding="utf-8-sig", newline="") as f:
            mine_cities = {r["name"] for r in csv.DictReader(f)}
        # 通用城市表里本来就有的大城市不算泄露
        with open(Path(__file__).parent / "us_cities.csv", encoding="utf-8", newline="") as f:
            words["城市"] = mine_cities - {r["name"] for r in csv.DictReader(f)}
    words["本机路径"] = {str(Path.home()), str(Path.home()).replace("\\", "/")}
    return {k: {w for w in v if len(w) > 3} for k, v in words.items()}


def check(root, book):
    found, files = [], 0
    patterns = [(kind, w, re.compile(rf"(?<![\w.]){re.escape(w)}(?!\w|\.\d)", re.I)) for kind, ws in secrets(book).items() for w in ws]
    for path in sorted(root.rglob("*")):
        if not path.is_file() or book in path.parents or SKIP & set(path.relative_to(root).parts):
            continue
        files += 1
        try:
            text = path.read_text(encoding="utf-8")
        except UnicodeDecodeError:
            print(f"不是文本文件，请自己看一下：{path.relative_to(root)}")
            continue
        for kind, w, p in patterns:
            for m in p.finditer(text):
                found.append(f"{path.relative_to(root)}:{text.count(chr(10), 0, m.start()) + 1} {kind} {w}")
    print("\n".join(found) if found else f"查了 {files} 个文件、{len(patterns)} 个词，没有发现个人信息")
    return 1 if found else 0
