"""导入程序：每种来源一个模块，都把原始文件转成同一种格式。

每个 read(path, account, owner) 可以再收 accounts.toml 里这个来源的 options，返回一个字典：
  rows   交易列表，每笔含 account、date（YYYY-MM-DD）、desc、amount（支出为负）、section
  start、end、open、close   可选，月结单的起止日期与期初、期末余额，有就会参与核对

section 用来说明这笔的性质，通用的取值有 purchases、deposits、fees、transfer、pending，其余原样保留。
微信、支付宝这类钱包另有 person（付给个人）、code（扫对方的收钱码，可能是店也可能是人）、refund（商家退款）、returned（退回的转账）、received（收到的钱）、remittance（跨境汇款到账）。
能导出 CSV 的来源先试通用的 csv，在 options 里写明列名即可。
PDF 或需要特别处理的来源，在这里加一个模块，再登记到 FORMATS。
"""
from . import alipay_csv, boa_pdf, generic_csv, robinhood_csv, wechat_xlsx

FORMATS = {
    "boa-debit-pdf": boa_pdf.read_debit,
    "boa-credit-pdf": boa_pdf.read_credit,
    "robinhood-csv": robinhood_csv.read,
    "wechat-xlsx": wechat_xlsx.read,
    "alipay-csv": alipay_csv.read,
    "csv": generic_csv.read,
}
