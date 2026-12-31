"""Automated pytest verification suite for AI Engineer OS."""

from __future__ import annotations

import sys
from pathlib import Path

import pytest
from fastapi.testclient import TestClient

OS_ROOT = Path(__file__).resolve().parent.parent
if str(OS_ROOT) not in sys.path:
    sys.path.insert(0, str(OS_ROOT))

import api.server as server_mod
from brain.memory import BrainStore
from brain.orchestrator import run_mission
from connectors.free_hub import get_open_apis
from data_lab.analyzer import (
    SAMPLE_CSV,
    profile_csv,
    query_csv_sql,
    train_baseline_model,
)
from quality.gate import audit_python_code


def test_brain_store_fts_recall_and_delete(tmp_path: Path) -> None:
    brain = BrainStore(db_path=tmp_path / "brain.db")
    m1 = brain.remember("Hybrid RAG Design", "Use BM25 and Reciprocal Rank Fusion.", kind="architecture", tags=["rag"])
    brain.remember("DuckDB Tips", "Use read-only SQL for CSV analytics.", kind="note", tags=["sql"])

    hits = brain.recall("BM25 fusion")
    assert len(hits) == 1
    assert hits[0]["id"] == m1["id"]
    assert brain.stats()["total_memories"] == 2

    assert brain.forget(m1["id"]) is True
    assert brain.stats()["total_memories"] == 1


def test_orchestrator_selects_relevant_agents_and_memorizes(tmp_path: Path) -> None:
    brain = BrainStore(db_path=tmp_path / "brain.db")
    mission = run_mission(
        "Build a FastAPI SaaS app with LangGraph AI agent and CSV churn ML prediction",
        brain=brain,
        use_llm=False,
    )
    agents = set(mission["selected_agents"])
    assert {"software_engineer", "ai_engineer", "data_scientist", "qa_security_reviewer"}.issubset(agents)
    assert brain.stats()["by_kind"]["mission"] == 1


def test_data_lab_profile_sql_and_ml() -> None:
    prof = profile_csv(SAMPLE_CSV)
    assert prof["rows"] == 20
    assert prof["columns"] == 8
    assert prof["duplicate_rows"] == 0

    sql_res = query_csv_sql(
        SAMPLE_CSV,
        "SELECT channel, COUNT(*) AS cnt FROM data GROUP BY channel ORDER BY cnt DESC",
    )
    assert sql_res["row_count"] == 3

    with pytest.raises(ValueError):
        query_csv_sql(SAMPLE_CSV, "DROP TABLE data")
    with pytest.raises(ValueError):
        query_csv_sql(SAMPLE_CSV, "SELECT * FROM read_csv('/etc/passwd')")

    reg = train_baseline_model(SAMPLE_CSV, target_col="revenue")
    assert reg["task"] == "regression"
    assert "r2" in reg["metrics"]

    clf = train_baseline_model(SAMPLE_CSV, target_col="churned")
    assert clf["task"] == "classification"
    assert "accuracy" in clf["metrics"]


def test_quality_gate_blocks_unsafe_code_and_secrets() -> None:
    clean = audit_python_code("def add(a: int, b: int) -> int:\n    return a + b\n")
    assert clean["passed"] is True
    assert clean["score"] == 100

    bad_code = (
        "import subprocess\n"
        "def run(x):\n"
        "    subprocess.run(x, shell=True)\n"
        "    return eval(x)\n"
    )
    bad = audit_python_code(bad_code)
    assert bad["passed"] is False
    rules = {f["rule"] for f in bad["findings"]}
    assert "subprocess-shell-true" in rules
    assert "unsafe-eval" in rules

    # Construct synthetic secret pattern without committing a real-looking token literal
    fake_secret = "AIza" + "A" * 35
    sec = audit_python_code(f'KEY = "{fake_secret}"\n')
    assert sec["passed"] is False
    assert sec["findings"][0]["rule"] == "secret-leak"


def test_open_apis_hub_loads_catalog() -> None:
    hub = get_open_apis(category="Weather")
    assert hub["count"] >= 2
    assert hub["free_tier_key_apis"]


def test_fastapi_server_routes_and_ui(tmp_path: Path, monkeypatch: pytest.MonkeyPatch) -> None:
    monkeypatch.setattr(server_mod, "BRAIN", BrainStore(db_path=tmp_path / "api_brain.db"))
    client = TestClient(server_mod.app)

    ui = client.get("/")
    assert ui.status_code == 200
    assert "AI Engineer OS" in ui.text

    h = client.get("/api/health")
    assert h.status_code == 200
    assert len(h.json()["agents"]) == 5

    m = client.post("/api/mission", json={"goal": "Build an analytics dashboard with FastAPI and DuckDB"})
    assert m.status_code == 200
    assert "data_analyst" in m.json()["selected_agents"]

    b = client.get("/api/brain?q=analytics")
    assert b.status_code == 200
    assert b.json()["count"] >= 1

    dp = client.post("/api/data/profile", json={"csv_text": SAMPLE_CSV})
    assert dp.status_code == 200
    assert dp.json()["rows"] == 20

    aud = client.post("/api/quality/audit", json={"code": "x = eval('1+1')"})
    assert aud.status_code == 200
    assert aud.json()["passed"] is False

    oa = client.get("/api/hub/open-apis?category=Finance")
    assert oa.status_code == 200
    assert oa.json()["count"] >= 2
