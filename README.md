# GDPR TOM Checks as Code (Python + OSCAL)

Self-built compliance-as-code assessment pipeline for a solo practice on macOS. It evaluates Technical and Organisational Measures (TOMs) mapped across **GDPR**, **ISO/IEC 27001:2022 Annex A**, and **NIST SP 800-53 Rev 5**, and exports **NIST OSCAL v1.1.3 `assessment-results` JSON** alongside a static HTML compliance dashboard.

---

## Architecture: Control → Criterion → Check → Evidence

```text
controls/tom-catalog.yaml (OSCAL-like baseline)
        │
        ├──► checks/mac.py          (automated macOS security baseline)
        ├──► checks/evidence.py     (local evidence-freshness checks)
        └──► checks/attestation.py  (manual attestations with expiry)
                │
                ▼
     CheckResult (pass | fail | attestation_due | error + UTC timestamp)
                │
                ├──► oscal/exporter.py   ──► out/assessment-results.json (OSCAL 1.1.3)
                └──► report/dashboard.py ──► out/dashboard.html
```

1. **TOM measure (`controls/tom-catalog.yaml`):** Defines each control's ID, category, owner, framework mappings, and check reference.
2. **Testable criterion:** Explicit `pass_criterion` string stating exactly what counts as passing.
3. **Check:** A small, single-purpose Python function returning a sanitized `CheckResult` (`TEST`, `EXAMINE`, or `INTERVIEW`).
4. **Timestamped evidence:** Recorded as an OSCAL `observation` linked to a `finding` (`satisfied` or `not-satisfied`) and rendered in `dashboard.html`.

---

## Framework Harmonisation Table

| ID | Measure | Type | GDPR | ISO/IEC 27001:2022 | NIST SP 800-53 Rev 5 | Pass Criterion |
| :--- | :--- | :--- | :--- | :--- | :--- | :--- |
| `TOM-01` | Full-disk encryption (FileVault) | Automated | Art. 32(1)(a) | A.8.24 | SC-28, SC-13 | `fdesetup status` reports `FileVault is On.` |
| `TOM-02` | Host application firewall enabled | Automated | Art. 32(1)(b) | A.8.20 | SC-7 | `socketfilterfw --getglobalstate` reports enabled (`State = 1`) |
| `TOM-03` | OS security updates current | Automated | Art. 32(1)(b), (d) | A.8.8 | SI-2, RA-5 | `softwareupdate -l` reports `No new software available.` |
| `TOM-04` | Encrypted backups (Time Machine) | Automated | Art. 32(1)(c) | A.8.13 | CP-9 | `tmutil latestbackup` exists and is ≤ 7 days old |
| `TOM-05` | Record of Processing Activities (RoPA) | Evidence | Art. 30 | A.5.34 | PT-1, PT-3 | `processing-register.*` exists, reviewed ≤ 365 days |
| `TOM-06` | Client & website Privacy Notice | Evidence | Art. 13, 14 | A.5.34 | PT-5 | `privacy-notice.*` exists, reviewed ≤ 365 days |
| `TOM-07` | Data Retention & Deletion Schedule | Evidence | Art. 5(1)(e) | A.5.34, A.8.10 | SI-12, PT-2 | `retention-schedule.*` exists, reviewed ≤ 365 days |
| `TOM-08` | Processor / Sub-processor DPA Register | Evidence | Art. 28 | A.5.20 | SA-9, SA-4 | `processor-dpa-list.*` exists, reviewed ≤ 365 days |
| `TOM-09` | Personal Data Breach Log & Runbook | Evidence | Art. 33, 34 | A.5.26 | IR-6, IR-4 | `breach-log.*` exists, reviewed ≤ 365 days |
| `TOM-10` | DPIA Screening & DPO Decision | Evidence | Art. 35, 37 | A.5.34 | RA-8, PT-1 | `dpia-dpo-decision.*` exists, reviewed ≤ 365 days |
| `TOM-11` | MFA on Google & critical accounts | Attestation | Art. 32(1)(b) | A.8.5 | IA-2 | Attested within last 180 days |
| `TOM-12` | Password manager & unique credentials | Attestation | Art. 32(1)(b) | A.5.17 | IA-5 | Attested within last 365 days |
| `TOM-13` | Workstation auto-lock & physical security | Attestation | Art. 32(1)(b) | A.7.7 | AC-11 | Attested within last 365 days |
| `TOM-14` | *(Phase 2)* Drive "anyone with link" scan | Automated | Art. 32(1)(b), 5(1)(f) | A.5.15 | AC-3, AC-21 | 0 unintended public links via Drive API |
| `TOM-15` | *(Phase 2)* Drive retention scan | Automated | Art. 5(1)(e) | A.8.10 | SI-12 | 0 client files past retention limit |
| `TOM-16` | Physical security of premises, safes, and equipment | Attestation | Art. 32(1)(b) | A.7.1, A.7.2, A.7.3, A.7.8 | PE-2, PE-3, PE-5 | Attested within last 365 days |
| `TOM-17` | Network segregation & perimeter firewall | Attestation | Art. 32(1)(b) | A.8.20, A.8.22 | SC-7, AC-4 | Attested within last 365 days |
| `TOM-18` | Individual named accounts & authorisation register | Evidence | Art. 32(1)(b), 32(4), 5(1)(f) | A.5.15, A.5.16, A.5.18 | AC-2, IA-2, AC-6 | `authorisation-register.*` exists, reviewed ≤ 365 days |
| `TOM-19` | Least-privilege access enforcement & periodic review | Attestation | Art. 32(1)(b), 5(1)(f), 25(2) | A.8.2, A.5.15, A.5.18 | AC-6, AC-3, AC-2 | Attested within last 180 days |
| `TOM-20` | System access & security audit logging | Attestation | Art. 32(1)(b), (d), 5(2) | A.8.15, A.8.16 | AU-2, AU-3, AU-6, AU-9, AU-12 | Attested within last 180 days |
| `TOM-21` | Vulnerability tracking & patch management | Evidence | Art. 32(1)(b), (d) | A.8.8 | RA-5, SI-2 | `patch-management.*` exists, reviewed ≤ 180 days |
| `TOM-22` | Browsers, apps & anti-malware signatures current | Attestation | Art. 32(1)(b), (d) | A.8.7, A.8.8, A.8.19 | SI-2, SI-3 | Attested within last 90 days |
| `TOM-23` | Backup restore testing & timely recovery | Evidence | Art. 32(1)(c), (d) | A.8.13, A.5.30 | CP-9, CP-10, CP-4 | `backup-restore-test.*` exists, reviewed ≤ 180 days |
| `TOM-24` | System redundancy & SPOF assessment | Evidence | Art. 32(1)(b), (c) | A.8.14 | CP-2, SI-13 | `redundancy-assessment.*` exists, reviewed ≤ 365 days |
| `TOM-25` | *(Phase 2)* Automated deletion of outdated data | Automated (`TBD`) | Art. 5(1)(e), 25(2) | A.8.10 | SI-12, MP-6 | Automated retention purge across stores |
| `TOM-26` | Encryption in transit & cloud/portable storage | Attestation | Art. 32(1)(a) | A.8.24 | SC-8, SC-12, SC-13 | Attested within last 365 days |
| `TOM-27` | Keyed hashing for pseudonymisation | Attestation | Art. 32(1)(a), 25(1) | A.8.11, A.8.24, A.5.34 | SI-19, SC-13 | Attested within last 365 days |
| `TOM-28` | Data minimisation via client-side processing | Evidence | Art. 5(1)(c), 25(1), 25(2) | A.5.34, A.8.27 | PT-3, SA-8 | `privacy-by-design-architecture.*` exists, reviewed ≤ 365 days |
| `TOM-29` | AI tool, plugin & browser extension allow-list | Evidence | Art. 28, 25(1), 32(1)(b) | A.5.10, A.5.19, A.8.19 | CM-7, SA-9 | `ai-tool-allowlist.*` exists, reviewed ≤ 180 days |
| `TOM-30` | Pseudonymise/anonymise data before AI tool input | Attestation | Art. 5(1)(c), 25(1), 32(1)(a) | A.8.11, A.8.12, A.5.34 | SI-19, AC-4, PT-2 | Attested within last 180 days |
| `TOM-31` | Cross-storage PII & secret scan log (OCR + sample test) | Evidence | Art. 32(1)(a), (b), (d), 5(1)(f) | A.8.12, A.5.17 | CA-7, SI-4, IA-5, AC-4 | `pii-secret-scan-log.*` exists, reviewed ≤ 90 days |
| `TOM-32` | *(Phase 2)* Automated PII & secret scanner with OCR | Automated (`TBD`) | Art. 32(1)(b), (d), 5(1)(f) | A.8.12, A.5.17 | CA-7, SI-4, IA-5, AC-4 | Automated multi-store scan + OCR + synthetic test |
| `TOM-33` | Data subject request procedure & log | Evidence | Art. 12, 15–22 | A.5.34 | PM-26, SI-18 | `dsr-log.*` exists, reviewed ≤ 365 days |
| `TOM-34` | Proof of newsletter/marketing consent | Evidence | Art. 7(1), 6(1)(a) | A.5.34 | PT-4 | `consent-records.*` exists, reviewed ≤ 180 days |
| `TOM-35` | Website served over trusted TLS | Automated | Art. 32(1)(a) | A.8.24, A.8.20 | SC-8, SC-23 | Trusted certificate, TLS 1.2+, ≥ 14 days left |
| `TOM-36` | Cookie consent & privacy-friendly defaults | Attestation | Art. 25(2), 7 | A.5.34 | PT-4, PT-5 | Attested within last 180 days |
| `TOM-37` | Feedback form review & 12-month deletion | Attestation | Art. 5(1)(c), (e) | A.8.10 | SI-12 | Attested within last 90 days |

---

## How Each Check Works

- **Automated macOS checks (`checks/mac.py`):** Calls `/usr/bin/fdesetup`, `/usr/libexec/ApplicationFirewall/socketfilterfw`, `/usr/sbin/softwareupdate`, and `/usr/bin/tmutil` via `subprocess.run`. Command outputs are sanitized so hostnames, serial numbers, usernames, and backup volume paths are never written into reports.
- **Evidence-freshness checks (`checks/evidence.py`):** Looks up each document stem in `TOM_EVIDENCE_DIR` (or `--evidence-dir`). Prefers an explicit `last_reviewed: YYYY-MM-DD` field in Markdown/YAML frontmatter (so file copies or cloud syncs do not reset freshness), falling back to file `mtime` for PDFs/CSVs.
- **Website check (`checks/web.py`):** Opens a verified TLS connection to the host in `params.host` or `TOM_SITE_HOST` and checks the protocol version and the days left on the certificate. The host name is not written into results.
- **Notion evidence checks (`checks/notion.py`):** For stems mapped in `notion-evidence.yaml`, reads the page properties `Last reviewed` and `Status` via the Notion API (status `Template` fails). Content, titles and page IDs are never written into reports.
- **Vault evidence checks (`checks/vault.py`):** For stems mapped in `vault-evidence.yaml`, finds the document by ID in a local Markdown vault and requires `status: approved`, a recent `approved_on` and a `next_review` that has not passed. Text, titles and paths are never written into reports.
- **Attestation checks (`checks/attestation.py`):** Reads `attestations.yaml` from the local evidence directory and returns `attestation_due` if a control has no record or its `attested_date` has expired.

---

## Quickstart

### 1. Install dependencies

```bash
python3 -m venv .venv
source .venv/bin/activate
pip install -r requirements.txt
```

### 2. Prepare your local evidence folder (stays outside Git)

Create a local folder (e.g., `~/Documents/gdpr-evidence/`) containing your Markdown/YAML/PDF documents (`processing-register.md`, `privacy-notice.md`, `retention-schedule.md`, `processor-dpa-list.md`, `breach-log.md`, `dpia-dpo-decision.md`) with frontmatter:

```markdown
---
last_reviewed: 2026-12-01
---
```

And an optional `attestations.yaml`:

```yaml
attestations:
  TOM-11:
    attested_date: 2026-12-01
    method: Verified Google Workspace 2SV settings
  TOM-12:
    attested_date: 2026-12-01
    method: Password manager vault review
  TOM-13:
    attested_date: 2026-12-01
    method: Screen auto-lock <= 5 min verified
```

### 3. Run the assessment

```bash
export TOM_EVIDENCE_DIR=~/Documents/gdpr-evidence
python3 run.py
```

Outputs are written to gitignored `out/`:
- `out/assessment-results.json` (OSCAL v1.1.3)
- `out/dashboard.html` (open in any browser)

Use `--strict` to exit with code `1` if any enabled control does not pass.

### 4. Generate anonymised sample outputs

```bash
python3 run.py --sample
```

This writes synthetic, anonymised outputs to [`samples/assessment-results.json`](samples/assessment-results.json) and [`samples/dashboard.html`](samples/dashboard.html) without inspecting your host or local evidence.

---

## Profiles: assess a subset of the catalog

A profile lists the control IDs that apply to one organisation. The first one is
`controls/profiles/trepolia-minimum.yaml`, the 23-control minimum for a solo
consulting practice, aligned with the Trepolia GDPR/AVG master template pack; the reasoning and the triggers for adding controls are in
[`docs/trepolia-minimum.md`](docs/trepolia-minimum.md).

```bash
python3 run.py --profile trepolia-minimum            # or --profile path/to/profile.yaml
```

Starter evidence files are in `templates/evidence/`. Each carries
`status: template`, and a file with that flag always fails its check, so copying
a template cannot turn a control green before the content is written.
Each template's `source:` line names the step of the
[Practical GDPR/AVG Guide](https://flame-orangutan-cb7.notion.site/Practical-GDPR-AVG-Guide-and-Implementation-Toolkit-for-Freelancers-and-SMEs-434296fe30264fc2a4a68a6e6314be7b)
it implements.

The guide's **TOM Register** template (step 9) is the human-readable view of
`controls/tom-catalog.yaml`: use the same TOM IDs in both, so a measure in the
register and its automated or evidence check in this report match. The
protection need of each activity is rated in the processing register
(`processing-register.md`, column *Protection need*), not in the catalog.

## Evidence kept in a docs-as-code vault

Map evidence stems to document IDs in `<evidence folder>/vault-evidence.yaml`, and
tom-checks reads each document's approval status and review dates from a local
folder such as an Obsidian vault under Git. Setup:
[`docs/vault-evidence.md`](docs/vault-evidence.md).

## Evidence kept in Notion

Map evidence stems to Notion pages in `<evidence folder>/notion-evidence.yaml`, and
tom-checks reads only each page's review date and status through a read-only
integration whose token sits in the macOS Keychain. Setup:
[`docs/notion-evidence.md`](docs/notion-evidence.md).

## Weekly automated run on macOS

```bash
python3 -m venv .venv && .venv/bin/pip install -r requirements.txt
scripts/install-schedule.sh --evidence-dir ~/Documents/gdpr-evidence --site-host <your-site>   # Mondays 09:00
launchctl kickstart gui/$(id -u)/nl.trepolia.tom-checks                # run once now
```

The installer writes `~/.config/tom-checks/config.env`, copies the starter
templates into the evidence folder (it never overwrites existing files), and
registers a launchd job. Each run writes `out/dashboard.html`, keeps a dated
OSCAL file in `out/history/`, and shows a macOS notification. Remove it with
`scripts/install-schedule.sh --uninstall`.

---

## Running Tests

```bash
python3 -m unittest discover -s tests -v
```

---

## Privacy & Security Rules

- `out/` and `local-evidence/` are gitignored; keep real evidence files outside the repository.
- No personal data, client names, hostnames, or hardware serials are stored in OSCAL observations or HTML reports.

---

## Licence

MIT, see [`LICENSE`](LICENSE).
