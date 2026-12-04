"""fUSD Watch - live monitor for Freedom Dollar (fUSD) collateral coverage.

Public API: fetch_snapshot, derive, evaluate_alerts, render_report.
See README.md for usage.
"""

from fusd_watch.fetch import fetch_snapshot
from fusd_watch.report import render_report
from fusd_watch.snapshot import derive, evaluate_alerts

__version__ = "0.1.0"

__all__ = [
    "__version__",
    "derive",
    "evaluate_alerts",
    "fetch_snapshot",
    "render_report",
]
