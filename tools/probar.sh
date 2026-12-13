#!/bin/bash
# Test run: AI vs AI match straight from launch, screenshots to a folder.
# Usage: tools/probar.sh <out_dir> <seconds> [every_ms] [config_file]
# Set GF_CAM="x,y,z,yaw,pitch,fov" in the environment to fix the camera.
OUT="$1"; SECS="${2:-40}"; EVERY="${3:-4000}"; CFG="${4:-}"
rm -rf "$OUT"; mkdir -p "$OUT"
cd "$(dirname "$0")/../build" || exit 1
GF_QUICKSTART=1 GF_AIONLY=1 GF_SHOT_DIR="$OUT" GF_SHOT_EVERY_MS="$EVERY" ./gameplayfootball $CFG > "$OUT/log.txt" 2>&1 &
PID=$!
sleep "$SECS"
kill $PID 2>/dev/null; wait $PID 2>/dev/null
for f in "$OUT"/*.bmp; do sips -s format png "$f" --out "${f%.bmp}.png" >/dev/null && rm "$f"; done
grep -E "FATAL|ERROR" "$OUT/log.txt" | head -5
ls "$OUT" | grep -c png
