"""Unit tests for macOS technical checks."""

from __future__ import annotations

import subprocess
import unittest
from datetime import datetime, timedelta, timezone
from unittest.mock import patch

from checks import mac


def _completed(stdout: str = "", stderr: str = "", returncode: int = 0) -> subprocess.CompletedProcess[str]:
    return subprocess.CompletedProcess(
        args=["cmd"], returncode=returncode, stdout=stdout, stderr=stderr
    )


class TestMacChecks(unittest.TestCase):
    def test_filevault_on_passes(self) -> None:
        with patch("checks.mac.subprocess.run", return_value=_completed("FileVault is On.\n")):
            res = mac.check_filevault()
        self.assertEqual(res.status, "pass")
        self.assertEqual(res.method, "TEST")

    def test_filevault_off_fails(self) -> None:
        with patch("checks.mac.subprocess.run", return_value=_completed("FileVault is Off.\n")):
            res = mac.check_filevault()
        self.assertEqual(res.status, "fail")

    def test_firewall_enabled_passes(self) -> None:
        with patch(
            "checks.mac.subprocess.run",
            return_value=_completed("Firewall is enabled. (State = 1)\n"),
        ):
            res = mac.check_firewall()
        self.assertEqual(res.status, "pass")

    def test_firewall_disabled_fails(self) -> None:
        with patch(
            "checks.mac.subprocess.run",
            return_value=_completed("Firewall is disabled. (State = 0)\n"),
        ):
            res = mac.check_firewall()
        self.assertEqual(res.status, "fail")

    def test_os_updates_none_passes(self) -> None:
        with patch(
            "checks.mac.subprocess.run",
            return_value=_completed(stderr="No new software available.\n"),
        ):
            res = mac.check_os_updates()
        self.assertEqual(res.status, "pass")

    def test_os_updates_pending_fails_with_count(self) -> None:
        sample_out = (
            "Software Update found the following new or updated software:\n"
            "* Label: macOS Sequoia 15.2-24C101\n"
            "* Label: Safari18.2SonomaAuto-18.2\n"
        )
        with patch("checks.mac.subprocess.run", return_value=_completed(stdout=sample_out)):
            res = mac.check_os_updates()
        self.assertEqual(res.status, "fail")
        self.assertEqual(res.details["pending_count"], 2)

    def test_os_updates_timeout_returns_error(self) -> None:
        with patch(
            "checks.mac.subprocess.run",
            side_effect=subprocess.TimeoutExpired(cmd="softwareupdate", timeout=25),
        ):
            res = mac.check_os_updates()
        self.assertEqual(res.status, "error")

    def test_timemachine_recent_passes_and_sanitizes_path(self) -> None:
        recent = (datetime.now(timezone.utc) - timedelta(days=2)).strftime("%Y-%m-%d-%H%M%S")
        raw_path = f"/Volumes/SecretClientDrive/Backups.backupdb/Tetianas-MacBook/{recent}\n"
        with patch("checks.mac.subprocess.run", return_value=_completed(stdout=raw_path)):
            res = mac.check_timemachine(max_age_days=7)
        self.assertEqual(res.status, "pass")
        self.assertNotIn("SecretClientDrive", res.summary)
        self.assertNotIn("Tetianas-MacBook", res.summary)

    def test_timemachine_stale_fails(self) -> None:
        old = (datetime.now(timezone.utc) - timedelta(days=20)).strftime("%Y-%m-%d-%H%M%S")
        with patch(
            "checks.mac.subprocess.run",
            return_value=_completed(stdout=f"/Volumes/TM/{old}.backup\n"),
        ):
            res = mac.check_timemachine(max_age_days=7)
        self.assertEqual(res.status, "fail")


if __name__ == "__main__":
    unittest.main()
