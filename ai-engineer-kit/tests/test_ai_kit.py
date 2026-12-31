"""Automated verification tests for AI Engineer Starter Kit."""

from __future__ import annotations

import sys
from pathlib import Path

import pytest
from fastapi.testclient import TestClient

KIT_ROOT = Path(__file__).resolve().parent.parent
if str(KIT_ROOT) not in sys.path:
    sys.path.insert(0, str(KIT_ROOT))

from agent.workflow import run_agent, safe_calculate
from api.app import app
from evals.run_eval import run_eval
from mcp_server.server import (
    count_tokens,
    eval_score_answer,
    list_open_apis,
    rag_search,
    run_ai_agent,
)
from open_apis.client import filter_open_apis, validate_catalog_url
from rag.hybrid_rag import HybridRAGIndex, chunk_markdown


def test_chunk_markdown_respects_headings_and_overlap() -> None:
    md = "# Title\n\n## Sec A\n" + " ".join(f"w{i}" for i in range(150)) + "\n\n## Sec B\nhello world"
    chunks = chunk_markdown(md, source="demo.md", chunk_words=100, overlap_words=20)
    assert len(chunks) == 3
    assert chunks[0].section == "Sec A"
    assert chunks[1].section == "Sec A"
    assert chunks[2].section == "Sec B"
    assert chunks[0].text.split()[-20:] == chunks[1].text.split()[:20]


def test_hybrid_rag_search_finds_relevant_section() -> None:
    idx = HybridRAGIndex()
    idx.add_markdown(
        "## FastAPI\nUse Pydantic v2 for validation.\n\n## Blender\nUse Cycles CPU rendering.",
        source="notes.md",
    )
    hits = idx.search("Pydantic schema validation", top_k=1)
    assert len(hits) == 1
    assert hits[0].chunk.section == "FastAPI"


def test_safe_calculate_blocks_unsafe_code() -> None:
    assert safe_calculate("(125 * 4) + 50") == 550.0
    with pytest.raises(ZeroDivisionError):
        safe_calculate("10 / 0")
    with pytest.raises(ValueError):
        safe_calculate("__import__('os').system('echo hacked')")


def test_agent_routes_math_tokens_and_rag() -> None:
    math_res = run_agent("Calculate (20 + 5) * 3")
    assert math_res["intent"] == "math"
    assert "75" in str(math_res["answer"])

    tok_res = run_agent("Count tokens: hello ai engineer")
    assert tok_res["intent"] == "token_count"
    assert "tokens" in str(tok_res["answer"])

    rag_res = run_agent("How does Hybrid RAG combine BM25 and vector search?")
    assert rag_res["intent"] == "knowledge"
    assert rag_res["citations"]
    assert "knowledge_base.md#c" in str(rag_res["answer"])


def test_fastapi_endpoints() -> None:
    client = TestClient(app)
    h = client.get("/health")
    assert h.status_code == 200
    assert h.json()["status"] == "ok"
    assert h.json()["chunks_indexed"] > 0

    q = client.post("/rag/query", json={"query": "MCPServer ToolAnnotations", "top_k": 2})
    assert q.status_code == 200
    assert q.json()["hits"][0]["section"] == "Model Context Protocol (MCP)"

    a = client.post("/agent/run", json={"query": "Calculate 100 / 4"})
    assert a.status_code == 200
    assert "25" in a.json()["answer"]

    t = client.post("/tokens/count", json={"text": "FastAPI agent API"})
    assert t.status_code == 200
    assert t.json()["tokens"] > 0


def test_mcp_tools_directly() -> None:
    res = rag_search("FastAPI Pydantic", top_k=2)
    assert res["hits"]
    tok = count_tokens("Hello MCP v2")
    assert tok["tokens"] > 0
    ev = eval_score_answer("Use Pydantic [kb#c1]", ["Pydantic"], must_cite=True)
    assert ev["passed"] is True
    ag = run_ai_agent("Calculate 7 * 8")
    assert "56" in str(ag["answer"])


def test_eval_harness_passes_all_golden_cases() -> None:
    report = run_eval()
    assert report["pass_rate"] == 1.0
    assert report["recall_at_3"] == 1.0


def test_open_apis_catalog_and_ssrf_guard() -> None:
    all_apis = filter_open_apis()
    assert all_apis["count"] >= 20
    assert all_apis["free_tier_key_apis"]

    weather = filter_open_apis(category="Weather")
    assert weather["count"] >= 2

    assert validate_catalog_url("https://api.frankfurter.dev/v1/latest?base=USD&symbols=INR")
    with pytest.raises(ValueError):
        validate_catalog_url("http://api.frankfurter.dev/v1/latest")
    with pytest.raises(ValueError):
        validate_catalog_url("https://evil.example.com/steal")

    client = TestClient(app)
    resp = client.get("/open-apis/catalog?category=Finance")
    assert resp.status_code == 200
    assert resp.json()["count"] >= 2

    blocked = client.post("/open-apis/fetch", json={"url": "https://127.0.0.1:8000/secret"})
    assert blocked.status_code == 400

    mcp_res = list_open_apis(category="India")
    assert mcp_res["count"] >= 2


def test_api_key_store_lifecycle_and_hash_only_storage(tmp_path: Path) -> None:
    from auth.api_keys import APIKeyError, APIKeyStore

    db_file = tmp_path / "keys.db"
    store = APIKeyStore(db_path=db_file)

    created = store.create_key(
        name="mobile-app",
        owner="manoj",
        prefix="myapp_live",
        scopes=["app:read"],
        rate_limit_per_min=2,
    )
    raw = created["api_key"]
    key_id = created["key_id"]
    assert raw.startswith("myapp_live_")

    # Raw key must never appear in SQLite bytes or list_keys() output
    assert raw.encode("utf-8") not in db_file.read_bytes()
    listed = store.list_keys()
    assert len(listed) == 1
    assert "api_key" not in listed[0]
    assert "key_hash" not in listed[0]

    # Scope enforcement + rate limiting
    verified = store.verify_key(raw, required_scope="app:read")
    assert verified.remaining_this_min == 1
    with pytest.raises(APIKeyError) as scope_exc:
        store.verify_key(raw, required_scope="app:admin")
    assert scope_exc.value.status_code == 403

    store.verify_key(raw, required_scope="app:read")
    with pytest.raises(APIKeyError) as rl_exc:
        store.verify_key(raw, required_scope="app:read")
    assert rl_exc.value.status_code == 429

    # Rotate: old key revoked, new key works
    rotated = store.rotate_key(key_id)
    assert rotated["api_key"].startswith("myapp_live_")
    with pytest.raises(APIKeyError) as old_exc:
        store.verify_key(raw)
    assert old_exc.value.status_code == 401
    assert store.verify_key(rotated["api_key"], required_scope="app:read").owner == "manoj"


def test_fastapi_api_key_routes_fail_closed_and_protect_endpoint(
    tmp_path: Path, monkeypatch: pytest.MonkeyPatch
) -> None:
    import api.app as api_module
    from auth.api_keys import APIKeyStore

    monkeypatch.setattr(api_module, "KEY_STORE", APIKeyStore(db_path=tmp_path / "http_keys.db"))
    client = TestClient(app)

    # Fail closed when ADMIN_API_KEY is unset
    monkeypatch.delenv("ADMIN_API_KEY", raising=False)
    assert client.post("/keys", json={"name": "fe"}).status_code == 503

    # Wrong admin key rejected
    monkeypatch.setenv("ADMIN_API_KEY", "super-secret-admin-test-key")
    assert client.post("/keys", json={"name": "fe"}, headers={"X-Admin-Key": "wrong"}).status_code == 401

    # Issue key -> access protected endpoint -> revoke -> blocked
    res = client.post(
        "/keys",
        json={"name": "web-fe", "owner": "manoj", "prefix": "jarvis_live", "scopes": ["app:read"]},
        headers={"X-Admin-Key": "super-secret-admin-test-key"},
    )
    assert res.status_code == 200
    body = res.json()
    raw_key = body["api_key"]
    key_id = body["key_id"]
    assert raw_key.startswith("jarvis_live_")

    assert client.get("/protected/ping").status_code == 401
    ok = client.get("/protected/ping", headers={"X-API-Key": raw_key})
    assert ok.status_code == 200
    assert ok.json()["owner"] == "manoj"

    rev = client.post(f"/keys/{key_id}/revoke", headers={"X-Admin-Key": "super-secret-admin-test-key"})
    assert rev.status_code == 200
    assert client.get("/protected/ping", headers={"X-API-Key": raw_key}).status_code == 401
