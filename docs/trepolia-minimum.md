# Trepolia minimum TOM baseline (v2)

**Profile:** `controls/profiles/trepolia-minimum.yaml`: 23 of 37 catalog controls.
**Source of truth:** the Trepolia GDPR/AVG master template pack in Notion. Evidence
templates in `templates/evidence/` use its structure and its activity IDs
(PA-01 to PA-06), so a reference such as "PA-04" means the same thing everywhere.
**Scope:** a one-person consulting and digital-products practice in the
Netherlands: one macOS laptop, Google account, Notion, AI assistants, a website
with digital product sales, a newsletter and a feedback form.

## Selection rule

A control is in the minimum if at least one holds:

1. The master pack names it as a duty for this practice (RoPA, privacy statement,
   DPA, breach register, DPIA/DPO decision, data subject requests, consent).
2. The published privacy statement promises it (section 6 security measures,
   section 3 AI use). A public promise without a check is a liability.
3. It is the cheapest proportionate Art. 32 measure against the likeliest risks:
   a lost laptop, a taken-over account, client data leaking into AI tools.

## Minimum controls

| ID | Measure | Check | Master pack link |
|---|---|---|---|
| TOM-01 | FileVault on | Automated | Section 9; privacy statement s.6 "encrypted devices" |
| TOM-02 | macOS firewall on | Automated | Section 9 "secure configuration" |
| TOM-03 | OS updates current | Automated | Section 9; privacy statement s.6 "timely updates" |
| TOM-04 | Backup ≤ 7 days old | Automated | Section 9; privacy statement s.6 "regular backups" |
| TOM-35 | Website on trusted TLS 1.2+ | Automated | Privacy statement s.6 "HTTPS/TLS"; RoPA PA-03 |
| TOM-05 | Register of processing | Evidence, 365 d | Section 1; RoPA template |
| TOM-06 | Privacy statement | Evidence, 365 d | Section 8; privacy statement template |
| TOM-07 | Retention schedule | Evidence, 365 d | Section 4; periods from RoPA and privacy statement s.4 |
| TOM-08 | Processor and DPA register | Evidence, 365 d | Section 5; DPA template |
| TOM-09 | Breach register and protocol | Evidence, 365 d | Section 11; breach template |
| TOM-10 | DPIA / DPO decision | Evidence, 365 d | Section 7 ("document the decision either way") |
| TOM-23 | Backup restore test | Evidence, 180 d | Section 9 "backups with tested restore" |
| TOM-29 | AI tool allow-list | Evidence, 180 d | Section 6; RoPA PA-05 |
| TOM-33 | Data subject request log | Evidence, 365 d | Section 10 |
| TOM-34 | Proof of newsletter consent | Evidence, 180 d | RoPA PA-04; Art. 7(1) |
| TOM-11 | MFA on critical accounts | Attestation, 180 d | Section 9; privacy statement s.6 |
| TOM-12 | Password manager | Attestation, 365 d | Privacy statement s.6 |
| TOM-13 | Auto-lock and device security | Attestation, 365 d | Section 9 |
| TOM-19 | Access limited to those who need it | Attestation, 180 d | Privacy statement s.6; RoPA PA-01, PA-06 |
| TOM-26 | Encryption in transit and of exports | Attestation, 365 d | Section 9; RoPA PA-01 |
| TOM-30 | Pseudonymise before AI; human review | Attestation, 180 d | Section 6; privacy statement s.3 |
| TOM-36 | Cookie consent, no pre-ticked boxes | Attestation, 180 d | Section 3; privacy statement s.1 |
| TOM-37 | Feedback form review, 12-month deletion | Attestation, 90 d | RoPA PA-06; feedback form notice |

## Deferred, with the trigger to add them

| ID | Measure | Add when |
|---|---|---|
| TOM-18 | Authorisation register | Anyone else (assistant, subcontractor) gets access to your accounts or client data. |
| TOM-31 | PII and secret scan log | You hold client exports with personal data, or after the first engagement ends. |
| TOM-21, TOM-22 | Patch log, browsers and anti-malware | A client contract asks for patch evidence. TOM-03 covers the OS until then. |
| TOM-20 | Audit logging | A client requires access logs, or you run systems others log in to. |
| TOM-16, TOM-17 | Physical security, network segregation | You rent an office or keep paper client files; work from a network with IoT or guest devices. |
| TOM-24, TOM-27, TOM-28 | Redundancy, keyed hashing, privacy-by-design architecture | You build or host tools that process client personal data. |
| TOM-14, TOM-15, TOM-25, TOM-32 | Phase 2 automated scans | After the Drive API checks are built. |

To add one, put its ID in the profile's `include` list.

## Open points

- **Evidence lives in the GRC vault.** Policies and registers are read by
  document ID from the private vault (setup: [`vault-evidence.md`](vault-evidence.md));
  only approved documents pass. Logs with personal data stay as local files in
  the evidence folder. The Notion pack holds the public guide and templates.
- **Website host:** set `--site-host` when installing the schedule, or TOM-35
  reports an error.
- **Google account type:** a personal Google account runs on consumer terms with
  no DPA. Record the decision in TOM-08 before the first client.

## Not proof of compliance

A green dashboard shows that measures exist and evidence is fresh. It does not
show that the documents are correct. Review content at the yearly review.
