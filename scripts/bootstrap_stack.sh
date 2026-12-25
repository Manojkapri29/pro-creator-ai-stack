#!/usr/bin/env bash
set -euo pipefail

echo "==> Installing system tools (Blender, FFmpeg, ImageMagick, Pandoc, SQLite3, Graphviz, Cairo/Pango)..."
sudo apt-get update -qq
sudo DEBIAN_FRONTEND=noninteractive apt-get install -y -qq \
  blender python3-numpy ffmpeg imagemagick pandoc sqlite3 tree graphviz libcairo2-dev libpango1.0-dev pkg-config

echo "==> Installing Python Data, AI, 3D, Creator, Office, and Dev stack..."
pip install -q --no-cache-dir \
  pandas polars duckdb numpy scipy scikit-learn statsmodels matplotlib seaborn plotly openpyxl tabulate \
  trimesh pillow yt-dlp youtube-transcript-api edge-tts faster-whisper markitdown rank-bm25 \
  manim streamlit datasette rich typer pypdf pdfplumber python-pptx python-docx \
  pytest pytest-cov mypy httpx fastapi uvicorn pydantic tiktoken mcp google-genai openai huggingface-hub

echo "==> Cloning open-source GitHub toolkits & Agent Skills repos into ~/tools..."
mkdir -p "$HOME/tools/repos"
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

echo "==> Done! All 11 GitHub repos + full Creator/Data/3D/SWE/AI stack installed."
