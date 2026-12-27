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

## Connect in Antigravity Remote (30 Seconds)

1. PowerShell chalne par ek secret HTTPS URL automatically clipboard me copy ho jayega:
   `https://<random>.trycloudflare.com/mcp/<secret-token>`
2. Antigravity mein:
   - Left sidebar → **Plugins** → **Add** → **Add MCP server** → **`+ Custom`**
   - *(Agar `+ Custom` na dikhe to **Settings → General → Interface Layout** ko **Software Engineering** par switch karein)*
   - **Name:** `jarvis-laptop`
   - **URL:** Clipboard wala URL paste karke **Save** karein.
3. Ek **New Chat** start karein aur test karein:
   - `Meri screen dekho aur batao kya khula hai`
   - `Jo video screen par chal raha hai usko 4 frames capture karke dekho aur samjhao`
   - `ollama_list_models se mere local models dikhao`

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
