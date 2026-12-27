# Antigravity Jarvis Pack (100% Free, Open-Source, Zero-Admin)

Gives Antigravity **Aankh (Eyes), Kaan (Ears), Haath (Hands), Yaaddasht (Memory), aur Local AI** — **bina Windows Admin ID/password** ke.

## Included Free Open-Source MCP Servers

| Capability | MCP Server | GitHub Repo | What It Gives Your Agent |
| :--- | :--- | :--- | :--- |
| **Aankh + Windows GUI Haath** | `windows-mcp` | [CursorTouch/Windows-MCP](https://github.com/CursorTouch/Windows-MCP) | See Windows screen, click, type, scroll, open apps |
| **Terminal + Files Haath** | `desktop-commander` | [wonderwhy-er/DesktopCommanderMCP](https://github.com/wonderwhy-er/DesktopCommanderMCP) | Run terminal commands, search/edit files, manage processes |
| **Browser Aankh + Haath** | `playwright` | [microsoft/playwright-mcp](https://github.com/microsoft/playwright-mcp) | Browse sites, fill forms, click UI, take screenshots |
| **Live Docs Aankh** | `context7` | [upstash/context7](https://github.com/upstash/context7) | Fetch up-to-date docs for any library/framework |
| **Yaaddasht (Memory)** | `memory` | [modelcontextprotocol/servers](https://github.com/modelcontextprotocol/servers) | Persistent knowledge-graph memory across chats |
| **Local Free AI** | `ollama-bridge` | `../ollama-bridge` | Use local Ollama models (`gemma4`, `llama3`, `qwen`, etc.) |
| **Kaan + Awaaz (Optional)** | `voicemode` | [mbailey/voicemode](https://github.com/mbailey/voicemode) | Talk to your agent by voice (enable with `-WithVoice`) |

---

## 1-Line Zero-Admin Windows Install (Antigravity Desktop / IDE / CLI)

Normal Windows PowerShell kholein (*Run as Administrator nahi karna*) aur yeh paste karke Enter dabayein:

```powershell
[Net.ServicePointManager]::SecurityProtocol='Tls12'; $d="$env:USERPROFILE\jarvis-pack"; mkdir $d -Force | Out-Null; iwr "https://raw.githubusercontent.com/Manojkapri29/pro-creator-ai-stack/main/jarvis-pack/install-jarvis-pack.ps1" -UseBasicParsing -OutFile "$d\install-jarvis-pack.ps1"; powershell -NoProfile -ExecutionPolicy Bypass -File "$d\install-jarvis-pack.ps1"
```

- **Voice bhi chalu karna ho to** aakhir mein `-WithVoice` add karein.
- Installer automatically aapke existing `%USERPROFILE%\.gemini\config\mcp_config.json` ka backup lekar saare MCP servers safely merge karta hai.
- Install ke baad **Antigravity Desktop App / IDE / `agy` CLI** restart karein aur **New Chat** open karein.

### Safety Note
`windows-mcp` aur `desktop-commander` agent ko aapke PC par direct control dete hain — hamesha Antigravity ki approval prompts padhkar confirm karein aur untrusted external webpages/files ko blindly execute na karwayein.
