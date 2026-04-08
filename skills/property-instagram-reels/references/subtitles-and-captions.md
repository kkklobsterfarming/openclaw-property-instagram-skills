# Subtitles and Caption Burn-in

## ASS subtitle workflow (best control)

Create a subtitle file `captions.ass` and burn it in:

```bash
ffmpeg -i input.mp4 -vf "ass=captions.ass" -c:v libx264 -crf 20 -preset medium -c:a copy subtitled.mp4
```

## Simple SRT burn-in

```bash
ffmpeg -i input.mp4 -vf "subtitles=captions.srt:force_style='FontName=Arial,FontSize=18,PrimaryColour=&H00FFFFFF,OutlineColour=&H00000000,BorderStyle=3,Outline=1,Shadow=0,MarginV=140'" \
  -c:v libx264 -crf 20 -preset medium -c:a copy subtitled.mp4
```

## Caption style guidance for property reels

- Use 1-2 short lines max
- Keep captions above the bottom Instagram UI area
- Prefer keywords and benefit phrases over full transcript walls
- Use high contrast with subtle box/background

## Recommended content styles

### Feature captions
- "Bright living area"
- "Designer kitchen"
- "Private pool"
- "Walk to MRT"

### Spoken-style captions
- Keep to the hook and CTA only
- Avoid captioning every filler word

## Safe caption zone

For 1080x1920 vertical:
- avoid the top 180px
- avoid the bottom 260px
- center or upper-lower third usually works best
