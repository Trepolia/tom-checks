# Reading evidence from Notion

Evidence documents can stay in Notion. For each evidence stem mapped in
`<evidence folder>/notion-evidence.yaml`, tom-checks reads **two page
properties** through the Notion API: the review date and the status. It does
not read page content, and it never writes page titles, IDs or URLs into the
dashboard or the OSCAL file. Stems that are not mapped are still checked as
local files.

| Page state | Result |
|---|---|
| "Last reviewed" within the control's limit | pass |
| "Last reviewed" older than the limit, or empty | fail |
| Status = "Template" | fail, whatever the date |
| Page archived or in trash | fail |
| No token, page not shared, API down | error |

## One-time setup (about 10 minutes)

1. **Evidence database in Notion.** Keep Trepolia's own filled-in documents in
   one private database, apart from the public master pack templates. Give it
   these properties:
   - `Last reviewed` (Date): the day you last checked the content.
   - `Status` (Status or Select) with the options `Template`, `Draft`, `Final`.
   - Optional `Control` (Text): the TOM ID, for your own overview.
   Duplicate each master pack template into this database and fill it in.

2. **Internal integration, read-only.** In Notion open
   Settings → Connections → Develop or manage integrations, create an
   *internal* integration for your workspace, and give it only the
   **Read content** capability (no insert, no update, no user information).
   Copy its secret.

3. **Share only the evidence database** with the integration: open the
   database, choose ••• → Connections → add the integration. Do not connect it
   to the whole workspace.

4. **Store the secret in the macOS Keychain**, not in a file:

   ```bash
   security add-generic-password -a "$USER" -s tom-checks-notion -w
   # paste the secret at the prompt
   ```

   For a one-off run you can instead export `NOTION_TOKEN`; the Keychain is
   used when that variable is empty.

5. **Map stems to pages.** Copy `templates/evidence/notion-evidence.example.yaml`
   to your evidence folder as `notion-evidence.yaml` and paste each page link
   (Copy link in Notion). Property names can be changed there if yours differ.

6. **Run it:** `python3 run.py --profile trepolia-minimum`. The weekly launchd
   job picks the mapping up automatically.

## Security notes

- The token can read only what you share with the integration. Rotate it in
  Notion if the laptop is lost; FileVault (TOM-01) protects the Keychain at rest.
- `notion-evidence.yaml` holds page links, which are not secret but are
  internal. It lives in the evidence folder and is gitignored in the repo.
- The API answers are not cached or logged; error messages contain only the
  HTTP status.
