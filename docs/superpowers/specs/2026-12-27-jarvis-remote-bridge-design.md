# Jarvis Remote Bridge — Design Spec

**Date:** 2026-12-27  
**Target Repo:** `Manojkapri29/pro-creator-ai-stack`  
**Directory:** `jarvis-remote-bridge/`

## 1. Intent & Why

The user primarily chats through **Antigravity Remote (Web/Cloud/Mobile)**, which runs in a cloud Linux VM and cannot run local `stdio` MCP servers from `jarvis-pack/`. They want one zero-admin, 1-click bridge on their Windows laptop that gives Antigravity Remote:
1. **Screen vision** (see what is open and capture screenshots).
2. **Video watching** (watch videos playing on screen via sequential frames, inspect local video files, and read YouTube video metadata/transcripts).
3. **Full laptop assistant tasks** (files, clipboard, system info, local Ollama models, opening apps/URLs, mouse/keyboard GUI actions, and PowerShell commands) — safely controlled by the user.

## 2. Approaches Considered

1. **Jarvis Remote Bridge — Streamable HTTP MCP + Cloudflare Quick Tunnel (Selected)**
   - Reuses the proven zero-admin, zero-`npm install` Node.js 18+ + PowerShell + portable `cloudflared.exe` architecture from `ollama-bridge/`.
   - Exposes all screen, video, Ollama, and laptop tools over **one** tokenized HTTPS MCP URL (`https://<random>.trycloudflare.com/mcp/<token>`).
   - Trade-off: Requires keeping one PowerShell window open on the laptop during active sessions (closing it revokes access immediately).
2. **Local Antigravity Desktop App / `jarvis-pack` + Video MCP**
   - Uses local `stdio` MCP servers (`windows-mcp`, `desktop-commander`, `ollama-bridge`).
   - Rejected because the user works from Antigravity Remote (Web/Cloud), where local `stdio` configs are not loaded.

## 3. Goals, Non-Goals & Anti-Goals

- **Goals:**
  - Zero Windows Administrator rights, zero UAC prompts, zero `npm install`.
  - Single Custom MCP URL in Antigravity (`Plugins -> Add -> Add MCP server -> + Custom`).
  - Native MCP `image` blocks (`image/jpeg`, base64) for screenshots and video frames so the cloud model can directly see the screen and videos.
  - Built-in Ollama tools (`ollama_list_models`, `ollama_ask`) so one bridge replaces needing a separate `ollama-bridge` URL.
  - Live terminal audit log showing every incoming tool call in real time.
  - Explicit safety switch at launch: **Mode 1: Read-Only Eyes** (default) vs **Mode 2: Full Jarvis Control** (`-FullControl` / `ALLOW_CONTROL=1`).
- **Non-Goals:**
  - Persistent background Windows service or unattended always-on remote access.
  - Raw live 60fps video streaming (MCP is request/response; sequential keyframes + transcripts fit the protocol cleanly).
  - macOS/Linux host GUI automation (target laptop is Windows 10/11).
- **Anti-Goals:**
  - Exposing destructive laptop control without user opt-in or without a secret token.
  - Non-ASCII characters in `.ps1` scripts (breaks Windows PowerShell 5.1 parsing).

## 4. Architecture & File Layout

```text
jarvis-remote-bridge/
├── server/
│   ├── http.mjs          # Streamable HTTP MCP server (auth, SSE keepalive, audit log, tool router)
│   ├── windows.mjs       # Windows PowerShell/.NET adapters (screen, windows, sysinfo, GUI, clipboard, shell)
│   ├── video.mjs         # Screen video sequence capture, local video ffmpeg keyframes, YouTube metadata+transcript
│   └── ollama.mjs        # Local Ollama client (list models + ask)
├── start-jarvis-remote.ps1   # Pure-ASCII zero-admin launcher (Node check, mode picker, cloudflared tunnel, clipboard URL)
├── start-jarvis-remote.bat   # 1-click double-click wrapper
├── test/
│   └── bridge.test.mjs   # Full automated Node test suite (mocked Windows/Ollama/YouTube + ASCII/.ps1 checks)
└── README.md             # 1-line PowerShell quick-start + Antigravity Remote setup steps
```

## 5. MCP Tool Surface (18 Tools)

### Read-Only Eyes & Local AI (Always Enabled — 10 Tools)
| Tool | Purpose | Output |
| :--- | :--- | :--- |
| `screen_capture` | Capture full screen or active window (scaled JPEG, default 1280px, q75) | MCP `image` + text metadata (resolution, active window) |
| `list_windows` | List visible open windows (`pid`, `processName`, `title`, foreground, bounds) | Structured JSON text |
| `watch_screen_video` | Capture 2–8 sequential screen frames spaced by `intervalSec` (0.5–10s) | Multiple MCP `image` blocks + timestamps |
| `inspect_video` | Inspect a YouTube URL (title, channel, thumbnail image, captions/transcript) or local video file (ffprobe metadata + ffmpeg keyframes if installed) | Text metadata/transcript + MCP `image` block(s) |
| `system_info` | CPU, RAM, disk free, battery, OS, uptime, monitors | Structured JSON text |
| `list_files` | List directory entries (supports shortcuts: `desktop`, `downloads`, `documents`, `home`) | Formatted directory listing |
| `read_file` | Read plain-text file (optional `startLine`/`endLine`, max 64 KB) | Text content |
| `clipboard_read` | Read current Windows clipboard text | Text |
| `ollama_list_models` | List installed local Ollama models | Model list with sizes |
| `ollama_ask` | Ask a local Ollama model (`prompt`, optional `model`, `system`, `think`) | Model reply |

### Full Control Hands (Enabled ONLY in Full Control Mode `ALLOW_CONTROL=1` — 8 Tools)
| Tool | Purpose |
| :--- | :--- |
| `open_app_or_url` | Launch an app, file, or URL (`Start-Process`) |
| `focus_window` | Focus/bring a window to front by title substring or PID |
| `gui_click` | Left/right/double click at `(x, y)` |
| `gui_type` | Type text or send hotkeys (e.g. `^c`, `%{TAB}`, `{SPACE}`, `{ENTER}`) |
| `gui_scroll` | Mouse wheel scroll up/down at optional `(x, y)` |
| `clipboard_write` | Write text to Windows clipboard |
| `write_file` | Create/overwrite a UTF-8 text file (max 256 KB) |
| `run_command` | Execute a PowerShell command (timeout 15s default / 60s max, output capped at 32 KB) |

## 6. Security Model & Protocol Details

- **Authentication:** 192-bit random hex token stored in `.bridge-token` (gitignored), checked via `crypto.timingSafeEqual` on `/mcp/<token>` or `Authorization: Bearer <token>`.
- **Network binding:** Node HTTP server binds strictly to `127.0.0.1`; public HTTPS access exists only while `cloudflared.exe` runs in the user's open PowerShell window.
- **Least privilege by default:** `ALLOW_CONTROL` defaults to `false`; `tools/list` hides control tools and `tools/call` rejects them unless explicitly enabled at launch.
- **Live audit trail:** Every tool call logs `[HH:MM:SS] TOOL <name> <summary> -> OK/ERR (ms)` in the laptop terminal.
- **MCP compliance:** Streamable HTTP (`2025-06-18`, `2025-03-26`, `2024-11-05`), `Mcp-Session-Id`, SSE keepalive for long calls (`watch_screen_video`, `ollama_ask`, `run_command`), and MCP tool annotations (`readOnlyHint`, `destructiveHint`, `idempotentHint`, `openWorldHint`).

## 7. Verification Strategy

- Automated `node --test jarvis-remote-bridge/test/bridge.test.mjs` verifying:
  - Health endpoint, 401 unauthorized checks, 405 GET check, `initialize`, `notifications/initialized`.
  - Read-Only mode exposes only 10 safe tools and blocks control tools.
  - Full-Control mode exposes all 18 tools and routes every tool cleanly.
  - `screen_capture` and `watch_screen_video` return valid MCP `image` + `text` content blocks.
  - `inspect_video` parses YouTube URLs/metadata/transcripts and handles local files with/without `ffmpeg`.
  - `start-jarvis-remote.ps1` is pure ASCII, has zero `#Requires -RunAsAdministrator` / `-Verb RunAs`, and uses BOM-free UTF-8.
- Existing repo test suites (`ollama-bridge/test/http.test.mjs`, `jarvis-pack/test/validate.test.mjs`) continue passing.
