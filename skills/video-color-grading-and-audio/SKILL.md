---
name: video-color-grading-and-audio
description: Cinematic video color grading and broadcast audio mastering workflow powered by kajisho5/color-grading-skill, FFmpeg filters, and pydub. Covers HDR-to-SDR Rec.709 tonemapping, 3D .cube LUTs, primary exposure/contrast/white-balance/curves, subtle film grain & vignette, voice denoise/EQ/compression, and -14 LUFS YouTube loudness normalization.
---

# Video Color Grading & Broadcast Audio Mastering

Use this skill when making raw camera/phone/screen footage look cinematic and sound broadcast-ready.

## 1. Color Grading Recipes (FFmpeg + `kajisho5/color-grading-skill`)
- **Primary Correction (Exposure, Contrast, Saturation, Gamma)**:
  ```bash
  ffmpeg -y -i in.mp4 -vf "eq=brightness=0.03:contrast=1.08:saturation=1.12:gamma=1.02" -c:v libx264 -crf 18 -c:a copy graded.mp4
  ```
- **Apply a 3D `.cube` Film LUT + Subtle Vignette**:
  ```bash
  ffmpeg -y -i in.mp4 -vf "lut3d=file=cinematic.cube,vignette=PI/6" -c:v libx264 -crf 18 -c:a copy lut_graded.mp4
  ```
- **HDR (PQ/HLG BT.2020) to Clean SDR Rec.709 Tonemapping**:
  ```bash
  ffmpeg -y -i hdr.mov -vf "zscale=t=linear:npl=100,format=gbrpf32le,zscale=p=bt709,tonemap=hable:desat=0,zscale=t=bt709:m=bt709:r=tv,format=yuv420p" -c:v libx264 -crf 18 -c:a copy sdr.mp4
  ```
- **Structured Color Grading Pipeline**: Reference `~/tools/video-repos/kajisho5__color-grading-skill/` for typed `HDR_TO_SDR`, `LUT_APPLY`, `PRIMARY_CORRECTION`, `LEGALIZE`, and `MATCH_CAMERA` contracts.

## 2. Broadcast Voice & Audio Mastering Chain
- **Clean Talking-Head Voice Chain (Highpass 80Hz + Hum/Noise Reduction + Compression + YouTube -14 LUFS)**:
  ```bash
  ffmpeg -y -i raw.mp4 -af "highpass=f=80,afftdn=nf=-25,acompressor=threshold=-18dB:ratio=3:attack=10:release=120:makeup=2,loudnorm=I=-14:TP=-1.5:LRA=11" -c:v copy -c:a aac -b:a 192k mastered.mp4
  ```
- **Measure Loudness Before & After**:
  ```bash
  ffmpeg -i mastered.mp4 -af loudnorm=I=-14:TP=-1.5:LRA=11:print_format=summary -f null -
  ```

## 3. Visual & Audio QA
- Create a side-by-side Before/After comparison frame (`hstack`) and inspect with `view_file` to verify skin tones, shadow detail, and zero clipping before delivering.
