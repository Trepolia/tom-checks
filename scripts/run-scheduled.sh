#!/bin/bash
# Weekly unattended run (called by launchd). Writes out/dashboard.html and
# out/assessment-results.json, keeps a dated copy in out/history/, and shows a
# macOS notification with the result.
set -u

REPO_DIR="$(cd "$(dirname "$0")/.." && pwd)"
CONFIG_FILE="${TOM_CHECKS_CONFIG:-$HOME/.config/tom-checks/config.env}"
# shellcheck disable=SC1090
[ -f "$CONFIG_FILE" ] && . "$CONFIG_FILE"
export TOM_SITE_HOST="${TOM_SITE_HOST:-}"

PROFILE="${TOM_PROFILE:-trepolia-minimum}"
PYTHON="$REPO_DIR/.venv/bin/python3"
[ -x "$PYTHON" ] || PYTHON="$(command -v python3)"

cd "$REPO_DIR" || exit 2
mkdir -p out/history

args=(--profile "$PROFILE" --strict)
[ -n "${TOM_EVIDENCE_DIR:-}" ] && args+=(--evidence-dir "$TOM_EVIDENCE_DIR")
"$PYTHON" run.py "${args[@]}" > out/last-run.txt 2>&1
rc=$?

stamp="$(date -u +%Y-%m-%d)"
[ -f out/assessment-results.json ] && cp out/assessment-results.json "out/history/$stamp-assessment-results.json"

summary="$(grep -E '^Evaluated ' out/last-run.txt | head -1)"
[ -n "$summary" ] || summary="Run failed; see out/last-run.txt"

if [ "$rc" -eq 0 ]; then
  title="TOM checks: all controls pass"
else
  title="TOM checks: action needed"
fi

if command -v osascript >/dev/null 2>&1; then
  osascript - "$title" "$summary" <<'OSA' >/dev/null 2>&1
on run argv
  display notification (item 2 of argv) with title (item 1 of argv)
end run
OSA
fi

echo "$(date -u +%Y-%m-%dT%H:%M:%SZ) rc=$rc $summary"
exit "$rc"
