# Jarvis Remote Bridge Implementation Plan

> **For agentic workers:** REQUIRED SUB-SKILL: Use superpowers:subagent-driven-development or superpowers:executing-plans to implement this plan task-by-task. Steps use checkbox (`- [ ]`) syntax for tracking.

**Goal:** Build `jarvis-remote-bridge/`, a zero-admin, zero-`npm install` Streamable HTTP MCP server + Cloudflare Quick Tunnel launcher for Windows so Antigravity Remote (Web/Cloud/Mobile) can see the laptop screen, watch videos (screen sequences, local files, YouTube), query local Ollama, and optionally control the laptop.

**Architecture:** Pure Node.js 18+ ESM modules split cleanly into Ollama client (`server/ollama.mjs`), Windows PowerShell/.NET adapter (`server/windows.mjs`), video inspection & screen-sequence watcher (`server/video.mjs`), and Streamable HTTP MCP server with token auth, SSE keepalive, tool annotations, and live audit logging (`server/http.mjs`). A pure-ASCII zero-admin PowerShell launcher (`start-jarvis-remote.ps1` + `.bat`) downloads portable `cloudflared.exe`, generates a 192-bit secret token, prompts for Read-Only vs Full Control mode, and copies the tokenized MCP URL to clipboard.

**Tech Stack:** Node.js 18+ built-in modules (`node:http`, `node:crypto`, `node:child_process`, `node:fs/promises`, `node:os`, `node:path`, `node:test`), Windows PowerShell 5.1 / .NET (`System.Drawing`, `System.Windows.Forms`, `User32`), Cloudflare Quick Tunnel (`cloudflared.exe`).

**Spec:** `docs/superpowers/specs/2026-12-27-jarvis-remote-bridge-design.md`

## Global Constraints

- Zero external npm packages (`package.json` not required; pure Node.js 18+ ESM `.mjs`).
- Zero Windows Administrator privileges and zero UAC elevation (`#Requires -RunAsAdministrator` and `-Verb RunAs` forbidden).
- Every `.ps1` file must be 100% pure ASCII (`!/[^\x00-\x7F]/`) for Windows PowerShell 5.1 compatibility.
- Default mode is Read-Only (`ALLOW_CONTROL=false`); Full Control tools are hidden from `tools/list` and rejected by `tools/call` unless enabled.
- Secret token checked with `crypto.timingSafeEqual` on `/mcp/<token>` or `Authorization: Bearer <token>`.
- MCP Streamable HTTP protocol versions `2025-06-18`, `2025-03-26`, `2024-11-05` with SSE keepalive and MCP tool annotations (`readOnlyHint`, `destructiveHint`, `idempotentHint`, `openWorldHint`).

## Review Focus

- **Path traversal / invalid paths in `read_file`, `write_file`, `list_files`:** Resolve `~`, shortcuts (`desktop`, `downloads`, `documents`, `home`), reject null bytes, cap file sizes (`64 KB` read / `256 KB` write), and report clear actionable errors for binary or missing files.
- **PowerShell injection in `focus_window`, `open_app_or_url`, `gui_type`, `clipboard_write`:** Pass user strings via environment variables or `-EncodedCommand` / base64 UTF-16LE rather than raw string interpolation into PowerShell code.
- **Long-running or hanging commands / `watch_screen_video`:** Enforce hard bounds (`count` 2..8, `intervalSec` 0.5..10, `timeoutSec` 1..60) and SSE keepalive so Cloudflare tunnels never time out mid-call.
- **YouTube URL variants & caption unavailability:** Support `youtube.com/watch?v=`, `youtu.be/`, `youtube.com/shorts/`, `youtube.com/live/`; gracefully return metadata + thumbnail even when captions are disabled or blocked.
- **Missing optional tools (`ffmpeg`, `ollama`, `cloudflared`):** Degrade cleanly with clear instructions instead of crashing the server.

---

### Task 1: Ollama Client (`server/ollama.mjs`) & Windows Adapter (`server/windows.mjs`)

**Files:**
- Create: `jarvis-remote-bridge/server/ollama.mjs`
- Create: `jarvis-remote-bridge/server/windows.mjs`
- Test: `jarvis-remote-bridge/test/bridge.test.mjs`

**Interfaces:**
- Produces `createOllamaClient({ baseUrl, defaultModel, fetchImpl }) -> { listModels(), pickModel(requested), ask({ prompt, system, model, think }) }`
- Produces `createWindowsAdapter({ runPs, fsOps, platform }) -> { screenCapture({ mode, maxWidth, quality }), listWindows(), systemInfo(), clipboardRead(), clipboardWrite(text), listFiles({ path, maxEntries }), readFileText({ path, startLine, endLine }), writeFileText({ path, content }), openAppOrUrl({ target, args }), focusWindow({ query, pid }), guiClick({ x, y, button, doubleClick }), guiType({ text, keys }), guiScroll({ delta, x, y }), runCommand({ command, cwd, timeoutSec }) }`

- [ ] **Step 1:** Create `jarvis-remote-bridge/server/ollama.mjs` with `createOllamaClient`.
- [ ] **Step 2:** Create `jarvis-remote-bridge/server/windows.mjs` using base64-encoded PowerShell (`-EncodedCommand`) and env-var parameter passing so no user text is ever interpolated raw into PowerShell source, plus pure Node `fs/promises` file helpers (`desktop`/`downloads`/`documents`/`home` shortcut expansion, null-byte guard, binary guard, line slicing).

---

### Task 2: Video Watching & Inspection Module (`server/video.mjs`)

**Files:**
- Create: `jarvis-remote-bridge/server/video.mjs`

**Interfaces:**
- Consumes `windowsAdapter.screenCapture`, `windowsAdapter.listWindows`
- Produces `extractYouTubeId(url) -> string | null`, `parseCaptionXml(xml) -> string`, `createVideoTools({ windows, fetchImpl, execFileImpl, sleepImpl }) -> { watchScreenVideo({ count, intervalSec, maxWidth, quality }), inspectVideo({ source, frameCount, maxTranscriptChars }) }`

- [ ] **Step 1:** Implement `extractYouTubeId` (watch, youtu.be, shorts, live, embed) and `parseCaptionXml` (decodes XML entities, strips tags, collapses whitespace).
- [ ] **Step 2:** Implement `watchScreenVideo` capturing `count` (clamped 2..8) frames at `intervalSec` (clamped 0.5..10) intervals, returning MCP content array of timestamped text + `image/jpeg` blocks.
- [ ] **Step 3:** Implement `inspectVideo`:
  - YouTube URL: fetches oEmbed metadata + watch page caption tracks (`captionTracks`) + thumbnail image (`image/jpeg`), returning structured metadata, transcript (capped), and thumbnail image block.
  - Local video file: validates file exists, inspects with `ffprobe` & extracts evenly-spaced JPEG keyframes with `ffmpeg` if installed, returning metadata + MCP `image` blocks; if `ffmpeg` is absent, returns file size/metadata + fallback hint to play it and call `watch_screen_video`.

---

### Task 3: Streamable HTTP MCP Server (`server/http.mjs`)

**Files:**
- Create: `jarvis-remote-bridge/server/http.mjs`

**Interfaces:**
- Consumes `createOllamaClient`, `createWindowsAdapter`, `createVideoTools`
- Produces `createJarvisRemoteServer(config) -> http.Server`

- [ ] **Step 1:** Implement `createJarvisRemoteServer` exposing:
  - `GET /health` -> `{ ok: true, server: "jarvis-remote-bridge", transport: "streamable-http", mode: "read-only" | "full-control", toolsCount }`
  - Constant-time auth on `/mcp/<token>` and `Authorization: Bearer <token>`
  - `initialize`, `ping`, `tools/list`, `tools/call` (supporting both string and rich MCP content arrays `[text, image]`), notifications (`202`), batch JSON-RPC, and SSE keepalive for `tools/call`
  - 10 read-only tools always registered + 8 control tools registered ONLY when `allowControl` is true
  - MCP tool `annotations` on every tool + live timestamped audit log (`onAudit` hook / console)

---

### Task 4: Zero-Admin Launchers, README & `.gitignore`

**Files:**
- Create: `jarvis-remote-bridge/start-jarvis-remote.ps1` (100% pure ASCII)
- Create: `jarvis-remote-bridge/start-jarvis-remote.bat`
- Create: `jarvis-remote-bridge/README.md`
- Modify: `.gitignore` (ignore `.bridge-token`, `.cloudflared.log`, `cloudflared.exe` anywhere in repo)
- Modify: `README.md` (add `jarvis-remote-bridge` quick-start link)

- [ ] **Step 1:** Write pure-ASCII `start-jarvis-remote.ps1` supporting `-FullControl` / `-ReadOnly` switches or interactive `1/2` mode picker, auto-downloading all server `.mjs` files if launched standalone via 1-liner, auto-downloading portable `cloudflared.exe`, starting Node server, waiting for `/health`, opening tunnel, copying `https://<...>.trycloudflare.com/mcp/<token>` to clipboard, and streaming live audit logs.
- [ ] **Step 2:** Write `start-jarvis-remote.bat` and `jarvis-remote-bridge/README.md` (with 1-line zero-admin PowerShell launch command + Antigravity Remote connect steps).

---

### Task 5: Comprehensive Tests, Verification & Git Push

**Files:**
- Create: `jarvis-remote-bridge/test/bridge.test.mjs`

- [ ] **Step 1:** Write thorough tests covering:
  - Health, auth (401 on missing/wrong token, path token & Bearer), 405 GET, 202 notifications, SSE keepalive.
  - Read-Only mode (10 tools only, rejects `run_command` / `gui_click` / `write_file`).
  - Full-Control mode (all 18 tools, executes mocked GUI/window/clipboard/shell/file tools, verifies audit log).
  - `screen_capture` & `watch_screen_video` returning real MCP `image` + `text` content blocks.
  - `inspect_video` for YouTube (all URL variants, metadata + transcript + thumbnail, fallback when captions missing) and local file (with mocked ffmpeg & fallback without ffmpeg).
  - Security invariants: `start-jarvis-remote.ps1` pure ASCII, no `#Requires -RunAsAdministrator`, no `-Verb RunAs`, BOM-free UTF-8.
- [ ] **Step 2:** Run `node --test jarvis-remote-bridge/test/bridge.test.mjs ollama-bridge/test/http.test.mjs jarvis-pack/test/validate.test.mjs` and confirm 100% pass.
- [ ] **Step 3:** Commit and push cleanly to `origin/main` so the 1-line PowerShell launcher works immediately from GitHub raw URLs.
