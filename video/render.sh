#!/usr/bin/env bash
# Render every scene and stitch them into two_flag_explainer.mp4.
# Usage: ./render.sh [l|m]     (default m = 720p30; l = 480p15 for iteration)
set -euo pipefail
cd "$(dirname "$0")"
Q="${1:-m}"
MANIM=../.venv/bin/manim
SCENES=(S1Why S2ColorCode S3Flags S4Columns S5Search S6Results S7Outlook)
case "$Q" in
  l) RES=480p15 ;;
  m) RES=720p30 ;;
  *) echo "quality must be l or m" >&2; exit 1 ;;
esac
for s in "${SCENES[@]}"; do
  "$MANIM" -q"$Q" --media_dir media scenes.py "$s"
done
LIST=media/concat_${RES}.txt
: > "$LIST"
for s in "${SCENES[@]}"; do
  echo "file '$(pwd)/media/videos/scenes/${RES}/${s}.mp4'" >> "$LIST"
done
OUT=two_flag_explainer.mp4
[ "$Q" = l ] && OUT=media/two_flag_explainer_preview.mp4
ffmpeg -y -loglevel error -f concat -safe 0 -i "$LIST" -c copy "$OUT"
for s in "${SCENES[@]}"; do
  printf '%-12s %6.1f s\n' "$s" "$(ffprobe -v error -show_entries format=duration -of csv=p=0 media/videos/scenes/${RES}/${s}.mp4)"
done
ls -lh "$OUT"
