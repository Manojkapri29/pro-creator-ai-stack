# AI Engineer Starter Kit (API + Hybrid RAG + LangGraph Agent + MCP v2 + Evals)

Ek **100% runnable, zero-cost-to-start** AI Engineering lab jisme woh sab kuch hai jo real AI Engineer banane mein lagta hai — **bina paid API key ke** offline chalta hai, aur jab chaho `GEMINI_API_KEY` set karke live LLM plug kar sakte ho!

## Kya-Kya Hai Is Kit Mein?

| File | Skill Covered | What It Does |
| :--- | :--- | :--- |
| `rag/hybrid_rag.py` | **RAG & Search** | Heading-aware Markdown chunking + overlap + **BM25 + TF-IDF Cosine + RRF** hybrid retrieval + `MarkItDown` PDF/DOCX/PPTX/XLSX ingestion |
| `agent/workflow.py` | **Agentic AI (LangGraph)** | Stateful `StateGraph` agent with intent routing, safe AST calculator (no `eval()`), `tiktoken` counter, XML `<context>` guardrails, grounded citations + optional Gemini hook |
| `api/app.py` | **API Engineering** | Production **FastAPI + Pydantic v2** REST API (`/health`, `/rag/index`, `/rag/query`, `/agent/run`, `/tokens/count`) + auto `/docs` |
| `mcp_server/server.py` | **Custom MCP Server (v2)** | Uses `mcp` SDK v2 `MCPServer` + `ToolAnnotations` (`readOnlyHint`, `idempotentHint`) |
| `evals/run_eval.py` + `evals/dataset.jsonl` | **LLM Evals** | Golden dataset testing `Recall@3`, keyword hit rate, citation rate, and `p50/p95` latency |
| `open_apis/` | **Free Open APIs (24 Zero-Key)** | Live-verified public APIs (`catalog.json`), SSRF-safe `httpx` client (`client.py`), FastAPI `/open-apis/*` & official free-tier key signup links |
| `auth/` | **App API Key Builder (Free)** | Self-hosted SQLite WAL API key manager (`api_keys.py` + `cli.py`) — 256-bit CSPRNG, SHA-256 hash-only, scopes, rate limits, revoke & rotate |
| `tests/test_ai_kit.py` | **Testing & QA** | Full `pytest` suite covering API, RAG, Agent, MCP tools, Open APIs, API key auth, and security checks |

## Quick Run Commands

```bash
cd ai-engineer-kit

# 1. Run full automated verification suite
python3 -m pytest -v

# 2. Run evaluation benchmark (saves evals/latest_report.json)
python3 evals/run_eval.py

# 3. Start the live AI REST API (OpenAPI docs at http://127.0.0.1:8000/docs)
uvicorn api.app:app --reload --port 8000

# 4. Run custom MCP v2 server (stdio transport)
python3 mcp_server/server.py
```

### Connect to Desktop Antigravity (`~/.gemini/config/mcp_config.json`)
Copy the entry from `mcp_config.ai_kit.json` and replace `/ABS/PATH/TO/` with your real repo path.

## 4-Week AI Engineer Learning Path (Hands-On)
1. **Week 1 — APIs & Validation:** Modify `api/app.py` to add a new Pydantic v2 endpoint (e.g., `/rag/ingest-file` or rate-limit validation) and write a `pytest` test.
2. **Week 2 — Hybrid RAG:** Drop your own PDFs/notes into `data/`, ingest via `MarkItDown`, and benchmark `Recall@3` before/after changing `chunk_words` and `overlap_words`.
3. **Week 3 — Agents & MCP:** Add a new safe tool inside `agent/workflow.py` and expose it via `mcp_server/server.py` (`MCPServer` + `ToolAnnotations`).
4. **Week 4 — Evals & Guardrails:** Add 20 real edge cases / prompt-injection attempts to `evals/dataset.jsonl`, run `python3 evals/run_eval.py`, and plug in `GEMINI_API_KEY` (`use_llm=True`) to compare latency & groundedness.
