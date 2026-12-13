"""Render a standalone, self-contained HTML compliance dashboard."""

from __future__ import annotations

import html
from typing import Any

from checks import CheckResult

_STATUS_LABELS = {
    "pass": "PASS",
    "fail": "FAIL",
    "attestation_due": "ATTESTATION DUE",
    "error": "ERROR",
}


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
        '<div class="banner">Sample Output — synthetic anonymised data for demonstration</div>'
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

    return f"""<!DOCTYPE html>
<html lang="en">
<head>
  <meta charset="utf-8" />
  <meta name="viewport" content="width=device-width, initial-scale=1" />
  <title>{title}</title>
  <style>
    :root {{
      --bg: #f8fafc;
      --surface: #ffffff;
      --border: #e2e8f0;
      --text: #0f172a;
      --muted: #475569;
      --pass-bg: #dcfce7;
      --pass-fg: #166534;
      --fail-bg: #fee2e2;
      --fail-fg: #991b1b;
      --due-bg: #fef3c7;
      --due-fg: #92400e;
      --err-bg: #e2e8f0;
      --err-fg: #334155;
      --accent: #1d4ed8;
    }}
    * {{ box-sizing: border-box; }}
    body {{
      margin: 0;
      font-family: -apple-system, BlinkMacSystemFont, "Segoe UI", Roboto, sans-serif;
      background: var(--bg);
      color: var(--text);
      line-height: 1.5;
    }}
    .container {{ max-width: 1180px; margin: 0 auto; padding: 28px 20px 48px; }}
    .banner {{
      background: #eff6ff;
      border: 1px solid #bfdbfe;
      color: #1e40af;
      padding: 10px 14px;
      border-radius: 8px;
      font-size: 0.9rem;
      margin-bottom: 18px;
      font-weight: 500;
    }}
    header {{
      display: flex;
      flex-wrap: wrap;
      justify-content: space-between;
      align-items: baseline;
      gap: 12px;
      margin-bottom: 22px;
    }}
    h1 {{ margin: 0; font-size: 1.65rem; letter-spacing: -0.02em; }}
    .meta {{ color: var(--muted); font-size: 0.9rem; }}
    .kpis {{
      display: grid;
      grid-template-columns: repeat(auto-fit, minmax(160px, 1fr));
      gap: 12px;
      margin-bottom: 22px;
    }}
    .kpi {{
      background: var(--surface);
      border: 1px solid var(--border);
      border-radius: 10px;
      padding: 14px 16px;
    }}
    .kpi-label {{ font-size: 0.8rem; color: var(--muted); text-transform: uppercase; letter-spacing: 0.04em; }}
    .kpi-val {{ font-size: 1.75rem; font-weight: 700; margin-top: 4px; }}
    .controls-bar {{
      display: flex;
      flex-wrap: wrap;
      gap: 8px;
      margin-bottom: 14px;
    }}
    .filter-btn {{
      background: var(--surface);
      border: 1px solid var(--border);
      color: var(--text);
      border-radius: 999px;
      padding: 6px 14px;
      font-size: 0.85rem;
      cursor: pointer;
    }}
    .filter-btn.active {{
      background: var(--text);
      color: #fff;
      border-color: var(--text);
    }}
    .table-wrap {{
      background: var(--surface);
      border: 1px solid var(--border);
      border-radius: 12px;
      overflow-x: auto;
    }}
    table {{ width: 100%; border-collapse: collapse; font-size: 0.92rem; }}
    th, td {{
      padding: 13px 14px;
      border-bottom: 1px solid var(--border);
      text-align: left;
      vertical-align: top;
    }}
    th {{
      background: #f1f5f9;
      font-size: 0.78rem;
      text-transform: uppercase;
      letter-spacing: 0.04em;
      color: var(--muted);
    }}
    tr:last-child td {{ border-bottom: none; }}
    .ctrl-id {{ font-weight: 700; font-family: ui-monospace, SFMono-Regular, Menlo, monospace; }}
    .ctrl-cat {{ font-size: 0.78rem; color: var(--muted); text-transform: capitalize; margin-top: 2px; }}
    .ctrl-title {{ font-weight: 600; }}
    .ctrl-criterion {{ font-size: 0.82rem; color: var(--muted); margin-top: 3px; }}
    .col-fw {{ min-width: 220px; font-size: 0.82rem; }}
    .col-fw > div {{ margin-bottom: 4px; }}
    .fw-label {{
      display: inline-block;
      width: 38px;
      font-weight: 600;
      color: var(--muted);
      font-size: 0.74rem;
    }}
    .tag {{
      display: inline-block;
      padding: 1px 6px;
      border-radius: 4px;
      font-size: 0.76rem;
      font-family: ui-monospace, SFMono-Regular, Menlo, monospace;
      margin-right: 3px;
    }}
    .tag-gdpr {{ background: #eff6ff; color: #1e40af; }}
    .tag-iso {{ background: #f3e8ff; color: #6b21a8; }}
    .tag-nist {{ background: #ecfeff; color: #155e75; }}
    .badge {{
      display: inline-block;
      padding: 4px 10px;
      border-radius: 999px;
      font-size: 0.76rem;
      font-weight: 700;
      white-space: nowrap;
    }}
    .badge-pass {{ background: var(--pass-bg); color: var(--pass-fg); }}
    .badge-fail {{ background: var(--fail-bg); color: var(--fail-fg); }}
    .badge-attestation_due {{ background: var(--due-bg); color: var(--due-fg); }}
    .badge-error {{ background: var(--err-bg); color: var(--err-fg); }}
    .ev-summary {{ font-size: 0.86rem; }}
    .ev-ts {{ font-size: 0.76rem; color: var(--muted); margin-top: 4px; font-family: ui-monospace, SFMono-Regular, Menlo, monospace; }}
  </style>
</head>
<body>
  <div class="container">
    {sample_banner}
    <header>
      <div>
        <h1>{title}</h1>
        <div class="meta">OSCAL v1.1.3 · Last run: {html.escape(run_timestamp)}</div>
      </div>
    </header>

    <section class="kpis">
      <div class="kpi">
        <div class="kpi-label">Compliance Score</div>
        <div class="kpi-val">{pass_pct}%</div>
      </div>
      <div class="kpi">
        <div class="kpi-label">Total Controls</div>
        <div class="kpi-val">{total}</div>
      </div>
      <div class="kpi">
        <div class="kpi-label">Pass</div>
        <div class="kpi-val" style="color: var(--pass-fg);">{counts['pass']}</div>
      </div>
      <div class="kpi">
        <div class="kpi-label">Fail</div>
        <div class="kpi-val" style="color: var(--fail-fg);">{counts['fail']}</div>
      </div>
      <div class="kpi">
        <div class="kpi-label">Attestation Due</div>
        <div class="kpi-val" style="color: var(--due-fg);">{counts['attestation_due']}</div>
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
