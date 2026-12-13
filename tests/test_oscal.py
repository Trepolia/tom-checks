"""Tests for catalog integrity, OSCAL export structure, and HTML dashboard."""

from __future__ import annotations

import json
import tempfile
import unittest
import uuid
from pathlib import Path

import run
from report.dashboard import render_dashboard_html


class TestOscalAndRunner(unittest.TestCase):
    def test_catalog_loads_expected_controls(self) -> None:
        meta, controls = run.load_catalog(run.DEFAULT_CATALOG)
        self.assertEqual(meta["oscal_version"], "1.1.3")
        enabled = [c for c in controls if c.get("enabled", True)]
        self.assertEqual(len(controls), 32)
        self.assertEqual(len(enabled), 28)
        for ctrl in controls:
            self.assertTrue(ctrl.get("gdpr"), f"{ctrl['id']} missing GDPR mapping")
            self.assertTrue(ctrl.get("iso27001"), f"{ctrl['id']} missing ISO 27001 mapping")
            self.assertTrue(ctrl.get("nist80053"), f"{ctrl['id']} missing NIST 800-53 mapping")

    def test_sample_run_generates_valid_oscal_and_html(self) -> None:
        with tempfile.TemporaryDirectory() as tmp:
            out_dir = Path(tmp)
            exit_code = run.main(["--sample", "--out-dir", str(out_dir)])
            self.assertEqual(exit_code, 0)

            oscal_file = out_dir / "assessment-results.json"
            dash_file = out_dir / "dashboard.html"
            self.assertTrue(oscal_file.is_file())
            self.assertTrue(dash_file.is_file())

            doc = json.loads(oscal_file.read_text(encoding="utf-8"))
            ar = doc["assessment-results"]
            uuid.UUID(ar["uuid"])
            self.assertEqual(ar["metadata"]["oscal-version"], "1.1.3")
            self.assertIn("import-ap", ar)

            result_block = ar["results"][0]
            obs_uuids = {o["uuid"] for o in result_block["observations"]}
            self.assertEqual(len(obs_uuids), 28)
            self.assertEqual(len(result_block["findings"]), 28)

            for finding in result_block["findings"]:
                self.assertIn(
                    finding["target"]["status"]["state"],
                    ("satisfied", "not-satisfied"),
                )
                for ref in finding["related-observations"]:
                    self.assertIn(ref["observation-uuid"], obs_uuids)

            html_text = dash_file.read_text(encoding="utf-8")
            self.assertIn("TOM-01", html_text)
            self.assertIn("ATTESTATION DUE", html_text)

    def test_dashboard_escapes_html(self) -> None:
        meta = {"title": "<script>alert(1)</script>"}
        html_text = render_dashboard_html(meta, [], "2026-12-11T10:00:00Z")
        self.assertNotIn("<script>alert(1)</script>", html_text)
        self.assertIn("&lt;script&gt;alert(1)&lt;/script&gt;", html_text)


if __name__ == "__main__":
    unittest.main()
