# fUSD Watch

Live monitor for Freedom Dollar (fUSD) collateral coverage on the Zano blockchain.

fUSD is a private stablecoin on Zano, backed by ZANO held in a public reserve.
The official dashboard at freedomdollar.com shows the current coverage ratio,
but only as a snapshot: no history, no alerts, no way to see how the backing
moves over time. fUSD Watch fills that gap. It fetches the live dashboard,
recomputes the ratio from the raw fields, stores every check as a snapshot,
warns when coverage falls under a threshold or drops fast, and renders a
static HTML report.

This tool is NOT affiliated with Freedom Dollar or Zano. It only reads public
data. Nothing here is financial advice.

## Live status (verified)

Last verified check by this tool, 4 Dec 2026 10:04 UTC (dashboard stamp
"Last updated: 12/04/2026, 9:59:42 AM"):

- Coverage ratio: **0.74x** (dashboard) / **0.7424x** (recomputed by this tool)
- Circulating fUSD: 5,592,014 (minted 12,000,000 minus 6,407,986 held;
  per the dashboard tooltip, held splits into $6,300,004 in the reserve
  plus $107,982 in the Freedom Swap balance)
- Public reserves: $4,151,730.55 (1,584,629.98 ZANO x about $2.62)
- Break-even ZANO price (coverage = 1.00x): $3.53
- Shortfall vs circulating: $1,440,283.45
- Cross-check at the same time: CoinGecko ZANO $2.59 (-1.15% vs dashboard,
  within the 2% tolerance); Freedom Swap rates API was unreachable at that
  moment (HTTP 522) and the tool reported the failure instead of guessing
- Status: CRITICAL, reserves below circulating fUSD

See [VERIFIKASI.md](VERIFIKASI.md) for the full verification record.

## Background: coverage over time (published observations)

These are observations from published sources, not data from this tool.
They show why a history matters: the ratio has fallen steadily.

| Date | Coverage | Source |
| --- | --- | --- |
| Early 2025 (launch) | ~10x | Coinranking: collateral "initially exceeded the value of issued tokens by roughly a factor of ten" |
| 27 Jul 2026 | 1.502072 | Pharos review of the issuer panel (minted 11.4M, circulating 7.4M, 1,254,693.99 ZANO at $8.859) |
| 31 Oct 2026 | 0.95x | freedomdollar.com dashboard (circulating 5.9M, reserves $5,601,070.82) |
| 4 Dec 2026 (~05:21 UTC) | 0.76x | Independent research from the live dashboard (circulating 5,592,101.82, reserves $4,232,501.27) |
| 4 Dec 2026 (09:58 UTC) | 0.75x | This tool, live check (see above) |
| 4 Dec 2026 (10:04 UTC) | 0.74x | This tool, live check (see above) |

The white paper says reserves "far exceed" circulation. The live dashboard
has shown otherwise at times. This tool records the live figure each time it
runs, so the trend is visible instead of argued from memory.

## How the ratio is computed

Coverage = (ZANO reserves x ZANO spot price) / circulating fUSD, where
circulating fUSD = minted fUSD - fUSD held in the reserve wallet.
Formula as published on the Zano forum.

The tool recomputes the ratio from the raw fields and prints both the
dashboard figure and its own recomputation. A mismatch of 0.01 or more is
flagged in the output.

## Install

Python 3.8 or newer. Standard library only, no dependencies.

```sh
git clone https://github.com/Pandaeus54/fusd-watch.git
cd fusd-watch
pip install -e . --no-deps
```

Or run without installing, from the repo root:

```sh
PYTHONPATH=src python3 -m fusd_watch check
```

## Usage

```sh
fusd-watch check        # fetch live data, print it, save a snapshot
fusd-watch history      # show stored snapshots and the coverage change
fusd-watch alert        # evaluate thresholds (exit 2 on CRITICAL)
fusd-watch report       # render data/report.html (static, no server)
fusd-watch cross-check  # compare dashboard ZANO price with CoinGecko and Freedom Swap
```

Options: `--data-dir DIR` (default: `data/` in the current directory),
`--source-url URL` (override the dashboard page, for testing),
`--debug-html FILE` (with `check`, saves the raw fetched page).

Suggested cron (one check per hour, report after):

```sh
0 * * * * cd /path/to/fusd-watch && fusd-watch check >/dev/null 2>&1
0 * * * * cd /path/to/fusd-watch && fusd-watch report >/dev/null 2>&1
```

## Data sources

- **Primary: freedomdollar.com dashboard.** The only public place that
  publishes circulating supply, minted supply, reserves, and the coverage
  ratio together. The page is server-rendered HTML, so the tool parses it
  directly. If the layout changes, the parser fails loudly with the missing
  field names instead of printing stale numbers.
- **Cross-check: CoinGecko public API** (ZANO/USD price, no key) and the
  **Freedom Swap public rates API** (`https://freedomswap.com/api/rates`,
  no auth: ZANO price, fUSD buy/sell vs USD, emergency stop flag). The
  Freedom Swap API was tested on 4 Dec 2026: it carries peg and price data
  but no supply, reserves, or coverage fields, so it cannot replace the
  dashboard. `cross-check` reports all three prices side by side.
- **Planned: on-chain verification.** The project publishes a
  [verify-reserves page](https://www.freedomdollar.com/en/verify-reserves)
  with a view-only Zano wallet tracking seed and a public transparency
  table, so anyone can query the chain directly and verify the reserve
  balance independent of the website. A future version will verify supply
  via the Zano daemon `get_asset_info` call and the reserve balance via
  that tracking seed, then show dashboard vs on-chain side by side.
  (Needs a synced Zano wallet; not implemented in v0.1.0.)

## Alerts

Thresholds are this tool operator's own watch levels. No protocol-published
minimum collateral ratio exists, so do not read these as protocol facts.

- WARNING below 1.10x coverage
- CRITICAL below 1.00x coverage (reserves below circulating fUSD)
- WARNING when coverage falls 0.05 points or more in 7 days

`alert` exits 2 on CRITICAL, 1 on WARNING or when no snapshot exists, 0 when
all clear. Useful for cron or monitoring wrappers.

## Related tools (not competitors)

- [Pharos fUSD page](https://pharos.watch/stablecoin/fusd-freedom-dollar/) -
  a stablecoin risk review with one reserves snapshot (last review 29 Oct 2026).
  Static, not live, no history, no alerts. It also notes the dashboard data is
  self-reported and the reserve balance was not independently verified by them.
- [freedomdollar/market-making-node](https://github.com/freedomdollar/market-making-node) -
  the official market-making bot (Java, updated 2 Dec 2026). It trades to defend
  the peg; it does not track coverage, history, or alerts.
- [Zano Pay Link](https://github.com/kmlgzl/zano-pay-link) (by @kml_gzl) -
  a community tool that generates payment links and QR codes for ZANO, fUSD,
  and Confidential Assets. Payment tooling, not a coverage tracker.
- [Zano Explorer](https://explorer.zano.org) and [ZanoStats](https://zanostats.com) -
  network statistics and asset metadata. Neither shows fUSD reserves or coverage.
- [Zano MCP](https://blog.zano.org/zano-mcp-give-your-ai-agent-eyes-on-a-privacy-blockchain/) -
  generic query tools for blocks, wallets, assets, and the DEX order book.
  No coverage-ratio tool.
- [beehive-nature fUSD Peg Health Monitor](https://github.com/beehive-nature/beehive-nature/blob/main/docs/fusd-peg-monitor.md) -
  a manual weekly runbook that tracks the same collateral ratio (plus DEX
  and CEX exit liquidity) to gate escrow risk. A procedure document, not a
  tool: no code, no automation, no alerts. It shows the community already
  watches this number by hand, which is what fUSD Watch automates.

As far as we could verify (web, GitHub, and X search, 4 Dec 2026), no other
tool archives the fUSD coverage ratio over time or alerts on it. If you know
one, please open an issue.

## Limitations (honest)

- The dashboard numbers are self-reported by the Freedom Dollar project.
  This tool mirrors and recomputes them; it does not yet verify them
  independently on-chain. See "Data sources" for the planned path.
- The dashboard rounds some figures ("5.6M"). Circulating supply is derived
  as minted minus fUSD held, which is exact to the dollar when both are shown
  precisely; the derivation is labelled in the output.
- If Freedom Dollar changes the dashboard layout, the parser fails loudly
  with the missing field names instead of printing stale numbers.
- ZANO price cross-checks use public APIs (CoinGecko, Freedom Swap). They
  are sanity checks only.
- No formal audit of fUSD exists (per the project FAQ). The audits of
  Zarcanum and d/v-CLSAG cover the chain cryptography, not fUSD.

## Development

```sh
python3 -m unittest discover -s tests -v   # stdlib unittest, no pytest needed
```

Layout follows a `src/` package layout: `fetch` (dashboard + APIs),
`snapshot` (coverage math + alerts), `store` (history), `report` (HTML),
`cli` (commands). See [CHANGELOG.md](CHANGELOG.md).

## fUSD facts used here

- fUSD asset ID (Zano): `86143388bd056a8f0bab669f78f14873fac8e2dd8d57898cdb725a2d5e2e4f8f`
- 4 decimals. No issuer, no admin keys, no blacklist, no freeze functions.
- Reserve ZANO is staked at about 2.5% APR per the project site, so the
  collateral grows slowly while the price is stable.
- This is fUSD on Zano, not FUSD on Flow.

## License

MIT. See [LICENSE](LICENSE).
