# Antigravity Software Development Agent Team (8 Specialists)

Ready-to-use custom Antigravity agents stored in [`.agents/agents/`](../.agents/agents/) — automatically discovered in this workspace (Remote Agents, App, IDE, and CLI) and installable globally across **all projects** on your Windows laptop with zero admin rights.

## Included Agents

| Agent | Role | Main / Subagent | When To Use |
| :--- | :--- | :--- | :--- |
| **`dev-lead`** | Engineering Lead & Orchestrator | Main + Subagent | Break down full features/apps, coordinate parallel engineers, enforce quality gates |
| **`software-architect`** | Principal System Architect | Main + Subagent | Architecture trade-offs, DB schemas, API contracts, implementation specs |
| **`frontend-engineer`** | Senior Frontend & UI/UX | Subagent | React, Next.js, Vite, Tailwind, modern CSS, a11y, responsive UI |
| **`backend-engineer`** | Senior Backend & DB | Subagent | Node.js, FastAPI, SQL/PostgreSQL, Firestore, auth, secure APIs |
| **`debugger-pro`** | Root-Cause Debugger | Subagent | Reproduce crashes/bugs, trace root cause, write failing regression test, fix |
| **`qa-test-engineer`** | QA, TDD & Verification | Subagent | Unit/integration/E2E tests, linters, typechecks, release gate |
| **`code-security-reviewer`** | Code & Security Auditor | Subagent | Read-only PR/diff review for bugs, injection, auth flaws, and bloat |
| **`devops-deployer`** | DevOps & Cloud Deployer | Subagent | Dockerfiles, GitHub Actions CI/CD, Cloud Run, Firebase, scripts |

---

## 1-Line Zero-Admin Global Install (All Projects on Your Windows Laptop)

Normal Windows PowerShell kholein (*Admin nahi chahiye*) aur paste karein:

```powershell
[Net.ServicePointManager]::SecurityProtocol='Tls12'; $d="$env:USERPROFILE\dev-agents"; mkdir $d -Force | Out-Null; iwr "https://raw.githubusercontent.com/Manojkapri29/pro-creator-ai-stack/main/dev-agents/install-dev-agents.ps1" -UseBasicParsing -OutFile "$d\install-dev-agents.ps1"; powershell -NoProfile -ExecutionPolicy Bypass -File "$d\install-dev-agents.ps1"
```

Install ke baad yeh saare 8 agents `%USERPROFILE%\.gemini\config\agents\` mein save ho jayenge aur aapke **har project** mein Antigravity App / IDE / `agy` CLI (`/agents`) par automatically milenge!

## How To Use In Chat

- **Auto-delegation:** Simply ask `"dev-lead ke through ek full-stack expense tracker build karo"` or `"code-security-reviewer se is diff ka security audit karwao"`.
- **Parallel Swarm / Team:** Use `/swarm` or `/teamwork` for large multi-file features.
- **Direct Agent Selection:** In Antigravity CLI run `/agents`, or pick `dev-lead` / `software-architect` in Antigravity App.
