#!/usr/bin/env bash
set -euo pipefail

# Batch convert videos to vertical reel-friendly outputs.
# Usage:
#   ./batch-reels.sh input_dir output_dir

INPUT_DIR="${1:-./input}"
OUTPUT_DIR="${2:-./output}"
mkdir -p "$OUTPUT_DIR"

find "$INPUT_DIR" -maxdepth 1 -type f \( -iname '*.mp4' -o -iname '*.mov' -o -iname '*.m4v' \) | while read -r file; do
  base="$(basename "$file")"
  name="${base%.*}"
  ffmpeg -y -i "$file" \
    -filter_complex "[0:v]scale=1080:1920:force_original_aspect_ratio=increase,crop=1080:1920,boxblur=20:10[bg]; \
                     [0:v]scale=1080:1920:force_original_aspect_ratio=decrease[fg]; \
                     [bg][fg]overlay=(W-w)/2:(H-h)/2,format=yuv420p" \
    -r 30 -c:v libx264 -crf 20 -preset medium -movflags +faststart \
    -c:a aac -b:a 192k \
    "$OUTPUT_DIR/${name}_vertical.mp4"
  echo "Created $OUTPUT_DIR/${name}_vertical.mp4"
done
