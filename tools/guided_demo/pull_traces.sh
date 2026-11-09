#!/usr/bin/env bash
# Copies the guided demo practice recordings (hand/body landmark traces, no video) from the phone to a
# folder OUTSIDE the repository. The repo is public and these files hold signers' movement data.
#
# Usage: tools/guided_demo/pull_traces.sh [out_dir]
#   ADB=path/to/adb  SERIAL=device-serial  PKG=application id (default: the Lab app)
set -euo pipefail
ADB=${ADB:-adb}
PKG=${PKG:-com.example.apphear.conversationlab}
OUT=${1:-I:/AppHear-Conversation-Claude/demo_traces}
DEVICE=()
[ -n "${SERIAL:-}" ] && DEVICE=(-s "$SERIAL")

if [ "$("$ADB" "${DEVICE[@]}" get-state 2>/dev/null | tr -d '')" != "device" ]; then
  echo "No phone connected (adb get-state). Connect it, or set SERIAL." >&2
  exit 1
fi
mkdir -p "$OUT"
files=$("$ADB" "${DEVICE[@]}" exec-out run-as "$PKG" ls files/demo_traces 2>/dev/null | tr -d '\r' || true)
if [ -z "$files" ]; then
  echo "No recordings on the phone (files/demo_traces of $PKG)."
  exit 0
fi
for f in $files; do
  "$ADB" "${DEVICE[@]}" exec-out run-as "$PKG" cat "files/demo_traces/$f" > "$OUT/$f"
  echo "pulled $f ($(wc -l < "$OUT/$f") lines)"
done
