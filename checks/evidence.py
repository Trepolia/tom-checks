"""Organisational evidence-freshness checks against a local evidence folder.

Never stores absolute local paths or file contents in emitted results—only the
logical document stem, review date, and age in days.
"""

from __future__ import annotations

from datetime import date, datetime, timezone
from pathlib import Path
from typing import Optional

import yaml

from checks import CheckResult

SUPPORTED_EXTENSIONS = (".md", ".yaml", ".yml", ".csv", ".pdf", ".txt")


def _find_evidence_file(evidence_dir: Path, stem: str) -> Optional[Path]:
    """Find the first matching file in evidence_dir for the given stem."""
    if not evidence_dir.exists() or not evidence_dir.is_dir():
        return None
    for ext in SUPPORTED_EXTENSIONS:
        candidate = evidence_dir / f"{stem}{ext}"
        if candidate.is_file():
            return candidate
    return None


def _parse_review_date(path: Path) -> tuple[date, str]:
    """Return (review_date, source) using frontmatter/YAML first, then file mtime."""
    suffix = path.suffix.lower()
    if suffix in (".md", ".yaml", ".yml"):
        raw = _read_frontmatter_or_yaml(path)
        if raw and "last_reviewed" in raw:
            parsed = _coerce_date(raw["last_reviewed"])
            if parsed is not None:
                return parsed, "metadata"

    mtime = datetime.fromtimestamp(path.stat().st_mtime, tz=timezone.utc).date()
    return mtime, "mtime"


def _read_frontmatter_or_yaml(path: Path) -> Optional[dict]:
    """Parse YAML frontmatter from Markdown or top-level keys from YAML files."""
    try:
        text = path.read_text(encoding="utf-8")
    except OSError:
        return None

    if path.suffix.lower() in (".yaml", ".yml"):
        data = yaml.safe_load(text)
        return data if isinstance(data, dict) else None

    if text.startswith("---"):
        parts = text.split("---", 2)
        if len(parts) >= 3:
            data = yaml.safe_load(parts[1])
            return data if isinstance(data, dict) else None
    return None


def _is_unfilled_template(path: Path) -> bool:
    """True if Markdown/YAML metadata still marks the file as a template.

    Starter templates carry `status: template` so that copying them into the
    evidence folder cannot make a control pass before the content is written.
    """
    if path.suffix.lower() not in (".md", ".yaml", ".yml"):
        return False
    raw = _read_frontmatter_or_yaml(path)
    return bool(raw) and str(raw.get("status", "")).strip().lower() == "template"


def _coerce_date(value: object) -> Optional[date]:
    """Convert a YAML date or ISO string into a datetime.date."""
    if isinstance(value, datetime):
        return value.date()
    if isinstance(value, date):
        return value
    if isinstance(value, str):
        try:
            return date.fromisoformat(value.strip()[:10])
        except ValueError:
            return None
    return None


def check_evidence_freshness(
    evidence_dir: Optional[Path],
    stem: str,
    max_age_days: int = 365,
    today: Optional[date] = None,
) -> CheckResult:
    """Verify an organisational evidence document exists and was recently reviewed."""
    if evidence_dir is None or not evidence_dir.exists():
        return CheckResult(
            status="fail",
            method="EXAMINE",
            summary=f"Local evidence folder not configured or missing (expected '{stem}.*').",
        )

    matched = _find_evidence_file(evidence_dir, stem)
    if matched is None:
        return CheckResult(
            status="fail",
            method="EXAMINE",
            summary=f"Missing evidence file for '{stem}'.",
        )

    if _is_unfilled_template(matched):
        return CheckResult(
            status="fail",
            method="EXAMINE",
            summary=(
                f"Evidence '{stem}' is still an unfilled template "
                "(remove 'status: template' once completed)."
            ),
            details={"stem": stem},
        )

    review_date, source = _parse_review_date(matched)
    ref_today = today or datetime.now(timezone.utc).date()
    age_days = max((ref_today - review_date).days, 0)

    if age_days <= max_age_days:
        return CheckResult(
            status="pass",
            method="EXAMINE",
            summary=(
                f"Evidence '{stem}' reviewed {age_days} day(s) ago "
                f"({review_date.isoformat()}, via {source})."
            ),
            details={"stem": stem, "age_days": age_days, "source": source},
        )

    return CheckResult(
        status="fail",
        method="EXAMINE",
        summary=(
            f"Evidence '{stem}' is stale: {age_days} day(s) old "
            f"(last reviewed {review_date.isoformat()}, limit {max_age_days} days)."
        ),
        details={"stem": stem, "age_days": age_days, "source": source},
    )
