---
status: template
last_reviewed:
owner: practice-owner
source: GDPR/AVG guide, step 11, and "Data Breach Register & Incident Protocol"
---
# Personal data breach register and protocol (GDPR Art. 33-34)

## Workflow (72-hour clock from awareness)
1. **Contain (hours 0-6):** stop the leak, isolate systems, revoke credentials, ask a wrong recipient to delete and confirm.
2. **Assess risk to individuals (hours 6-24):** data types, volume, identifiability, encryption, possible harm. Decide: unlikely to result in a risk / risk / high risk.
3. **Notify (by hour 72):** risk: report to the AP (Meldloket datalekken, Art. 33). High risk: also inform individuals (Art. 34). Facts may be reported in phases (Art. 33(4)).
4. **Record and improve:** complete the entry, including why you did not notify, fix the root cause, and update the TOM register (guide, step 9d).

If Trepolia is the processor: notify the client without undue delay; the client notifies the AP (Art. 33(2)).

## Register (Art. 33(5)): personal data breaches only, including those not notified
| Breach ID | Discovered (date, time) | What happened | Personal data affected | No. of data subjects | Risk level and reasoning | AP notified (date), Art. 33 | Individuals informed (date), Art. 34 | Remedial and preventive actions | TOM register updated (date) |
|---|---|---|---|---|---|---|---|---|---|
| EXAMPLE-01 (fictional) | 15 Jan 2026, 09:30 | Quotation emailed to the wrong external recipient | Contact name, business address, pricing | 1 | Unlikely to result in a risk: business contact data only; recipient confirmed deletion | Not required | Not required | Recipient check before sending | TOM-06 recipient check added, [date] |
