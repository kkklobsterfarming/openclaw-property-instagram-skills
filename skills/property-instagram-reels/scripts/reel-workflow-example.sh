#!/usr/bin/env bash
set -euo pipefail

# Example property reel workflow
# Usage:
#   ./reel-workflow-example.sh input.mp4 output.mp4

INPUT="${1:-input.mp4}"
OUTPUT="${2:-final_reel.mp4}"
WORKDIR="$(mktemp -d)"
trap 'rm -rf "$WORKDIR"' EXIT

TRIMMED="$WORKDIR/trimmed.mp4"
VERTICAL="$WORKDIR/vertical.mp4"
HOOKED="$WORKDIR/hooked.mp4"
BRANDED="$WORKDIR/branded.mp4"

# Trim a useful section (edit timestamps as needed)
ffmpeg -y -ss 00:00:00 -to 00:00:15 -i "$INPUT" \
  -c:v libx264 -crf 18 -preset medium -c:a aac "$TRIMMED"

# Make it vertical with blurred background
ffmpeg -y -i "$TRIMMED" \
  -filter_complex "[0:v]scale=1080:1920:force_original_aspect_ratio=increase,crop=1080:1920,boxblur=20:10[bg]; \
                   [0:v]scale=1080:1920:force_original_aspect_ratio=decrease[fg]; \
                   [bg][fg]overlay=(W-w)/2:(H-h)/2,format=yuv420p" \
  -c:v libx264 -crf 20 -preset medium -c:a aac "$VERTICAL"

# Add a simple hook
ffmpeg -y -i "$VERTICAL" \
  -vf "drawtext=text='Modern home with killer natural light':fontcolor=white:fontsize=54:box=1:boxcolor=black@0.45:boxborderw=20:x=(w-text_w)/2:y=140" \
  -c:v libx264 -crf 20 -preset medium -c:a copy "$HOOKED"

# Add CTA near the end
ffmpeg -y -i "$HOOKED" \
  -vf "drawtext=text='DM VIEWING for details':fontcolor=white:fontsize=50:box=1:boxcolor=black@0.55:boxborderw=20:x=(w-text_w)/2:y=h-240:enable='gte(t,10)'" \
  -c:v libx264 -crf 20 -preset medium -c:a copy "$OUTPUT"

echo "Created $OUTPUT"
