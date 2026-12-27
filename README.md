# Pro Creator & AI Engineer Stack (100% Free Open-Source)

A complete, one-command open-source setup for **Data Analysts, Software Engineers, YouTubers/Content Creators, 3D Artists, and AI Engineers** — designed to plug directly into **Antigravity** (and any Agent Skills / MCP client) for studio-, production-, and boardroom-grade output.

---

## What's Inside

| Path | Description |
| :--- | :--- |
| [`AGENTS.md`](./AGENTS.md) | Master AI Company OS & multi-role orchestration playbook + quality gates |
| [`company-os/`](./company-os/) | **4-Tier AI Company Operating System** (`COMPANY_CHARTER.md`, `ORG_CHART.json`, `STARTUP_LAUNCH_PLAYBOOK.md`) — 14 agents from CEO → 5 VPs → 8 Specialists |
| [`skills/`](./skills/) | **20 ready-to-use Agent Skills** (`SKILL.md`) covering Company OS, Data, SWE, React, Remotion, Blender 3D, YouTube, AI/MCP, Superpowers TDD/Debugging/Verification, Office Docs, Diagrams & Trend Research |
| [`scripts/bootstrap_stack.sh`](./scripts/bootstrap_stack.sh) | One-command Linux installer for Blender, FFmpeg, Manim, DuckDB, Polars, `yt-dlp`, `edge-tts`, `faster-whisper`, Streamlit, Datasette, FastAPI, MCP SDK + **11 top GitHub repos** |
| [`scripts/pro-stack`](./scripts/pro-stack) | Health-check CLI (`pro-stack check`, `pro-stack mcp`, `pro-stack bootstrap`) |
| [`config/mcp_config.desktop.json`](./config/mcp_config.desktop.json) | Plug-and-play desktop MCP configuration (Blender MCP, Fetch, Git, Memory, Sequential Thinking, Filesystem) |
| [`GITHUB_REPOS_INDEX.md`](./GITHUB_REPOS_INDEX.md) | Curated catalog of all 11 open-source GitHub repositories wired into this stack |
| [`irc-traffic-counter/`](./irc-traffic-counter/) | **Indian IRC 60–100 Hour Traffic Survey Counter** (`IRC:64-1990`, `IRC:106-1990`, `IRC:SP:19-2020`, 15 vehicle classes, auto-resume SQLite WAL, live formula-driven `.xlsx`, QC re-tag UI, 1-click zero-admin Windows launcher) |
| [`.agents/agents/`](./.agents/agents/) & [`dev-agents/`](./dev-agents/) | **8 Ready-to-Use Antigravity Software Development Agents** (`dev-lead`, `software-architect`, `frontend-engineer`, `backend-engineer`, `debugger-pro`, `qa-test-engineer`, `code-security-reviewer`, `devops-deployer`) + 1-line zero-admin global Windows installer |
| [`jarvis-remote-bridge/`](./jarvis-remote-bridge/) | **1-Click Zero-Admin Remote Laptop MCP Bridge** (Screen Capture, Video Watching, Local Ollama & Opt-In Laptop Control for Antigravity Web/Cloud/Mobile via Cloudflare Tunnel) |
| [`jarvis-pack/`](./jarvis-pack/) | Zero-Admin local Windows MCP pack (`windows-mcp`, `desktop-commander`, `playwright`, `context7`, `memory`, `ollama-bridge`) for Antigravity Desktop / IDE / CLI |
| [`ollama-bridge/`](./ollama-bridge/) | Standalone zero-admin Streamable HTTP + stdio MCP bridge for local Ollama models |
| [`showcase/`](./showcase/) | Working demos: Blender 3D Neon Logo (`bpy`), DuckDB + SciPy KPI Analytics, Hinglish YouTube Script Package, and Manim 720p30 Explainer Intro |

---

## Quick Start (Linux / Remote VM / WSL)

```bash
git clone https://github.com/Manojkapri29/pro-creator-ai-stack.git
cd pro-creator-ai-stack
bash scripts/bootstrap_stack.sh
bash scripts/pro-stack check
```

## Live Desktop Blender MCP Setup
1. Install Blender Desktop (free) and clone `ahujasid/blender-mcp`.
2. In Blender: `Edit > Preferences > Add-ons > Install...` → select `addon.py` → enable **Blender MCP** → press `N` in 3D View → **BlenderMCP** tab → **Connect**.
3. Copy [`config/mcp_config.desktop.json`](./config/mcp_config.desktop.json) into your local `~/.gemini/config/mcp_config.json`.

---

## Included Agent Skills (`skills/`)
- **Engineering & Superpowers:** `spec-and-brainstorm`, `writing-plans`, `test-driven-development`, `systematic-debugging`, `verification-before-completion`, `software-engineer-pro`
- **Web, React & Design:** `vercel-react-best-practices`, `frontend-design`
- **Data Analysis & Office:** `data-analyst-pro`, `office-docs-pro`, `archify-diagrams`
- **YouTube, 3D & Video:** `youtube-content-creator`, `blender-3d-studio`, `remotion-motion-graphics`, `trend-research-last30days`
- **AI, MCP & Automation:** `ai-engineer-pro`, `mcp-builder`, `github-tool-installer`, `pro-output-orchestrator`
