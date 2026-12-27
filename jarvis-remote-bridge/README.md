# Jarvis Remote Bridge for Antigravity Web / Cloud / Mobile (Zero-Admin)

Connect your Windows laptop directly to **Antigravity Remote (Web/Cloud/Mobile)** over **one single Custom MCP URL** — **bina Windows Admin ID/password, bina UAC prompt, bina `npm install`**.

Gives Antigravity:
- **Screen Eyes:** Live screenshots (`screen_capture`) + all open windows/tabs (`list_windows`)
- **Video Watching:** Sequential screen frames while a video plays (`watch_screen_video`) + YouTube metadata/transcript/thumbnail & local video `ffmpeg` keyframes (`inspect_video`)
- **Local Free AI:** Built-in Ollama (`ollama_list_models`, `ollama_ask`) — no separate `ollama-bridge` URL needed
- **Laptop Assistant Control (Opt-In):** Open apps/URLs, focus windows, click/type/hotkeys/scroll, clipboard, files, system info, and PowerShell commands — with a live real-time audit log in your terminal!

---

## 1-Line Zero-Admin Launch (Windows PowerShell — NO Admin Needed)

Normal Windows PowerShell kholein (*Run as Administrator nahi karna*) aur yeh paste karke Enter dabayein:

**Full Jarvis Control Mode (Screen + Videos + Ollama + Mouse/Keyboard/Apps/Files/Terminal):**
```powershell
[Net.ServicePointManager]::SecurityProtocol='Tls12'; $d="$env:USERPROFILE\jarvis-remote-bridge"; mkdir $d -Force | Out-Null; iwr "https://raw.githubusercontent.com/Manojkapri29/pro-creator-ai-stack/main/jarvis-remote-bridge/start-jarvis-remote.ps1" -UseBasicParsing -OutFile "$d\start-jarvis-remote.ps1"; powershell -NoProfile -ExecutionPolicy Bypass -File "$d\start-jarvis-remote.ps1" -FullControl
```

**Read-Only Eyes Mode (Sirf Screen + Videos + Files Read + Ollama — koi mouse/keyboard/write control nahi):**
```powershell
[Net.ServicePointManager]::SecurityProtocol='Tls12'; $d="$env:USERPROFILE\jarvis-remote-bridge"; mkdir $d -Force | Out-Null; iwr "https://raw.githubusercontent.com/Manojkapri29/pro-creator-ai-stack/main/jarvis-remote-bridge/start-jarvis-remote.ps1" -UseBasicParsing -OutFile "$d\start-jarvis-remote.ps1"; powershell -NoProfile -ExecutionPolicy Bypass -File "$d\start-jarvis-remote.ps1" -ReadOnly
```

---

## Connect in Antigravity (2 Ways)

### Way 1: Antigravity Web / Mobile / Cloud (Remote Agents — No `+ Custom` button needed!)
Antigravity Web (`antigravity.google.com`) ke Plugins page par sirf Marketplace plugins dikhte hain (custom MCP button nahi hota). Isliye:
1. PowerShell chalne par jo secret URL (`https://<random>.trycloudflare.com/mcp/<token>`) clipboard mein copy hua hai, use **Settings → Environment** (ya chat mein dikhne wale secure credential prompt) mein `JARVIS_BRIDGE_URL` ke naam se save karein.
2. Isi chat mein bolein:
   - `Meri screen dekho aur batao kya khula hai`
   - `Screen par chal rahe video ke 4 frames capture karke dekho`
   - `ollama_list_models se mere models dikhao`
   *(Agent directly `client/jarvis-ctl.mjs` ke through aapke laptop bridge ko call karega — new chat ya Plugins button ki zaroorat nahi!)*

### Way 2: Antigravity Desktop App (Native MCP Server)
1. Pehle **Settings → General → Interface Layout** ko **Software Engineering** par set karein *(Knowledge Work layout mein MCP Servers hidden rehte hain)*.
2. Phir **Plugins → Installed** kholein → niche **MCP Servers** tak scroll karein → **`Add MCP Server (+)`** → **`+ Custom`** click karein.
3. Clipboard wala `https://<random>.trycloudflare.com/mcp/<token>` URL paste karein, Name `jarvis-laptop` dein, aur **Add** karein.

---

## Security & Privacy Controls

- **192-bit random secret token** (`.bridge-token`), verified with constant-time comparison.
- **Localhost-only server** (`127.0.0.1:8790`) exposed only while the PowerShell window is open — press `Ctrl+C` or close the window to cut laptop access instantly.
- **Read-Only by default** unless you pass `-FullControl` or pick `[2]` at launch.
- **Live audit log** prints every single tool call and duration in your laptop terminal.

---

## Verify Tests Locally

```bash
node --test jarvis-remote-bridge/test/bridge.test.mjs
```
