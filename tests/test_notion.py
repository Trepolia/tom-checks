"""Unit tests for Notion-backed evidence checks (no network access)."""

from __future__ import annotations

import tempfile
import unittest
from datetime import date
from pathlib import Path
from unittest.mock import patch

import run
from checks import notion

TODAY = date(2026, 12, 14)
PAGE = "116cbfbb93ce832ca536812750bc2347"


def _page(reviewed: str | None = "2026-11-01", status: str | None = "Final", **extra):
    props = {}
    if reviewed is not None:
        props["Last reviewed"] = {"type": "date", "date": {"start": reviewed}}
    if status is not None:
        props["Status"] = {"type": "status", "status": {"name": status}}
    return {"object": "page", "properties": props, **extra}


def _fetch(page):
    return lambda page_id, token: page


class TestNotionIds(unittest.TestCase):
    def test_ids_from_url_uuid_and_bare(self) -> None:
        url = f"https://app.notion.com/p/Practical-GDPR-Toolkit-{PAGE}?source=copy_link"
        dashed = "116cbfbb-93ce-832c-a536-812750bc2347"
        for value in (url, dashed, PAGE.upper()):
            self.assertEqual(notion.normalise_page_id(value), PAGE)
        self.assertIsNone(notion.normalise_page_id("not-a-page"))


class TestNotionFreshness(unittest.TestCase):
    def check(self, page, **kw):
        return notion.check_page_freshness(
            PAGE, "processing-register", token="t", fetch=_fetch(page), today=TODAY, **kw
        )

    def test_fresh_page_passes(self) -> None:
        res = self.check(_page("2026-11-01"))
        self.assertEqual(res.status, "pass")
        self.assertEqual(res.details["source"], "notion")
        self.assertNotIn(PAGE, res.summary)

    def test_stale_page_fails(self) -> None:
        self.assertEqual(self.check(_page("2025-01-01")).status, "fail")

    def test_template_status_fails_even_if_recent(self) -> None:
        res = self.check(_page("2026-12-01", status="Template"))
        self.assertEqual(res.status, "fail")
        self.assertIn("template", res.summary)

    def test_missing_review_date_fails(self) -> None:
        self.assertEqual(self.check(_page(None)).status, "fail")

    def test_archived_page_fails(self) -> None:
        self.assertEqual(self.check(_page(in_trash=True)).status, "fail")

    def test_custom_property_names(self) -> None:
        page = {"properties": {"Reviewed on": {"type": "date", "date": {"start": "2026-12-01"}}}}
        res = self.check(page, config={"review_property": "Reviewed on"})
        self.assertEqual(res.status, "pass")

    def test_api_error_is_reported_without_body(self) -> None:
        def boom(page_id, token):
            raise notion.NotionError("HTTP 404 (page not found or not shared with the integration)")
        res = notion.check_page_freshness(PAGE, "breach-log", token="t", fetch=boom, today=TODAY)
        self.assertEqual(res.status, "error")
        self.assertIn("404", res.summary)

    def test_missing_token_is_error(self) -> None:
        with patch.object(notion, "resolve_token", return_value=None):
            res = notion.check_page_freshness(PAGE, "breach-log", fetch=_fetch(_page()), today=TODAY)
        self.assertEqual(res.status, "error")


class TestRunnerRouting(unittest.TestCase):
    def test_mapped_stem_goes_to_notion_unmapped_to_files(self) -> None:
        with tempfile.TemporaryDirectory() as tmp:
            ev = Path(tmp)
            (ev / "notion-evidence.yaml").write_text(
                f"notion:\n  pages:\n    processing-register: {PAGE}\n", encoding="utf-8"
            )
            cfg = notion.load_config(ev)
            _, controls = run.load_catalog(run.DEFAULT_CATALOG)
            ropa = next(c for c in controls if c["id"] == "TOM-05")
            breach = next(c for c in controls if c["id"] == "TOM-09")
            with patch.object(notion, "fetch_page", return_value=_page("2026-12-01")), \
                 patch.object(notion, "resolve_token", return_value="t"):
                res_ropa = run.evaluate_control(ropa, ev, {}, cfg)
            res_breach = run.evaluate_control(breach, ev, {}, cfg)
        self.assertEqual(res_ropa.details.get("source"), "notion")
        self.assertEqual(res_ropa.status, "pass")
        self.assertIn("Missing evidence file", res_breach.summary)


if __name__ == "__main__":
    unittest.main()
