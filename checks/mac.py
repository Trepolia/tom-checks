"""Automated macOS technical baseline checks.

Each function executes a single read-only macOS CLI command and returns a
sanitized CheckResult with no hostnames, serials, usernames, or volume names.
"""

from __future__ import annotations

import re
import subprocess
from datetime import datetime, timezone
from typing import Sequence

from checks import CheckResult

FDESETUP_BIN = "/usr/bin/fdesetup"
SOCKETFILTERFW_BIN = "/usr/libexec/ApplicationFirewall/socketfilterfw"
SOFTWAREUPDATE_BIN = "/usr/sbin/softwareupdate"
TMUTIL_BIN = "/usr/bin/tmutil"

_TM_DATE_RE = re.compile(r"(\d{4}-\d{2}-\d{2}-\d{6})")


def _run_cmd(cmd: Sequence[str], timeout: int = 10) -> subprocess.CompletedProcess[str]:
    """Run a local system command with capture_output and timeout."""
    return subprocess.run(
        list(cmd),
        capture_output=True,
        text=True,
        timeout=timeout,
        check=False,
    )


def check_filevault() -> CheckResult:
    """Verify FileVault full-disk encryption is enabled."""
    try:
        proc = _run_cmd([FDESETUP_BIN, "status"])
    except (FileNotFoundError, subprocess.TimeoutExpired) as exc:
        return CheckResult(
            status="error",
            method="TEST",
            summary=f"Unable to run fdesetup: {type(exc).__name__}.",
        )

    output = f"{proc.stdout}\n{proc.stderr}".strip()
    if "FileVault is On." in output:
        return CheckResult(
            status="pass",
            method="TEST",
            summary="FileVault full-disk encryption is On.",
        )
    if "FileVault is Off." in output:
        return CheckResult(
            status="fail",
            method="TEST",
            summary="FileVault full-disk encryption is Off.",
        )
    return CheckResult(
        status="error",
        method="TEST",
        summary=f"Unexpected fdesetup exit code {proc.returncode}.",
    )


def check_firewall() -> CheckResult:
    """Verify the macOS Application Firewall global state is enabled."""
    try:
        proc = _run_cmd([SOCKETFILTERFW_BIN, "--getglobalstate"])
    except (FileNotFoundError, subprocess.TimeoutExpired) as exc:
        return CheckResult(
            status="error",
            method="TEST",
            summary=f"Unable to run socketfilterfw: {type(exc).__name__}.",
        )

    output = f"{proc.stdout}\n{proc.stderr}".lower()
    if "enabled" in output or "state = 1" in output:
        return CheckResult(
            status="pass",
            method="TEST",
            summary="macOS Application Firewall is enabled.",
        )
    if "disabled" in output or "state = 0" in output:
        return CheckResult(
            status="fail",
            method="TEST",
            summary="macOS Application Firewall is disabled.",
        )
    return CheckResult(
        status="error",
        method="TEST",
        summary=f"Unexpected socketfilterfw exit code {proc.returncode}.",
    )


def check_os_updates(timeout: int = 25) -> CheckResult:
    """Check whether macOS reports any pending software updates."""
    try:
        proc = _run_cmd([SOFTWAREUPDATE_BIN, "-l"], timeout=timeout)
    except FileNotFoundError:
        return CheckResult(
            status="error",
            method="TEST",
            summary="softwareupdate binary not found (non-macOS host).",
        )
    except subprocess.TimeoutExpired:
        return CheckResult(
            status="error",
            method="TEST",
            summary="softwareupdate timed out checking Apple update catalog.",
        )

    combined = f"{proc.stdout}\n{proc.stderr}"
    if "No new software available." in combined:
        return CheckResult(
            status="pass",
            method="TEST",
            summary="No pending macOS software updates.",
        )

    if proc.returncode != 0:
        return CheckResult(
            status="error",
            method="TEST",
            summary=f"softwareupdate failed with exit code {proc.returncode} (offline or catalog unreachable).",
        )

    pending = [
        line for line in combined.splitlines()
        if line.strip().startswith("* ") or line.strip().startswith("Title:")
    ]
    count = len(pending)
    if count > 0:
        return CheckResult(
            status="fail",
            method="TEST",
            summary=f"{count} pending macOS update(s) available.",
            details={"pending_count": count},
        )

    return CheckResult(
        status="error",
        method="TEST",
        summary="Could not determine macOS update status from command output.",
    )


def check_timemachine(max_age_days: int = 7) -> CheckResult:
    """Verify a Time Machine backup exists within max_age_days."""
    try:
        proc = _run_cmd([TMUTIL_BIN, "latestbackup"])
    except (FileNotFoundError, subprocess.TimeoutExpired) as exc:
        return CheckResult(
            status="error",
            method="TEST",
            summary=f"Unable to run tmutil: {type(exc).__name__}.",
        )

    combined = f"{proc.stdout}\n{proc.stderr}".strip()
    if proc.returncode != 0 or not proc.stdout.strip():
        return CheckResult(
            status="fail",
            method="TEST",
            summary="No recent Time Machine backup found (destination unmounted or unconfigured).",
        )

    match = _TM_DATE_RE.search(combined)
    if not match:
        return CheckResult(
            status="error",
            method="TEST",
            summary="Time Machine backup path did not contain a parseable timestamp.",
        )

    backup_dt = datetime.strptime(match.group(1), "%Y-%m-%d-%H%M%S").replace(
        tzinfo=timezone.utc
    )
    age_days = (datetime.now(timezone.utc) - backup_dt).days
    age_days = max(age_days, 0)
    backup_date = backup_dt.strftime("%Y-%m-%d")

    if age_days <= max_age_days:
        return CheckResult(
            status="pass",
            method="TEST",
            summary=f"Latest Time Machine backup is {age_days} day(s) old ({backup_date}).",
            details={"age_days": age_days, "backup_date": backup_date},
        )
    return CheckResult(
        status="fail",
        method="TEST",
        summary=f"Latest Time Machine backup is {age_days} day(s) old (threshold: {max_age_days} days).",
        details={"age_days": age_days, "backup_date": backup_date},
    )
