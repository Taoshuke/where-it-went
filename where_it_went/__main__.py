"""命令入口：where-it-went demo / mcp / init / build，在仓库里也可以用 python -m where_it_went"""
import argparse
import shutil
import sys
import webbrowser
from pathlib import Path

from . import lang, page, privacy
from .lang import L
from .ledger import BookError, create

HERE = Path(__file__).resolve().parent
ROOT = HERE.parent
# 在仓库里运行时账本放在仓库的 data，装成命令后没有仓库，放在用户主目录
IN_REPO = (ROOT / "pyproject.toml").exists()
BOOK = ROOT / "data" if IN_REPO else Path.home() / "where-it-went"
COMMAND = "python -m where_it_went" if IN_REPO else "where-it-went"


def cmd_demo(chosen):
    if IN_REPO:
        book = ROOT / "example"
    else:
        book = Path.home() / "where-it-went-example"
        shutil.copytree(HERE / "example", book, dirs_exist_ok=True)
    cmd_build(book, chosen)
    webbrowser.open((book / "output" / "bills.html").as_uri())


def cmd_init(book):
    create(book)
    if lang.now() == "en":
        print(f"Your book is ready: {book}\nNext: fill in accounts.toml, put your files in statements, then run {COMMAND} build")
        return
    print(f"账本建好了：{book}\n下一步：填写 accounts.toml，把流水放进 statements，然后运行 {COMMAND} build")


def cmd_build(book, chosen):
    if not (book / "accounts.toml").exists():
        raise BookError(L(f"{book} 里没有账本，先运行 {COMMAND} init", f"No book in {book}. Run {COMMAND} init first"))
    made = page.make(book, chosen)
    out, data, todo, checked = made["page"], made["data"], made["todo"], made["checked"]
    if data["lang"] == "en":
        for one in page.totals(data).values():
            print(f"{one['count']:,} transactions, {one['sign']}{one['total'] / 100:,.2f} in total")
        if checked:
            print(f"{checked} statements reconciled")
        if todo:
            print(f"{len(todo)} could not be categorized. See {out.parent / 'unclassified.csv'}, add rules to rules.toml and run this again")
        for n in made["notices"]:
            print(f"Note: {n}")
        print(f"Page: {out}")
        return
    for one in page.totals(data).values():
        for y, v in sorted(one["by_year"].items()):
            print(f"{y} 年 {one['sign']}{v / 100:,.2f}")
        print(f"共 {one['count']} 笔支出，合计 {one['sign']}{one['total'] / 100:,.2f}")
    if checked:
        print(f"{checked} 份月结单余额对上")
    for n in made["notices"]:
        print(f"提示：{n}")
    if todo:
        print(f"有 {len(todo)} 笔认不出类别，列在 {out.parent / 'unclassified.csv'}，在 rules.toml 里补上规则后再运行一次")
    print(f"网页：{out}")


def main():
    for stream in (sys.stdout, sys.stderr):
        stream.reconfigure(encoding="utf-8")
    p = argparse.ArgumentParser(prog=COMMAND, description="把银行流水变成一页看得懂的支出账单")
    p.add_argument("command", choices=["demo", "mcp", "init", "build", "check-private"], help="demo 打开示例账单，mcp 启动给 Agent 用的服务，init 新建账本，build 生成网页，check-private 查公开文件里有没有个人信息")
    p.add_argument("book", nargs="?", default=BOOK, type=Path, help=f"账本文件夹，默认 {BOOK}")
    p.add_argument("--lang", choices=["zh", "en"], help="界面语言 / language: zh or en")
    a = p.parse_args()
    try:
        page.pick_language(a.book.resolve(), a.lang)
        if a.command == "demo":
            cmd_demo(a.lang)
        elif a.command == "mcp":
            from .server import create_server
            create_server(a.book.resolve(), a.lang).run()
        elif a.command == "init":
            cmd_init(a.book.resolve())
        elif a.command == "build":
            cmd_build(a.book.resolve(), a.lang)
        elif not IN_REPO:
            raise BookError("check-private 用来检查仓库，请在下载的仓库里运行")
        else:
            return privacy.check(ROOT, a.book.resolve())
    except BookError as e:
        print(e, file=sys.stderr)
        return 1


if __name__ == "__main__":
    sys.exit(main())
