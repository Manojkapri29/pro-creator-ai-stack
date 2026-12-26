---
name: video-captions-and-reels
description: Talking-head Reels, YouTube Shorts, and TikTok editing workflow inspired by kurbaitaev/ghost-editor and Melvynx/video-agent-skills. Handles word-level Whisper transcription (English/Hindi/Hinglish), animated word-highlight ASS/SRT captions (Hormozi/karaoke style via pysubs2 + libass), face-safe vertical 1080x1920 framing, multi-take cleanup, and beat-paced B-roll insertion.
---

# Talking-Head Reels, Shorts & Animated Captions Studio

Use this skill whenever turning raw talking-head footage or long-form YouTube videos into high-retention 9:16 Reels/Shorts with word-synced animated captions.

## 0. Automatic Style Selection (Auto-Pick Best Style Per Video)
When the user does not specify an editing style, automatically inspect the footage/topic and apply the highest-retention matching style:
- **Tech / AI / Data Breakdown (Shorts/Reels)** → **Clean OS / Data Story** (sharp kinetic callout cards, punch-in zooms on hooks, high-contrast cyan/yellow word-highlight captions, crisp UI pops/whooshes).
- **Podcast / Storytelling / Opinion / Hinglish Vlog** → **Face RESULT / Editorial** (warm filmic color grade + subtle grain, two-tier bold captions placed cleanly away from the face, `-14 LUFS` voice + ducked ambient BGM).
- **Coding / Dashboard / Screen Tutorial** → **Tech Tutorial Pro** (`auto-editor` dead-air removal, bottom-right facecam PiP, speed ramps on loading/install waits, zoom focus on key code/charts).
- **Startup / Product Launch / Promo** → **Launch / Cinematic HUD** (Blender 3D hero visual + Remotion/Manim beat-synced motion graphics + high-contrast color grade + energetic cuts).
- **Concept / Math / System Explainer** → **Whiteboard / Vector Explainer** (Manim/SVG animated diagrams synced to voiceover beats).

## 1. End-to-End Reel/Short Pipeline
1. **Normalize & Inspect Raw Footage**:
   - Conform to `1080x1920`, `30 fps`, `-14 LUFS` audio; inspect a contact sheet (`tile=4x3`) via `view_file` to locate the speaker's face & safe caption zone (middle 75% vertical band; never cover the chin/eyes or bottom platform UI).
2. **Word-Level Transcription (`faster-whisper`)**:
   ```python
   from faster_whisper import WhisperModel
   model = WhisperModel("small", device="cpu", compute_type="int8")
   segments, info = model.transcribe("talk.mp4", word_timestamps=True)
   ```
   - Fix brand/technical names cleanly before burning captions.
3. **Remove Dead Air & Bad Takes**:
   - Single clean take: `auto-editor talk.mp4 --margin 0.15sec -o tight.mp4` or `ffmpeg-skill make short talk.mp4 --for shorts`.
   - Multi-take script: keep the cleanest fluent take per sentence, trimming on word timestamps (`start - 0.10s` to `end + 0.22s`).
4. **Animated Word-Highlight Captions (`pysubs2` -> `.ass` -> FFmpeg `ass=` filter)**:
   - Group into crisp **2–4 word chunks** per line (max 1–2 lines), bold sans-serif (`DejaVu Sans` / `Montserrat`), high-contrast thick black outline (`Outline=3`) + active-word pop color (electric yellow `#FFE600` or cyan `#00E5FF`) using ASS `{\c&H00E6FF&}` karaoke/override tags.
   - Burn with `ffmpeg -y -i tight_9x16.mp4 -vf "ass=captions.ass" -c:v libx264 -crf 18 -pix_fmt yuv420p -c:a copy final_short.mp4`.
5. **Retention Pacing & Visual Beats**:
   - Pattern interrupt every 3–5 seconds: subtle punch-in zoom (`1.0 -> 1.08`), B-roll cutaway, stat callout card, or SFX whoosh/pop.
   - Full editorial templates & 21 named Reel styles live in `~/tools/video-repos/kurbaitaev__ghost-editor/` and `~/tools/video-repos/Melvynx__video-agent-skills/`.

## 2. Verification Gate
- Always extract at least 3 frames (`0.5s`, middle, near-end) via `ffmpeg` and inspect with `view_file` to confirm zero clipped captions, zero face overlap, and crisp contrast.
