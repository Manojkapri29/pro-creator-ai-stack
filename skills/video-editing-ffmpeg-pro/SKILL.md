---
name: video-editing-ffmpeg-pro
description: Complete local AI video editing workflow powered by kajisho5/ffmpeg-skill (18.8k stars), FFmpeg, auto-editor, PySceneDetect, and MoviePy. Use for cutting, trimming, silence/pause removal (jump-cuts), scene detection & clip splitting, 9:16 vertical Shorts/Reels reframing, B-roll & facecam PiP overlays, speed ramps, blur/redaction, stabilization, split-screen grids, background music ducking, loudness mastering (-14 LUFS), and contact-sheet visual QA.
---

# Video Editing Pro (FFmpeg + Auto-Editor + PySceneDetect + MoviePy)

Use this skill for deterministic, local, zero-API-cost video editing with verified outputs.

## 1. Tool Selection Cheat Sheet
- **Fast one-shot natural edits & self-verified checks**: `ffmpeg-skill edit IN -o OUT [flags]` or `ffmpeg-skill make short IN --for shorts` (repo: `~/tools/video-repos/kajisho5__ffmpeg-skill`).
- **Automatic silence/dead-air jump-cuts & NLE timeline export**: `auto-editor input.mp4 --margin 0.2sec -o cut.mp4` (or `--export resolve` / `--export premiere` for DaVinci/Premiere XML!).
- **Automatic shot/scene cut detection & splitting**: `scenedetect -i input.mp4 detect-content split-video` (`Breakthrough/PySceneDetect`).
- **Complex multi-track Python compositing**: `moviepy` + raw `ffmpeg -filter_complex` (always verify raw commands first or test on a 5-second slice).

## 2. Core Production Recipes
- **Trim / Concatenate / Crossfade**:
  ```bash
  ffmpeg-skill edit a.mp4@5-15 b.mp4@0-10 -o merged.mp4 --crossfade 0.5 --lufs -14
  ```
- **Auto-Remove Pauses / Silence (Talking-Head Jump Cuts)**:
  ```bash
  auto-editor talk.mp4 --margin 0.15sec --edit audio:threshold=4% -o talk_tight.mp4
  ```
- **Facecam Picture-in-Picture (PiP) Overlay**:
  ```bash
  ffmpeg-skill overlay screen.mp4 -o pip.mp4 --video face.mp4 --position bottom-right --scale-percent 25
  ```
- **Speed Ramp / Blur Sensitive Area / Split Grid**:
  ```bash
  ffmpeg-skill speedramp in.mp4 -o ramp.mp4 --speed 2.0 --start 4 --end 8
  ffmpeg-skill redact in.mp4 -o blurred.mp4 --x 300 --y 400 --width 180 --height 45
  ffmpeg-skill grid a.mp4 b.mp4 -o side_by_side.mp4 --cols 2 --rows 1
  ```
- **Background Music Ducking Under Voiceover (FFmpeg `sidechaincompress`)**:
  ```bash
  ffmpeg -y -i voice.mp4 -i bgm.mp3 -filter_complex \
    "[1:a]volume=0.22[bgm];[bgm][0:a]sidechaincompress=threshold=0.03:ratio=8:attack=25:release=350[ducked];[0:a][ducked]amix=inputs=2:duration=first[aout]" \
    -map 0:v -map "[aout]" -c:v copy -c:a aac -b:a 192k mixed.mp4
  ```

## 3. Mandatory Visual & Technical QA
1. Check codec, duration, resolution, and loudness: `ffprobe -v error -show_format -show_streams out.mp4` or `ffmpeg-skill check out.mp4 --platform youtube`.
2. Generate a visual contact sheet (12 key moments in one image) and ALWAYS inspect with `view_file` before delivering:
   ```bash
   ffmpeg -y -i out.mp4 -vf "fps=1/5,scale=320:-1,tile=4x3" -frames:v 1 contact_sheet.png
   ```
