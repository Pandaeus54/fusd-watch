"""Snapshot math: coverage recomputation, status, and alert evaluation.

Coverage ratio, as published on the Zano forum:
  coverage = (ZANO reserves x ZANO spot price) / circulating fUSD
  circulating fUSD = minted fUSD - fUSD held in the reserve wallet

Alert thresholds are this tool operator's own watch levels. No
protocol-published minimum collateral ratio exists, so they must never
be presented as protocol facts.
"""

import datetime

__all__ = [
    "CRITICAL_COVERAGE",
    "TIMELINE_EVENTS",
    "WARN_COVERAGE",
    "WARN_WEEKLY_DROP",
    "derive",
    "evaluate_alerts",
    "fmt_num",
    "fmt_usd",
    "print_snapshot",
    "status_of",
    "weekly_change",
]

WARN_COVERAGE = 1.10
CRITICAL_COVERAGE = 1.00
WARN_WEEKLY_DROP = 0.05  # coverage points lost in 7 days

# Timeline events worth marking on the report. Facts only, from the
# official Zano blog and Monthly Update #24 (Nov 2026).
TIMELINE_EVENTS = [
    ("2026-09-25", "Gateway Addresses flaw found; illegal minting discovered"),
    ("2026-09-27", "Emergency release v2.2.3.600 (HF7); chain resumed from block 3,833,000"),
    ("2026-10-01", "Official fUSD incident write-up published"),
    ("2026-11-12", "Zano Path Forward: Gateway re-implementation planned for Q1 2027"),
    ("2026-12-01", "Zano Quest launched"),
]


def fmt_usd(value):
    """Format a number as dollars, for example $4,188,171.75."""
    return "$%s" % format(value, ",.2f")


def fmt_num(value):
    """Format a number with thousands separators and two decimals."""
    return format(value, ",.2f")


def derive(snapshot):
    """Recompute coverage and related figures from the parsed fields.

    The dashboard rounds circulating supply ("5.6M") but shows minted and
    fUSD held precisely, so minted minus held is the more exact
    circulating figure whenever both are available. The displayed value
    is kept as a cross-check.
    """
    if snapshot.get("minted") is not None and snapshot.get("fusd_held") is not None:
        derived = snapshot["minted"] - snapshot["fusd_held"]
        if snapshot.get("circulating") is not None and abs(derived - snapshot["circulating"]) > 1.0:
            snapshot["circulating_displayed"] = snapshot["circulating"]
        snapshot["circulating"] = derived
        snapshot["circulating_derived"] = True
    circulating = snapshot.get("circulating")
    reserves_usd = snapshot["reserves_usd"]
    reserves_zano = snapshot["reserves_zano"]
    snapshot["coverage_recomputed"] = reserves_usd / circulating if circulating else None
    displayed = snapshot.get("coverage_displayed")
    if displayed is not None and snapshot["coverage_recomputed"] is not None:
        snapshot["coverage_diff"] = round(snapshot["coverage_recomputed"] - displayed, 4)
    snapshot["break_even_zano_price"] = circulating / reserves_zano if reserves_zano else None
    snapshot["shortfall_usd"] = circulating - reserves_usd
    snapshot["reserve_ratio_pct"] = (reserves_usd / circulating * 100.0) if circulating else None
    return snapshot


def status_of(coverage):
    """One-line status for a coverage ratio."""
    if coverage is None:
        return "UNKNOWN"
    if coverage < CRITICAL_COVERAGE:
        return "CRITICAL - reserves below circulating fUSD"
    if coverage < WARN_COVERAGE:
        return "WARNING - thin buffer above 1.00x"
    return "OK - reserves above circulating fUSD"


def print_snapshot(snap):
    """Print one snapshot in human-readable form."""
    if snap.get("circulating_derived"):
        circ_note = " (minted - fUSD held)"
    elif not snap.get("circulating_precise", True):
        circ_note = " (rounded on dashboard)"
    else:
        circ_note = ""
    print("fUSD Watch %s - %s" % (snap.get("tool_version", "?"), snap["fetched_utc"]))
    print("source: %s" % snap["source_url"])
    if snap.get("dashboard_updated"):
        print("dashboard last updated: %s" % snap["dashboard_updated"])
    print("circulating fUSD: %s%s" % (fmt_num(snap["circulating"]), circ_note))
    if snap.get("minted") is not None:
        minted_note = "" if snap.get("minted_precise", True) else " (rounded on dashboard)"
        print("minted fUSD: %s%s" % (fmt_num(snap["minted"]), minted_note))
    if snap.get("fusd_held") is not None:
        print("fUSD held in reserve wallet: %s" % fmt_num(snap["fusd_held"]))
    print("public reserves: %s (%s ZANO x %s)" % (
        fmt_usd(snap["reserves_usd"]), fmt_num(snap["reserves_zano"]),
        fmt_usd(snap["zano_price_usd"])))
    print("coverage ratio (dashboard): %.2fx" % snap["coverage_displayed"])
    print("coverage ratio (recomputed): %.4fx" % snap["coverage_recomputed"])
    if snap.get("coverage_diff") is not None and abs(snap["coverage_diff"]) >= 0.01:
        print("NOTE: recomputed ratio differs from displayed by %.4f" % snap["coverage_diff"])
    print("break-even ZANO price (coverage = 1.00x): %s" % fmt_usd(snap["break_even_zano_price"]))
    if snap["shortfall_usd"] > 0:
        print("shortfall vs circulating: %s" % fmt_usd(snap["shortfall_usd"]))
    else:
        print("surplus vs circulating: %s" % fmt_usd(-snap["shortfall_usd"]))
    print("status: %s" % status_of(snap["coverage_recomputed"]))


def weekly_change(rows):
    """Coverage change from stored snapshots.

    Returns:
        A (delta, since_timestamp, full_week) tuple, or None if fewer
        than two snapshots exist. full_week is True only when the
        history spans at least 7 days, so the delta is a genuine
        7-day change; otherwise it is the change since the first
        snapshot and callers must label it that way.
    """
    if len(rows) < 2:
        return None
    latest = rows[-1]
    now = datetime.datetime.strptime(latest["fetched_utc"], "%Y-%m-%dT%H:%M:%SZ")
    now = now.replace(tzinfo=datetime.timezone.utc)
    week_ago = now - datetime.timedelta(days=7)
    base = None
    full_week = False
    for row in rows[:-1]:
        ts = datetime.datetime.strptime(row["fetched_utc"], "%Y-%m-%dT%H:%M:%SZ")
        ts = ts.replace(tzinfo=datetime.timezone.utc)
        if ts <= week_ago:
            base = row
            full_week = True
    if base is None:
        base = rows[0]
    return latest["coverage_recomputed"] - base["coverage_recomputed"], base["fetched_utc"], full_week


def evaluate_alerts(rows):
    """Evaluate alert thresholds against stored snapshots.

    Returns:
        A list of (level, message) tuples, possibly empty.
    """
    alerts = []
    if not rows:
        return alerts
    latest = rows[-1]
    cov = latest["coverage_recomputed"]
    if cov is not None:
        if cov < CRITICAL_COVERAGE:
            alerts.append(("CRITICAL", "coverage %.4fx is below 1.00x (reserves below circulating fUSD)" % cov))
        elif cov < WARN_COVERAGE:
            alerts.append(("WARNING", "coverage %.4fx is below the %.2fx watch level" % (cov, WARN_COVERAGE)))
    change = weekly_change(rows)
    if change is not None:
        delta, since, _full_week = change
        if delta <= -WARN_WEEKLY_DROP:
            alerts.append(("WARNING", "coverage fell %.4f points since %s" % (-delta, since)))
    return alerts
