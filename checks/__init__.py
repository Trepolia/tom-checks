"""Check modules and shared result model for GDPR TOM assessments."""

from __future__ import annotations

from dataclasses import dataclass, field
from datetime import datetime, timezone
from typing import Any, Literal

CheckStatus = Literal["pass", "fail", "attestation_due", "error"]
OscalMethod = Literal["TEST", "EXAMINE", "INTERVIEW"]


def utc_now_iso() -> str:
    """Return current UTC time formatted as ISO-8601 with Z suffix."""
    return datetime.now(timezone.utc).strftime("%Y-%m-%dT%H:%M:%SZ")


@dataclass
class CheckResult:
    """Standardised, sanitized output returned by every TOM check."""

    status: CheckStatus
    summary: str
    method: OscalMethod
    timestamp: str = field(default_factory=utc_now_iso)
    details: dict[str, Any] = field(default_factory=dict)
