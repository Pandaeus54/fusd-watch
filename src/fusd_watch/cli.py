"""Command-line interface for fUSD Watch.

Commands:
  check        fetch the live dashboard and save a snapshot
  history      show stored snapshots and the coverage change
  alert        evaluate thresholds (exit 2 on CRITICAL)
  report       render a static HTML report
  cross-check  compare the dashboard ZANO price with CoinGecko and
               the Freedom Swap peg rates
"""

import argparse
import sys
import urllib.error

from fusd_watch import __version__
from fusd_watch.fetch import coingecko_zano_price, fetch_snapshot, freedomswap_rates
from fusd_watch.report import write_report
from fusd_watch.snapshot import evaluate_alerts, fmt_usd, print_snapshot, status_of, weekly_change
from fusd_watch.store import history_path, load_history, save_snapshot

__all__ = ["main"]


def _data_dir(args):
    """Resolve the data directory: explicit flag, else ./data."""
    import os

    if args.data_dir is not None:
        return args.data_dir
    return os.path.join(os.getcwd(), "data")


def cmd_check(args):
    """Fetch live data, print it, and save a snapshot."""
    try:
        snap = fetch_snapshot(source_url=args.source_url, debug_html=args.debug_html)
    except RuntimeError as exc:
        print("ERROR: %s" % exc, file=sys.stderr)
        return 1
    data_dir = _data_dir(args)
    print_snapshot(snap)
    save_snapshot(data_dir, snap)
    alerts = evaluate_alerts(load_history(data_dir))
    for level, msg in alerts:
        print("%s: %s" % (level, msg))
    print("snapshot saved to %s" % history_path(data_dir))
    return 0


def cmd_history(args):
    """Print stored snapshots, newest last, plus the coverage change."""
    rows = load_history(_data_dir(args))
    if not rows:
        print("no snapshots yet - run `check` first")
        return 0
    rows = rows[-args.limit:]
    print("%-20s %-12s %-12s %-14s %-10s" % ("fetched (UTC)", "coverage", "reserves USD", "ZANO price", "status"))
    for row in rows:
        cov = row.get("coverage_recomputed")
        print("%-20s %-12s %-12s %-14s %-10s" % (
            row["fetched_utc"], ("%.4fx" % cov) if cov is not None else "-",
            fmt_usd(row["reserves_usd"]), fmt_usd(row["zano_price_usd"]),
            status_of(cov).split(" - ")[0]))
    change = weekly_change(load_history(_data_dir(args)))
    if change is not None:
        delta, since, full_week = change
        if full_week:
            print("7-day change: %+.4f points (since %s)" % (delta, since))
        else:
            print("change since first snapshot: %+.4f points (since %s)" % (delta, since))
    return 0


def cmd_alert(args):
    """Evaluate thresholds against the latest snapshot."""
    rows = load_history(_data_dir(args))
    if not rows:
        print("no snapshots yet - run `check` first")
        return 1
    latest = rows[-1]
    print("latest snapshot: %s (coverage %.4fx)" % (latest["fetched_utc"], latest["coverage_recomputed"]))
    alerts = evaluate_alerts(rows)
    if not alerts:
        print("OK: no alert threshold breached")
        return 0
    for level, msg in alerts:
        print("%s: %s" % (level, msg))
    return 2 if any(level == "CRITICAL" for level, _ in alerts) else 1


def cmd_report(args):
    """Render the static HTML report from stored snapshots."""
    import os

    data_dir = _data_dir(args)
    rows = load_history(data_dir)
    if not rows:
        print("no snapshots yet - run `check` first")
        return 1
    out_path = args.out or os.path.join(data_dir, "report.html")
    write_report(rows, out_path)
    print("report written to %s" % out_path)
    return 0


def cmd_cross_check(args):
    """Compare the dashboard ZANO price with CoinGecko and Freedom Swap."""
    rows = load_history(_data_dir(args))
    if not rows:
        print("no snapshots yet - run `check` first")
        return 1
    latest = rows[-1]
    dash = latest["zano_price_usd"]
    problems = 0

    print("dashboard ZANO price: %s (snapshot %s)" % (fmt_usd(dash), latest["fetched_utc"]))
    try:
        price = coingecko_zano_price()
    except (urllib.error.URLError, ValueError, KeyError, TimeoutError) as exc:
        print("ERROR: CoinGecko price fetch failed: %s" % exc, file=sys.stderr)
        problems += 1
    else:
        diff_pct = (price - dash) / dash * 100.0 if dash else 0.0
        print("CoinGecko ZANO price: %s (%+.2f%% vs dashboard)" % (fmt_usd(price), diff_pct))
        if abs(diff_pct) > 2.0:
            print("WARNING: CoinGecko price differs by more than 2% - dashboard price may be stale")
            problems += 1
        else:
            print("OK: CoinGecko price agrees within 2%")

    try:
        rates = freedomswap_rates()
    except (urllib.error.URLError, ValueError, KeyError, TimeoutError) as exc:
        print("ERROR: Freedom Swap rates fetch failed: %s" % exc, file=sys.stderr)
        problems += 1
    else:
        print("Freedom Swap ZANO price: %s" % fmt_usd(rates["zanoPrice"]))
        print("Freedom Swap fUSD buy/sell vs USD: %.3f / %.3f" % (rates["buy"], rates["sell"]))
        if rates.get("emergencyStop"):
            print("WARNING: Freedom Swap emergency stop is ON")
            problems += 1
        if not rates.get("zanoSwapsEnabled", True):
            print("NOTE: Freedom Swap ZANO swaps are currently disabled")
    return 1 if problems else 0


def build_parser():
    """Build the argument parser."""
    parser = argparse.ArgumentParser(
        prog="fusd-watch", description="Live monitor for fUSD collateral coverage.")
    parser.add_argument("--version", action="version", version="fUSD Watch " + __version__)
    sub = parser.add_subparsers(dest="command", required=True)

    p = sub.add_parser("check", help="fetch the live dashboard and save a snapshot")
    p.add_argument("--data-dir", default=None)
    p.add_argument("--source-url", default=None)
    p.add_argument("--debug-html", default=None, help="save the raw fetched page to this file")
    p.set_defaults(func=cmd_check)

    p = sub.add_parser("history", help="show stored snapshots")
    p.add_argument("--data-dir", default=None)
    p.add_argument("--limit", type=int, default=20)
    p.set_defaults(func=cmd_history)

    p = sub.add_parser("alert", help="evaluate alert thresholds against the latest snapshot")
    p.add_argument("--data-dir", default=None)
    p.set_defaults(func=cmd_alert)

    p = sub.add_parser("report", help="render a static HTML report")
    p.add_argument("--data-dir", default=None)
    p.add_argument("--out", default=None)
    p.set_defaults(func=cmd_report)

    p = sub.add_parser("cross-check", help="compare the dashboard ZANO price with CoinGecko and Freedom Swap")
    p.add_argument("--data-dir", default=None)
    p.set_defaults(func=cmd_cross_check)
    return parser


def main(argv=None):
    """Entry point for the fusd-watch console script."""
    args = build_parser().parse_args(argv)
    return args.func(args)


if __name__ == "__main__":
    sys.exit(main())
