---
name: youtube-content-creator
description: 'End-to-end YouTube and social content creation workflow in English, Hindi, or Hinglish: competitor & transcript research (yt-dlp, youtube-transcript-api), high-retention hooks and scripts, SEO titles/descriptions/tags/chapters, high-CTR thumbnail concepts and 3D/AI generation, FFmpeg video editing (Shorts/Reels 9:16 repurposing, SRT subtitle burn-in, loudness normalization), and free neural voiceover drafts (edge-tts). Use when planning, scripting, researching, editing, or packaging YouTube videos, Shorts, Reels, or podcasts.'
---
# YouTube & Content Creator Studio

Use this skill to research, script, package, edit, and repurpose high-performing YouTube videos and short-form clips.

## 1. Environment Check & Auto-Bootstrap

```bash
which ffmpeg yt-dlp edge-tts 2>&1 || true
```

If missing in a fresh VM:

```bash
sudo apt-get update -qq && sudo DEBIAN_FRONTEND=noninteractive apt-get install -y -qq ffmpeg imagemagick
pip install -q yt-dlp youtube-transcript-api edge-tts faster-whisper pillow
```

## 2. Research & Transcript Extraction (GitHub Open-Source Tools)

- **Inspect competitor video metadata (no full download needed)**:
  ```bash
  yt-dlp --dump-json --skip-download "<YOUTUBE_URL>" | jq '{title, duration, view_count, like_count, tags, upload_date}'
  ```
- **Fetch auto/manual transcripts for topic research or repurposing**:
  ```python
  from youtube_transcript_api import YouTubeTranscriptApi
  api = YouTubeTranscriptApi()
  transcript = api.fetch("<VIDEO_ID>", languages=["en", "hi"])
  text = " ".join(s.text for s in transcript)
  ```
- **Download subtitles or audio for editing**:
  ```bash
  yt-dlp --write-auto-subs --sub-lang en,hi --skip-download "<YOUTUBE_URL>"
  ```
- **Auto-generate accurate SRT captions from local audio/video (`faster-whisper`)**:
  ```python
  from faster_whisper import WhisperModel
  model = WhisperModel("small", device="cpu", compute_type="int8")
  segments, _ = model.transcribe("input.mp4")
  ```

## 3. High-Retention Script & Packaging Framework

Match the user's preferred language/tone (English, Hindi, or Hinglish). Deliver:
1. **3-5 High-CTR Title Options**: Curiosity gap, clear payoff, under 60 characters.
2. **2-3 Thumbnail Concepts**: Max 2-4 bold words, strong visual contrast, clear focal subject (combine with `generate_image` or `blender-3d-studio` for 3D renders).
3. **Hook (0:00-0:30)**: Open with immediate stakes/payoff (no slow "Hey guys welcome back" intros); show proof or visual preview in the first 10 seconds.
4. **Structured Chapters**: Clear beats with `[B-ROLL]`, `[ON-SCREEN GRAPHIC]`, and `[PATTERN INTERRUPT]` cues every 30-45 seconds.
5. **SEO Description, Chapters & Tags**: Keyword-rich first 2 lines, timestamped chapters (`00:00`), CTA/links, and targeted tags.

## 4. Video, Audio & Shorts Post-Production (`ffmpeg`)

- **YouTube Broadcast Audio Loudness Normalization (-14 LUFS)**:
  ```bash
  ffmpeg -y -i input.mp4 -af loudnorm=I=-14:TP=-1.5:LRA=11 -c:v copy output_norm.mp4
  ```
- **Repurpose 16:9 Long-Form to 9:16 YouTube Shorts / Reels (center crop + 1080x1920)**:
  ```bash
  ffmpeg -y -ss 00:01:10 -t 45 -i input.mp4 -vf "crop=ih*9/16:ih,scale=1080:1920" -c:v libx264 -crf 18 -c:a aac short.mp4
  ```
- **Burn SRT Subtitles with Bold Creator Styling**:
  ```bash
  ffmpeg -y -i short.mp4 -vf "subtitles=captions.srt:force_style='FontName=DejaVu Sans,FontSize=18,PrimaryColour=&H00FFFFFF,OutlineColour=&H00000000,Outline=2,Alignment=2,MarginV=60'" -c:a copy short_subbed.mp4
  ```
- **Generate Free Neural Voiceover Drafts (`edge-tts`)**:
  ```bash
  # List Hindi/Indian English voices: edge-tts --list-voices | grep -E "hi-IN|en-IN"
  edge-tts --voice "en-IN-PrabhatNeural" --text "Your script line here" --write-media vo.mp3 --write-subtitles vo.vtt
  ```

## 5. Verification

Always verify rendered video/audio outputs with `ffprobe` (`ffprobe -v error -show_format -show_streams output.mp4`) and visually inspect thumbnails/frames using `view_file`.