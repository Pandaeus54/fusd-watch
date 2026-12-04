"""Tests for fUSD Watch (stdlib unittest, AAA pattern).

Network is mocked everywhere except the fixture-based parser test, which
runs against a real saved copy of the freedomdollar.com dashboard page
(tests/fixtures/how-it-works-2026-12-04.html, fetched 4 Dec 2026).
"""

import json
import os
import sys
import tempfile
import unittest
from unittest import mock

sys.path.insert(0, os.path.join(os.path.dirname(__file__), "..", "src"))

from fusd_watch.fetch import html_to_text, parse_dashboard  # noqa: E402
from fusd_watch.report import render_report  # noqa: E402
from fusd_watch.snapshot import derive, evaluate_alerts, status_of  # noqa: E402
from fusd_watch.store import load_history, save_snapshot  # noqa: E402

FIXTURE = os.path.join(os.path.dirname(__file__), "fixtures", "how-it-works-2026-12-04.html")


def make_snapshot(coverage, fetched="2026-12-04T09:53:21Z"):
    """Build a minimal snapshot dict for alert/history tests."""
    snap = {
        "fetched_utc": fetched,
        "reserves_usd": coverage * 5_592_014.0,
        "reserves_zano": 1_584_627.98,
        "zano_price_usd": 2.64,
        "circulating": 5_592_014.0,
        "coverage_displayed": round(coverage, 2),
    }
    return derive(snap)


class TestParseDashboard(unittest.TestCase):
    def test_parse_real_dashboard_page_returns_live_fields(self):
        # Arrange: a real saved dashboard page (fetched 4 Dec 2026).
        with open(FIXTURE, encoding="utf-8") as fh:
            page = fh.read()
        # Act: strip tags and parse.
        data = parse_dashboard(html_to_text(page))
        # Assert: every field matches the live dashboard that day.
        self.assertAlmostEqual(data["coverage_displayed"], 0.75)
        self.assertAlmostEqual(data["reserves_usd"], 4_196_079.01, places=2)
        self.assertAlmostEqual(data["reserves_zano"], 1_584_621.98, places=2)
        self.assertAlmostEqual(data["zano_price_usd"], 2.65, places=2)
        self.assertAlmostEqual(data["fusd_held"], 6_407_898.0)
        self.assertAlmostEqual(data["minted"], 12_000_000.0)
        self.assertEqual(data["dashboard_updated"], "12/04/2026, 8:31:32 AM")

    def test_parse_page_without_dashboard_fields_raises(self):
        # Arrange: a page with no dashboard block at all.
        # Act + Assert: parsing fails loudly instead of returning numbers.
        with self.assertRaises(ValueError):
            parse_dashboard("<html><body><p>hello</p></body></html>")

    def test_parse_homepage_variant_labels(self):
        # Arrange: the homepage uses "ISSUED fUSD Tokens" instead of
        # "CIRCULATING TOKENS".
        text = (
            "ISSUED fUSD Tokens 4.2M fUSD ZANO RESERVES $7,042,005.84 "
            "$14.463 x 486,898.00 ZANO COVERAGE RATIO 1.68x "
            "Last updated: 9/17/2025, 2:07:03 PM"
        )
        # Act:
        data = parse_dashboard(text)
        # Assert:
        self.assertAlmostEqual(data["coverage_displayed"], 1.68)
        self.assertAlmostEqual(data["circulating"], 4_200_000.0)
        self.assertFalse(data["circulating_precise"])


class TestDerive(unittest.TestCase):
    def test_derive_prefers_minted_minus_held_over_rounded_display(self):
        # Arrange: circulating shown rounded ("5.6M") while minted and
        # held are precise.
        snap = {
            "circulating": 5_600_000.0,
            "circulating_precise": False,
            "minted": 12_000_000.0,
            "fusd_held": 6_407_986.0,
            "reserves_usd": 4_188_171.75,
            "reserves_zano": 1_584_627.98,
            "coverage_displayed": 0.75,
        }
        # Act:
        out = derive(dict(snap))
        # Assert: derived circulating wins, recomputed ratio matches display.
        self.assertAlmostEqual(out["circulating"], 5_592_014.0)
        self.assertTrue(out["circulating_derived"])
        self.assertAlmostEqual(out["coverage_recomputed"], 0.7490, places=4)
        self.assertAlmostEqual(out["break_even_zano_price"], 3.53, places=2)
        self.assertGreater(out["shortfall_usd"], 0)

    def test_derive_flags_display_mismatch(self):
        # Arrange: displayed ratio disagrees with the recomputation.
        snap = {
            "circulating": 5_000_000.0,
            "reserves_usd": 6_000_000.0,
            "reserves_zano": 2_000_000.0,
            "coverage_displayed": 0.90,
        }
        # Act:
        out = derive(dict(snap))
        # Assert: recomputed 1.20x, diff recorded as +0.30.
        self.assertAlmostEqual(out["coverage_recomputed"], 1.20)
        self.assertAlmostEqual(out["coverage_diff"], 0.30, places=4)


class TestStatusAndAlerts(unittest.TestCase):
    def test_status_thresholds(self):
        self.assertTrue(status_of(0.75).startswith("CRITICAL"))
        self.assertTrue(status_of(1.05).startswith("WARNING"))
        self.assertTrue(status_of(1.50).startswith("OK"))
        self.assertEqual(status_of(None), "UNKNOWN")

    def test_alert_critical_below_one(self):
        # Arrange: one snapshot below 1.00x.
        rows = [make_snapshot(0.75)]
        # Act:
        alerts = evaluate_alerts(rows)
        # Assert: exactly one CRITICAL alert.
        self.assertEqual(len(alerts), 1)
        self.assertEqual(alerts[0][0], "CRITICAL")

    def test_alert_quiet_above_watch_level(self):
        # Arrange: one healthy snapshot.
        rows = [make_snapshot(1.50)]
        # Act + Assert: no alerts.
        self.assertEqual(evaluate_alerts(rows), [])

    def test_alert_warns_on_fast_weekly_drop(self):
        # Arrange: coverage fell 0.10 points over 8 days.
        rows = [
            make_snapshot(1.20, fetched="2026-11-26T09:00:00Z"),
            make_snapshot(1.10, fetched="2026-12-04T09:00:00Z"),
        ]
        # Act:
        alerts = evaluate_alerts(rows)
        # Assert: a WARNING about the drop is present.
        self.assertTrue(any("fell 0.1000 points" in msg for _, msg in alerts))


class TestStore(unittest.TestCase):
    def test_save_then_load_round_trip(self):
        # Arrange: an empty temp data dir and one snapshot.
        with tempfile.TemporaryDirectory() as tmp:
            snap = make_snapshot(0.75)
            # Act: save, then load.
            save_snapshot(tmp, snap)
            rows = load_history(tmp)
            # Assert: the same snapshot comes back.
            self.assertEqual(len(rows), 1)
            self.assertAlmostEqual(rows[0]["coverage_recomputed"], 0.75, places=4)

    def test_load_missing_history_returns_empty(self):
        with tempfile.TemporaryDirectory() as tmp:
            self.assertEqual(load_history(tmp), [])


class TestReport(unittest.TestCase):
    def test_report_contains_latest_figures_and_chart(self):
        # Arrange: two snapshots.
        rows = [
            make_snapshot(0.76, fetched="2026-12-04T05:21:00Z"),
            make_snapshot(0.75, fetched="2026-12-04T09:53:21Z"),
        ]
        # Act:
        doc = render_report(rows)
        # Assert: figures, chart, and disclaimer are present; no em dash.
        self.assertIn("0.7500x", doc)
        self.assertIn("<svg", doc)
        self.assertIn("Not affiliated with Freedom Dollar", doc)
        self.assertNotIn("\u2014", doc)

    def test_report_with_single_snapshot_has_no_chart(self):
        rows = [make_snapshot(0.75)]
        doc = render_report(rows)
        self.assertIn("Not enough snapshots yet", doc)

    def test_report_labels_short_history_honestly(self):
        # Arrange: two snapshots 4 hours apart, history under 7 days.
        rows = [
            make_snapshot(0.76, fetched="2026-12-04T05:21:00Z"),
            make_snapshot(0.75, fetched="2026-12-04T09:53:21Z"),
        ]
        # Act:
        doc = render_report(rows)
        # Assert: no "7-day change" claim; honest since-first-snapshot label.
        self.assertNotIn("7-day change", doc)
        self.assertIn(
            "Change since first snapshot: -0.0100 coverage points (since 2026-12-04T05:21:00Z)",
            doc)

    def test_report_labels_full_week_history(self):
        # Arrange: snapshots 8 days apart, history spans a full week.
        rows = [
            make_snapshot(0.85, fetched="2026-11-26T09:00:00Z"),
            make_snapshot(0.75, fetched="2026-12-04T09:00:00Z"),
        ]
        # Act:
        doc = render_report(rows)
        # Assert: genuine 7-day label; no since-first-snapshot label.
        self.assertIn("7-day change: -0.1000 coverage points (since 2026-11-26T09:00:00Z)", doc)
        self.assertNotIn("Change since first snapshot", doc)


class TestFetchFailure(unittest.TestCase):
    def test_fetch_snapshot_raises_when_all_sources_fail(self):
        # Arrange: every HTTP fetch fails with a network error.
        import urllib.error

        from fusd_watch.fetch import fetch_snapshot

        with mock.patch(
            "fusd_watch.fetch.fetch_html",
            side_effect=urllib.error.URLError("network down"),
        ):
            # Act + Assert: a clear RuntimeError, not a bare traceback.
            with self.assertRaises(RuntimeError):
                fetch_snapshot(source_url="https://example.invalid/")


if __name__ == "__main__":
    unittest.main()
