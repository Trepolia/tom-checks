"""Unit tests for control profiles and the unfilled-template guard."""

from __future__ import annotations

import tempfile
import unittest
from datetime import date
from pathlib import Path

import run
from checks import evidence

ROOT = Path(__file__).resolve().parent.parent


class TestProfiles(unittest.TestCase):
    def setUp(self) -> None:
        self.meta, self.controls = run.load_catalog(run.DEFAULT_CATALOG)

    def test_trepolia_profile_selects_listed_enabled_controls(self) -> None:
        profile = run.load_profile("trepolia-minimum")
        meta, selected = run.apply_profile(self.meta, self.controls, profile)
        ids = [c["id"] for c in selected]
        self.assertEqual(sorted(ids), sorted(profile["include"]))
        self.assertTrue(all(c.get("enabled", True) for c in selected))
        self.assertEqual(meta["profile"], "trepolia-minimum")
        # Catalog order is kept, so reports read the same as the full baseline.
        self.assertEqual(ids, sorted(ids))

    def test_profile_overrides_merge_params(self) -> None:
        profile = {"include": ["TOM-35"], "overrides": {"TOM-35": {"params": {"host": "example.org"}}}}
        _, selected = run.apply_profile(self.meta, self.controls, profile)
        self.assertEqual(selected[0]["params"]["host"], "example.org")
        self.assertEqual(selected[0]["params"]["min_days_valid"], 14)
        # The catalog itself is not modified.
        cat = next(c for c in self.controls if c["id"] == "TOM-35")
        self.assertNotIn("host", cat["params"])

    def test_unknown_control_id_is_rejected(self) -> None:
        with self.assertRaises(SystemExit):
            run.apply_profile(self.meta, self.controls, {"include": ["TOM-99"]})

    def test_missing_profile_is_rejected(self) -> None:
        with self.assertRaises(SystemExit):
            run.load_profile("does-not-exist")

    def test_profile_run_writes_only_profile_controls(self) -> None:
        with tempfile.TemporaryDirectory() as tmp:
            rc = run.main(["--sample", "--profile", "trepolia-minimum", "--out-dir", tmp])
            html = (Path(tmp) / "dashboard.html").read_text(encoding="utf-8")
        self.assertEqual(rc, 0)
        self.assertIn("TOM-30", html)
        self.assertNotIn("TOM-17", html)


class TestTemplateGuard(unittest.TestCase):
    def test_unfilled_template_fails_even_if_recent(self) -> None:
        with tempfile.TemporaryDirectory() as tmp:
            ev_dir = Path(tmp)
            (ev_dir / "breach-log.md").write_text(
                "---\nstatus: template\nlast_reviewed: 2026-12-01\n---\n# Breach log\n",
                encoding="utf-8",
            )
            res = evidence.check_evidence_freshness(
                ev_dir, "breach-log", max_age_days=365, today=date(2026, 12, 14)
            )
        self.assertEqual(res.status, "fail")
        self.assertIn("template", res.summary)

    def test_shipped_templates_are_marked_and_cover_profile_stems(self) -> None:
        tpl_dir = ROOT / "templates" / "evidence"
        _, controls = run.load_catalog(run.DEFAULT_CATALOG)
        profile = run.load_profile("trepolia-minimum")
        stems = [
            c["params"]["stem"]
            for c in controls
            if c["id"] in profile["include"] and c.get("type") == "evidence_freshness"
        ]
        for stem in stems:
            path = tpl_dir / f"{stem}.md"
            self.assertTrue(path.is_file(), f"missing template {stem}.md")
            res = evidence.check_evidence_freshness(tpl_dir, stem, today=date(2026, 12, 14))
            self.assertEqual(res.status, "fail", stem)


if __name__ == "__main__":
    unittest.main()
