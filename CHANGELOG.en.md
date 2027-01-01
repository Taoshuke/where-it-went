# Changelog

[中文](CHANGELOG.md)

The format is based on [Keep a Changelog](https://keepachangelog.com/en/1.1.0/), and versions follow [Semantic Versioning](https://semver.org/).

## [0.3.0] - 2027-01-01

### Added

- The software card on the home page is now Subscriptions. It lists only the ones still active, with separate totals for monthly and yearly plans, the price of each and the next payment date. Stopped ones are greyed out in the details, where you can open every payment
- Subscriptions that are not recognized can be listed under `[[subscriptions]]` in `rules.toml`; add `ended = true` to those you no longer renew

### Changed

- Subscriptions now sit right below the cards. Largest transactions moved to the bottom and shows as many rows as fit, so both columns always end level

## [0.2.0] - 2026-12-25

### Added

- WeChat Pay statements (Excel) and Alipay statements (CSV) can be read directly
- Accounts in Chinese yuan. Dollars and yuan are totalled separately; with a `rates.csv` in the book, the page also shows the combined total in each currency, converted at the rate on the day of each payment
- The map now covers the whole world instead of the contiguous United States. Pick a dot or a city name to list every transaction there
- Switch between English and Chinese at the top right of the page
- A layout made for phones, with tabs for overview, categories, map and transactions
- Currency exchanges, money passed on for someone else, and loans made over WeChat or Alipay can be listed one by one under `exchanged` in `rules.toml`; they do not count as spending
- When a statement does not name the city, you can give it under `visited` in `rules.toml`

### Changed

- Spending is always sorted into the same eight groups, in a fixed order
- Bars no longer carry numbers; hover over one to see the amount
- A transfer listed under `returned` is left out in full. Its amount is no longer reduced by the part that came back, and `back` has no effect, so do not list transfers that were only partly returned
- The MCP tools `add_account` and `spending` take a `currency`; each query returns one currency

### Fixed

- Months on the right of the yearly bar chart were cut off in narrower windows

## [0.1.0] - 2026-12-23

First release.

### Added

- Reads bank statements and CSV exports, checks them against opening and closing balances, and stops when they do not match
- Leaves out card payments, transfers between your own accounts and other money that was not spent, and subtracts refunds
- Sorts merchants with built-in rules and your own, and lists the ones it does not recognize
- Builds a single HTML page to browse by year, month, card and category, with a map of US cities
- An MCP server, so any agent that supports MCP can add statements, categorize and answer questions
- One-line install with `uvx`; `demo` opens the example book
- Page, settings files and messages in English and Chinese

[0.3.0]: https://github.com/Taoshuke/where-it-went/compare/v0.2.0...v0.3.0
[0.2.0]: https://github.com/Taoshuke/where-it-went/compare/v0.1.0...v0.2.0
[0.1.0]: https://github.com/Taoshuke/where-it-went/releases/tag/v0.1.0
