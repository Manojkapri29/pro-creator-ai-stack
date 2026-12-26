---
name: davinci-resolve-and-openmontage
description: Professional NLE & Agentic Video Production skill covering live DaVinci Resolve MCP integration (samuelgursky/davinci-resolve-mcp), FCPXML/Resolve timeline export from auto-editor, OpenMontage end-to-end AI video pipelines (OpenMontageInc/OpenMontage), and pure-code beat-synced showcase videos (Moessif/code-video-showcase).
---

# DaVinci Resolve MCP, OpenMontage & Code-Driven Video Studio

Use this skill for pro desktop NLE workflows (DaVinci Resolve) and end-to-end agentic video production systems.

## 1. Live Desktop DaVinci Resolve MCP (`samuelgursky/davinci-resolve-mcp`)
- Cloned repo: `~/tools/video-repos/samuelgursky__davinci-resolve-mcp` (full 3,600-line reference in `docs/SKILL.md`).
- **Studio Edition**: Enable `Preferences > General > External scripting using -> Local` in DaVinci Resolve, then connect the MCP server in local desktop `~/.gemini/config/mcp_config.json`.
- **Free Edition + Zero-Cost Bridge**:
  - Export frame-accurate jump-cut timelines directly from CLI into DaVinci Resolve / Premiere / Final Cut using `auto-editor`:
    ```bash
    auto-editor raw_footage.mp4 --margin 0.15sec --export resolve -o timeline.fcpxml
    ```
  - Import `timeline.fcpxml` directly into DaVinci Resolve (`File > Import > Timeline`) so all silence cuts arrive as editable non-destructive timeline cuts!

## 2. End-to-End Agentic Video Systems (Local GitHub Toolkits)
- **OpenMontage (`~/tools/video-repos/OpenMontageInc__OpenMontage`, 91k ⭐)**: Prompt-to-video orchestration architecture (scripting -> storyboard -> voiceover -> animation -> editing -> final render).
- **Beat-Synced Pure-Code Showcase Videos (`~/tools/video-repos/Moessif__code-video-showcase`)**: Render crisp UI/product/SaaS launch showcase videos using HTML/Canvas/SVG/Three.js + Python NumPy/SciPy beat sync + FFmpeg — zero generative video API costs!
- Combine with `blender-3d-studio` (3D hero shots), `remotion-motion-graphics` (React motion graphics), and `manim` (technical/math/AI explainers) for a complete studio pipeline.
