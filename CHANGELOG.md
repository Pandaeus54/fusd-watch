# fUSD Watch changelog

All notable changes to this project are documented here.
Format follows Keep a Changelog.

## [Unreleased]

### Fixed
- The coverage-change line no longer claims "7-day change" when the
  history spans less than 7 days. It now reads "change since first
  snapshot" until a snapshot at least 7 days old exists, in the HTML
  report, the `history` command, and the README usage line.

### Added
- Planned: independent on-chain verification of supply (Zano daemon
  `get_asset_info`) and reserve balance (published view-only tracking seed),
  shown side by side with the dashboard figures.

## [0.1.0] - 2026-12-04

### Added
- Live fetch of the freedomdollar.com dashboard (server-rendered HTML).
- Coverage recomputation from raw fields, with a mismatch flag at 0.01.
- Break-even ZANO price (coverage = 1.00x) and reserve shortfall/surplus.
- Snapshot history (JSON lines) with 7-day change tracking.
- Alert thresholds: WARNING below 1.10x, CRITICAL below 1.00x, WARNING on
  a 0.05 point weekly drop. `alert` exits 2 on CRITICAL.
- Static HTML report with SVG coverage chart and official-event timeline.
- `cross-check`: CoinGecko ZANO price plus Freedom Swap rates
  (zanoPrice, fUSD buy/sell vs USD, emergency stop flag).
- Test suite (stdlib unittest) including a parser test against a real
  saved dashboard page from 4 Dec 2026.
