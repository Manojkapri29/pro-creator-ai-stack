#!/usr/bin/env bash
set -euo pipefail

echo "==> Installing system tools (Blender, FFmpeg, ImageMagick, Pandoc, SQLite3, Graphviz, Cairo/Pango)..."
sudo apt-get update -qq
sudo DEBIAN_FRONTEND=noninteractive apt-get install -y -qq \
  blender python3-numpy ffmpeg imagemagick pandoc sqlite3 tree graphviz libcairo2-dev libpango1.0-dev pkg-config

echo "==> Installing Python Data, AI, 3D, Video Editing, Creator, Office, and Dev stack..."
pip install -q --no-cache-dir \
  pandas polars duckdb numpy scipy scikit-learn statsmodels matplotlib seaborn plotly openpyxl tabulate \
  trimesh pillow yt-dlp youtube-transcript-api edge-tts faster-whisper markitdown rank-bm25 \
  manim streamlit datasette rich typer pypdf pdfplumber python-pptx python-docx \
  auto-editor scenedetect opencv-python-headless moviepy pysubs2 srt pydub \
  pytest pytest-cov mypy httpx fastapi uvicorn pydantic tiktoken mcp google-genai openai huggingface-hub

echo "==> Installing ffmpeg-skill CLI (kajisho5/ffmpeg-skill)..."
npm install -g ffmpeg-skill

echo "==> Cloning open-source GitHub toolkits, Agent Skills & Video Editing repos into ~/tools..."
mkdir -p "$HOME/tools/repos" "$HOME/tools/video-repos"
[ -d "$HOME/tools/blender-mcp" ] || gh repo clone ahujasid/blender-mcp "$HOME/tools/blender-mcp" -- --depth 1
[ -d "$HOME/tools/mcp-servers" ] || gh repo clone modelcontextprotocol/servers "$HOME/tools/mcp-servers" -- --depth 1

for repo in \
  obra/superpowers \
  anthropics/skills \
  addyosmani/agent-skills \
  Leonxlnx/taste-skill \
  mvanhorn/last30days-skill \
  vercel-labs/agent-skills \
  tt-a1i/archify \
  danielmiessler/Fabric \
  haidrrrry/claude-remotion-skill
do
  dir="$HOME/tools/repos/${repo//\//__}"
  [ -d "$dir" ] || gh repo clone "$repo" "$dir" -- --depth 1
done

for vrepo in \
  kajisho5/ffmpeg-skill \
  kajisho5/color-grading-skill \
  kajisho5/video-editing-skill \
  kurbaitaev/ghost-editor \
  samuelgursky/davinci-resolve-mcp \
  Moessif/code-video-showcase \
  Melvynx/video-agent-skills \
  OpenMontageInc/OpenMontage
do
  vdir="$HOME/tools/video-repos/${vrepo//\//__}"
  [ -d "$vdir" ] || gh repo clone "$vrepo" "$vdir" -- --depth 1
done

echo "==> Done! All 19 GitHub repos + full Video Editing/Creator/Data/3D/SWE/AI stack installed."
