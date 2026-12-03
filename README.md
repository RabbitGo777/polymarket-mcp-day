# Polymarket up/down through MCP: one day, fourteen markets

What does a free MCP server let an AI, or you, find out about Polymarket's crypto markets without downloading
a file? Two notebooks show it on one full day, 2026-12-02. That is the first day with all seven coins: BTC, ETH,
SOL, XRP, DOGE, BNB and HYPE, each with a 5-minute and a 15-minute series, 2,688 markets in all. The
markets sit next to the books and trades of Binance, Bybit, OKX and Coinbase and the Chainlink oracle that
settles them.

Every number comes from the free [keydata MCP server](https://keydata.shop/ai) at `https://keydata.shop/mcp`. It
needs no key and has nothing to install. The SQL runs on the server, and only summaries come back.

## Findings

All numbers describe one day, 2026-12-02. That day every coin fell, HYPE the most at −5.2%.

**Polymarket's up/down markets are mostly BTC.** BTC's two series hold 81% of the day's 9.3 million USDC. HYPE,
listed that day, holds 0.4%, although on Binance it traded more than XRP, DOGE or BNB.

![Volume of each series](figures/04_volume.png)

**The spread follows the volume.** It is 1 cent on BTC with 350-380 USDC at the best bid and ask, and 4.7 cents
on HYPE's 5-minute markets with 8 USDC. Half of HYPE's spread, the cost of buying at the ask, is more than the
venue's largest taker fee.

![Spread and size against volume](figures/05_liquidity.png)

**A market leans from its first bar.** Markets settle on Chainlink's 60-second average, so the minute before
the start already counts. In three markets out of four, the first bar leans the way the coin moved in that
minute. On 5-minute markets that alone picks the winner 59.7% of the time. Over 15 minutes it does not help.

![How sure the markets are as they run](figures/06_decision.png)

**A minute before the end, the price is a fair probability.** The Brier score is 0.057 on 5-minute markets and
0.040 on 15-minute ones, against 0.249 for always guessing the base rate. The favourite still loses 4-9% of the
time.

![Calibration](figures/07_calibration.png)

**The oracle is priced in dollars.** Chainlink matches Coinbase within a basis point for every coin and sits 11.7
bps below Binance, Bybit and OKX. That gap is the price of USDT, about 0.9988 dollars that day. Chainlink's TWAP
reproduces 99.3% of the 5-minute outcomes and 98.8% of the 15-minute ones, even from 10-second bars.

![Chainlink against each venue](figures/11_oracle_gap.png)

**On the exchanges the perpetuals dominate.** They carry 77-93% of each coin's volume. The spread is one price
step almost everywhere, so depth is what tells the venues apart.

![Depth within 5 bps](figures/10_venue_depth.png)

## The fourteen markets

| Series | Markets | Up won | Volume, USDC | Per market | Spread, ¢ | Best bid + ask, USDC | Brier, 60 s before end | Favourite lost |
|---|---|---|---|---|---|---|---|---|
| BTC 5m | 288 | 49.7% | 6,218,942 | 21,594 | 1.1 | 380 | 0.064 | 8.7% |
| BTC 15m | 96 | 46.9% | 1,350,856 | 14,071 | 1.0 | 348 | 0.045 | 6.2% |
| ETH 5m | 288 | 47.6% | 636,681 | 2,211 | 1.1 | 48 | 0.055 | 9.0% |
| ETH 15m | 96 | 46.9% | 243,387 | 2,535 | 1.2 | 64 | 0.031 | 5.2% |
| SOL 5m | 288 | 45.5% | 244,233 | 848 | 1.7 | 21 | 0.061 | 9.4% |
| SOL 15m | 96 | 45.8% | 95,275 | 992 | 1.8 | 25 | 0.031 | 4.2% |
| XRP 5m | 288 | 44.4% | 125,048 | 434 | 2.1 | 17 | 0.054 | 7.6% |
| XRP 15m | 96 | 47.9% | 85,800 | 894 | 1.8 | 25 | 0.038 | 6.2% |
| DOGE 5m | 288 | 47.9% | 73,650 | 256 | 2.9 | 14 | 0.049 | 5.9% |
| DOGE 15m | 96 | 45.8% | 43,692 | 455 | 2.6 | 21 | 0.043 | 6.2% |
| BNB 5m | 288 | 45.1% | 97,111 | 337 | 3.0 | 11 | 0.055 | 8.0% |
| BNB 15m | 96 | 50.0% | 42,330 | 441 | 2.6 | 15 | 0.033 | 5.2% |
| HYPE 5m | 288 | 44.8% | 20,661 | 72 | 4.7 | 8 | 0.062 | 9.4% |
| HYPE 15m | 96 | 42.7% | 20,264 | 211 | 3.6 | 12 | 0.062 | 7.3% |

Volume counts both tokens, within each market's own window. Spread and size are medians over the Up token's
10-second bars. The full table, with book depth and quote updates, is [results/markets.csv](results/markets.csv).

## Notebooks

| Notebook | Contents |
|---|---|
| [01_mcp_tour](notebooks/01_mcp_tour.ipynb) | The handshake and the server's instructions, then each of the eight tools once, on HYPE: what to ask your AI, the call it makes and what comes back |
| [02_one_day_all_markets](notebooks/02_one_day_all_markets.ipynb) | The day for every coin and market: volume, liquidity, how markets make up their mind, calibration, upsets, hours, exchanges, the oracle and settlement |

Both are committed with their outputs, so they can be read on GitHub without running anything.

## Ask it yourself

Connect your AI to the server and ask the same questions in plain words. In Claude: Settings → Connectors →
Add custom connector, URL `https://keydata.shop/mcp`. In Claude Code:

```bash
claude mcp add --transport http keydata https://keydata.shop/mcp
```

Cursor, VS Code and the rest are on [keydata.shop/ai](https://keydata.shop/ai). Try:

- *Which exchange has the deepest HYPE book, spot and perp?*
- *How well does the Polymarket price 60 seconds before the end predict the outcome, 5-minute against 15-minute?*
- *In which hour does each coin's Polymarket volume peak?*
- *How far is Chainlink from Coinbase and from Binance, and why?*

## Run it

Python 3.12. Nothing is downloaded: the notebooks call the server.

```bash
python -m venv .venv
source .venv/bin/activate
pip install -r requirements.txt
make notebooks   # runs from cache/ in seconds
make refresh     # asks the server again
make test
```

The server keeps the newest 30 days, so 2026-12-02 leaves it at the start of January 2027. Every answer the
notebooks used is saved in `cache/`, so they still run after that. To study a newer day, change `DAY`,
`START` and `END` in `mcplab/client.py` and run `make refresh`.

The client is about a hundred lines of the standard library, in `mcplab/client.py`. MCP over HTTP is JSON-RPC
in a POST: an `initialize` handshake, then `tools/list` and `tools/call`. Any language can do the same.

## How the results stay honest

- **Each market's own window.** A market is quoted before it opens and after it ends. Every query keeps only
  the bars with `market_start_ts <= ts < market_end_ts`.
- **No look past the forecast.** The price "60 seconds before the end" is the last bar that closed by then. The
  outcome is only ever the label.
- **Intervals with the rates.** One day gives 96 or 288 markets per series. Rates come with 95% Wilson
  intervals, and differences inside them are not reported as findings.
- **Aggregated on the server.** No answer was cut at the server's 1,000-row cap. The client refuses a cut
  answer instead of computing on part of the data.

## Layout

```
notebooks/   the two notebooks, with outputs
mcplab/      the MCP client with its cache, chart style, statistics
cache/       every server answer the notebooks used
results/     tables written by the notebooks
figures/     charts written by the notebooks
tests/       checks for the client and the statistics
```

## Limits

This is one day, and a falling one, so regimes, outages and quiet days are not represented. The bars are 10
seconds long, while Polymarket follows Binance within 50 to 400 milliseconds
([the measurement](https://keydata.shop/research/polymarket-binance-lag)). Lead-lag, queue position, fills and
an exact settlement replay need finer data. [keydata.shop](https://keydata.shop) sells the same days as 1-second
aggregates ($1 a day) and raw ticks ($2 a day). For a full day of those, free, see
[polymarket-updown-research](https://github.com/RabbitGo777/polymarket-updown-research). This is research and
not financial advice.

## License

Code: [MIT](LICENSE). Data: from [keydata.shop](https://keydata.shop) under its [terms](https://keydata.shop/terms).
Polymarket, Binance, Bybit, OKX, Coinbase, Chainlink and Hyperliquid are their owners' marks, and this project
is not affiliated with them.
