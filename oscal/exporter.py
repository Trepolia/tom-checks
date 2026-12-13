"""Export TOM assessment results as NIST OSCAL v1.1.3 assessment-results JSON."""

from __future__ import annotations

import uuid
from typing import Any

from checks import CheckResult, utc_now_iso

OSCAL_VERSION = "1.1.3"
CUSTOM_NS = "https://example.org/ns/gdpr-tom-checks"


def build_oscal_assessment_results(
    catalog_meta: dict[str, Any],
    evaluations: list[tuple[dict[str, Any], CheckResult]],
    run_timestamp: str | None = None,
) -> dict[str, Any]:
    """Build an OSCAL 1.1.3 assessment-results dictionary from check evaluations."""
    now = run_timestamp or utc_now_iso()
    party_uuid = str(uuid.uuid4())

    include_controls = [
        {"control-id": control["id"]} for control, _ in evaluations
    ]

    observations: list[dict[str, Any]] = []
    findings: list[dict[str, Any]] = []

    for control, result in evaluations:
        obs_uuid = str(uuid.uuid4())
        find_uuid = str(uuid.uuid4())
        control_id = control["id"]

        observations.append(
            {
                "uuid": obs_uuid,
                "title": f"Check output for {control_id}: {control['title']}",
                "description": (
                    f"Criterion: {control['pass_criterion']} | "
                    f"Observed: {result.summary}"
                ),
                "methods": [result.method],
                "collected": result.timestamp,
                "props": [
                    {"name": "control-id", "value": control_id, "ns": CUSTOM_NS},
                    {"name": "check-status", "value": result.status, "ns": CUSTOM_NS},
                ],
            }
        )

        oscal_state = "satisfied" if result.status == "pass" else "not-satisfied"
        framework_props = [
            {"name": "check-status", "value": result.status, "ns": CUSTOM_NS},
            {
                "name": "gdpr",
                "value": ", ".join(control.get("gdpr", [])),
                "ns": CUSTOM_NS,
            },
            {
                "name": "iso27001",
                "value": ", ".join(control.get("iso27001", [])),
                "ns": CUSTOM_NS,
            },
            {
                "name": "nist80053",
                "value": ", ".join(control.get("nist80053", [])),
                "ns": CUSTOM_NS,
            },
        ]

        findings.append(
            {
                "uuid": find_uuid,
                "title": f"{control_id}: {control['title']} ({result.status})",
                "description": result.summary,
                "target": {
                    "type": "objective-id",
                    "target-id": f"{control_id}_obj",
                    "status": {
                        "state": oscal_state,
                        "reason": result.summary,
                    },
                },
                "related-observations": [{"observation-uuid": obs_uuid}],
                "props": framework_props,
            }
        )

    return {
        "assessment-results": {
            "uuid": str(uuid.uuid4()),
            "metadata": {
                "title": f"{catalog_meta.get('title', 'GDPR TOM')} - Assessment Results",
                "last-modified": now,
                "version": str(catalog_meta.get("version", "1.0.0")),
                "oscal-version": OSCAL_VERSION,
                "roles": [
                    {"id": "assessor", "title": "Practice Owner / Self-Assessor"}
                ],
                "parties": [
                    {
                        "uuid": party_uuid,
                        "type": "organization",
                        "name": "Solo Practice (Anonymised)",
                    }
                ],
            },
            "import-ap": {
                "href": "controls/tom-catalog.yaml",
                "remarks": "Practice GDPR TOM catalog and profile baseline.",
            },
            "results": [
                {
                    "uuid": str(uuid.uuid4()),
                    "title": "GDPR Technical and Organisational Measures Assessment",
                    "description": (
                        "Automated macOS baseline, local evidence-freshness, and "
                        "attestation checks mapped to GDPR, ISO/IEC 27001:2022, and "
                        "NIST SP 800-53 Rev 5."
                    ),
                    "start": now,
                    "end": now,
                    "reviewed-controls": {
                        "description": "Enabled TOM controls from practice baseline.",
                        "control-selections": [
                            {"include-controls": include_controls}
                        ],
                    },
                    "observations": observations,
                    "findings": findings,
                }
            ],
        }
    }
