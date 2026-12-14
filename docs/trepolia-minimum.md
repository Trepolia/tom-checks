# Trepolia minimum TOM baseline

**Profile:** `controls/profiles/trepolia-minimum.yaml` (16 of 32 catalog controls)
**Scope:** a one-person consulting practice in the Netherlands: one macOS laptop,
a Google account (Gmail, Drive, Calendar), several AI assistants, client contact
and invoice data, and client ISMS material during engagements.
**Goal:** be ready for the first client, then keep the evidence fresh with a
weekly automated run.

## Selection rule

A control is in the minimum if at least one holds:

1. GDPR requires it outright for this practice (Art. 5, 13, 28, 30, 33, 35/37 decisions).
2. It is the cheapest proportionate Art. 32 measure against the most likely
   risks for a solo practice: a lost or stolen laptop, a taken-over Google
   account, and client data leaking into AI tools.
3. It can be checked automatically or in under 15 minutes a quarter.

## Minimum controls

| ID | Measure | How it is checked | Why it is in the minimum |
|---|---|---|---|
| TOM-01 | FileVault on | Automated, weekly | A lost laptop is the most likely breach; encryption usually makes it "unlikely to result in risk" (no AP notice). |
| TOM-02 | macOS firewall on | Automated | Free, one setting, blocks unsolicited inbound connections on public Wi-Fi. |
| TOM-03 | OS updates current | Automated | Unpatched OS is the main technical attack path. |
| TOM-04 | Backup ≤ 7 days old | Automated (Time Machine) | Art. 32(1)(c) availability. If you back up another way, see "Adjustments". |
| TOM-05 | Record of processing (RoPA) | Evidence file, yearly | Art. 30; the 5(5) exemption rarely fits regular client work. |
| TOM-06 | Privacy notice | Evidence file, yearly | Art. 13/14; needed before the first client or website visitor. |
| TOM-07 | Retention schedule | Evidence file, yearly | Art. 5(1)(e); separates the 7-year fiscal duty from everything else. |
| TOM-08 | Processor / DPA register | Evidence file, yearly | Art. 28: Google and AI tools are processors; covers the client DPA when Trepolia is the processor. |
| TOM-09 | Breach log + runbook | Evidence file, yearly | Art. 33(5) log duty and the 72-hour clock. |
| TOM-10 | DPIA / DPO decision | Evidence file, yearly | A short written "not required, because…" answers the first question any client or auditor asks. |
| TOM-11 | MFA on Google and critical accounts | Attestation, 180 days | Account takeover is the second most likely breach. |
| TOM-12 | Password manager | Attestation, yearly | Prerequisite for unique passwords and for TOM-11 recovery codes. |
| TOM-13 | Auto-lock and device security | Attestation, yearly | Covers the unattended-laptop case. |
| TOM-23 | Backup restore test | Evidence file, 180 days | Art. 32(1)(d) asks for testing; an untested backup is not a measure. |
| TOM-29 | AI tool allow-list | Evidence file, 180 days | Several AI assistants are in daily use; each is a potential processor and transfer. |
| TOM-30 | No raw personal data into AI tools | Attestation, 180 days | The practical control that keeps TOM-29 tools out of client personal data. |

## Deferred, with the trigger to add them

| ID | Measure | Add when |
|---|---|---|
| TOM-26 | Encryption in transit and portable storage | You first exchange client files outside Google Drive (USB, email attachments, client portals). |
| TOM-18, TOM-19 | Authorisation register, least-privilege review | Anyone else (assistant, subcontractor) gets access to your accounts or client data, or a client grants you access to their systems. |
| TOM-31 | PII and secret scan log | You hold client exports with personal data, or after the first engagement ends. |
| TOM-21, TOM-22 | Patch log, browsers and anti-malware | A client contract asks for patch evidence. TOM-03 covers the OS until then. |
| TOM-20 | Audit logging | A client requires access logs, or you run systems others log in to. |
| TOM-16, TOM-17 | Physical security, network segregation | You rent an office or keep paper client files; you run IoT or guest devices on the home network you work from. |
| TOM-24, TOM-27, TOM-28 | Redundancy, keyed hashing, privacy-by-design architecture | You build or host tools that process client personal data. |
| TOM-14, TOM-15, TOM-25, TOM-32 | Phase 2 automated scans (Drive links, retention, PII) | After the Drive API checks are built. |

To add one, put its ID in the profile's `include` list.

## Adjustments to consider

- **Backups:** TOM-04 checks Time Machine. If you rely on Google Drive alone,
  a local encrypted Time Machine disk is still the simplest way to meet
  Art. 32(1)(c), because a synced folder also syncs deletions and ransomware.
- **Google account type:** a personal Google account is offered under
  consumer terms, not a Workspace DPA. Record this in TOM-08 and decide
  whether to move client work to Google Workspace before the first client.

## Not proof of compliance

A green dashboard shows that measures exist and evidence is fresh. It does not
show that the documents are correct. Review content at the yearly review.
