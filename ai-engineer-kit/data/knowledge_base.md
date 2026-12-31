# AI Engineering & Antigravity Knowledge Base

## REST API Engineering with FastAPI
A production AI API separates request validation, business logic, and observability.
FastAPI uses Pydantic v2 schemas for strict input and output typing, automatic OpenAPI docs at `/docs`, and async endpoints.
Always expose a `/health` endpoint, validate payload lengths, add timeouts and retries around LLM calls, and never hardcode API keys.

## Hybrid RAG Architecture
Retrieval-Augmented Generation (RAG) grounds LLM answers in verified documents to reduce hallucinations.
Use Microsoft MarkItDown to convert PDF, DOCX, PPTX, and Excel files into clean Markdown before chunking.
Split documents into 300-600 token chunks with 10-15% overlap and store metadata such as source, section, and chunk_id.
Hybrid search combines BM25 lexical matching with vector similarity (TF-IDF locally or dense embeddings in production) using Reciprocal Rank Fusion (RRF).
Measure retrieval quality with Recall@k and MRR independently from generation faithfulness.

## Stateful AI Agents with LangGraph
An AI agent combines an LLM or router, structured state, bounded tool-calling loops, memory, and safety guardrails.
LangGraph models agent workflows as explicit directed graphs (`StateGraph`) with typed state, conditional edges, and checkpointing.
Never execute arbitrary user text with Python `eval()`; use AST-based evaluators or strict allow-listed tool schemas.
Separate system instructions from untrusted context using XML delimiters such as `<context>...</context>` to resist prompt injection.

## Model Context Protocol (MCP)
MCP standardizes how AI agents connect to external tools, databases, files, and APIs.
In `mcp` SDK v2, `FastMCP` was renamed to `MCPServer` (`from mcp.server.mcpserver import MCPServer`).
Add accurate `ToolAnnotations` (`readOnlyHint`, `destructiveHint`, `idempotentHint`, `openWorldHint`) to every tool.
Use `stdio` transport for local desktop Antigravity servers (`~/.gemini/config/mcp_config.json`) and Streamable HTTP for remote bridges.

## Evaluation-Driven AI Development
Build evaluation harnesses before tuning prompts or models.
Create a golden dataset (`dataset.jsonl`) with representative questions, expected sources, expected keywords, and edge cases.
Run deterministic checks (JSON schema validity, citation presence, keyword hits, p50/p95 latency) on every change before adding LLM-as-a-judge rubrics.

## Antigravity Laptop & Chrome Access
Cloud/remote Antigravity runs in a Linux sandbox and cannot directly read your personal Windows laptop files or logged-in desktop Chrome.
For remote Web/Cloud/Mobile sessions, run `jarvis-remote-bridge` in Windows PowerShell (zero-admin) and save its full `https://<tunnel>.trycloudflare.com/mcp/<token>` URL as `JARVIS_BRIDGE_URL`.
For Antigravity Desktop App, IDE, or CLI, install `jarvis-pack` to connect `windows-mcp`, `desktop-commander`, `playwright`, `context7`, `memory`, and `ollama-bridge` natively.
