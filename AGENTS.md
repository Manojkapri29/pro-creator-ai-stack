# Master Workspace Playbook — Max-Quality Multi-Role Execution

This workspace is configured for a **Data Analyst, Software Engineer, YouTuber/Content Creator, 3D Artist, and AI Expert**. Whenever working on any task here, automatically combine the installed Antigravity skills and open-source GitHub tools below to deliver **studio-, production-, and boardroom-grade output** on the first pass.

## 1. Automatic Skill & Tool Routing

| Role / Task | Automatically Use Skills | Installed Free Open-Source Tools |
| :--- | :--- | :--- |
| **Software Engineering & APIs** | `spec-and-brainstorm`, `writing-plans`, `test-driven-development`, `software-engineer-pro`, `verification-before-completion` | `ruff`, `mypy`, `pytest`, `fastapi`, `uvicorn`, `httpx`, `docker`, `gh`, `uv` |
| **React / Next.js / Web UI** | `vercel-react-best-practices`, `frontend-design`, `modern-web-guidance`, `generative_ui` | `node`, `npm`, `pnpm`, `yarn`, Tailwind, Chrome DevTools MCP |
| **Bug Fixing & Debugging** | `systematic-debugging`, `test-driven-development`, `verification-before-completion` | Root-cause tracing first, minimal failing test before fix |
| **Data Analysis, SQL & BI** | `data-analyst-pro`, `generative_ui` + `~/tools/repos/anthropics__skills/skills/{xlsx,pdf,pptx}` | `duckdb`, `polars`, `pandas`, `scipy`, `scikit-learn`, `statsmodels`, `matplotlib`, `seaborn`, `plotly`, `openpyxl`, `streamlit`, `datasette`, `sqlite3`, `pypdf`, `pdfplumber`, `python-pptx`, `python-docx` |
| **3D Modeling & Renders** | `blender-3d-studio` | `blender` (headless Cycles CPU, `use_denoising=False`), `trimesh`, `pillow`, `~/tools/blender-mcp` (`ahujasid/blender-mcp`) |
| **YouTube, Shorts & Motion Video** | `youtube-content-creator`, `remotion-motion-graphics` + `~/tools/repos/mvanhorn__last30days-skill` | `ffmpeg`, `imagemagick`, `yt-dlp`, `youtube-transcript-api`, `faster-whisper`, `edge-tts`, `manim`, `remotion` |
| **AI Systems, RAG & Custom MCP** | `ai-engineer-pro`, `mcp-builder`, `github-tool-installer` | `mcp`, `pydantic`, `tiktoken`, `markitdown`, `rank-bm25`, `google-genai`, `openai`, `huggingface-hub`, `~/tools/mcp-servers` |
| **Architecture & Diagrams** | `~/tools/repos/tt-a1i__archify`, `~/tools/repos/addyosmani__agent-skills`, `~/tools/repos/danielmiessler__Fabric` | `graphviz` (`dot`), `pandoc`, Mermaid, interactive standalone HTML |

## 2. Non-Negotiable Quality Bar
1. **Plan Before Heavy Builds**: Break multi-step work into clean, modular files and contracts before coding.
2. **Real Deliverables, Zero Placeholders**: Produce runnable code, real DuckDB/SciPy stats, real `.glb`/`.blend`/`.png` renders, real MP3/VTT voiceovers, and interactive dashboards—never fake numbers or TODO stubs.
3. **Visual Self-Inspection**: Inspect every generated chart, Blender render, thumbnail, Manim/Remotion frame, or UI before presenting; fix framing, overlap, or contrast immediately.
4. **Evidence Before Completion**: Run actual verification commands (`pytest`, `ruff`, `ffprobe`, `ls -lh`, smoke tests) and confirm exit code `0` before declaring done.
5. **No Generic AI Look**: Apply studio-grade design restraint (`frontend-design` / `taste-skill`) and match the user's preferred language cleanly (English, Hindi, or Hinglish).
6. **Fresh Environment Auto-Bootstrap**: If any binary/library is missing in a fresh Linux VM, run `/home/antigravity/tools/bootstrap_stack.sh`.
