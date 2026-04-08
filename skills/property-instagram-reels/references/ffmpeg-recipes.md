# FFmpeg Recipes for Property Reels

These are practical starting points for short-form property video editing.

## 1) Convert horizontal footage to vertical 9:16 with center crop

```bash
ffmpeg -i input.mp4 \
  -vf "crop=in_h*9/16:in_h,scale=1080:1920,fps=30" \
  -c:v libx264 -crf 20 -preset medium -pix_fmt yuv420p \
  -c:a aac -b:a 192k \
  vertical.mp4
```

Use when the important subject stays mostly centered.

## 2) Convert horizontal footage to vertical with blurred background

```bash
ffmpeg -i input.mp4 \
  -filter_complex "[0:v]scale=1080:1920:force_original_aspect_ratio=increase,crop=1080:1920,boxblur=20:10[bg]; \
                   [0:v]scale=1080:1920:force_original_aspect_ratio=decrease[fg]; \
                   [bg][fg]overlay=(W-w)/2:(H-h)/2,format=yuv420p" \
  -c:v libx264 -crf 20 -preset medium \
  -c:a aac -b:a 192k \
  vertical_blur_bg.mp4
```

Use when you do not want to crop out room edges or property details.

## 3) Trim best segment from a clip

```bash
ffmpeg -ss 00:00:03 -to 00:00:08 -i input.mp4 \
  -c:v libx264 -crf 18 -preset medium -c:a aac trimmed.mp4
```

## 4) Speed up slow walkthrough footage slightly

```bash
ffmpeg -i input.mp4 \
  -filter:v "setpts=0.85*PTS" \
  -filter:a "atempo=1.15" \
  -c:v libx264 -crf 20 -preset medium sped_up.mp4
```

Good for reducing dead air without looking unnatural.

## 5) Add simple text hook at the top

```bash
ffmpeg -i input.mp4 \
  -vf "drawtext=text='POV\\: your next family home':fontcolor=white:fontsize=56:box=1:boxcolor=black@0.45:boxborderw=24:x=(w-text_w)/2:y=140" \
  -c:v libx264 -crf 20 -preset medium -c:a copy hooked.mp4
```

## 6) Add end-card CTA

```bash
ffmpeg -i input.mp4 \
  -vf "drawtext=text='DM VIEWING for details':fontcolor=white:fontsize=54:box=1:boxcolor=black@0.55:boxborderw=24:x=(w-text_w)/2:y=h-260:enable='gte(t,12)'" \
  -c:v libx264 -crf 20 -preset medium -c:a copy cta.mp4
```

Adjust `gte(t,12)` to when the CTA should appear.

## 7) Concatenate selected highlight clips

Create `clips.txt`:

```text
file 'clip1.mp4'
file 'clip2.mp4'
file 'clip3.mp4'
```

Then run:

```bash
ffmpeg -f concat -safe 0 -i clips.txt -c copy combined.mp4
```

If stream parameters differ, re-encode instead:

```bash
ffmpeg -f concat -safe 0 -i clips.txt -c:v libx264 -crf 20 -preset medium -c:a aac combined.mp4
```

## 8) Add royalty-free music under property footage

```bash
ffmpeg -i video.mp4 -i music.mp3 \
  -filter_complex "[1:a]volume=0.18[m];[0:a][m]amix=inputs=2:duration=first:dropout_transition=2[a]" \
  -map 0:v -map "[a]" \
  -c:v copy -c:a aac -b:a 192k with_music.mp4
```

If source has no useful speech, you can mute the original audio and use only music.

## 9) Add a logo watermark

```bash
ffmpeg -i input.mp4 -i logo.png \
  -filter_complex "[1:v]scale=180:-1[logo];[0:v][logo]overlay=W-w-40:40" \
  -c:v libx264 -crf 20 -preset medium -c:a copy branded.mp4
```

## 10) Export safe Instagram-friendly output

```bash
ffmpeg -i input.mp4 \
  -vf "scale=1080:1920,fps=30,format=yuv420p" \
  -c:v libx264 -profile:v high -level 4.1 -preset medium -crf 20 \
  -movflags +faststart \
  -c:a aac -b:a 192k \
  final_reel.mp4
```

## Suggested production flow

1. Trim the best bits from each source clip
2. Standardize them to the same vertical format
3. Concatenate the chosen highlights
4. Add hook text and optional captions
5. Add CTA and branding
6. Add music and export final delivery

## Practical advice

- Keep clips short: 1-3 seconds each for hype reels
- Show exterior, living, kitchen, master, standout feature, CTA
- Do not overdo transitions; pacing matters more
- Always review on a phone-sized preview before final export
