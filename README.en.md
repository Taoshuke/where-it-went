<div align="center">

<img src="docs/logo/icon.svg" alt="Where it went" height="96">

# where-it-went

**Hand your bank statements to an agent. Get back one page that shows where the money went.**

[Get started](#get-started) · [See it](#see-it) · [Why the numbers add up](#why-the-numbers-add-up) · [Supported statements](#supported-statements) · [Your data](#your-data) · [Changelog](CHANGELOG.en.md) · [中文](README.md)

</div>

![The spending page, by year, month, card and category, with subscriptions at the lower right](docs/en/screenshot.png)

You cannot find out what you spent in a year by adding up your statements. A purchase shows up once on the card and again when you pay the card off. Money you move to yourself looks spent, and refunds are mixed in.

where-it-went merges every statement, counts each purchase once, reconciles the balances to the cent, sorts it all into categories, and writes one web page.

## Get started

Send this to your agent:

```text
Use https://github.com/Taoshuke/where-it-went to show me where my money went this year.
```

It sets itself up, asks which cards you use, and tells you where to download the statements. You sign in to your bank and save the files.

The agent needs to run commands on your computer and support MCP. Claude Code does both. You can also [run it yourself](#run-it-yourself).

## See it

**Open any number to see what is behind it.** This is groceries and dining in 2026. Scroll down for every transaction.

![Groceries and dining in 2026, with monthly totals, subcategories and the largest transactions](docs/en/category.png)

**Know what you are signed up for.** The home page lists monthly and yearly subscriptions separately, each with its price and next payment date. Stopped ones are kept in the details.

**See which cities the money went to.** Pick a city to list everything you paid for there.

![World map of cities with spending](docs/en/map.png)

**When a new statement arrives, or you have a question, just tell the agent.**

> **You:** Add freedom-card-december.csv from my Downloads folder. It is my Freedom credit card.
>
> **Agent:** I added the December Freedom statement under a new "Freedom credit" account. The card's net spending this month is **$165.41**, after subtracting a $23.99 Amazon return. The $310.00 "Payment Thank You-Mobile" isn't counted, since it's a payment toward the card, not spending.
>
> I sorted one merchant myself: SQ *BLUE LANTERN (Chicago, $38.50) went under Dining / Restaurants and takeout, because your bank's file labels it "Food & Drink."
>
> **You:** How much did I spend on eating out this year?
>
> **Agent:** You spent **$444.76** eating out in 2026, across 30 transactions. Your biggest single meal out was $41.91 at a local restaurant on October 25.

## Why the numbers add up

An agent may read a statement, but the program does the arithmetic and the checking. On the left is what the bank wrote. On the right is what the program does with it.

| On the statement | Amount | Result |
|---|--:|---|
| `CHECKCARD 0105 WAL-MART HOUSTON TX` | -52.10 | **Counted.** Walmart, supermarket, Houston |
| `AMAZON MKTPLACE REFUND` | +23.99 | **Subtracted** from online shopping |
| `Online payment to CRD 0002` | -800.00 | **Not counted.** You are paying off the card |
| `Zelle payment to ALEX SAMPLE` | -300.00 | **Not counted.** You paid yourself |
| `SQ *QWXYZ LLC` | -18.00 | **Unknown.** Counted for now, and listed for you to sort |

- **One cent off and it stops.** When a statement shows balances, the opening one plus every transaction must equal the closing one
- **A missing statement is noticed.** PDF statements the program reads itself must continue from one to the next, in date and in balance, or you are told where the gap is
- **A misread statement is not saved.** If the agent misses or misreads a row, the balance is off, the statement is rejected, and your existing data stays as it was
- **You decide the categories.** Your rules come before the built-in ones. Sort a merchant once and it stays sorted

## Supported statements

| Statement | Read by | Checked against |
|---|---|---|
| Bank of America PDF | The program | Opening and closing balance, and the statement before it |
| Robinhood credit card CSV | The program | The balance after every row |
| WeChat Pay Excel | The program | The counts and amounts stated in the file |
| Alipay CSV | The program | The counts stated in the file, plus the amount for income |
| CSV from any other bank | The program, once you [say what each column is](where_it_went/importers/generic_csv.py) | The balance after every row, if there is such a column |
| Other PDFs, screenshots, photos | The agent | The opening and closing balance on the statement |

A statement that shows no balance cannot be checked, and the agent will tell you so.

- **Currencies.** US dollars and Chinese yuan, each totalled on its own. If you have both, put daily exchange rates in `rates.csv` in the book folder, with the header `date,cny_per_usd`, and the page adds a combined total at the rate on the day of each payment
- **Categories.** When none of the built-in ones fits, the agent adds one, such as Utilities
- **Languages.** English and Chinese; switch at the top right of the page

## Run it yourself

Install [uv](https://docs.astral.sh/uv/getting-started/installation/) first. It takes care of Python and the dependencies, and there is nothing to clone.

Take a look at the example. This opens it in your browser:

```sh
uvx --from https://github.com/Taoshuke/where-it-went/archive/refs/heads/main.zip where-it-went demo --lang en
```

For your own statements, install the program and create a folder for them:

```sh
uv tool install https://github.com/Taoshuke/where-it-went/archive/refs/heads/main.zip
where-it-went init --lang en
```

1. Put your statements in `where-it-went/statements` in your home directory
2. Open `where-it-went/accounts.toml` and list your accounts, following the comments there
3. Run `where-it-went build`. The page is `where-it-went/output/bills.html`
4. Merchants it does not recognize are listed in `output/unclassified.csv`. Give them a category in `rules.toml` and run `build` again

Each month, drop in the new statements and run `build`. To upgrade, run the install command again with `--reinstall`.

## Your data

- **The program never goes online.** Apart from the download at install time, your statements, rules and page stay in the `where-it-went` folder on your computer. Delete it and they are gone
- **An agent sees your statements.** Whatever it reads is sent to your model provider. If you do not want that, [run it yourself](#run-it-yourself)
- **To publish your own version**, keep your book in the repository's `data` folder, which git ignores. Before publishing, run `python -m where_it_went check-private` to look for your name, card numbers and payees in every other file

## For agents

<details>
<summary>Follow this when a user asks you to use this project</summary>

<br>

They may not know the command line and may not have any statements yet. Do whatever you can yourself.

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

</details>

## License

[MIT](LICENSE)
