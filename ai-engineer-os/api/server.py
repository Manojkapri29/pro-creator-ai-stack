"""Unified FastAPI server for AI Engineer OS (Brain + Multi-Agent + Data Lab + Free Hub + Quality Gate)."""

from __future__ import annotations

import os
import sys
from pathlib import Path
from typing import Any

OS_ROOT = Path(__file__).resolve().parent.parent
if str(OS_ROOT) not in sys.path:
    sys.path.insert(0, str(OS_ROOT))

from fastapi import FastAPI, HTTPException
from fastapi.responses import FileResponse, HTMLResponse
from pydantic import BaseModel, Field

from brain.memory import BrainStore
from brain.orchestrator import AGENT_ROLES, run_mission
from connectors.free_hub import get_open_apis, search_github_repos, search_hf_hub
from data_lab.analyzer import (
    SAMPLE_CSV,
    profile_csv,
    query_csv_sql,
    train_baseline_model,
)
from quality.gate import audit_python_code

UI_PATH = OS_ROOT / "ui" / "index.html"
BRAIN = BrainStore(db_path=os.getenv("AI_OS_BRAIN_DB") or None)

app = FastAPI(
    title="AI Engineer OS",
    description="100% Free, Shareable Multi-Agent Studio for Software Engineering, AI Engineering, Data Science, Data Analysis & Quality Gates.",
    version="1.0.0",
)


class MissionRequest(BaseModel):
    goal: str = Field(..., min_length=3, max_length=2000)
    use_llm: bool = False


class MemoryRequest(BaseModel):
    title: str = Field(..., min_length=1, max_length=160)
    content: str = Field(..., min_length=1, max_length=20_000)
    kind: str = Field(default="note", min_length=1, max_length=40)
    tags: list[str] = Field(default_factory=list)


class CsvRequest(BaseModel):
    csv_text: str = Field(..., min_length=5, max_length=500_000)


class CsvSqlRequest(CsvRequest):
    sql: str = Field(..., min_length=6, max_length=4000)


class TrainRequest(CsvRequest):
    target_col: str = Field(..., min_length=1, max_length=120)


class AuditRequest(BaseModel):
    code: str = Field(..., min_length=1, max_length=200_000)
    filename: str = Field(default="snippet.py", min_length=1, max_length=120)


@app.get("/", response_class=HTMLResponse)
def serve_ui() -> Any:
    if UI_PATH.exists():
        return FileResponse(UI_PATH, media_type="text/html")
    return HTMLResponse("<h1>AI Engineer OS</h1><p>UI file missing. Visit <a href='/docs'>/docs</a>.</p>")


@app.get("/api/health")
def health() -> dict[str, Any]:
    return {
        "status": "ok",
        "version": "1.0.0",
        "agents": list(AGENT_ROLES.keys()),
        "brain": BRAIN.stats(),
        "llm_enhanced_ready": bool(os.getenv("GEMINI_API_KEY")),
    }


@app.post("/api/mission")
def create_mission(req: MissionRequest) -> dict[str, Any]:
    try:
        return run_mission(req.goal, brain=BRAIN, use_llm=req.use_llm)
    except ValueError as exc:
        raise HTTPException(status_code=400, detail=str(exc)) from exc


@app.get("/api/brain")
def brain_search(q: str = "", kind: str = "", limit: int = 20) -> dict[str, Any]:
    items = BRAIN.recall(q, limit=limit) if q.strip() else BRAIN.list_memories(kind=kind or None, limit=limit)
    return {"count": len(items), "stats": BRAIN.stats(), "items": items}


@app.post("/api/brain")
def brain_add(req: MemoryRequest) -> dict[str, Any]:
    try:
        return BRAIN.remember(title=req.title, content=req.content, kind=req.kind, tags=req.tags)
    except ValueError as exc:
        raise HTTPException(status_code=400, detail=str(exc)) from exc


@app.delete("/api/brain/{mem_id}")
def brain_delete(mem_id: str) -> dict[str, Any]:
    deleted = BRAIN.forget(mem_id)
    if not deleted:
        raise HTTPException(status_code=404, detail=f"Memory '{mem_id}' not found.")
    return {"deleted": True, "id": mem_id}


@app.get("/api/data/sample")
def data_sample() -> dict[str, str]:
    return {"csv_text": SAMPLE_CSV.strip()}


@app.post("/api/data/profile")
def data_profile(req: CsvRequest) -> dict[str, Any]:
    try:
        return profile_csv(req.csv_text)
    except Exception as exc:
        raise HTTPException(status_code=400, detail=str(exc)) from exc


@app.post("/api/data/sql")
def data_sql(req: CsvSqlRequest) -> dict[str, Any]:
    try:
        return query_csv_sql(req.csv_text, req.sql)
    except Exception as exc:
        raise HTTPException(status_code=400, detail=str(exc)) from exc


@app.post("/api/data/train")
def data_train(req: TrainRequest) -> dict[str, Any]:
    try:
        return train_baseline_model(req.csv_text, req.target_col)
    except Exception as exc:
        raise HTTPException(status_code=400, detail=str(exc)) from exc


@app.get("/api/hub/hf")
def hub_hf(q: str = "agent", kind: str = "models", limit: int = 8) -> dict[str, Any]:
    normalized = "datasets" if kind == "datasets" else "models"
    return search_hf_hub(query=q, kind=normalized, limit=limit)


@app.get("/api/hub/github")
def hub_github(q: str = "ai agent", limit: int = 8) -> dict[str, Any]:
    return search_github_repos(query=q, limit=limit)


@app.get("/api/hub/open-apis")
def hub_open_apis(category: str = "", q: str = "") -> dict[str, Any]:
    return get_open_apis(category=category, search=q)


@app.post("/api/quality/audit")
def quality_audit(req: AuditRequest) -> dict[str, Any]:
    return audit_python_code(req.code, filename=req.filename)
