#!/usr/bin/env python3
"""Run GDPR TOM checks and emit OSCAL assessment-results JSON + HTML dashboard."""

from __future__ import annotations

import argparse
import json
import os
from pathlib import Path
from typing import Any, Optional

import yaml

from checks import CheckResult, attestation, evidence, gdrive, mac, notion, utc_now_iso, vault, web
from oscal.exporter import build_oscal_assessment_results
from report.dashboard import render_dashboard_html

ROOT_DIR = Path(__file__).resolve().parent
DEFAULT_CATALOG = ROOT_DIR / "controls" / "tom-catalog.yaml"
PROFILES_DIR = ROOT_DIR / "controls" / "profiles"


def load_catalog(catalog_path: Path) -> tuple[dict[str, Any], list[dict[str, Any]]]:
    """Load catalog metadata and control definitions from YAML."""
    data = yaml.safe_load(catalog_path.read_text(encoding="utf-8")) or {}
    return data.get("metadata", {}), data.get("controls", [])


def load_profile(profile_arg: str) -> dict[str, Any]:
    """Load a profile by name (controls/profiles/<name>.yaml) or by file path."""
    candidate = Path(profile_arg).expanduser()
    if not candidate.is_file():
        candidate = PROFILES_DIR / f"{profile_arg}.yaml"
    if not candidate.is_file():
        raise SystemExit(f"Profile not found: {profile_arg}")
    data = yaml.safe_load(candidate.read_text(encoding="utf-8")) or {}
    if not isinstance(data.get("include"), list) or not data["include"]:
        raise SystemExit(f"Profile '{profile_arg}' has no 'include' list.")
    return data


def apply_profile(
    meta: dict[str, Any],
    controls: list[dict[str, Any]],
    profile: dict[str, Any],
) -> tuple[dict[str, Any], list[dict[str, Any]]]:
    """Keep only the profile's controls (catalog order) and relabel metadata.

    A profile selects controls; it cannot switch on a control the catalog
    disables, because disabled controls have no working check yet.
    """
    wanted = [str(cid) for cid in profile["include"]]
    known = {str(c.get("id")) for c in controls}
    unknown = sorted(set(wanted) - known)
    if unknown:
        raise SystemExit(f"Profile lists unknown control IDs: {', '.join(unknown)}")
    overrides = profile.get("overrides") or {}
    selected = []
    for ctrl in controls:
        cid = str(ctrl.get("id"))
        if cid not in set(wanted):
            continue
        override = overrides.get(cid) or {}
        if override.get("params"):
            ctrl = dict(ctrl)
            ctrl["params"] = {**(ctrl.get("params") or {}), **override["params"]}
        selected.append(ctrl)
    new_meta = dict(meta)
    new_meta["profile"] = profile.get("profile", new_meta.get("profile"))
    if profile.get("title"):
        new_meta["title"] = profile["title"]
    if profile.get("version"):
        new_meta["version"] = profile["version"]
    return new_meta, selected


def evaluate_control(
    control: dict[str, Any],
    evidence_dir: Optional[Path],
    attestations: dict[str, dict[str, Any]],
    notion_config: Optional[dict[str, Any]] = None,
    vault_config: Optional[dict[str, Any]] = None,
) -> CheckResult:
    """Dispatch a single catalog control to its check function."""
    check_name = control.get("check", "")
    params = control.get("params", {}) or {}

    if check_name == "mac.check_filevault":
        return mac.check_filevault()
    if check_name == "mac.check_firewall":
        return mac.check_firewall()
    if check_name == "mac.check_os_updates":
        return mac.check_os_updates()
    if check_name == "mac.check_timemachine":
        return mac.check_timemachine(max_age_days=int(params.get("max_age_days", 7)))
    if check_name == "evidence.check_evidence_freshness":
        doc_id = vault.document_for_stem(vault_config or {}, str(params["stem"]))
        if doc_id:
            return vault.check_document(
                doc_id=doc_id,
                stem=str(params["stem"]),
                max_age_days=int(params.get("max_age_days", 365)),
                config=vault_config,
            )
        page_id = notion.page_for_stem(notion_config or {}, str(params["stem"]))
        if page_id:
            return notion.check_page_freshness(
                page_id=page_id,
                stem=str(params["stem"]),
                max_age_days=int(params.get("max_age_days", 365)),
                config=notion_config,
            )
        return evidence.check_evidence_freshness(
            evidence_dir=evidence_dir,
            stem=str(params["stem"]),
            max_age_days=int(params.get("max_age_days", 365)),
        )
    if check_name == "attestation.check_attestation":
        return attestation.check_attestation(
            control_id=str(control["id"]),
            attestations=attestations,
            max_age_days=int(params.get("max_age_days", 365)),
        )
    if check_name == "web.check_site_tls":
        return web.check_site_tls(
            host=params.get("host"),
            min_days_valid=int(params.get("min_days_valid", 14)),
        )
    if check_name == "gdrive.check_public_links":
        return gdrive.check_public_links()
    if check_name == "gdrive.check_retention":
        return gdrive.check_retention()

    return CheckResult(
        status="error",
        method="TEST",
        summary=f"Unknown check identifier '{check_name}'.",
    )


def build_sample_evaluations(
    controls: list[dict[str, Any]],
    ref_time: str,
) -> list[tuple[dict[str, Any], CheckResult]]:
    """Generate anonymised synthetic evaluations for GitHub sample output."""
    sample_map: dict[str, CheckResult] = {
        "TOM-01": CheckResult(
            status="pass",
            method="TEST",
            timestamp=ref_time,
            summary="FileVault full-disk encryption is On.",
        ),
        "TOM-02": CheckResult(
            status="pass",
            method="TEST",
            timestamp=ref_time,
            summary="macOS Application Firewall is enabled.",
        ),
        "TOM-03": CheckResult(
            status="pass",
            method="TEST",
            timestamp=ref_time,
            summary="No pending macOS software updates.",
        ),
        "TOM-04": CheckResult(
            status="pass",
            method="TEST",
            timestamp=ref_time,
            summary="Latest Time Machine backup is 2 day(s) old (2026-12-09).",
        ),
        "TOM-05": CheckResult(
            status="pass",
            method="EXAMINE",
            timestamp=ref_time,
            summary="Evidence 'processing-register' reviewed 45 day(s) ago (2026-10-27, via metadata).",
        ),
        "TOM-06": CheckResult(
            status="pass",
            method="EXAMINE",
            timestamp=ref_time,
            summary="Evidence 'privacy-notice' reviewed 45 day(s) ago (2026-10-27, via metadata).",
        ),
        "TOM-07": CheckResult(
            status="pass",
            method="EXAMINE",
            timestamp=ref_time,
            summary="Evidence 'retention-schedule' reviewed 120 day(s) ago (2026-08-13, via metadata).",
        ),
        "TOM-08": CheckResult(
            status="fail",
            method="EXAMINE",
            timestamp=ref_time,
            summary="Evidence 'processor-dpa-list' is stale: 390 day(s) old (last reviewed 2025-11-16, limit 365 days).",
        ),
        "TOM-09": CheckResult(
            status="pass",
            method="EXAMINE",
            timestamp=ref_time,
            summary="Evidence 'breach-log' reviewed 30 day(s) ago (2026-11-11, via metadata).",
        ),
        "TOM-10": CheckResult(
            status="pass",
            method="EXAMINE",
            timestamp=ref_time,
            summary="Evidence 'dpia-dpo-decision' reviewed 90 day(s) ago (2026-09-12, via metadata).",
        ),
        "TOM-11": CheckResult(
            status="attestation_due",
            method="INTERVIEW",
            timestamp=ref_time,
            summary="Attestation expired: 210 day(s) old (attested 2026-05-15, limit 180 days).",
        ),
        "TOM-12": CheckResult(
            status="pass",
            method="INTERVIEW",
            timestamp=ref_time,
            summary="Attested 60 day(s) ago (2026-10-12): Password manager vault audit.",
        ),
        "TOM-13": CheckResult(
            status="pass",
            method="INTERVIEW",
            timestamp=ref_time,
            summary="Attested 60 day(s) ago (2026-10-12): Screen lock timeout <= 5 min verified.",
        ),
        "TOM-16": CheckResult(
            status="pass",
            method="INTERVIEW",
            timestamp=ref_time,
            summary="Attested 60 day(s) ago (2026-10-12): Locked office & backup drive safe verified.",
        ),
        "TOM-17": CheckResult(
            status="pass",
            method="INTERVIEW",
            timestamp=ref_time,
            summary="Attested 60 day(s) ago (2026-10-12): Router firewall and guest VLAN segregation verified.",
        ),
        "TOM-18": CheckResult(
            status="pass",
            method="EXAMINE",
            timestamp=ref_time,
            summary="Evidence 'authorisation-register' reviewed 30 day(s) ago (2026-11-11, via metadata).",
        ),
        "TOM-19": CheckResult(
            status="pass",
            method="INTERVIEW",
            timestamp=ref_time,
            summary="Attested 45 day(s) ago (2026-10-27): Least-privilege roles & semi-annual access review.",
        ),
        "TOM-20": CheckResult(
            status="pass",
            method="INTERVIEW",
            timestamp=ref_time,
            summary="Attested 45 day(s) ago (2026-10-27): System access and authentication logfiles verified.",
        ),
        "TOM-21": CheckResult(
            status="pass",
            method="EXAMINE",
            timestamp=ref_time,
            summary="Evidence 'patch-management' reviewed 45 day(s) ago (2026-10-27, via metadata).",
        ),
        "TOM-22": CheckResult(
            status="pass",
            method="INTERVIEW",
            timestamp=ref_time,
            summary="Attested 20 day(s) ago (2026-11-21): Browsers, apps, and XProtect signatures current.",
        ),
        "TOM-23": CheckResult(
            status="pass",
            method="EXAMINE",
            timestamp=ref_time,
            summary="Evidence 'backup-restore-test' reviewed 40 day(s) ago (2026-11-01, via metadata).",
        ),
        "TOM-24": CheckResult(
            status="pass",
            method="EXAMINE",
            timestamp=ref_time,
            summary="Evidence 'redundancy-assessment' reviewed 90 day(s) ago (2026-09-12, via metadata).",
        ),
        "TOM-26": CheckResult(
            status="pass",
            method="INTERVIEW",
            timestamp=ref_time,
            summary="Attested 60 day(s) ago (2026-10-12): TLS/HTTPS and encrypted archive transfers verified.",
        ),
        "TOM-27": CheckResult(
            status="pass",
            method="INTERVIEW",
            timestamp=ref_time,
            summary="Attested 60 day(s) ago (2026-10-12): Keyed HMAC-SHA256 pseudonymisation policy verified.",
        ),
        "TOM-28": CheckResult(
            status="pass",
            method="EXAMINE",
            timestamp=ref_time,
            summary="Evidence 'privacy-by-design-architecture' reviewed 90 day(s) ago (2026-09-12, via metadata).",
        ),
        "TOM-29": CheckResult(
            status="pass",
            method="EXAMINE",
            timestamp=ref_time,
            summary="Evidence 'ai-tool-allowlist' reviewed 30 day(s) ago (2026-11-11, via metadata).",
        ),
        "TOM-30": CheckResult(
            status="pass",
            method="INTERVIEW",
            timestamp=ref_time,
            summary="Attested 30 day(s) ago (2026-11-11): Pre-AI PII pseudonymisation/anonymisation verified.",
        ),
        "TOM-33": CheckResult(
            status="pass",
            method="EXAMINE",
            timestamp=ref_time,
            summary="Evidence 'dsr-log' reviewed 30 day(s) ago (2026-11-11, via metadata).",
        ),
        "TOM-34": CheckResult(
            status="pass",
            method="EXAMINE",
            timestamp=ref_time,
            summary="Evidence 'consent-records' reviewed 60 day(s) ago (2026-10-12, via metadata).",
        ),
        "TOM-35": CheckResult(
            status="pass",
            method="TEST",
            timestamp=ref_time,
            summary="Website serves a trusted certificate over TLSv1.3, valid 71 more day(s).",
        ),
        "TOM-36": CheckResult(
            status="pass",
            method="INTERVIEW",
            timestamp=ref_time,
            summary="Attested 45 day(s) ago (2026-10-27): No analytics cookies before consent; no pre-ticked boxes.",
        ),
        "TOM-37": CheckResult(
            status="attestation_due",
            method="INTERVIEW",
            timestamp=ref_time,
            summary="Attestation expired: 101 day(s) old (attested 2026-09-01, limit 90 days).",
        ),
        "TOM-31": CheckResult(
            status="pass",
            method="EXAMINE",
            timestamp=ref_time,
            summary="Evidence 'pii-secret-scan-log' reviewed 15 day(s) ago (2026-11-26, via metadata).",
        ),
    }

    evaluations: list[tuple[dict[str, Any], CheckResult]] = []
    for ctrl in controls:
        if not ctrl.get("enabled", True):
            continue
        res = sample_map.get(
            ctrl["id"],
            CheckResult(
                status="pass",
                method="TEST",
                timestamp=ref_time,
                summary="Sample synthetic pass.",
            ),
        )
        evaluations.append((ctrl, res))
    return evaluations


def resolve_evidence_dir(cli_value: Optional[str]) -> Optional[Path]:
    """Resolve local evidence directory from CLI arg, env var, or default."""
    if cli_value:
        return Path(cli_value).expanduser()
    env_dir = os.environ.get("TOM_EVIDENCE_DIR")
    if env_dir:
        return Path(env_dir).expanduser()
    default_local = ROOT_DIR / "local-evidence"
    return default_local if default_local.exists() else None


def parse_args(argv: Optional[list[str]] = None) -> argparse.Namespace:
    parser = argparse.ArgumentParser(
        description="Assess GDPR TOM controls and generate OSCAL JSON + HTML dashboard."
    )
    parser.add_argument(
        "--catalog",
        type=Path,
        default=DEFAULT_CATALOG,
        help="Path to TOM YAML catalog (default: controls/tom-catalog.yaml).",
    )
    parser.add_argument(
        "--profile",
        default=None,
        help="Assess only a profile's controls: a name in controls/profiles/ "
        "(e.g. trepolia-minimum) or a path to a profile YAML.",
    )
    parser.add_argument(
        "--evidence-dir",
        default=None,
        help="Path to local evidence directory (or set TOM_EVIDENCE_DIR).",
    )
    parser.add_argument(
        "--attestations",
        type=Path,
        default=None,
        help="Path to local attestations YAML (default: <evidence-dir>/attestations.yaml).",
    )
    parser.add_argument(
        "--out-dir",
        type=Path,
        default=None,
        help="Directory for output files (default: out/, or samples/ with --sample).",
    )
    parser.add_argument(
        "--sample",
        action="store_true",
        help="Generate anonymised synthetic outputs in samples/ without scanning host.",
    )
    parser.add_argument(
        "--strict",
        action="store_true",
        help="Exit with code 1 if any enabled control does not pass.",
    )
    return parser.parse_args(argv)


def main(argv: Optional[list[str]] = None) -> int:
    args = parse_args(argv)
    meta, controls = load_catalog(args.catalog)
    if args.profile:
        meta, controls = apply_profile(meta, controls, load_profile(args.profile))

    if args.sample:
        run_ts = "2026-12-11T10:00:00Z"
        out_dir = args.out_dir or (ROOT_DIR / "samples")
        evaluations = build_sample_evaluations(controls, run_ts)
    else:
        run_ts = utc_now_iso()
        out_dir = args.out_dir or (ROOT_DIR / "out")
        evidence_dir = resolve_evidence_dir(args.evidence_dir)
        att_path = args.attestations or (
            evidence_dir / "attestations.yaml" if evidence_dir else None
        )
        attestations_data = attestation.load_attestations(att_path)
        notion_config = notion.load_config(evidence_dir)
        vault_config = vault.load_config(evidence_dir)

        evaluations = []
        for ctrl in controls:
            if not ctrl.get("enabled", True):
                continue
            result = evaluate_control(
                ctrl, evidence_dir, attestations_data, notion_config, vault_config
            )
            evaluations.append((ctrl, result))

    out_dir.mkdir(parents=True, exist_ok=True)
    oscal_doc = build_oscal_assessment_results(meta, evaluations, run_timestamp=run_ts)
    oscal_path = out_dir / "assessment-results.json"
    oscal_path.write_text(json.dumps(oscal_doc, indent=2) + "\n", encoding="utf-8")

    html_doc = render_dashboard_html(
        meta, evaluations, run_timestamp=run_ts, is_sample=args.sample
    )
    dash_path = out_dir / "dashboard.html"
    dash_path.write_text(html_doc, encoding="utf-8")

    summary_counts = {"pass": 0, "fail": 0, "attestation_due": 0, "error": 0}
    for ctrl, res in evaluations:
        summary_counts[res.status] = summary_counts.get(res.status, 0) + 1
        print(f"[{res.status.upper():15}] {ctrl['id']} - {ctrl['title']}: {res.summary}")

    print(
        f"\nEvaluated {len(evaluations)} controls: "
        f"{summary_counts['pass']} pass, {summary_counts['fail']} fail, "
        f"{summary_counts['attestation_due']} attestation due, "
        f"{summary_counts['error']} error."
    )
    print(f"Wrote OSCAL JSON: {oscal_path}")
    print(f"Wrote Dashboard : {dash_path}")

    if args.strict and summary_counts["pass"] != len(evaluations):
        return 1
    return 0


if __name__ == "__main__":
    raise SystemExit(main())
