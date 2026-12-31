"""Production FastAPI service exposing Hybrid RAG, LangGraph Agent, and Token tools."""

from __future__ import annotations

import hmac
import os
import time
from typing import Annotated, Any

import httpx
from fastapi import Depends, FastAPI, Header, HTTPException
from pydantic import BaseModel, Field

from agent.workflow import count_tokens, run_agent
from auth.api_keys import APIKeyError, APIKeyStore, VerifiedKey
from open_apis.client import fetch_open_api_json, filter_open_apis
from rag.hybrid_rag import build_default_index

app = FastAPI(
    title="AI Engineer Starter Kit API",
    description="Reusable REST API template with Hybrid RAG, LangGraph tool-calling agent, API Key Auth, and Open APIs.",
    version="1.1.0",
)

INDEX = build_default_index()
KEY_STORE = APIKeyStore(db_path=os.getenv("API_KEYS_DB_PATH") or None)


class IndexDocRequest(BaseModel):
    source: str = Field(..., min_length=1, max_length=120)
    content: str = Field(..., min_length=1, max_length=200_000)


class RagQueryRequest(BaseModel):
    query: str = Field(..., min_length=1, max_length=2000)
    top_k: int = Field(default=3, ge=1, le=10)


class AgentRunRequest(BaseModel):
    query: str = Field(..., min_length=1, max_length=2000)
    use_llm: bool = Field(
        default=False,
        description="Set true to synthesize via Gemini when GEMINI_API_KEY is configured.",
    )


class TokenCountRequest(BaseModel):
    text: str = Field(..., max_length=100_000)
    model: str = Field(default="gpt-4o-mini", min_length=1, max_length=64)


@app.get("/health")
def health() -> dict[str, Any]:
    return {
        "status": "ok",
        "chunks_indexed": len(INDEX.chunks),
    }


@app.post("/rag/index")
def rag_index(req: IndexDocRequest) -> dict[str, Any]:
    added = INDEX.add_markdown(req.content, source=req.source)
    if added == 0:
        raise HTTPException(status_code=400, detail="No indexable content found in document.")
    return {"source": req.source, "chunks_added": added, "total_chunks": len(INDEX.chunks)}


@app.post("/rag/query")
def rag_query(req: RagQueryRequest) -> dict[str, Any]:
    t0 = time.perf_counter()
    results = INDEX.search(req.query, top_k=req.top_k)
    latency_ms = round((time.perf_counter() - t0) * 1000, 2)
    return {
        "query": req.query,
        "hits": [r.to_dict() for r in results],
        "latency_ms": latency_ms,
    }


@app.post("/agent/run")
def agent_run(req: AgentRunRequest) -> dict[str, Any]:
    t0 = time.perf_counter()
    result = run_agent(req.query, index=INDEX, use_llm=req.use_llm)
    result["latency_ms"] = round((time.perf_counter() - t0) * 1000, 2)
    return result


@app.post("/tokens/count")
def tokens_count(req: TokenCountRequest) -> dict[str, Any]:
    return {
        "model": req.model,
        "tokens": count_tokens(req.text, model=req.model),
    }


class OpenApiFetchRequest(BaseModel):
    url: str = Field(..., min_length=8, max_length=500)


@app.get("/open-apis/catalog")
def open_apis_catalog(
    category: str = "",
    q: str = "",
    include_free_key_apis: bool = True,
) -> dict[str, Any]:
    return filter_open_apis(
        category=category,
        search=q,
        include_free_key_apis=include_free_key_apis,
    )


@app.post("/open-apis/fetch")
def open_apis_fetch(req: OpenApiFetchRequest) -> dict[str, Any]:
    try:
        return fetch_open_api_json(req.url)
    except ValueError as exc:
        raise HTTPException(status_code=400, detail=str(exc)) from exc
    except httpx.HTTPError as exc:
        raise HTTPException(status_code=502, detail=f"Upstream API error: {exc}") from exc


def require_admin_key(x_admin_key: str = Header(default="")) -> None:
    expected = os.getenv("ADMIN_API_KEY", "")
    if not expected:
        raise HTTPException(
            status_code=503,
            detail="ADMIN_API_KEY env var is not configured. Set it before managing keys over HTTP.",
        )
    if not x_admin_key or not hmac.compare_digest(x_admin_key, expected):
        raise HTTPException(status_code=401, detail="Invalid or missing X-Admin-Key.")


def require_app_key(x_api_key: str = Header(default="")) -> VerifiedKey:
    try:
        return KEY_STORE.verify_key(x_api_key, required_scope="app:read")
    except APIKeyError as exc:
        raise HTTPException(status_code=exc.status_code, detail=str(exc)) from exc


class CreateKeyRequest(BaseModel):
    name: str = Field(..., min_length=1, max_length=100)
    owner: str = Field(default="default", min_length=1, max_length=80)
    prefix: str = Field(default="mk_live", min_length=2, max_length=24)
    scopes: list[str] = Field(default_factory=lambda: ["app:read"])
    rate_limit_per_min: int = Field(default=60, ge=1, le=10000)
    expires_in_days: int | None = Field(default=None, ge=1, le=3650)


@app.post("/keys", dependencies=[Depends(require_admin_key)])
def create_api_key_route(req: CreateKeyRequest) -> dict[str, Any]:
    return KEY_STORE.create_key(
        name=req.name,
        owner=req.owner,
        scopes=req.scopes,
        prefix=req.prefix,
        rate_limit_per_min=req.rate_limit_per_min,
        expires_in_days=req.expires_in_days,
    )


@app.get("/keys", dependencies=[Depends(require_admin_key)])
def list_api_keys_route(owner: str | None = None) -> dict[str, Any]:
    items = KEY_STORE.list_keys(owner=owner)
    return {"count": len(items), "keys": items}


@app.post("/keys/{key_id}/revoke", dependencies=[Depends(require_admin_key)])
def revoke_api_key_route(key_id: str) -> dict[str, Any]:
    try:
        return KEY_STORE.revoke_key(key_id)
    except APIKeyError as exc:
        raise HTTPException(status_code=exc.status_code, detail=str(exc)) from exc


@app.post("/keys/{key_id}/rotate", dependencies=[Depends(require_admin_key)])
def rotate_api_key_route(key_id: str) -> dict[str, Any]:
    try:
        return KEY_STORE.rotate_key(key_id)
    except APIKeyError as exc:
        raise HTTPException(status_code=exc.status_code, detail=str(exc)) from exc


@app.get("/protected/ping")
def protected_ping(key: Annotated[VerifiedKey, Depends(require_app_key)]) -> dict[str, Any]:
    return {
        "ok": True,
        "key_id": key.key_id,
        "owner": key.owner,
        "name": key.name,
        "scopes": key.scopes,
        "remaining_this_min": key.remaining_this_min,
        "usage_count": key.usage_count,
    }
