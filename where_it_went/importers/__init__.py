"""导入程序：每种来源一个模块，都把原始文件转成同一种格式。

每个 read(path, account, owner) 可以再收 accounts.toml 里这个来源的 options，返回一个字典：
  rows   交易列表，每笔含 account、date（YYYY-MM-DD）、desc、amount（支出为负）、section
  start、end、open、close   可选，月结单的起止日期与期初、期末余额，有就会参与核对

section 用来说明这笔的性质，通用的取值有 purchases、deposits、fees、transfer、pending，其余原样保留。
能导出 CSV 的来源先试通用的 csv，在 options 里写明列名即可。
PDF 或需要特别处理的来源，在这里加一个模块，再登记到 FORMATS。
"""
from . import boa_pdf, generic_csv, robinhood_csv

FORMATS = {
    "boa-debit-pdf": boa_pdf.read_debit,
    "boa-credit-pdf": boa_pdf.read_credit,
    "robinhood-csv": robinhood_csv.read,
    "csv": generic_csv.read,
}
