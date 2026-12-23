# Reading evidence from a docs-as-code vault

Policies and registers can stay in a local folder of Markdown documents, such as
a private Git repository opened in Obsidian. For each evidence stem mapped in
`<evidence folder>/vault-evidence.yaml`, tom-checks finds the document by its
`id` and uses four frontmatter fields: `id`, `status`, `approved_on` and
`next_review`. No network access or token is needed. Text, titles and paths are
never written into the dashboard or the OSCAL file; the document ID is.

| Document state | Result |
|---|---|
| `status: approved`, approved within the control's limit, `next_review` not passed | pass |
| Any other status (`draft`, `in-review`, `retired`) | fail |
| `approved_on` or `next_review` empty or invalid | fail |
| `next_review` in the past, or approval older than the limit | fail |
| No document with that ID | fail |
| Vault folder missing, or two documents share the ID | error |

To renew a document, review it and approve it again with a new `approved_on`.

## Setup

1. Copy `templates/evidence/vault-evidence.example.yaml` to your evidence folder
   as `vault-evidence.yaml`.
2. Set `path` to the vault and map each stem to a document ID.
3. Run `python3 run.py --profile trepolia-minimum`. The weekly launchd job picks
   the mapping up automatically.

If a stem is mapped in both the vault and Notion, the vault is used. Unmapped
stems are checked as before. Keep logs with personal data (data subject
requests, breaches, consent records) as local files in the evidence folder,
because Git history cannot be fully cleaned.

## Limits

The check reads the files on disk, including uncommitted changes. It confirms
that a document is approved and current, not that its content is correct.
