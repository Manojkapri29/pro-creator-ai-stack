"""Dynamic Multi-Agent Mission Orchestrator built on LangGraph StateGraph.

Decomposes any engineering, AI, data science, or analytics goal across 5 specialized
agent roles, recalls prior Brain memories, recommends free tools/models/APIs, and
saves every mission back to persistent memory. Optionally synthesizes an executive
blueprint via Gemini when GEMINI_API_KEY is configured and use_llm=True.
"""

from __future__ import annotations

import os
from typing import Any, TypedDict

from langgraph.graph import END, START, StateGraph

from brain.memory import BrainStore

AGENT_ROLES: dict[str, dict[str, Any]] = {
    "software_engineer": {
        "title": "Principal Software Engineer",
        "triggers": ["app", "api", "backend", "frontend", "react", "next", "fastapi", "website", "deploy", "docker", "auth", "key", "bug", "cli", "build", "dashboard"],
        "tools": ["FastAPI", "Pydantic v2", "SQLite WAL / Postgres", "Docker", "GitHub Actions", "API Key Builder"],
        "deliverables": [
            "Modular project structure with typed request/response contracts",
            "Environment-driven config (.env) and zero hardcoded secrets",
            "Dockerfile & one-command launcher script (start.sh / start.ps1)",
        ],
    },
    "ai_engineer": {
        "title": "Staff AI / Agentic Engineer",
        "triggers": ["ai", "agent", "llm", "rag", "mcp", "prompt", "embedding", "model", "hugging", "chatbot", "gemini", "ollama", "voice", "automation"],
        "tools": ["LangGraph", "MCP SDK v2", "Hybrid RAG (BM25 + RRF)", "Hugging Face Hub", "MarkItDown", "tiktoken"],
        "deliverables": [
            "Stateful tool-calling workflow with bounded loops & XML prompt delimiters",
            "Golden evaluation dataset (dataset.jsonl) with Recall@k and latency checks",
            "Typed MCP server tools with readOnly/idempotent annotations",
        ],
    },
    "data_scientist": {
        "title": "Senior Data Scientist",
        "triggers": ["ml", "machine learning", "predict", "forecast", "model", "train", "classification", "regression", "anomaly", "cluster", "feature", "csv", "dataset", "science"],
        "tools": ["scikit-learn", "SciPy", "NumPy", "Pandas", "Hugging Face Datasets"],
        "deliverables": [
            "Baseline train/test pipeline (imputation, scaling/encoding, CV metrics)",
            "Leakage check and quantitative comparison vs naive baseline",
            "Reproducible artifact report (RMSE/R2 or Accuracy/F1)",
        ],
    },
    "data_analyst": {
        "title": "Lead Data Analyst & BI Architect",
        "triggers": ["data", "sql", "analytics", "kpi", "dashboard", "excel", "report", "csv", "chart", "insight", "finance", "traffic", "trend"],
        "tools": ["DuckDB", "Polars", "Pandas", "IQR/Z-score Outlier Checks", "Open APIs"],
        "deliverables": [
            "Automated schema/missingness/duplicate/outlier audit",
            "Reproducible DuckDB SQL KPI queries with clear units & denominators",
            "Top-down executive summary with actionable next steps",
        ],
    },
    "qa_security_reviewer": {
        "title": "QA, Debugging & Security Gatekeeper",
        "triggers": [],  # Always included as the minimum-bug verification gate!
        "tools": ["pytest", "Ruff", "Mypy", "AST Safety Scanner", "Secret-Pattern Scanner"],
        "deliverables": [
            "Automated unit/integration tests covering happy path and edge cases",
            "AST check blocking eval()/exec()/shell=True/pickle.loads() leaks",
            "Clean lint & exit-code-0 verification evidence before shipping",
        ],
    },
}


class MissionState(TypedDict):
    goal: str
    use_llm: bool
    selected_agents: list[str]
    recalled_memories: list[dict[str, Any]]
    workstreams: list[dict[str, Any]]
    recommended_stack: list[str]
    executive_summary: str
    trace: list[str]


def _select_agents(state: MissionState) -> dict[str, object]:
    q = state["goal"].lower()
    picked: list[str] = []
    for role_id, meta in AGENT_ROLES.items():
        if role_id == "qa_security_reviewer":
            continue
        if any(tok in q for tok in meta["triggers"]):
            picked.append(role_id)

    if not picked:
        # Broad/ambiguous big goal -> engage full engineering + AI squad.
        picked = ["software_engineer", "ai_engineer", "data_analyst"]

    picked.append("qa_security_reviewer")
    return {
        "selected_agents": picked,
        "trace": [*state["trace"], f"select_agents:{','.join(picked)}"],
    }


def _synthesize_with_gemini(goal: str, workstreams: list[dict[str, Any]]) -> str | None:
    api_key = os.getenv("GEMINI_API_KEY")
    if not api_key:
        return None
    from google import genai

    roles_text = "\n".join(f"- {w['title']}: {', '.join(w['deliverables'])}" for w in workstreams)
    prompt = (
        "You are a Staff Engineering Lead. Create a concise, concrete, step-by-step execution "
        "blueprint (5-7 bullets, zero fluff) for this project goal using only free open-source tools.\n\n"
        f"<goal>\n{goal}\n</goal>\n\n<agents>\n{roles_text}\n</agents>"
    )
    client = genai.Client(api_key=api_key)
    resp = client.models.generate_content(
        model=os.getenv("GEMINI_MODEL", "gemini-2.5-flash"),
        contents=prompt,
    )
    return (resp.text or "").strip() or None


def create_mission_graph(brain: BrainStore):
    def recall_brain(state: MissionState) -> dict[str, object]:
        memories = brain.recall(state["goal"], limit=3)
        return {
            "recalled_memories": memories,
            "trace": [*state["trace"], f"brain_recall:{len(memories)}"],
        }

    def build_workstreams(state: MissionState) -> dict[str, object]:
        workstreams: list[dict[str, Any]] = []
        stack: list[str] = []
        for idx, role_id in enumerate(state["selected_agents"], start=1):
            meta = AGENT_ROLES[role_id]
            workstreams.append(
                {
                    "step": idx,
                    "agent_id": role_id,
                    "title": meta["title"],
                    "tools": meta["tools"],
                    "deliverables": meta["deliverables"],
                    "status": "ready",
                }
            )
            for tool in meta["tools"]:
                if tool not in stack:
                    stack.append(tool)
        return {
            "workstreams": workstreams,
            "recommended_stack": stack,
            "trace": [*state["trace"], f"workstreams:{len(workstreams)}"],
        }

    def finalize_and_memorize(state: MissionState) -> dict[str, object]:
        summary = None
        mode = "deterministic_local"
        if state["use_llm"]:
            summary = _synthesize_with_gemini(state["goal"], state["workstreams"])
            if summary:
                mode = "gemini_enhanced"

        if not summary:
            agent_names = ", ".join(w["title"] for w in state["workstreams"])
            mem_note = (
                f" Reused {len(state['recalled_memories'])} prior Brain memories."
                if state["recalled_memories"]
                else " Stored as a new Brain memory for future reuse."
            )
            summary = (
                f"Dispatched {len(state['workstreams'])} specialist agents ({agent_names}) "
                f"for '{state['goal']}'. Stack: {', '.join(state['recommended_stack'][:8])}."
                f"{mem_note}"
            )

        brain.remember(
            title=f"Mission: {state['goal'][:70]}",
            content=summary,
            kind="mission",
            tags=state["selected_agents"],
        )
        return {
            "executive_summary": summary,
            "trace": [*state["trace"], f"finalize:{mode}"],
        }

    graph = StateGraph(MissionState)
    graph.add_node("select_agents", _select_agents)
    graph.add_node("recall_brain", recall_brain)
    graph.add_node("build_workstreams", build_workstreams)
    graph.add_node("finalize", finalize_and_memorize)

    graph.add_edge(START, "select_agents")
    graph.add_edge("select_agents", "recall_brain")
    graph.add_edge("recall_brain", "build_workstreams")
    graph.add_edge("build_workstreams", "finalize")
    graph.add_edge("finalize", END)
    return graph.compile()


def run_mission(goal: str, brain: BrainStore, use_llm: bool = False) -> dict[str, Any]:
    clean_goal = goal.strip()
    if not clean_goal:
        raise ValueError("goal must not be empty")

    app = create_mission_graph(brain)
    final = app.invoke(
        {
            "goal": clean_goal,
            "use_llm": use_llm,
            "selected_agents": [],
            "recalled_memories": [],
            "workstreams": [],
            "recommended_stack": [],
            "executive_summary": "",
            "trace": [],
        }
    )
    return {
        "goal": final["goal"],
        "selected_agents": final["selected_agents"],
        "recalled_memories": final["recalled_memories"],
        "workstreams": final["workstreams"],
        "recommended_stack": final["recommended_stack"],
        "executive_summary": final["executive_summary"],
        "trace": final["trace"],
    }
