---
name: github-tool-installer
description: Curated catalog and workflow for discovering, installing, and connecting free open-source GitHub tools, CLIs, and MCP servers for Data Analysis, Software Engineering, YouTube/Content Creation, 3D Modeling (Blender), and AI Engineering. Use when the user asks to find or install free GitHub tools, connect open-source repos or MCP servers, or bootstrap their complete multi-role creator/engineer stack in a fresh environment.
---
# GitHub Open-Source Tool Connector & Stack Bootstrapper

Use this skill to quickly find, vet, install, and wire up free open-source GitHub tools and MCP servers across Data Analysis, Software Engineering, YouTube/Content Creation, 3D Modeling, and AI Engineering.

## 1. One-Command Multi-Role Stack Bootstrap (Remote VM / Linux)

When starting in a fresh Linux VM, install the user's core free stack in one shot:

```bash
# 1. System tools: Blender (3D) + python3-numpy (GLB export), FFmpeg (video/audio), ImageMagick (thumbnails), Pandoc (docs), SQLite3, Graphviz
sudo apt-get update -qq && sudo DEBIAN_FRONTEND=noninteractive apt-get install -y -qq \
  blender python3-numpy ffmpeg imagemagick pandoc sqlite3 tree graphviz

# 2. Python Data + AI + Creator + 3D + Dev toolkit
pip install -q --no-cache-dir \
  pandas polars duckdb numpy scipy scikit-learn statsmodels matplotlib seaborn plotly openpyxl tabulate \
  trimesh pillow yt-dlp youtube-transcript-api edge-tts faster-whisper markitdown rank-bm25 \
  pytest pytest-cov mypy httpx fastapi uvicorn pydantic tiktoken mcp google-genai openai huggingface-hub

# 3. Clone key GitHub toolkits
mkdir -p ~/tools
[ -d ~/tools/blender-mcp ] || gh repo clone ahujasid/blender-mcp ~/tools/blender-mcp -- --depth 1
[ -d ~/tools/mcp-servers ] || gh repo clone modelcontextprotocol/servers ~/tools/mcp-servers -- --depth 1
```

## 2. Curated Free GitHub Tools Catalog (By Role)

### 3D Modeling & Animation
- **Blender** (`blender/blender` / `apt install blender python3-numpy`): Free 3D modeling, sculpting, animation, Cycles rendering, GLB/OBJ/STL export via `bpy`.
- **Blender MCP** (`ahujasid/blender-mcp`): Connects AI agents directly to live desktop Blender via MCP (`uvx blender-mcp` + `addon.py`).
- **Trimesh** (`mikedh/trimesh`): Python mesh loading, repair, boolean ops, and 3D format conversion.

### Data Analysis & BI
- **DuckDB** (`duckdb/duckdb`): Blazing-fast in-process SQL analytics directly on CSV/Parquet/JSON.
- **Polars** (`pola-rs/polars`): Rust-powered ultra-fast DataFrame library.
- **MarkItDown** (`microsoft/markitdown`): Convert PDF, DOCX, PPTX, Excel, and HTML to clean Markdown for AI & analytics.

### YouTube & Content Creation
- **yt-dlp** (`yt-dlp/yt-dlp`): Industry-standard video/audio/subtitle/metadata CLI for research and repurposing.
- **FFmpeg** (`FFmpeg/FFmpeg`): Automated cutting, 9:16 Shorts cropping, SRT captions, audio loudness normalization.
- **faster-whisper** (`SYSTRAN/faster-whisper`): Fast CPU/GPU Whisper speech-to-text for auto-generating SRT captions in English/Hindi.
- **edge-tts** (`rany2/edge-tts`): Free high-quality neural text-to-speech voiceovers (English, Hindi `hi-IN`, Indian English `en-IN`) + automatic VTT subtitles.
- **Manim** (`ManimCommunity/manim`): Programmatic 2D/3D explainer animations for tech/AI YouTube videos (install on demand when making animated explainers).
- **Remotion** (`remotion-dev/remotion`): Programmatic React-based video creation (install via `npx create-video@latest` on demand).

### Software Engineering & Productivity
- **Ruff** (`astral-sh/ruff`) & **uv** (`astral-sh/uv`): Ultra-fast Python linter/formatter and package runner (`uvx`).
- **FastAPI** (`fastapi/fastapi`) & **Graphviz**: Production Python APIs and programmatic architecture diagrams.
- **GitHub CLI** (`cli/cli` — `gh`): PRs, issues, Actions CI debugging, repo cloning/creation.

### AI & MCP Ecosystem
- **Official MCP Servers** (`modelcontextprotocol/servers`): Reference MCP servers (Filesystem, Git, Fetch, Memory, Sequential Thinking).
- **Rank-BM25** (`dorianbrown/rank_bm25`) & **MCP Python SDK** (`modelcontextprotocol/python-sdk`): Local hybrid RAG retrieval and custom MCP server building.
- **Ollama** (`ollama/ollama`): Free local LLM serving on desktop/GPU machines.

## 3. Discovering & Safely Installing New GitHub Tools

When the user asks for a new free GitHub tool for a specific job:
1. Search with `gh search repos "<keywords>" --sort stars --limit 10 --json fullName,stargazersCount,description,updatedAt,licenseInfo`.
2. Vet before installing: check stars, recent commit activity, open-source license (MIT/Apache-2.0/GPL), and `README.md` (`gh repo view <owner>/<repo>`).
3. Install via the cleanest native method (`apt`, `pip`, `uvx`, `npm`, or shallow `gh repo clone ... -- --depth 1` into `~/tools/<repo>`).
4. Verify the installed binary/import works with a quick `--version` or smoke test before reporting done.
5. Note on MCP servers: In remote Antigravity sessions, run tools via CLI/Python directly; for the user's **local desktop Antigravity**, provide the exact `~/.gemini/config/mcp_config.json` snippet so they can plug in MCP servers like `blender-mcp`.