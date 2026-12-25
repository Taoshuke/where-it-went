<div align="center">

<img src="docs/logo/icon.svg" alt="Where it went" height="96">

# where-it-went

**Hand your bank statements to an agent. Get back one page that shows where the money went.**

[See it](#see-it) · [How it works](#how-it-works) · [Quick start](#quick-start) · [Any statement](#any-statement) · [Changelog](CHANGELOG.en.md) · [中文](README.md)

</div>

![The spending page, by year, month, card and category](docs/en/screenshot.png)

Your spending is spread over several cards and wallets, mixed with card payments, transfers to yourself and refunds. No single statement tells you what you actually spent.

where-it-went merges them, reconciles the balances, removes what was not spending, and sorts the rest.

- **The numbers add up.** A one-cent difference or a missing statement stops the build and names the file
- **Nothing is counted twice.** A purchase counts once, the card payment does not, and refunds are subtracted
- **No manual entry.** Hand the files to an agent, or build the page yourself with one command
- **It stays on your computer.** The program never goes online, and the result is one HTML file you can double-click

## See it

**Open any number to see what is behind it.** This is supermarkets and dining in 2026; scroll down for every transaction.

![Supermarkets and dining in 2026, with monthly totals, subcategories and the largest purchases](docs/en/category.png)

**See which cities the money went to.** Zoom the map, or pick a city to list everything you bought there.

![Map of cities with spending](docs/en/map.png)

The first two pictures come from [`example`](example) in this repository. It is a real book: amounts and dates are unchanged, names and card numbers have been removed, and each city is replaced by a large city in the same state. The map comes from the author's own book, with only large cities listed on the right.

## How it works

On the left is what a bank statement says. On the right is what where-it-went makes of it:

| On the statement | Amount | Result |
|---|--:|---|
| `CHECKCARD 0105 WAL-MART #1234 HOUSTON TX` | -52.10 | **Walmart**, supermarket, Houston |
| `AMAZON MKTPLACE REFUND` | +23.99 | **Refund**, subtracted from online shopping |
| `Online payment to CRD 0002` | -800.00 | **Not counted.** A card payment; the purchases already were |
| `Zelle payment to ALEX SAMPLE` | -300.00 | **Not counted.** You paid yourself |
| `SQ *QWXYZ LLC` | -18.00 | **Unknown.** Counted for now, and listed for you to sort |

Every build takes four steps:

1. **Read.** Whatever the format, every statement becomes the same date, merchant and amount. Transactions that appear in two files count once
2. **Reconcile.** The opening balance plus every transaction must equal the closing balance, and each statement must continue from the last
3. **Sort.** Your own rules come first, then the built-in ones for common merchants. Sort an unknown merchant once and it stays sorted
4. **Build.** Everything is written into one self-contained HTML file

## Quick start

### Let an agent do it

Send this to your agent:

> Use https://github.com/Taoshuke/where-it-went to show me where my money went this year.

It sets itself up. If you have not downloaded any statements yet, it tells you where to get them.

The agent needs to run commands on your computer and support MCP. Claude Code does both.

When you have a new statement later, just hand it over:

> **You:** Add freedom-card-december.csv from my Downloads folder. It is my Freedom credit card.
>
> **Agent:** I added the December Freedom statement under a new "Freedom credit" account. The card's net spending this month is **$165.41**, after subtracting a $23.99 Amazon return. The $310.00 "Payment Thank You-Mobile" isn't counted, since it's a payment toward the card, not spending.
>
> I sorted one merchant myself: SQ *BLUE LANTERN (Chicago, $38.50) went under Dining / Restaurants and takeout, because your bank's file labels it "Food & Drink."
>
> **You:** How much did I spend on eating out this year?
>
> **Agent:** You spent **$444.76** eating out in 2026, across 30 transactions. Your biggest single meal out was $41.91 at a local restaurant on October 25.

These are an agent's actual answers, shortened. The book is the example above; the Freedom statement was made up for this demo.

A file that does not reconcile is rejected, and your book stays as it was.

### Run it yourself

Install [uv](https://docs.astral.sh/uv/getting-started/installation/) first. There is nothing to clone; it takes care of Python and the dependencies.

See the result. This opens the page above in your browser:

```sh
uvx --from https://github.com/Taoshuke/where-it-went/archive/refs/heads/main.zip where-it-went demo --lang en
```

Then use your own statements:

```sh
uv tool install https://github.com/Taoshuke/where-it-went/archive/refs/heads/main.zip
where-it-went init --lang en    # creates a where-it-went folder in your home directory
where-it-went build             # writes output/bills.html inside it
```

Before running `build`, put your statements in `where-it-went/statements` and list your accounts in `accounts.toml`, following the comments there.

Merchants it could not recognise are listed in `output/unclassified.csv`. Add them to `rules.toml` and run `build` again. Each month, drop in the new statements and run `build`.

## Any statement

Any bank, any format. CSV exports, PDF statements, phone screenshots: if your agent can read it, it can go in.

The agent reads and the program checks. When a statement shows its opening and closing balance, the program adds up what the agent read. One misread or missing row and the total is off, so the file is rejected. A statement without balances cannot be checked, and the agent will tell you so.

Categories are open too. When none fits, the agent adds one, such as Utilities.

WeChat Pay statements in Excel and Alipay statements in CSV can be read directly.

Without an agent, use CSV for everything else and say which columns hold the date, merchant and amount; [see how](where_it_went/importers/generic_csv.py).

Amounts can be in US dollars or Chinese yuan. Each is totalled on its own. If you have both, put daily exchange rates in `rates.csv` in the book folder, with the header `date,cny_per_usd`, and the page adds the combined total at the top, once in dollars and once in yuan. The map covers the whole world. The page comes in English and Chinese; switch at the top right.

## For agents

Follow this when a user asks you to use this project. They may not know the command line and may not have any statements yet. Do whatever you can yourself.

**Install**

1. If you already have the where-it-went tools, skip this part.
2. Run `uvx --version`. If uv is missing, tell the user it is needed and install it once they agree.
   - Windows: `powershell -ExecutionPolicy ByPass -c "irm https://astral.sh/uv/install.ps1 | iex"`
   - macOS and Linux: `curl -LsSf https://astral.sh/uv/install.sh | sh`
3. Add this server to your own MCP configuration, for all projects. If you have just installed uv, set `command` to the full path of uvx, which is in `.local/bin` in the user's home directory. Leave out `--lang en` if the user speaks Chinese.

   ```json
   {
     "mcpServers": {
       "where-it-went": {
         "command": "uvx",
         "args": ["--from", "https://github.com/Taoshuke/where-it-went/archive/refs/heads/main.zip", "where-it-went", "mcp", "--lang", "en"]
       }
     }
   }
   ```

   In Claude Code, run:

   ```sh
   claude mcp add --scope user where-it-went -- uvx --from https://github.com/Taoshuke/where-it-went/archive/refs/heads/main.zip where-it-went mcp --lang en
   ```

4. If the tools do not appear right away, ask the user to start a new session and send the same message again.

**Get the statements**

1. Ask which cards and wallets they pay with. Names are enough; do not ask for full card numbers. US dollars and Chinese yuan are supported.
2. Start with the one they use most. Move on to the next once they have seen a result.
3. Look in the Downloads folder first. If there is no statement for that card, look up how to download one from that bank today, and tell the user where to click and which dates to choose. Prefer a CSV export, then PDF statements, then screenshots.
4. The user signs in and downloads. Never ask for a password or a verification code.
5. When they say it is done, find the file in Downloads yourself. Do not make them give you its name.

**Add them**

Follow the instructions that come with the tools. Then tell the user how much they spent, where the page is and which cards are still missing. Say so if a statement had no balances to check.

## Your data

- Statements, card numbers and rules stay in the `where-it-went` folder on your computer. Delete it and they are gone
- Apart from the download at install time, the program never goes online. When an agent does the work, the statements it reads are sent to your model provider
- To change the code and publish your own version, keep your book in the repository's `data` folder, which git ignores. Before publishing, run `python -m where_it_went check-private` to look for your name, card numbers and payees in every other file

## License

[MIT](LICENSE)
