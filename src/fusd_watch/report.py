"""Static HTML report rendering (no server, no JavaScript needed)."""

import html

from fusd_watch.fetch import FUSD_ASSET_ID, utcnow_iso
from fusd_watch.snapshot import (
    TIMELINE_EVENTS,
    evaluate_alerts,
    fmt_num,
    fmt_usd,
    status_of,
    weekly_change,
)

__all__ = ["render_report", "svg_chart"]


def svg_chart(rows, width=720, height=220):
    """Inline SVG line chart of coverage over time."""
    if len(rows) < 2:
        return "<p>Not enough snapshots yet for a chart (need at least 2 checks).</p>"
    pts = [(r["fetched_utc"], r["coverage_recomputed"]) for r in rows if r.get("coverage_recomputed") is not None]
    if len(pts) < 2:
        return "<p>Not enough snapshots yet for a chart (need at least 2 checks).</p>"
    values = [v for _, v in pts]
    lo = min(min(values), 1.0) - 0.05
    hi = max(max(values), 1.0) + 0.05
    span = hi - lo or 1.0
    step_x = width / max(len(pts) - 1, 1)
    coords = []
    for i, (_, v) in enumerate(pts):
        x = 40 + i * step_x * 0.85
        y = 10 + (hi - v) / span * (height - 40)
        coords.append((x, y))
    poly = " ".join("%.1f,%.1f" % (x, y) for x, y in coords)
    y1 = 10 + (hi - 1.0) / span * (height - 40)
    circles = "".join(
        '<circle cx="%.1f" cy="%.1f" r="3" fill="#b3541e"/>' % (x, y) for x, y in coords)
    labels = "".join(
        '<text x="%.1f" y="%.1f" font-size="10" fill="#555">%.2f</text>' % (x, y - 8, v)
        for (x, y), (_, v) in zip(coords, pts))
    first = pts[0][0][:10]
    last = pts[-1][0][:10]
    return (
        '<svg width="%d" height="%d" viewBox="0 0 %d %d" xmlns="http://www.w3.org/2000/svg">'
        '<line x1="40" y1="%.1f" x2="%d" y2="%.1f" stroke="#888" stroke-dasharray="4 3"/>'
        '<text x="42" y="%.1f" font-size="10" fill="#888">coverage 1.00x</text>'
        '<polyline points="%s" fill="none" stroke="#b3541e" stroke-width="2"/>%s%s'
        '<text x="40" y="%d" font-size="10" fill="#555">%s</text>'
        '<text x="%d" y="%d" font-size="10" fill="#555" text-anchor="end">%s</text>'
        '</svg>'
        % (width + 40, height, width + 40, height, y1, width + 30, y1, y1 - 4,
           poly, circles, labels, height - 4, first, width + 30, height - 4, last)
    )


def render_report(rows):
    """Render the full HTML report document for stored snapshots."""
    latest = rows[-1]
    cov = latest["coverage_recomputed"]
    status = status_of(cov)
    alerts = evaluate_alerts(rows)
    change = weekly_change(rows)
    esc = html.escape
    history_rows = ""
    for row in reversed(rows):
        history_rows += (
            "<tr><td>%s</td><td>%.4fx</td><td>%s</td><td>%s</td><td>%s</td><td>%s</td></tr>"
            % (
                esc(row["fetched_utc"]),
                row["coverage_recomputed"],
                esc(fmt_usd(row["reserves_usd"])),
                esc(fmt_num(row["reserves_zano"])),
                esc(fmt_usd(row["zano_price_usd"])),
                esc(fmt_num(row["circulating"])),
            )
        )
    alert_html = ""
    for level, msg in alerts:
        alert_html += '<p class="alert %s">%s: %s</p>' % (level.lower(), esc(level), esc(msg))
    if not alert_html:
        alert_html = '<p class="alert ok">OK: no alert threshold breached.</p>'
    events_html = "".join(
        "<li><strong>%s</strong> - %s</li>" % (esc(d), esc(e)) for d, e in TIMELINE_EVENTS)
    week_html = ""
    if change is not None:
        delta, since, full_week = change
        if full_week:
            week_html = "<p>7-day change: %+.4f coverage points (since %s).</p>" % (delta, esc(since))
        else:
            week_html = "<p>Change since first snapshot: %+.4f coverage points (since %s).</p>" % (delta, esc(since))
    minted = esc(fmt_num(latest["minted"])) if latest.get("minted") is not None else "-"
    held = esc(fmt_num(latest["fusd_held"])) if latest.get("fusd_held") is not None else "-"
    return """<!DOCTYPE html>
<html lang="en">
<head>
<meta charset="utf-8">
<title>fUSD Watch - Freedom Dollar coverage report</title>
<style>
body { font-family: system-ui, sans-serif; max-width: 860px; margin: 2em auto; padding: 0 1em; color: #222; }
h1 { font-size: 1.6em; } h2 { font-size: 1.2em; margin-top: 1.5em; }
table { border-collapse: collapse; width: 100%%; font-size: 0.9em; }
th, td { border: 1px solid #ccc; padding: 4px 8px; text-align: right; }
th:first-child, td:first-child { text-align: left; }
.alert { padding: 0.5em 0.8em; border-left: 4px solid #888; background: #f5f5f5; }
.alert.warning { border-color: #b58900; background: #fff8e1; }
.alert.critical { border-color: #b3261e; background: #fdecea; }
.alert.ok { border-color: #2e7d32; background: #e8f5e9; }
.big { font-size: 2em; font-weight: bold; }
.muted { color: #555; font-size: 0.9em; }
</style>
</head>
<body>
<h1>fUSD Watch - Freedom Dollar coverage report</h1>
<p class="muted">Community monitoring tool. Not affiliated with Freedom Dollar or Zano.
Data source: freedomdollar.com dashboard (public). Report generated %s from %d snapshot(s).</p>
<h2>Latest snapshot (%s)</h2>
<p><span class="big">%.4fx</span> coverage ratio (recomputed) - %s</p>
<p>Dashboard displays %.2fx. Break-even ZANO price (coverage = 1.00x): %s.
Public reserves: %s (%s ZANO x %s). Circulating fUSD: %s. Minted: %s. fUSD held in reserve wallet: %s.</p>
%s
%s
<h2>Coverage trend</h2>
%s
<h2>History</h2>
<table>
<tr><th>Fetched (UTC)</th><th>Coverage</th><th>Reserves USD</th><th>Reserves ZANO</th>
<th>ZANO price</th><th>Circulating fUSD</th></tr>
%s
</table>
<h2>Timeline (official events)</h2>
<ul>%s</ul>
<h2>How the ratio is computed</h2>
<p>coverage = (ZANO reserves x ZANO spot price) / circulating fUSD, where
circulating fUSD = minted fUSD - fUSD held in the reserve wallet.
Formula as published on the Zano forum. The tool recomputes the ratio from
the raw fields and shows both the dashboard figure and its own recomputation.</p>
<p class="muted">Notes: the dashboard numbers are self-reported by the Freedom Dollar
project; no formal audit of fUSD exists (per the project FAQ). No protocol-published
minimum collateral ratio exists, so the 1.10x warning and 1.00x critical levels are
this tool operator's own watch levels, not protocol facts. The white paper says
reserves "far exceed" circulation; the live dashboard has shown otherwise at times
(for example 0.75x on 4 Dec 2026). Always check the live dashboard before quoting
any figure. Nothing here is financial advice.</p>
<p class="muted">fUSD asset ID (Zano): %s. This is fUSD on Zano, not FUSD on Flow.</p>
</body>
</html>
""" % (
        esc(utcnow_iso()),
        len(rows),
        esc(latest["fetched_utc"]),
        cov,
        esc(status),
        latest["coverage_displayed"],
        esc(fmt_usd(latest["break_even_zano_price"])),
        esc(fmt_usd(latest["reserves_usd"])),
        esc(fmt_num(latest["reserves_zano"])),
        esc(fmt_usd(latest["zano_price_usd"])),
        esc(fmt_num(latest["circulating"])),
        minted,
        held,
        alert_html,
        week_html,
        svg_chart(rows),
        history_rows,
        events_html,
        FUSD_ASSET_ID,
    )


def write_report(rows, out_path):
    """Write the rendered report to a file. Returns the path."""
    with open(out_path, "w", encoding="utf-8") as fh:
        fh.write(render_report(rows))
    return out_path
