"""Evidence checks against documents in a local docs-as-code vault.

A vault is a folder of Markdown documents (for example a private Git repository
opened in Obsidian) whose frontmatter carries `id`, `status`, `approved_on` and
`next_review`. Only those four fields are used; the text, titles and paths of
documents are never written into results.

Which document backs which evidence stem is configured outside the repository,
in <evidence-dir>/vault-evidence.yaml:

    vault:
      path: ~/vaults/GRC
      documents:
        processing-register: REC-01
        privacy-notice: POL-01

See docs/vault-evidence.md.
"""

from __future__ import annotations

from datetime import date, datetime, timezone
from pathlib import Path
from typing import Any, Optional

import yaml

from checks import CheckResult
from checks.evidence import _coerce_date

CONFIG_FILENAME = "vault-evidence.yaml"
APPROVED_STATUS = "approved"


def load_config(evidence_dir: Optional[Path]) -> dict[str, Any]:
    """Load the local stem -> document ID mapping; empty dict if absent."""
    if evidence_dir is None:
        return {}
    path = evidence_dir / CONFIG_FILENAME
    if not path.is_file():
        return {}
    data = yaml.safe_load(path.read_text(encoding="utf-8")) or {}
    vault = data.get("vault") if isinstance(data, dict) else None
    return vault if isinstance(vault, dict) else {}


def document_for_stem(config: dict[str, Any], stem: str) -> Optional[str]:
    """Return the document ID mapped to a stem, if any."""
    documents = config.get("documents") or {}
    raw = documents.get(stem) if isinstance(documents, dict) else None
    return str(raw).strip() if raw else None


def _frontmatter(path: Path) -> Optional[dict[str, Any]]:
    """Parse the frontmatter block; None if absent or unreadable."""
    try:
        lines = path.read_text(encoding="utf-8").splitlines()
    except (OSError, UnicodeDecodeError):
        return None
    if not lines or lines[0].strip() != "---":
        return None
    for end, line in enumerate(lines[1:], start=1):
        if line.strip() == "---":
            try:
                data = yaml.safe_load("\n".join(lines[1:end]))
            except yaml.YAMLError:
                return None
            return data if isinstance(data, dict) else None
    return None


def find_documents(vault_dir: Path, doc_id: str) -> list[dict[str, Any]]:
    """Return the frontmatter of every document with this ID.

    Hidden folders (.git, .obsidian, .trash) are skipped.
    """
    found = []
    for path in sorted(vault_dir.rglob("*.md")):
        if any(part.startswith(".") for part in path.relative_to(vault_dir).parts):
            continue
        meta = _frontmatter(path)
        if meta and str(meta.get("id", "")).strip() == doc_id:
            found.append(meta)
    return found


def check_document(
    doc_id: str,
    stem: str,
    max_age_days: int = 365,
    config: Optional[dict[str, Any]] = None,
    today: Optional[date] = None,
) -> CheckResult:
    """Verify a vault document is approved, recently approved and not overdue."""

    def result(status: str, text: str, **details: Any) -> CheckResult:
        return CheckResult(
            status=status,
            method="EXAMINE",
            summary=f"Evidence '{stem}' ({doc_id}) {text}",
            details={"stem": stem, "source": "vault", **details},
        )

    raw_path = (config or {}).get("path")
    vault_dir = Path(str(raw_path)).expanduser() if raw_path else None
    if vault_dir is None or not vault_dir.is_dir():
        return result("error", "cannot be read: vault folder not configured or missing.")

    matches = find_documents(vault_dir, doc_id)
    if not matches:
        return result("fail", "was not found in the vault.")
    if len(matches) > 1:
        return result("error", f"is ambiguous: {len(matches)} vault documents share this ID.")

    meta = matches[0]
    status = str(meta.get("status") or "missing").strip().lower()
    if status != APPROVED_STATUS:
        return result("fail", f"is not approved (status: {status}).")

    approved = _coerce_date(meta.get("approved_on"))
    if approved is None:
        return result("fail", "has no valid 'approved_on' date.")
    next_review = _coerce_date(meta.get("next_review"))
    if next_review is None:
        return result("fail", "has no valid 'next_review' date.")

    ref_today = today or datetime.now(timezone.utc).date()
    age_days = (ref_today - approved).days
    # One day of tolerance: the local date can be ahead of the UTC date.
    if age_days < -1:
        return result("fail", f"has an approval date in the future ({approved.isoformat()}).")
    age_days = max(age_days, 0)

    if next_review < ref_today:
        return result(
            "fail", f"is overdue for review since {next_review.isoformat()}.", age_days=age_days
        )
    if age_days > max_age_days:
        return result(
            "fail",
            f"is stale: approved {age_days} day(s) ago ({approved.isoformat()}, "
            f"limit {max_age_days} days).",
            age_days=age_days,
        )
    return result(
        "pass",
        f"approved {age_days} day(s) ago ({approved.isoformat()}), "
        f"next review {next_review.isoformat()}.",
        age_days=age_days,
    )
