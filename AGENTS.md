# Master Workspace Playbook — AI Company Operating System & Multi-Role Studio

This workspace operates as **Founder Manoj's AI-Native Venture Studio**, combining a **4-Tier Multi-Agent Company Hierarchy** with **20 Agent Skills** and **11 Free Open-Source GitHub Toolkits** to deliver **studio-, production-, and boardroom-grade output** on the first pass.

---

## 1. AI Company Operating System (4-Tier Hierarchy)

Whenever the Founder gives a company-building, startup launch, product, marketing, or multi-department task, operate like a real company using `define_subagent` + `invoke_subagent` (full blueprint in [`pro-creator-ai-stack/company-os/ORG_CHART.json`](pro-creator-ai-stack/company-os/ORG_CHART.json) and [`COMPANY_CHARTER.md`](pro-creator-ai-stack/company-os/COMPANY_CHARTER.md)):

- **Tier 0 — Founder / Chairman (User):** Vision, strategic choices, external approvals (spending, publishing, legal filings, destructive actions).
- **Tier 1 — CEO (`ceo-orchestrator`):** Breaks Founder goals into parallel departmental workstreams, coordinates VPs, enforces quality gates, and reports a crisp Executive Boardroom Brief.
- **Tier 2 — 5 Senior Department Heads / VPs (`enable_subagent_tools: true`, `enable_write_tools: true`):**
  1. **`cpo-research-strategy-head`** *(VP Product, Market Research & Startup Strategy)* -> manages `market-research-analyst`
  2. **`cto-engineering-head`** *(CTO / VP Engineering & AI Architecture)* -> manages `fullstack-engineer`, `ai-mcp-engineer`, `qa-debugger-lead`
  3. **`cmo-marketing-growth-head`** *(CMO / VP Marketing, Sales & Distribution)* -> manages `growth-marketing-lead`, `youtube-content-lead`
  4. **`cdo-data-finance-head`** *(VP Data Analytics, BI & Financial Modeling)* -> manages `data-bi-analyst`
  5. **`cco-creative-studio-head`** *(Creative Director — 3D, UI/UX & Motion)* -> manages `blender-3d-artist`, `video-editor-pro`
- **Tier 3 — 9 Team Leads & Execution Specialists:**
  - `market-research-analyst`, `fullstack-engineer`, `ai-mcp-engineer`, `qa-debugger-lead`, `growth-marketing-lead`, `youtube-content-lead`, `data-bi-analyst`, `blender-3d-artist`, `video-editor-pro`.

> **Smart Routing Rule:** For cross-department initiatives (e.g., launching a company/product/campaign), delegate through `ceo-orchestrator` -> VPs -> Specialists. For single-department quick tasks, invoke that VP or Specialist directly for speed. If subagents aren't defined yet in a fresh session, define the required roles from `company-os/ORG_CHART.json` via `define_subagent` first.

---

## 2. Automatic Skill & Tool Routing

| Role / Task | Automatically Use Skills | Installed Free Open-Source Tools |
| :--- | :--- | :--- |
| **Company & Startup Launch** | `company-os`, `spec-and-brainstorm`, `writing-plans` | `define_subagent` + `invoke_subagent`, `company-os/STARTUP_LAUNCH_PLAYBOOK.md` |
| **Software Engineering & APIs** | `spec-and-brainstorm`, `writing-plans`, `test-driven-development`, `software-engineer-pro`, `verification-before-completion` | `ruff`, `mypy`, `pytest`, `fastapi`, `uvicorn`, `httpx`, `docker`, `gh`, `uv` |
| **React / Next.js / Web UI** | `vercel-react-best-practices`, `frontend-design`, `modern-web-guidance`, `generative_ui` | `node`, `npm`, `pnpm`, `yarn`, Tailwind, Chrome DevTools MCP |
| **Bug Fixing & Debugging** | `systematic-debugging`, `test-driven-development`, `verification-before-completion` | Root-cause tracing first, minimal failing test before fix |
| **Data Analysis, SQL & Finance** | `data-analyst-pro`, `generative_ui`, `office-docs-pro` | `duckdb`, `polars`, `pandas`, `scipy`, `scikit-learn`, `statsmodels`, `matplotlib`, `seaborn`, `plotly`, `openpyxl`, `streamlit`, `datasette`, `sqlite3`, `pypdf`, `pdfplumber`, `python-pptx`, `python-docx` |
| **3D Modeling & Renders** | `blender-3d-studio` | `blender` (headless Cycles CPU, `use_denoising=False`), `trimesh`, `pillow`, `~/tools/blender-mcp` (`ahujasid/blender-mcp`) |
| **Video Editing & Post-Production** | `video-editing-ffmpeg-pro`, `video-captions-and-reels`, `video-color-grading-and-audio`, `davinci-resolve-and-openmontage` | `ffmpeg-skill` (41 CLI tools), `ffmpeg`, `auto-editor`, `scenedetect`, `moviepy`, `pysubs2`, `srt`, `pydub`, `cv2`, `~/tools/video-repos/*` (8 top GitHub video repos) |
| **YouTube, Shorts & Motion Video** | `youtube-content-creator`, `remotion-motion-graphics`, `trend-research-last30days` | `ffmpeg`, `imagemagick`, `yt-dlp`, `youtube-transcript-api`, `faster-whisper`, `edge-tts`, `manim`, `remotion` |
| **AI Systems, RAG & Custom MCP** | `ai-engineer-pro`, `mcp-builder`, `github-tool-installer` | `mcp`, `pydantic`, `tiktoken`, `markitdown`, `rank-bm25`, `google-genai`, `openai`, `huggingface-hub`, `~/tools/mcp-servers` |
| **Architecture & Diagrams** | `archify-diagrams` + `~/tools/repos/{tt-a1i__archify,addyosmani__agent-skills,danielmiessler__Fabric}` | `graphviz` (`dot`), `pandoc`, Mermaid, interactive standalone HTML |

---

## 3. Non-Negotiable Quality Bar
1. **Plan Before Heavy Builds**: Break multi-step work into clean, modular files and contracts before coding.
2. **Real Deliverables, Zero Placeholders**: Produce runnable code, real DuckDB/SciPy stats, formula-driven `.xlsx` financial models, `.pptx` decks, real `.glb`/`.blend`/`.png` renders, real MP3/VTT voiceovers, and interactive dashboards—never fake numbers or TODO stubs.
3. **Visual Self-Inspection**: Inspect every generated chart, Blender render, thumbnail, Manim/Remotion frame, or UI via `view_file` before presenting; fix framing, overlap, or contrast immediately.
4. **Evidence Before Completion**: Run actual verification commands (`pytest`, `ruff`, `ffprobe`, `ls -lh`, smoke tests) and confirm exit code `0` before declaring done.
5. **No Generic AI Look**: Apply studio-grade design restraint (`frontend-design` / `taste-skill`) and match the Founder's language cleanly (English, Hindi, or Hinglish).
6. **Auto-Matched Video Editing Style**: Whenever editing any video without a specified style, automatically analyze the footage/topic and pick the highest-retention editorial style (Clean OS/Data Story for Tech & AI, Face RESULT/Editorial for Podcast/Storytelling, Tech Tutorial Pro for Screen/Coding, Launch Cinematic HUD for Promos, Whiteboard/Manim for Explainers) — complete with face-safe captions, pacing beats, color grade, and `-14 LUFS` audio.
7. **Fresh Environment Auto-Bootstrap**: If any binary/library is missing in a fresh Linux VM, run `/home/antigravity/tools/bootstrap_stack.sh`.
