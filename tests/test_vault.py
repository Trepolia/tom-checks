"""Unit tests for evidence checks against a local docs-as-code vault."""

from __future__ import annotations

import tempfile
import unittest
from datetime import date
from pathlib import Path

import run
from checks import vault

TODAY = date(2026, 12, 23)
GOOD = {"status": "approved", "approved_on": "2026-12-01", "next_review": "2027-12-01"}


class TestVaultEvidence(unittest.TestCase):
    def setUp(self) -> None:
        tmp = tempfile.TemporaryDirectory()
        self.addCleanup(tmp.cleanup)
        self.root = Path(tmp.name)
        self.vault = self.root / "vault"
        self.config = {"path": str(self.vault), "documents": {"privacy-notice": "POL-01"}}

    def _write(self, rel: str = "10-policies/POL-01 Secret Title.md", doc_id="POL-01", **meta):
        path = self.vault / rel
        path.parent.mkdir(parents=True, exist_ok=True)
        fields = "".join(f"{k}: {v}\n" for k, v in {**GOOD, **meta}.items())
        path.write_text(f"---\nid: {doc_id}\n{fields}---\n# Body with client data\n", "utf-8")

    def _check(self, max_age_days: int = 365):
        return vault.check_document("POL-01", "privacy-notice", max_age_days, self.config, TODAY)

    def test_approved_and_current_passes_without_leaking(self) -> None:
        self._write()
        res = self._check()
        self.assertEqual(res.status, "pass")
        text = f"{res.summary} {res.details}"
        for secret in ("Secret Title", "client data", str(self.root)):
            self.assertNotIn(secret, text)

    def test_failing_states(self) -> None:
        cases = {
            "draft": {"status": "draft"},
            "in review": {"status": "in-review"},
            "retired": {"status": "retired"},
            "no status": {"status": ""},
            "no approval date": {"approved_on": ""},
            "no next review": {"next_review": ""},
            "overdue": {"next_review": "2026-12-22"},
            "stale": {"approved_on": "2025-12-01"},
            "future approval": {"approved_on": "2027-01-15"},
        }
        for name, meta in cases.items():
            with self.subTest(name):
                self._write(**meta)
                self.assertEqual(self._check().status, "fail")

    def test_boundaries_pass(self) -> None:
        self._write(approved_on="2026-06-26", next_review="2026-12-23")
        self.assertEqual(self._check(max_age_days=180).status, "pass")
        self.assertEqual(self._check(max_age_days=179).status, "fail")

    def test_missing_duplicate_and_hidden(self) -> None:
        self._write(rel=".trash/old.md")
        self.assertEqual(self._check().status, "fail")
        self._write()
        self.assertEqual(self._check().status, "pass")
        self._write(rel="copy.md")
        self.assertEqual(self._check().status, "error")

    def test_missing_vault_is_error(self) -> None:
        self.assertEqual(self._check().status, "error")
        res = vault.check_document("POL-01", "privacy-notice", config={})
        self.assertEqual(res.status, "error")

    def test_unreadable_neighbour_is_ignored(self) -> None:
        self._write()
        (self.vault / "broken.md").write_text("---\nid: [\n---\n", "utf-8")
        (self.vault / "binary.md").write_bytes(b"\xff\xfe\x00")
        self.assertEqual(self._check().status, "pass")

    def test_dispatch_prefers_vault_and_falls_back(self) -> None:
        self._write(status="draft")
        evidence = self.root / "evidence"
        evidence.mkdir()
        for stem in ("privacy-notice", "dsr-log"):
            (evidence / f"{stem}.md").write_text("---\nlast_reviewed: 2026-12-01\n---\n", "utf-8")
        (evidence / vault.CONFIG_FILENAME).write_text(
            f"vault:\n  path: {self.vault}\n  documents:\n    privacy-notice: POL-01\n", "utf-8"
        )
        config = vault.load_config(evidence)

        def status(stem: str) -> str:
            control = {
                "id": "TOM-X",
                "check": "evidence.check_evidence_freshness",
                "params": {"stem": stem, "max_age_days": 36500},
            }
            return run.evaluate_control(control, evidence, {}, {}, config).status

        self.assertEqual(status("privacy-notice"), "fail")
        self.assertEqual(status("dsr-log"), "pass")

    def test_config_absent(self) -> None:
        self.assertEqual(vault.load_config(None), {})
        self.assertEqual(vault.load_config(self.root), {})
        self.assertIsNone(vault.document_for_stem({}, "privacy-notice"))


if __name__ == "__main__":
    unittest.main()
