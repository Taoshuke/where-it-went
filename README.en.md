# spending-report

[中文](README.md)

Turns bank statements and transaction exports into a single, readable spending page. It runs on your own computer, never goes online, and produces one self-contained HTML file. The page itself is in Chinese.

![Example spending page with fictional data](docs/screenshot.png)

- Browse by year, month, account and category, down to every transaction
- Every statement is reconciled against its opening and closing balance; a missing statement or a one-cent difference stops the build
- Card payments, transfers to yourself, brokerage transfers and mistaken transfers that came back are not counted; refunds reduce spending
- Merchants it cannot recognise are listed for you, never silently dropped

## Try the example

Requires Python 3.11 or later.

```
git clone https://github.com/Taoshuke/spending-report.git
cd spending-report
pip install -r requirements.txt
python -m spending_report build example
```

Open `example/output/bills.html`. Everyone and everything in the example is fictional.

## Set up your own book

```
python -m spending_report init
```

This creates a `data` folder. **All of your personal data lives there and nowhere else**, and git ignores it.

1. Put statements or exports in `data/statements`
2. Fill in `data/accounts.toml`, following the comments in the file
3. Run `python -m spending_report build`
4. Add the merchants listed in `data/output/unclassified.csv` to `data/rules.toml`, then build again

## Supported files

| format | File |
|---|---|
| `boa-debit-pdf` | Bank of America checking statement PDF |
| `boa-credit-pdf` | Bank of America credit card statement PDF |
| `robinhood-csv` | Robinhood credit card CSV exported from the mobile app |
| `csv` | Any other bank: columns `date,desc,amount`, spending negative, optional `balance` |

To support another bank, add a module to `spending_report/importers` and register it in `FORMATS`.

## Before you publish changes

`python -m spending_report check-private` takes names, card numbers, payees, and the merchants and cities only you use from your book, and looks for them in every file outside `data`.

## Limits

Chinese interface, US dollars, and a map of the contiguous United States only.

## License

MIT
