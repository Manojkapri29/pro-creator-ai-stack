"""Custom MCP v2 Server exposing Hybrid RAG, LangGraph Agent, Eval, and Token tools.

Plug directly into Antigravity Desktop / IDE / CLI via `mcp_config.ai_kit.json`.
"""

from __future__ import annotations

import sys
from pathlib import Path
from typing import Any

# Ensure sibling packages (`rag`, `agent`) resolve cleanly when launched via stdio.
KIT_ROOT = Path(__file__).resolve().parent.parent
if str(KIT_ROOT) not in sys.path:
    sys.path.insert(0, str(KIT_ROOT))

from mcp.server.mcpserver import MCPServer
from mcp.types import ToolAnnotations

from agent.workflow import count_tokens as _count_tokens
from agent.workflow import run_agent as _run_agent
from open_apis.client import filter_open_apis as _filter_open_apis
from rag.hybrid_rag import build_default_index

mcp = MCPServer("ai-engineer-kit")
_INDEX = build_default_index()


@mcp.tool(
    annotations=ToolAnnotations(
        readOnlyHint=True,
        destructiveHint=False,
        idempotentHint=True,
        openWorldHint=False,
    )
)
def rag_search(query: str, top_k: int = 3) -> dict[str, Any]:
    """Search the local AI Engineering knowledge base using Hybrid BM25 + TF-IDF RRF."""
    if not query.strip():
        return {"error": "query must not be empty", "hits": []}
    bounded_k = max(1, min(top_k, 10))
    hits = _INDEX.search(query, top_k=bounded_k)
    return {"query": query, "hits": [h.to_dict() for h in hits]}


@mcp.tool(
    annotations=ToolAnnotations(
        readOnlyHint=True,
        destructiveHint=False,
        idempotentHint=True,
        openWorldHint=False,
    )
)
def count_tokens(text: str, model: str = "gpt-4o-mini") -> dict[str, Any]:
    """Count tokens using tiktoken for prompt budgeting and cost estimation."""
    return {"model": model, "tokens": _count_tokens(text, model=model)}


@mcp.tool(
    annotations=ToolAnnotations(
        readOnlyHint=True,
        destructiveHint=False,
        idempotentHint=True,
        openWorldHint=False,
    )
)
def eval_score_answer(
    answer: str,
    expected_keywords: list[str],
    must_cite: bool = True,
) -> dict[str, Any]:
    """Score an AI answer deterministically on keyword coverage and citation presence."""
    lowered = answer.lower()
    matched = [kw for kw in expected_keywords if kw.lower() in lowered]
    missing = [kw for kw in expected_keywords if kw.lower() not in lowered]
    has_citation = ("[" in answer and "#c" in answer and "]" in answer)
    keyword_score = len(matched) / len(expected_keywords) if expected_keywords else 1.0
    passed = keyword_score == 1.0 and (has_citation if must_cite else True)
    return {
        "passed": passed,
        "keyword_score": round(keyword_score, 3),
        "matched_keywords": matched,
        "missing_keywords": missing,
        "has_citation": has_citation,
    }


@mcp.tool(
    annotations=ToolAnnotations(
        readOnlyHint=True,
        destructiveHint=False,
        idempotentHint=True,
        openWorldHint=False,
    )
)
def run_ai_agent(query: str) -> dict[str, Any]:
    """Run the LangGraph stateful AI agent (safe math, token counter, or Hybrid RAG)."""
    return _run_agent(query, index=_INDEX, use_llm=False)


@mcp.tool(
    annotations=ToolAnnotations(
        readOnlyHint=True,
        destructiveHint=False,
        idempotentHint=True,
        openWorldHint=False,
    )
)
def list_open_apis(category: str = "", search: str = "") -> dict[str, Any]:
    """Search the curated catalog of 24 zero-key Open APIs and official free-tier API key links."""
    return _filter_open_apis(category=category, search=search, include_free_key_apis=True)


if __name__ == "__main__":
    mcp.run()
