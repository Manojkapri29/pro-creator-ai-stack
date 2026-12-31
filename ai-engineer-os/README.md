# AI Engineer OS (100% Free, Open-Source, Shareable Multi-Agent Studio)

Ek **shareable, one-command AI Engineering Environment** jo **Software Engineer + AI Engineer + Data Scientist + Data Analyst + QA/Security Gatekeeper** ko ek hi clean Web Studio + FastAPI backend mein combine karta hai — **bina paid SaaS, bina API key ke**!

## Kya-Kya Hai Iske Andar?

| Module | File | Power |
| :--- | :--- | :--- |
| **Persistent Brain** | `brain/memory.py` | SQLite WAL + **FTS5 BM25** memory across sessions (notes, architecture, bug fixes, missions) |
| **5-Agent Team** | `brain/orchestrator.py` | **LangGraph `StateGraph`** orchestrator (`software_engineer`, `ai_engineer`, `data_scientist`, `data_analyst`, `qa_security_reviewer`) + optional Gemini hook |
| **Data Science & BI Lab** | `data_lab/analyzer.py` | Pandas profiling + IQR outliers + **DuckDB read-only SQL** + **scikit-learn** baseline ML (`Ridge` / `LogisticRegression`) |
| **Free Ecosystem Hub** | `connectors/free_hub.py` | Live **Hugging Face Hub** (models & datasets) + **GitHub Public API** + **24 verified Zero-Key Open APIs** |
| **Minimum-Bug Quality Gate** | `quality/gate.py` | AST syntax check, blocks `eval()`/`exec()`/`pickle`/`shell=True`, flags bare `except:` & hardcoded secret keys |
| **Web Studio UI + REST API** | `api/server.py`, `ui/index.html` | Responsive light/dark UI + full OpenAPI docs at `/docs` |

## 1-Command Launch (Kisi Ko Bhi Share Karo!)

### Linux / macOS / WSL
```bash
git clone https://github.com/Manojkapri29/pro-creator-ai-stack.git
cd pro-creator-ai-stack/ai-engineer-os
bash start.sh
```

### Windows (Zero-Admin PowerShell)
```powershell
git clone https://github.com/Manojkapri29/pro-creator-ai-stack.git
cd pro-creator-ai-stack\ai-engineer-os
powershell -ExecutionPolicy Bypass -File .\start.ps1
```

### Docker (Exact Reproducible Build)
```bash
cd ai-engineer-os
docker compose up --build
```

Open **`http://127.0.0.1:8080`** (Web Studio) or **`http://127.0.0.1:8080/docs`** (API Docs).

> **Optional Live LLM Upgrade:** Set `GEMINI_API_KEY` in your environment (free tier at https://aistudio.google.com/apikey) and tick *Enhance with Gemini* in Mission Control.

## Verify Locally
```bash
ruff check .
python3 -m pytest -v
```
