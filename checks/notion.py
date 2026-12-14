"""Evidence-freshness checks against pages in a Notion workspace.

Reads only two page properties through the Notion API: a review date (default
"Last reviewed") and a status (default "Status"; the value "Template" fails the
check). Page content, titles and URLs are never read into results.

Which page backs which evidence stem is configured outside the repository, in
<evidence-dir>/notion-evidence.yaml:

    notion:
      review_property: Last reviewed   # optional
      status_property: Status          # optional
      pages:
        processing-register: 0123456789abcdef0123456789abcdef
        privacy-notice: https://www.notion.so/...-<page id>

The integration token comes from NOTION_TOKEN or, on macOS, from the login
Keychain item "tom-checks-notion" (see docs/notion-evidence.md).
"""

from __future__ import annotations

import json
import os
import re
import subprocess
import urllib.error
import urllib.request
from datetime import date, datetime, timezone
from pathlib import Path
from typing import Any, Callable, Optional

import yaml

from checks import CheckResult

NOTION_API = "https://api.notion.com/v1/pages/"
NOTION_VERSION = "2022-06-28"
KEYCHAIN_SERVICE = "tom-checks-notion"
CONFIG_FILENAME = "notion-evidence.yaml"
DEFAULT_REVIEW_PROPERTY = "Last reviewed"
DEFAULT_STATUS_PROPERTY = "Status"
TEMPLATE_STATUS = "template"

_ID_TAIL_RE = re.compile(r"([0-9a-fA-F]{32})$")

PageFetcher = Callable[[str, str], dict[str, Any]]


class NotionError(Exception):
    """Sanitised failure reaching or reading the Notion API."""


def load_config(evidence_dir: Optional[Path]) -> dict[str, Any]:
    """Load the local stem -> page mapping; empty dict if absent."""
    if evidence_dir is None:
        return {}
    path = evidence_dir / CONFIG_FILENAME
    if not path.is_file():
        return {}
    data = yaml.safe_load(path.read_text(encoding="utf-8")) or {}
    notion = data.get("notion") if isinstance(data, dict) else None
    return notion if isinstance(notion, dict) else {}


def page_for_stem(config: dict[str, Any], stem: str) -> Optional[str]:
    """Return the normalised page ID mapped to a stem, if any."""
    pages = config.get("pages") or {}
    raw = pages.get(stem) if isinstance(pages, dict) else None
    return normalise_page_id(str(raw)) if raw else None


def normalise_page_id(value: str) -> Optional[str]:
    """Extract a 32-hex page ID from a bare ID, a dashed UUID or a Notion URL."""
    tail = value.strip().split("?")[0].split("#")[0].rstrip("/").rsplit("/", 1)[-1]
    match = _ID_TAIL_RE.search(tail.replace("-", ""))
    return match.group(1).lower() if match else None


def resolve_token() -> Optional[str]:
    """NOTION_TOKEN env var first, then the macOS login Keychain."""
    token = os.environ.get("NOTION_TOKEN", "").strip()
    if token:
        return token
    try:
        proc = subprocess.run(
            ["/usr/bin/security", "find-generic-password", "-s", KEYCHAIN_SERVICE, "-w"],
            capture_output=True,
            text=True,
            timeout=10,
            check=False,
        )
    except (FileNotFoundError, subprocess.TimeoutExpired):
        return None
    token = proc.stdout.strip()
    return token if proc.returncode == 0 and token else None


def fetch_page(page_id: str, token: str, timeout: float = 15.0) -> dict[str, Any]:
    """GET /v1/pages/{id}. Raises NotionError with no response body in it."""
    req = urllib.request.Request(
        NOTION_API + page_id,
        headers={
            "Authorization": f"Bearer {token}",
            "Notion-Version": NOTION_VERSION,
            "Accept": "application/json",
        },
        method="GET",
    )
    try:
        with urllib.request.urlopen(req, timeout=timeout) as resp:
            return json.loads(resp.read().decode("utf-8"))
    except urllib.error.HTTPError as exc:
        hint = {
            401: "token rejected",
            403: "integration lacks access",
            404: "page not found or not shared with the integration",
            429: "rate limited",
        }.get(exc.code, "API error")
        raise NotionError(f"HTTP {exc.code} ({hint})") from None
    except (urllib.error.URLError, TimeoutError, OSError, ValueError) as exc:
        raise NotionError(type(exc).__name__) from None


def _property(page: dict[str, Any], name: str) -> Optional[dict[str, Any]]:
    props = page.get("properties") or {}
    if name in props:
        return props[name]
    lowered = {k.lower(): v for k, v in props.items()}
    return lowered.get(name.lower())


def _review_date(prop: Optional[dict[str, Any]]) -> Optional[date]:
    if not prop:
        return None
    raw: Optional[str] = None
    if prop.get("type") == "date" and prop.get("date"):
        raw = prop["date"].get("start")
    elif prop.get("type") == "formula" and (prop.get("formula") or {}).get("type") == "date":
        raw = ((prop["formula"] or {}).get("date") or {}).get("start")
    if not raw:
        return None
    try:
        return date.fromisoformat(raw[:10])
    except ValueError:
        return None


def _is_template(prop: Optional[dict[str, Any]]) -> bool:
    if not prop:
        return False
    kind = prop.get("type")
    if kind in ("status", "select"):
        value = (prop.get(kind) or {}).get("name", "")
        return str(value).strip().lower() == TEMPLATE_STATUS
    if kind == "checkbox":
        return bool(prop.get("checkbox"))
    return False


def check_page_freshness(
    page_id: str,
    stem: str,
    max_age_days: int = 365,
    config: Optional[dict[str, Any]] = None,
    token: Optional[str] = None,
    fetch: Optional[PageFetcher] = None,
    today: Optional[date] = None,
) -> CheckResult:
    """Verify a Notion evidence page is completed and reviewed recently."""
    config = config or {}
    review_name = str(config.get("review_property") or DEFAULT_REVIEW_PROPERTY)
    status_name = str(config.get("status_property") or DEFAULT_STATUS_PROPERTY)

    token = token or resolve_token()
    if not token:
        return CheckResult(
            status="error",
            method="EXAMINE",
            summary=f"Notion token not configured for '{stem}' (NOTION_TOKEN or Keychain '{KEYCHAIN_SERVICE}').",
        )
    try:
        page = (fetch or fetch_page)(page_id, token)
    except NotionError as exc:
        return CheckResult(
            status="error",
            method="EXAMINE",
            summary=f"Unable to read Notion page for '{stem}': {exc}.",
        )

    if page.get("archived") or page.get("in_trash"):
        return CheckResult(
            status="fail",
            method="EXAMINE",
            summary=f"Notion page for '{stem}' is archived or in trash.",
            details={"stem": stem, "source": "notion"},
        )
    if _is_template(_property(page, status_name)):
        return CheckResult(
            status="fail",
            method="EXAMINE",
            summary=f"Evidence '{stem}' in Notion is still marked as a template.",
            details={"stem": stem, "source": "notion"},
        )

    reviewed = _review_date(_property(page, review_name))
    if reviewed is None:
        return CheckResult(
            status="fail",
            method="EXAMINE",
            summary=f"Evidence '{stem}' in Notion has no '{review_name}' date.",
            details={"stem": stem, "source": "notion"},
        )

    ref_today = today or datetime.now(timezone.utc).date()
    age_days = max((ref_today - reviewed).days, 0)
    details = {"stem": stem, "age_days": age_days, "source": "notion"}
    if age_days <= max_age_days:
        return CheckResult(
            status="pass",
            method="EXAMINE",
            summary=f"Evidence '{stem}' reviewed {age_days} day(s) ago ({reviewed.isoformat()}, via Notion).",
            details=details,
        )
    return CheckResult(
        status="fail",
        method="EXAMINE",
        summary=(
            f"Evidence '{stem}' is stale: {age_days} day(s) old "
            f"(last reviewed {reviewed.isoformat()} in Notion, limit {max_age_days} days)."
        ),
        details=details,
    )
