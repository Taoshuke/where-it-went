"""中文和英文。程序内部的类别和名称一律用中文，给人看的时候才换。"""
import tomllib
from pathlib import Path

with open(Path(__file__).parent / "english.toml", "rb") as f:
    NAMES = tomllib.load(f)["names"]
CHINESE = {en: zh for zh, en in NAMES.items()}
_lang = "zh"


def use(lang):
    global _lang
    _lang = lang


def now():
    return _lang


def L(zh, en):
    return en if _lang == "en" else zh


def nm(name):
    """内部名称换成要显示的。"""
    return L(name, NAMES.get(name, name))


def items(names):
    return L("、", ", ").join(names)
