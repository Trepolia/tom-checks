---
status: template        # delete this line once the register reflects your real processing
last_reviewed:          # YYYY-MM-DD of your last full review
owner: practice-owner
source: GDPR/AVG guide, steps 1-5 and 7, "Register of Processing Activities (Verwerkingsregister)"
---
# Register of processing activities (Verwerkingsregister, GDPR Art. 30)

Structure and activity IDs follow the master pack, so PA-xx means the same
activity in every Trepolia document. Use one legal basis per purpose.

**Controller (Art. 30(1)(a)):** [LEGAL BUSINESS NAME], [ADDRESS], KvK [NUMBER], [CONTACT EMAIL]  
**Next review:** [DATE, at least every 12 months and whenever you add an activity, tool or provider]  
**DPIA needed (Art. 35):** [yes / no], because [REASON], decided [DATE] (guide, step 7)  
**DPO needed (Art. 37):** [yes / no], because [REASON], decided [DATE] (guide, step 7)

| ID | Purpose (30(1)(b)) | Legal basis (Art. 6) | Categories of personal data (30(1)(c)) | Categories of data subjects (30(1)(c)) | Recipients / processors (30(1)(d)) | Transfers outside EEA + safeguard (30(1)(e)) | Retention period + source (30(1)(f)) | Security measures (30(1)(g)) | Protection need (guide, step 9a) |
|---|---|---|---|---|---|---|---|---|---|
| PA-01 | Client contracting and delivery | Contract 6(1)(b) | Name, business contact details, job title, project briefs | Business clients and contact persons | [email host, cloud storage, PM tool] | [e.g. US: DPF / SCCs, or None] | Contract + 2 years (own policy) | TOM-01, TOM-11, TOM-19, TOM-26 | Normal |
| PA-02 | Financial administration and invoicing | Legal obligation 6(1)(c) | Legal name, address, KvK, VAT ID, IBAN, transactions | Clients, suppliers | Bookkeeping software (processor); accountant (often independent controller); Belastingdienst | [Specify or None] | 7 years (Art. 52 AWR) | TOM-01, TOM-04, TOM-11 | High (IBAN, fraud risk) |
| PA-03 | Website and digital product sales | Contract 6(1)(b) | Name, email, IP address, payment reference | Customers | Web host, payment provider, delivery platform | [Specify or None] | 2 years after purchase; invoice data see PA-02 | TOM-35, TOM-36 | Normal |
| PA-04 | Newsletter and marketing | Consent 6(1)(a), Art. 7 | Name, email, click data | Subscribers | Email marketing platform | [Specify or None] | Until consent is withdrawn; keep proof of consent | TOM-34, TOM-36 | Normal |
| PA-05 | AI-assisted notes and summaries | Contract 6(1)(b) | Pseudonymised intake notes | Clients and prospects | AI provider (processor, no training on inputs) | [Specify or None] | Delete inputs when the report is finished | TOM-29, TOM-30 | High (client content) |
| PA-06 | Feedback form | Legitimate interests 6(1)(f); optional email: consent 6(1)(a) | Rating, comments, optional email | Readers, website visitors | Notion (processor) | US: DPF / SCCs | 12 months, then deleted | TOM-37, TOM-11 | Normal |
