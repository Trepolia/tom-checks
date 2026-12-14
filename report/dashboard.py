"""Render a standalone, self-contained HTML compliance dashboard."""

from __future__ import annotations

import base64
import html
from pathlib import Path
from typing import Any
from urllib.parse import quote

from checks import CheckResult

_STATUS_LABELS = {
    "pass": "PASS",
    "fail": "FAIL",
    "attestation_due": "ATTESTATION DUE",
    "error": "ERROR",
}


_FONTS_DIR = Path(__file__).parent / "fonts"

# Trepolia avatar: white "T" on a graphite square with one light-navy bar.
_FAVICON = "data:image/svg+xml," + quote(
    '<svg xmlns="http://www.w3.org/2000/svg" viewBox="0 0 64 64">'
    '<rect width="64" height="64" rx="12" fill="#171717"/>'
    '<text x="32" y="44" text-anchor="middle" font-family="Georgia,serif" '
    'font-weight="600" font-size="36" fill="#F7F6F3">T</text>'
    '<rect x="17" y="49" width="30" height="5" rx="2.5" fill="#8FA9D6"/></svg>'
)


def _font_faces() -> str:
    """Embed the brand fonts so the page stays self-contained.

    Fonts are inlined rather than loaded from Google Fonts: the dashboard
    makes no third-party requests, which matters for a GDPR report.
    """
    faces = [
        ("Source Sans 3", "SourceSans3-latin.woff2", "200 900"),
        ("Source Serif 4", "SourceSerif4-latin.woff2", "200 900"),
    ]
    css: list[str] = []
    for family, filename, weight in faces:
        path = _FONTS_DIR / filename
        if not path.is_file():
            continue
        data = base64.b64encode(path.read_bytes()).decode("ascii")
        css.append(
            f'@font-face {{ font-family: "{family}"; font-style: normal; '
            f"font-weight: {weight}; font-display: swap; "
            f'src: local("{family}"), url(data:font/woff2;base64,{data}) format("woff2"); }}'
        )
    return "\n    ".join(css)


def render_dashboard_html(
    catalog_meta: dict[str, Any],
    evaluations: list[tuple[dict[str, Any], CheckResult]],
    run_timestamp: str,
    is_sample: bool = False,
) -> str:
    """Return a complete standalone HTML string visualising TOM check results."""
    total = len(evaluations)
    counts = {"pass": 0, "fail": 0, "attestation_due": 0, "error": 0}
    for _, res in evaluations:
        counts[res.status] = counts.get(res.status, 0) + 1

    pass_pct = round((counts["pass"] / total) * 100) if total else 0
    title = html.escape(str(catalog_meta.get("title", "GDPR TOM Compliance Dashboard")))
    sample_banner = (
        '<div class="banner"><strong>Sample output.</strong> Synthetic, anonymised data for demonstration.</div>'
        if is_sample
        else ""
    )

    rows_html: list[str] = []
    for control, result in evaluations:
        cid = html.escape(str(control["id"]))
        ctitle = html.escape(str(control["title"]))
        category = html.escape(str(control.get("category", "other")))
        criterion = html.escape(str(control.get("pass_criterion", "")))
        summary = html.escape(result.summary)
        ts = html.escape(result.timestamp)
        status_key = html.escape(result.status)
        status_label = html.escape(_STATUS_LABELS.get(result.status, result.status.upper()))

        gdpr_tags = _render_tags(control.get("gdpr", []), "gdpr")
        iso_tags = _render_tags(control.get("iso27001", []), "iso")
        nist_tags = _render_tags(control.get("nist80053", []), "nist")

        rows_html.append(
            f"""
            <tr data-status="{status_key}" data-category="{category}">
              <td class="col-id">
                <div class="ctrl-id">{cid}</div>
                <div class="ctrl-cat">{category}</div>
              </td>
              <td>
                <div class="ctrl-title">{ctitle}</div>
                <div class="ctrl-criterion">{criterion}</div>
              </td>
              <td class="col-fw">
                <div><span class="fw-label">GDPR</span> {gdpr_tags}</div>
                <div><span class="fw-label">ISO</span> {iso_tags}</div>
                <div><span class="fw-label">NIST</span> {nist_tags}</div>
              </td>
              <td class="col-status">
                <span class="badge badge-{status_key}">{status_label}</span>
              </td>
              <td class="col-evidence">
                <div class="ev-summary">{summary}</div>
                <div class="ev-ts">{ts} · {html.escape(result.method)}</div>
              </td>
            </tr>"""
        )

    table_body = "\n".join(rows_html)

    footer_note = "Sample output" if is_sample else "Confidential"

    return f"""<!DOCTYPE html>
<html lang="en">
<head>
  <meta charset="utf-8" />
  <meta name="viewport" content="width=device-width, initial-scale=1" />
  <title>{title} · Trepolia</title>
  <link rel="icon" href="{_FAVICON}" />
  <style>
    {_font_faces()}
    /* Trepolia brand, Palette 1 (graphite and navy). Navy is the single highlight. */
    :root {{
      --graphite: #171717;
      --paper: #F7F6F3;
      --navy: #1F3A68;
      --light-navy: #8FA9D6;
      --grey: #6B6B6B;
      --stone: #E5E2DC;
      --bar: #CFCFCF;
      --head: "Source Serif 4", Georgia, "Times New Roman", serif;
      --body: "Source Sans 3", -apple-system, BlinkMacSystemFont, "Segoe UI", Roboto, sans-serif;
      --mono: ui-monospace, SFMono-Regular, Menlo, monospace;
    }}
    * {{ box-sizing: border-box; }}
    body {{
      margin: 0;
      font-family: var(--body);
      background: var(--paper);
      color: var(--graphite);
      line-height: 1.5;
    }}
    .container {{ max-width: 1180px; margin: 0 auto; padding: 28px 20px 40px; }}
    .brandbar {{
      display: flex;
      justify-content: space-between;
      align-items: flex-end;
      gap: 12px;
      padding-bottom: 16px;
      border-bottom: 1px solid var(--stone);
      margin-bottom: 24px;
    }}
    .wordmark {{ font: 600 1.6rem/1 var(--head); letter-spacing: -0.01em; color: var(--graphite); }}
    .bars {{ display: grid; gap: 3px; margin-top: 6px; width: 7.2rem; }}
    .bars span {{ height: 4px; border-radius: 2px; background: var(--graphite); }}
    .bars span.var {{ background: var(--light-navy); }}
    .product {{ color: var(--grey); font-size: 0.9rem; text-align: right; }}
    .banner {{
      border: 1px solid var(--stone);
      border-left: 3px solid var(--graphite);
      color: var(--graphite);
      padding: 10px 14px;
      font-size: 0.9rem;
      margin-bottom: 22px;
    }}
    header {{ margin-bottom: 22px; }}
    h1 {{ margin: 0; font: 600 1.9rem/1.15 var(--head); letter-spacing: -0.01em; }}
    .meta {{ color: var(--grey); font-size: 0.9rem; margin-top: 6px; }}
    .kpis {{
      display: grid;
      grid-template-columns: repeat(auto-fit, minmax(160px, 1fr));
      gap: 12px;
      margin-bottom: 24px;
    }}
    .kpi {{ border: 1px solid var(--stone); border-radius: 6px; padding: 14px 16px; }}
    .kpi-label {{ font-size: 0.8rem; color: var(--grey); text-transform: uppercase; letter-spacing: 0.05em; }}
    .kpi-val {{ font: 600 1.9rem/1.2 var(--head); margin-top: 4px; }}
    .kpi-score .kpi-val {{ color: var(--navy); }}
    .meter {{ height: 6px; background: var(--bar); border-radius: 3px; margin-top: 8px; overflow: hidden; }}
    .meter span {{ display: block; height: 100%; background: var(--navy); }}
    .controls-bar {{ display: flex; flex-wrap: wrap; gap: 8px; margin-bottom: 14px; }}
    .filter-btn {{
      background: transparent;
      border: 1px solid var(--stone);
      color: var(--graphite);
      border-radius: 999px;
      padding: 6px 14px;
      font: 400 0.88rem var(--body);
      cursor: pointer;
    }}
    .filter-btn:hover {{ border-color: var(--grey); }}
    .filter-btn:focus-visible {{ outline: 2px solid var(--navy); outline-offset: 2px; }}
    .filter-btn.active {{ background: var(--graphite); color: var(--paper); border-color: var(--graphite); }}
    .table-wrap {{ border: 1px solid var(--stone); border-radius: 6px; overflow-x: auto; }}
    table {{ width: 100%; border-collapse: collapse; font-size: 0.93rem; }}
    th, td {{
      padding: 13px 14px;
      border-bottom: 1px solid var(--stone);
      text-align: left;
      vertical-align: top;
    }}
    th {{
      font-size: 0.78rem;
      font-weight: 600;
      text-transform: uppercase;
      letter-spacing: 0.05em;
      color: var(--grey);
    }}
    tr:last-child td {{ border-bottom: none; }}
    .ctrl-id {{ font-weight: 600; font-family: var(--mono); font-size: 0.88rem; }}
    .ctrl-cat {{ font-size: 0.78rem; color: var(--grey); text-transform: capitalize; margin-top: 2px; }}
    .ctrl-title {{ font-weight: 600; }}
    .ctrl-criterion {{ font-size: 0.84rem; color: var(--grey); margin-top: 3px; }}
    .col-fw {{ min-width: 220px; font-size: 0.82rem; }}
    .col-fw > div {{ margin-bottom: 4px; }}
    .fw-label {{ display: inline-block; width: 38px; font-weight: 600; color: var(--grey); font-size: 0.74rem; }}
    .tag {{
      display: inline-block;
      padding: 1px 6px;
      border-radius: 3px;
      font-size: 0.76rem;
      font-family: var(--mono);
      margin-right: 3px;
      background: var(--stone);
      color: var(--graphite);
    }}
    /* Status is told by label and shape, not by colour alone. */
    .badge {{
      display: inline-block;
      padding: 3px 10px;
      border-radius: 999px;
      font-size: 0.76rem;
      font-weight: 600;
      letter-spacing: 0.03em;
      white-space: nowrap;
      border: 1px solid var(--graphite);
    }}
    .badge-pass {{ border-color: var(--stone); color: var(--grey); }}
    .badge-fail {{ background: var(--graphite); color: var(--paper); }}
    .badge-attestation_due {{ border-style: dashed; color: var(--graphite); }}
    .badge-error {{ border-style: dotted; border-color: var(--grey); color: var(--grey); }}
    .ev-summary {{ font-size: 0.88rem; }}
    .ev-ts {{ font-size: 0.76rem; color: var(--grey); margin-top: 4px; font-family: var(--mono); }}
    footer {{
      display: flex;
      justify-content: space-between;
      gap: 12px;
      margin-top: 28px;
      padding-top: 14px;
      border-top: 1px solid var(--stone);
      color: var(--grey);
      font-size: 0.82rem;
    }}
  </style>
</head>
<body>
  <div class="container">
    <div class="brandbar">
      <div aria-label="Trepolia">
        <div class="wordmark">Trepolia</div>
        <div class="bars" aria-hidden="true">
          <span style="width:62%"></span><span style="width:78%"></span><span style="width:54%"></span><span class="var" style="width:100%"></span><span style="width:70%"></span>
        </div>
      </div>
      <div class="product">GDPR TOM checks</div>
    </div>
    {sample_banner}
    <header>
      <h1>{title}</h1>
      <div class="meta">OSCAL v1.1.3 · Last run: {html.escape(run_timestamp)}</div>
    </header>

    <section class="kpis">
      <div class="kpi kpi-score">
        <div class="kpi-label">Compliance Score</div>
        <div class="kpi-val">{pass_pct}%</div>
        <div class="meter" role="img" aria-label="{pass_pct}% of controls pass"><span style="width:{pass_pct}%"></span></div>
      </div>
      <div class="kpi">
        <div class="kpi-label">Total Controls</div>
        <div class="kpi-val">{total}</div>
      </div>
      <div class="kpi">
        <div class="kpi-label">Pass</div>
        <div class="kpi-val">{counts['pass']}</div>
      </div>
      <div class="kpi">
        <div class="kpi-label">Fail</div>
        <div class="kpi-val">{counts['fail']}</div>
      </div>
      <div class="kpi">
        <div class="kpi-label">Attestation Due</div>
        <div class="kpi-val">{counts['attestation_due']}</div>
      </div>
    </section>

    <div class="controls-bar">
      <button class="filter-btn active" onclick="filterRows('all', this)">All ({total})</button>
      <button class="filter-btn" onclick="filterRows('status:pass', this)">Pass ({counts['pass']})</button>
      <button class="filter-btn" onclick="filterRows('status:fail', this)">Fail ({counts['fail']})</button>
      <button class="filter-btn" onclick="filterRows('status:attestation_due', this)">Attestation Due ({counts['attestation_due']})</button>
      <button class="filter-btn" onclick="filterRows('category:technical', this)">Technical</button>
      <button class="filter-btn" onclick="filterRows('category:organisational', this)">Organisational</button>
      <button class="filter-btn" onclick="filterRows('category:attestation', this)">Attestation</button>
    </div>

    <div class="table-wrap">
      <table>
        <thead>
          <tr>
            <th>ID</th>
            <th>Measure &amp; Pass Criterion</th>
            <th>Framework Mapping</th>
            <th>Status</th>
            <th>Evidence &amp; Timestamp</th>
          </tr>
        </thead>
        <tbody id="tom-rows">
          {table_body}
        </tbody>
      </table>
    </div>

    <footer>
      <span>Trepolia · GDPR TOM checks</span>
      <span>{footer_note}</span>
    </footer>
  </div>
  <script>
    function filterRows(criteria, btn) {{
      document.querySelectorAll('.filter-btn').forEach(b => b.classList.remove('active'));
      btn.classList.add('active');
      document.querySelectorAll('#tom-rows tr').forEach(row => {{
        if (criteria === 'all') {{
          row.style.display = '';
          return;
        }}
        const [kind, val] = criteria.split(':');
        row.style.display = row.dataset[kind] === val ? '' : 'none';
      }});
    }}
  </script>
</body>
</html>
"""


def _render_tags(items: list[str], css_suffix: str) -> str:
    return " ".join(
        f'<span class="tag tag-{css_suffix}">{html.escape(str(item))}</span>'
        for item in items
    )
