#!/bin/bash
# Install (or remove) a weekly launchd job that runs the TOM checks.
#   scripts/install-schedule.sh                 # Mondays 09:00, evidence in ~/Documents/gdpr-evidence
#   scripts/install-schedule.sh --evidence-dir "/path/to/evidence" --site-host example.nl --weekday 1 --hour 9
#   scripts/install-schedule.sh --uninstall
set -euo pipefail

LABEL="nl.trepolia.tom-checks"
PLIST="$HOME/Library/LaunchAgents/$LABEL.plist"
REPO_DIR="$(cd "$(dirname "$0")/.." && pwd)"
CONFIG_DIR="$HOME/.config/tom-checks"
EVIDENCE_DIR="$HOME/Documents/gdpr-evidence"
PROFILE="trepolia-minimum"
SITE_HOST=""
WEEKDAY=1   # 0 = Sunday, 1 = Monday
HOUR=9

while [ $# -gt 0 ]; do
  case "$1" in
    --evidence-dir) EVIDENCE_DIR="$2"; shift 2 ;;
    --profile) PROFILE="$2"; shift 2 ;;
    --site-host) SITE_HOST="$2"; shift 2 ;;
    --weekday) WEEKDAY="$2"; shift 2 ;;
    --hour) HOUR="$2"; shift 2 ;;
    --uninstall)
      launchctl bootout "gui/$(id -u)/$LABEL" 2>/dev/null || true
      rm -f "$PLIST"
      echo "Removed $LABEL."
      exit 0 ;;
    *) echo "Unknown option: $1" >&2; exit 2 ;;
  esac
done

[ "$(uname)" = "Darwin" ] || { echo "This installer is for macOS (launchd)." >&2; exit 2; }

mkdir -p "$CONFIG_DIR" "$EVIDENCE_DIR" "$HOME/Library/LaunchAgents" "$REPO_DIR/out"
chmod 700 "$CONFIG_DIR"
printf 'TOM_EVIDENCE_DIR=%q\nTOM_PROFILE=%q\nTOM_SITE_HOST=%q\nexport TOM_EVIDENCE_DIR TOM_PROFILE TOM_SITE_HOST\n' \
  "$EVIDENCE_DIR" "$PROFILE" "$SITE_HOST" > "$CONFIG_DIR/config.env"

# Copy starter templates only where no file exists yet; never overwrite evidence.
for tpl in "$REPO_DIR"/templates/evidence/*.md; do
  dest="$EVIDENCE_DIR/$(basename "$tpl")"
  [ -e "$dest" ] || cp "$tpl" "$dest"
done
[ -e "$EVIDENCE_DIR/attestations.yaml" ] || \
  cp "$REPO_DIR/templates/evidence/attestations.example.yaml" "$EVIDENCE_DIR/attestations.yaml"

chmod +x "$REPO_DIR/scripts/run-scheduled.sh"

cat > "$PLIST" <<PLIST
<?xml version="1.0" encoding="UTF-8"?>
<!DOCTYPE plist PUBLIC "-//Apple//DTD PLIST 1.0//EN" "http://www.apple.com/DTDs/PropertyList-1.0.dtd">
<plist version="1.0">
<dict>
  <key>Label</key><string>$LABEL</string>
  <key>ProgramArguments</key>
  <array>
    <string>/bin/bash</string>
    <string>$REPO_DIR/scripts/run-scheduled.sh</string>
  </array>
  <key>StartCalendarInterval</key>
  <dict>
    <key>Weekday</key><integer>$WEEKDAY</integer>
    <key>Hour</key><integer>$HOUR</integer>
    <key>Minute</key><integer>0</integer>
  </dict>
  <key>StandardOutPath</key><string>$REPO_DIR/out/launchd.log</string>
  <key>StandardErrorPath</key><string>$REPO_DIR/out/launchd.log</string>
</dict>
</plist>
PLIST

launchctl bootout "gui/$(id -u)/$LABEL" 2>/dev/null || true
launchctl bootstrap "gui/$(id -u)" "$PLIST"

echo "Installed $LABEL: weekday $WEEKDAY at $HOUR:00, profile $PROFILE."
echo "Evidence folder: $EVIDENCE_DIR"
echo "Run it now:      launchctl kickstart gui/$(id -u)/$LABEL"
echo "Dashboard:       $REPO_DIR/out/dashboard.html"
