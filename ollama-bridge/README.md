# Ollama Bridge for Antigravity (Zero-Admin Setup)

Connect your local PC's Ollama models to **Antigravity Remote (Web/Cloud)** or **Antigravity Desktop / IDE / CLI** — **bina Windows Admin ID/password, bina UAC prompt, bina `npm install`**.

## Requirements
- Local Ollama app running (`http://127.0.0.1:11434`)
- Node.js 18+ (zero external npm packages needed)

---

## Mode A: Antigravity Remote (Web / Cloud Chat) — 1-Click Zero-Admin
1. Double-click **`start-remote-bridge.bat`**.
   - Pehli baar chalane par yeh portable `cloudflared.exe` isi user folder mein download karega (no installer, no admin rights).
   - Automatic random secret token generate hoga (`.bridge-token`) aur aapka final HTTPS MCP URL clipboard mein copy ho jayega:
     `https://<random>.trycloudflare.com/mcp/<secret-token>`
2. Antigravity mein:
   - Left sidebar → **Plugins** → **Add** → **Add MCP server** → **`+ Custom`**
   - *(Agar `+ Custom` option na dikhe to **Settings → General → Interface Layout** ko **Software Engineering** par switch karein)*
   - **Name:** `ollama-bridge`
   - **URL:** Clipboard wala URL paste karke **Save** karein.
3. Ek **new conversation** start karein aur poochhein:
   - `ollama-bridge se mere installed models ki list dikhao, phir ollama_ask se "namaste" ka jawab lao`

> **Security Note:** Remote HTTP mode mein `ollama_process_files` (local file reading) by default **OFF** rehta hai taaki sirf `ollama_list_models` aur `ollama_ask` exposed hon. Agar enable karna ho to `set ALLOW_FILE_READ=1` karke launch karein.

---

## Mode B: Antigravity Local (Desktop App / IDE / CLI) — 1-Click Zero-Admin
1. Double-click **`setup-local-antigravity.bat`**.
   - Yeh sirf aapke user folder (`%USERPROFILE%\.gemini\config\mcp_config.json`) mein `ollama-bridge` (`stdio`) add karta hai — koi admin rights nahi chahiye.
2. Antigravity App / IDE / CLI restart karein ya new chat start karein.

---

## Verify Locally
```bash
node --test test/http.test.mjs
```
