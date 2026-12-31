"""Stateful AI Agent built with LangGraph, safe AST tools, and grounded citations.

Works 100% offline with deterministic synthesis and optionally enhances responses
using Gemini when `GEMINI_API_KEY` is configured and `use_llm=True`.
"""

from __future__ import annotations

import ast
import operator
import os
import re
from typing import Literal, TypedDict

import tiktoken
from langgraph.graph import END, START, StateGraph

from rag.hybrid_rag import HybridRAGIndex, build_default_index

_OPS = {
    ast.Add: operator.add,
    ast.Sub: operator.sub,
    ast.Mult: operator.mul,
    ast.Div: operator.truediv,
    ast.Pow: operator.pow,
    ast.Mod: operator.mod,
    ast.USub: operator.neg,
    ast.UAdd: operator.pos,
}

_CALC_EXPR_RE = re.compile(r"([0-9(][0-9\s+\-*/().%]*[0-9)])")


def safe_calculate(expression: str) -> float:
    """Safely evaluate basic arithmetic via AST (never calls Python eval)."""
    node = ast.parse(expression.strip(), mode="eval")

    def _eval(n: ast.AST) -> float:
        if isinstance(n, ast.Expression):
            return _eval(n.body)
        if isinstance(n, ast.Constant) and isinstance(n.value, (int, float)):
            return float(n.value)
        if isinstance(n, ast.BinOp) and type(n.op) in _OPS:
            right = _eval(n.right)
            if isinstance(n.op, ast.Div) and right == 0:
                raise ZeroDivisionError("Division by zero")
            if isinstance(n.op, ast.Pow) and abs(right) > 100:
                raise ValueError("Exponent too large")
            return float(_OPS[type(n.op)](_eval(n.left), right))
        if isinstance(n, ast.UnaryOp) and type(n.op) in _OPS:
            return float(_OPS[type(n.op)](_eval(n.operand)))
        raise ValueError(f"Unsupported expression element: {type(n).__name__}")

    return _eval(node)


def count_tokens(text: str, model: str = "gpt-4o-mini") -> int:
    try:
        enc = tiktoken.encoding_for_model(model)
    except KeyError:
        enc = tiktoken.get_encoding("cl100k_base")
    return len(enc.encode(text))


class AgentState(TypedDict):
    query: str
    intent: Literal["math", "token_count", "knowledge"]
    use_llm: bool
    citations: list[dict[str, object]]
    tool_calls: list[dict[str, object]]
    trace: list[str]
    answer: str


def _classify_intent(state: AgentState) -> dict[str, object]:
    q = state["query"].lower().strip()
    if "token" in q and ("count" in q or "kitne" in q or "how many" in q):
        intent: Literal["math", "token_count", "knowledge"] = "token_count"
    elif any(k in q for k in ["calculate", "compute", "what is", "kitna"]) and _CALC_EXPR_RE.search(q):
        has_operator = any(op in q for op in ["+", "-", "*", "/", "%"])
        intent = "math" if has_operator else "knowledge"
    else:
        intent = "knowledge"
    return {"intent": intent, "trace": [*state["trace"], f"classify:{intent}"]}


def _route_after_classify(state: AgentState) -> str:
    return "tool_node" if state["intent"] in {"math", "token_count"} else "retrieve_node"


def _tool_node(state: AgentState) -> dict[str, object]:
    q = state["query"]
    tool_calls = list(state["tool_calls"])

    if state["intent"] == "math":
        m = _CALC_EXPR_RE.search(q)
        expr = m.group(1).strip() if m else ""
        try:
            value = safe_calculate(expr)
            tool_calls.append({"tool": "safe_calculate", "input": expr, "output": value})
            answer = f"Calculated `{expr}` = `{value:g}`."
        except (ValueError, SyntaxError, ZeroDivisionError) as exc:
            tool_calls.append({"tool": "safe_calculate", "input": expr, "error": str(exc)})
            answer = f"Could not safely calculate `{expr}`: {exc}"
    else:
        target = q.split(":", 1)[1].strip() if ":" in q else q
        n = count_tokens(target)
        tool_calls.append({"tool": "count_tokens", "input": target, "output": n})
        answer = f"Token count (cl100k_base) for provided text is `{n}` tokens."

    return {
        "tool_calls": tool_calls,
        "answer": answer,
        "trace": [*state["trace"], "tool_node"],
    }


def _synthesize_with_gemini(query: str, citations: list[dict[str, object]]) -> str | None:
    api_key = os.getenv("GEMINI_API_KEY")
    if not api_key:
        return None
    from google import genai

    context_blocks = "\n".join(
        f"[{c['chunk_id']} | {c['section']}]\n{c['text']}" for c in citations
    )
    prompt = (
        "Answer the user question strictly using the text inside <context>. "
        "Cite relevant chunk IDs like [knowledge_base.md#c1]. "
        "If the answer is not in <context>, say you do not have enough grounded context.\n\n"
        f"<context>\n{context_blocks}\n</context>\n\nQuestion: {query}"
    )
    client = genai.Client(api_key=api_key)
    resp = client.models.generate_content(
        model=os.getenv("GEMINI_MODEL", "gemini-2.5-flash"),
        contents=prompt,
    )
    return (resp.text or "").strip() or None


def create_agent(index: HybridRAGIndex | None = None):
    rag_index = index or build_default_index()

    def retrieve_node(state: AgentState) -> dict[str, object]:
        hits = rag_index.search(state["query"], top_k=3)
        citations = [h.to_dict() for h in hits]
        tool_calls = [
            *state["tool_calls"],
            {"tool": "hybrid_rag_search", "input": state["query"], "hits": len(citations)},
        ]
        return {
            "citations": citations,
            "tool_calls": tool_calls,
            "trace": [*state["trace"], f"retrieve:{len(citations)}"],
        }

    def synthesize_node(state: AgentState) -> dict[str, object]:
        citations = state["citations"]
        if not citations:
            return {
                "answer": "No grounded context found in the knowledge base for this question.",
                "trace": [*state["trace"], "synthesize:empty"],
            }

        if state["use_llm"]:
            llm_answer = _synthesize_with_gemini(state["query"], citations)
            if llm_answer:
                return {"answer": llm_answer, "trace": [*state["trace"], "synthesize:gemini"]}

        top = citations[0]
        refs = ", ".join(f"[{c['chunk_id']}]" for c in citations[:2])
        answer = (
            f"Based on {top['section']} {refs}: {top['text']}"
        )
        return {"answer": answer, "trace": [*state["trace"], "synthesize:grounded_local"]}

    graph = StateGraph(AgentState)
    graph.add_node("classify", _classify_intent)
    graph.add_node("tool_node", _tool_node)
    graph.add_node("retrieve_node", retrieve_node)
    graph.add_node("synthesize_node", synthesize_node)

    graph.add_edge(START, "classify")
    graph.add_conditional_edges(
        "classify",
        _route_after_classify,
        {"tool_node": "tool_node", "retrieve_node": "retrieve_node"},
    )
    graph.add_edge("tool_node", END)
    graph.add_edge("retrieve_node", "synthesize_node")
    graph.add_edge("synthesize_node", END)
    return graph.compile()


def run_agent(query: str, index: HybridRAGIndex | None = None, use_llm: bool = False) -> dict[str, object]:
    app = create_agent(index=index)
    initial: AgentState = {
        "query": query,
        "intent": "knowledge",
        "use_llm": use_llm,
        "citations": [],
        "tool_calls": [],
        "trace": [],
        "answer": "",
    }
    final = app.invoke(initial)
    return {
        "query": final["query"],
        "intent": final["intent"],
        "answer": final["answer"],
        "citations": final["citations"],
        "tool_calls": final["tool_calls"],
        "trace": final["trace"],
    }
