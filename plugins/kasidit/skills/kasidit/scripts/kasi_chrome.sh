#!/usr/bin/env bash
# kasi_chrome.sh — make sure the user's REAL Chrome has a window. macOS only.
#
#   kasi_chrome.sh [url]      open or focus Chrome, optionally on a URL
#   kasi_chrome.sh --status   report only, change nothing
#
# Why: a headless/automation Chrome (Playwright, Puppeteer) counts as "running",
# so the Dock icon and plain `open -a` focus it and no window appears.
# Never kills a process: test runs owned by other sessions stay alive.
# Exit: 0 window is there · 1 no window · 2 unsupported / Chrome missing / bad URL
set -u
APP="Google Chrome"

[ "$(uname -s)" = "Darwin" ] || { echo "chrome: unsupported OS (macOS only)"; exit 2; }
open -Ra "$APP" 2>/dev/null || { echo "chrome: $APP is not installed"; exit 2; }

STATUS_ONLY=0; URL=""
case "${1:-}" in
  --status) STATUS_ONLY=1 ;;
  "") ;;
  http://*|https://*) URL="$1" ;;
  *) echo "chrome: only http(s) URLs are accepted"; exit 2 ;;
esac

AUTOMATION='--headless|--remote-debugging-pipe|--enable-automation|playwright_|puppeteer_'
main_procs() { ps -axo pid=,command= | grep -E '^ *[0-9]+ /.*/MacOS/Google Chrome( |$)' | grep -v 'Google Chrome Helper'; }
real_pids()  { main_procs | grep -Ev -- "$AUTOMATION" | awk '{print $1}'; }
auto_count() { main_procs | grep -Ec -- "$AUTOMATION"; }

# Windows owned by the given pids, on any Space, minimized ones included.
window_count() {
  [ $# -gt 0 ] || { echo 0; return; }
  osascript -l JavaScript - "$@" 2>/dev/null <<'JS' || echo 0
ObjC.import("CoreGraphics");
function run(argv) {
  const pids = argv.map(Number);
  const all = ObjC.deepUnwrap(ObjC.castRefToObject($.CGWindowListCopyWindowInfo(0, 0))) || [];
  return all.filter(w => pids.includes(w.kCGWindowOwnerPID) && w.kCGWindowLayer === 0 &&
    w.kCGWindowBounds.Width > 200 && w.kCGWindowBounds.Height > 200).length;
}
JS
}

focus() {
  osascript -l JavaScript - "$1" >/dev/null 2>&1 <<'JS'
ObjC.import("AppKit");
function run(argv) { $.NSRunningApplication.runningApplicationWithProcessIdentifier(Number(argv[0])).activateWithOptions(3); }
JS
}

pids="$(real_pids)"; autos="$(auto_count)"
# shellcheck disable=SC2086
wins="$(window_count $pids)"

if [ "$STATUS_ONLY" = 1 ]; then
  echo "chrome: real=$(echo $pids | wc -w | tr -d ' ') windows=$wins automation=$autos"
  [ "$wins" -gt 0 ]; exit $?
fi

if [ "$wins" -gt 0 ] && [ -z "$URL" ]; then
  focus "$(echo $pids | awk '{print $1}')"
  echo "chrome: already open, focused"; exit 0
fi

# -n is the fix: without it macOS reuses the automation process.
# If the real Chrome is up already, the new process hands over to it and exits.
if [ -n "$URL" ]; then open -na "$APP" --args "$URL"
elif [ -n "$pids" ]; then open -na "$APP" --args --new-window
else open -na "$APP"; fi

for _ in 1 2 3 4 5 6 7 8 9 10 11 12 13 14 15 16 17 18 19 20; do
  sleep 0.5
  pids="$(real_pids)"
  # shellcheck disable=SC2086
  if [ "$(window_count $pids)" -gt 0 ]; then
    focus "$(echo $pids | awk '{print $1}')"
    note=""; [ "$autos" -gt 0 ] && note=" ($autos automation Chrome left running)"
    echo "chrome: window open$note"; exit 0
  fi
done
echo "chrome: no window after 10s"; exit 1
