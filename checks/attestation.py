"""Manual attestation checks with configurable expiry."""

from __future__ import annotations

from datetime import date, datetime, timezone
from pathlib import Path
from typing import Any, Optional

import yaml

from checks import CheckResult


def load_attestations(attestations_path: Optional[Path]) -> dict[str, dict[str, Any]]:
    """Load manual attestations keyed by control ID from a local YAML file."""
    if attestations_path is None or not attestations_path.is_file():
        return {}
    data = yaml.safe_load(attestations_path.read_text(encoding="utf-8")) or {}
    raw_items = data.get("attestations", {})
    if isinstance(raw_items, dict):
        return {str(k): v for k, v in raw_items.items() if isinstance(v, dict)}
    return {}


def check_attestation(
    control_id: str,
    attestations: dict[str, dict[str, Any]],
    max_age_days: int = 365,
    today: Optional[date] = None,
) -> CheckResult:
    """Return pass if a valid non-expired attestation exists, else attestation_due."""
    record = attestations.get(control_id)
    if not record or "attested_date" not in record:
        return CheckResult(
            status="attestation_due",
            method="INTERVIEW",
            summary=f"Manual attestation due for {control_id} (no record found).",
        )

    raw_date = record["attested_date"]
    if isinstance(raw_date, datetime):
        attested_date = raw_date.date()
    elif isinstance(raw_date, date):
        attested_date = raw_date
    else:
        try:
            attested_date = date.fromisoformat(str(raw_date).strip()[:10])
        except ValueError:
            return CheckResult(
                status="attestation_due",
                method="INTERVIEW",
                summary=f"Invalid attested_date for {control_id}; re-attestation required.",
            )

    ref_today = today or datetime.now(timezone.utc).date()
    age_days = max((ref_today - attested_date).days, 0)
    note = str(record.get("method", "manual review")).strip()

    if age_days <= max_age_days:
        return CheckResult(
            status="pass",
            method="INTERVIEW",
            summary=(
                f"Attested {age_days} day(s) ago ({attested_date.isoformat()}): {note}."
            ),
            details={"age_days": age_days, "attested_date": attested_date.isoformat()},
        )

    return CheckResult(
        status="attestation_due",
        method="INTERVIEW",
        summary=(
            f"Attestation expired: {age_days} day(s) old "
            f"(attested {attested_date.isoformat()}, limit {max_age_days} days)."
        ),
        details={"age_days": age_days, "attested_date": attested_date.isoformat()},
    )
