"""Phase 2 placeholder for Google Drive API compliance checks."""

from __future__ import annotations

from checks import CheckResult


def check_public_links() -> CheckResult:
    """Placeholder for Phase 2 Google Drive 'anyone with the link' scan."""
    return CheckResult(
        status="error",
        method="TEST",
        summary="Phase 2 check not yet enabled (requires Google Drive API setup).",
    )


def check_retention() -> CheckResult:
    """Placeholder for Phase 2 Google Drive retention-period scan."""
    return CheckResult(
        status="error",
        method="TEST",
        summary="Phase 2 check not yet enabled (requires Google Drive API setup).",
    )
