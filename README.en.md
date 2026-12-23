# where-it-went

[中文](README.md)

Turns bank statements and transaction exports into a single, readable spending page. It runs on your own computer, never goes online, and produces one self-contained HTML file. The page itself is in Chinese.

![Spending page](docs/screenshot.png)

- Browse by year, month, account and category, down to every transaction
- Every statement is reconciled against its opening and closing balance; a missing statement or a one-cent difference stops the build
- Card payments, transfers to yourself, brokerage transfers and mistaken transfers that came back are not counted; refunds reduce spending
- Merchants it cannot recognise are listed for you, never silently dropped

## See a real book first

Requires Python 3.11 or later.

```
git clone https://github.com/Taoshuke/where-it-went.git
cd where-it-went
pip install -r requirements.txt
python -m where_it_went build example
```

Open `example/output/bills.html`. This is a real book with real amounts, dates, banks and categories. Payees are shown as Anonymous, card numbers are fake, cities are reduced to states, local shops are unnamed, and a few sensitive expenses show only their amounts.

## Set up your own book

```
python -m where_it_went init
```

This creates a `data` folder. **All of your personal data lives there and nowhere else**, and git ignores it.

1. Put statements or exports in `data/statements`
2. Fill in `data/accounts.toml`, following the comments in the file
3. Run `python -m where_it_went build`
4. Add the merchants listed in `data/output/unclassified.csv` to `data/rules.toml`, then build again

## What it can read

**Anything that exports CSV.** Banks, credit cards and e-wallets all name their columns differently. Say which column is which in `accounts.toml`; no code needed.

```toml
[[sources]]
format = "csv"
account = "wallet"
files = "statements/wallet_*.csv"

[sources.options]
columns = { date = "Posted", desc = ["Merchant", "Memo"], amount = "Amount" }
out = { "Direction" = ["Debit"] }
in = { "Direction" = ["Credit"] }
skip = { "Status" = ["Declined"] }
```

Text above the header row is skipped, and both UTF-8 and GBK files work. Separate paid and received columns, positive spending and other date orders are covered too; see the notes at the top of [`generic_csv.py`](where_it_went/importers/generic_csv.py). A row whose direction is unclear stops the build instead of being guessed.

**Statement PDFs and files that need special handling have their own importers.** These exist today, with more to come.

- Bank of America checking statements, `boa-debit-pdf`
- Bank of America credit card statements, `boa-credit-pdf`
- Robinhood credit card exports, `robinhood-csv`

**To add a new source**, write a module in `where_it_went/importers` that turns the file into the common transaction format, and register it in `FORMATS`. Reconciliation, categories and the page stay as they are.

## Before you publish changes

`python -m where_it_went check-private` takes names, card numbers, payees, and the merchants and cities only you use from your book, and looks for them in every file outside `data`.

## Limits

Chinese interface, US dollars, and a map of the contiguous United States only.

## License

MIT
