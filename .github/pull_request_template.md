## What changes


## Publishing checklist

Automated (must be green before merge): **unit** tests, **secrets-and-personal-data** (gitleaks over full history + personal-data scan).

Manual, before merge:
- [ ] No real personal or client data: names, emails, home paths, client names, KvK, IBAN. Sample rows are marked SAMPLE or EXAMPLE and are fictional.
- [ ] No employer or third-party material; content is rebuilt from public standards.
- [ ] No real evidence files; `git status` shows only intended files.
- [ ] Claims are true and provable; status is labelled honestly (draft, sample, demo).
- [ ] Docs and templates still match the Notion guide (step numbers, template names).

After merge:
- [ ] Tests and Pages deploy on `main` are green (if a deploy fails, start a new run; do not re-run the failed one).
- [ ] Demo and repo checked logged out, in a private window.
