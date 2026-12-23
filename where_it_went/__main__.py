"""命令入口：python -m where_it_went init / build / check-private"""
import argparse
import csv
import shutil
import sys
from pathlib import Path

from . import page, privacy
from .ledger import BookError, build
from .rules import UNKNOWN

ROOT = Path(__file__).resolve().parent.parent
FIELDS = ["date", "account", "desc", "amount", "kind", "why"]


def save(path, rows):
    with open(path, "w", encoding="utf-8-sig", newline="") as f:
        w = csv.DictWriter(f, FIELDS, extrasaction="ignore")
        w.writeheader()
        w.writerows(rows)


def cmd_init(book):
    if (book / "accounts.toml").exists():
        raise BookError(f"{book} 已经是一个账本，没有改动")
    (book / "statements").mkdir(parents=True, exist_ok=True)
    for name in ("accounts.toml", "rules.toml"):
        shutil.copy(Path(__file__).parent / "starter" / name, book / name)
    print(f"账本建好了：{book}\n下一步：填写 accounts.toml，把流水放进 statements，然后运行 python -m where_it_went build")


def cmd_build(book):
    if not (book / "accounts.toml").exists():
        raise BookError(f"{book} 里没有账本，先运行 python -m where_it_went init")
    conf, rules, rows, checked, notices, asof = build(book)
    out, data = page.write(book, conf, rules, rows, asof)
    save(out.parent / "transactions.csv", rows)
    todo = [r for r in rows if r["why"] == UNKNOWN]
    save(out.parent / "unclassified.csv", todo)
    for y in data["years"]:
        print(f"{y} 年 ${sum(t[5] for t in data['tx'] if t[0].startswith(y)) / 100:,.2f}")
    print(f"共 {len(data['tx'])} 笔支出，合计 ${sum(t[5] for t in data['tx']) / 100:,.2f}" + (f"，{checked} 份月结单余额对上" if checked else ""))
    for n in notices:
        print(f"提示：{n}")
    if todo:
        print(f"有 {len(todo)} 笔认不出类别，列在 {out.parent / 'unclassified.csv'}，在 rules.toml 里补上规则后再运行一次")
    print(f"网页：{out}")


def main():
    for stream in (sys.stdout, sys.stderr):
        stream.reconfigure(encoding="utf-8")
    p = argparse.ArgumentParser(prog="where_it_went", description="把银行流水变成一页看得懂的支出账单")
    p.add_argument("command", choices=["init", "build", "check-private"], help="init 新建账本，build 生成网页，check-private 查公开文件里有没有个人信息")
    p.add_argument("book", nargs="?", default=ROOT / "data", type=Path, help="账本文件夹，默认 data")
    a = p.parse_args()
    try:
        if a.command == "init":
            cmd_init(a.book.resolve())
        elif a.command == "build":
            cmd_build(a.book.resolve())
        else:
            return privacy.check(ROOT, a.book.resolve())
    except BookError as e:
        print(e, file=sys.stderr)
        return 1


if __name__ == "__main__":
    sys.exit(main())
