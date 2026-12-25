---
name: remotion-motion-graphics
description: Create and edit professional motion graphics videos with Remotion (React-based video). Use this skill EVERY time the user wants to create a video, edit a video, animate something, build an intro/outro/logo animation, make a Reel/Short/promo/launch video, add text animations or captions to footage, composite images and B-roll into a video, or mentions Remotion, motion graphics, video rendering, or "make this video look better/less generic". Always read this skill BEFORE writing any Remotion code.
---
# Remotion Motion Graphics

Remotion renders React components frame-by-frame into video. Code quality is not the bottleneck — **motion design craft is**.

## Non-Negotiable Rules (Apply to Every Composition)
1. **NEVER use linear interpolation.** Every `interpolate()` uses an easing curve; every entrance prefers `spring()`. Always set `extrapolateLeft/Right: "clamp"`.
2. **Entrances animate 2–3 properties together** (`opacity` + `translateY` + `scale`). Never a lone opacity fade.
3. **Stagger everything** (3–6 frame offsets for lists, words, cards). Nothing enters simultaneously.
4. **Exits are faster than entrances** (~10 frames vs ~20 frames).
5. **Five-layer stack per scene** (bottom to top): background mesh/gradient -> assets -> graphics/typography -> color grade -> grain + vignette. Never flat solid backgrounds.
6. **Every still image gets Ken Burns** (slow scale `1 -> 1.08` + subtle pan). Every video asset uses `<OffthreadVideo>`, never `<Video>`.
7. **Idle elements breathe**: anything on screen >2s gets subtle sinusoidal micro-motion.
8. **Derive all timing from `fps`** via `useVideoConfig()`. No magic frame numbers.
9. **Centralize one `src/theme.ts` object** (colors, easings, spring presets, fonts).
10. **Render -> extract frames -> visually inspect -> fix -> re-render.** Never deliver an unverified render.

## Workflow
1. **Scope**: Duration, fps (30 default), dimensions (`1080x1920` Shorts/Reels, `1920x1080` YouTube), assets, audio.
2. **Setup**: `npm install remotion @remotion/cli react react-dom @remotion/transitions` (full reference patterns & `assets/theme.ts` live in `~/tools/repos/haidrrrry__claude-remotion-skill/remotion-motion-graphics/`).
3. **Pacing**: HIT -> hold (15–20 frames) -> build -> HIT. Motion starts within first 15 frames; never >90 frames without a visual beat. Keep critical 9:16 text inside the middle 75% safe zone.
4. **Render**: `npx remotion render src/index.ts <CompId> out/video.mp4 --codec h264 --crf 17` (pass `--browser-executable=<path>` if sandbox Chromium download is blocked).
5. **Verify**: Extract key frames (`npx remotion still` or `ffmpeg -v error -ss 1.5 -i out/video.mp4 -frames:v 1 check.png`) and inspect with `view_file` for spacing, contrast, safe zones, and layer order before delivering.