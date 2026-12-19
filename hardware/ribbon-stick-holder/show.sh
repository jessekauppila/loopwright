#!/bin/bash
# Show the stick holder beside a Rerun recording, in the browser.
#
#   hardware/ribbon-stick-holder/show.sh                 the newest runs/jaw-*.rrd
#   hardware/ribbon-stick-holder/show.sh runs/some.rrd   a recording of your choice
#
# Everything is served on this computer only. Press Ctrl-C to stop.
# The page loads the three.js library from cdn.jsdelivr.net, so it needs the internet.
set -e
here="$(cd "$(dirname "$0")" && pwd)"
repo="$(cd "$here/../.." && pwd)"
rrd="${1:-$(ls -t "$repo"/runs/jaw-*.rrd 2>/dev/null | head -1)}"
if [ -z "$rrd" ] || [ ! -f "$rrd" ]; then
  echo "No recording found. Make one first:  .venv/bin/python ribbon/jaw.py --view sideways --no-view"
  exit 1
fi
echo "Recording: $rrd"
# Rerun's launcher starts the viewer as a separate program, so stop it by what it was started with.
stop_viewer() { pkill -f "Rerun --serve-web --bind 127.0.0.1 --port 9877" 2>/dev/null || true; }
stop_viewer
pkill -f "http.server 8765 --bind 127.0.0.1" 2>/dev/null || true
"$repo/.venv/bin/rerun" --serve-web --bind 127.0.0.1 --port 9877 --web-viewer-port 9090 "$rrd" >/dev/null 2>&1 &
rerun_pid=$!
"$repo/.venv/bin/python" -m http.server 8765 --bind 127.0.0.1 --directory "$here/page" >/dev/null 2>&1 &
page_pid=$!
trap 'kill $rerun_pid $page_pid 2>/dev/null; stop_viewer' EXIT
sleep 2
open "http://127.0.0.1:8765/"
echo "Page: http://127.0.0.1:8765/   (Ctrl-C to stop)"
wait
