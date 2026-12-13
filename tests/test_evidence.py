"""Unit tests for organisational evidence-freshness and attestation checks."""

from __future__ import annotations

import os
import tempfile
import unittest
from datetime import date, datetime, timedelta, timezone
from pathlib import Path

from checks import attestation, evidence


class TestEvidenceAndAttestation(unittest.TestCase):
    def test_evidence_frontmatter_fresh_passes(self) -> None:
        with tempfile.TemporaryDirectory() as tmp:
            ev_dir = Path(tmp)
            (ev_dir / "processing-register.md").write_text(
                "---\nlast_reviewed: 2026-11-01\n---\n# RoPA\n",
                encoding="utf-8",
            )
            res = evidence.check_evidence_freshness(
                ev_dir, "processing-register", max_age_days=365, today=date(2026, 12, 11)
            )
        self.assertEqual(res.status, "pass")
        self.assertEqual(res.details["source"], "metadata")

    def test_evidence_frontmatter_stale_fails(self) -> None:
        with tempfile.TemporaryDirectory() as tmp:
            ev_dir = Path(tmp)
            (ev_dir / "breach-log.md").write_text(
                "---\nlast_reviewed: 2025-01-01\n---\n# Breach Log\n",
                encoding="utf-8",
            )
            res = evidence.check_evidence_freshness(
                ev_dir, "breach-log", max_age_days=365, today=date(2026, 12, 11)
            )
        self.assertEqual(res.status, "fail")
        self.assertIn("stale", res.summary)

    def test_evidence_missing_file_fails(self) -> None:
        with tempfile.TemporaryDirectory() as tmp:
            res = evidence.check_evidence_freshness(
                Path(tmp), "privacy-notice", max_age_days=365, today=date(2026, 12, 11)
            )
        self.assertEqual(res.status, "fail")
        self.assertIn("Missing", res.summary)

    def test_evidence_mtime_fallback_for_csv(self) -> None:
        with tempfile.TemporaryDirectory() as tmp:
            csv_path = Path(tmp) / "processor-dpa-list.csv"
            csv_path.write_text("processor,dpa_signed\n", encoding="utf-8")
            old_ts = (datetime(2025, 1, 1, tzinfo=timezone.utc)).timestamp()
            os.utime(csv_path, (old_ts, old_ts))
            res = evidence.check_evidence_freshness(
                Path(tmp), "processor-dpa-list", max_age_days=365, today=date(2026, 12, 11)
            )
        self.assertEqual(res.status, "fail")
        self.assertEqual(res.details["source"], "mtime")

    def test_attestation_valid_and_expired(self) -> None:
        with tempfile.TemporaryDirectory() as tmp:
            att_file = Path(tmp) / "attestations.yaml"
            att_file.write_text(
                "attestations:\n"
                "  TOM-11:\n"
                "    attested_date: 2026-10-01\n"
                "    method: Verified Google Workspace 2SV\n"
                "  TOM-12:\n"
                "    attested_date: 2025-01-01\n"
                "    method: Password manager audit\n",
                encoding="utf-8",
            )
            loaded = attestation.load_attestations(att_file)
            res_ok = attestation.check_attestation(
                "TOM-11", loaded, max_age_days=180, today=date(2026, 12, 11)
            )
            res_due = attestation.check_attestation(
                "TOM-12", loaded, max_age_days=365, today=date(2026, 12, 11)
            )
            res_missing = attestation.check_attestation(
                "TOM-13", loaded, max_age_days=365, today=date(2026, 12, 11)
            )
        self.assertEqual(res_ok.status, "pass")
        self.assertEqual(res_due.status, "attestation_due")
        self.assertEqual(res_missing.status, "attestation_due")


if __name__ == "__main__":
    unittest.main()
