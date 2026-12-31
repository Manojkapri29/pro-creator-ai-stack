"""Free Ecosystem Connector: Hugging Face Hub + GitHub Public Search + 24 Zero-Key Open APIs."""

from __future__ import annotations

import json
from pathlib import Path
from typing import Any

import httpx

DEFAULT_UA = "ai-engineer-os/1.0 (+https://github.com/Manojkapri29/pro-creator-ai-stack)"
OPEN_APIS_CATALOG = (
    Path(__file__).resolve().parent.parent.parent
    / "ai-engineer-kit"
    / "open_apis"
    / "catalog.json"
)


def search_hf_hub(query: str = "agent", kind: str = "models", limit: int = 8) -> dict[str, Any]:
    """Search free open-source models or datasets on Hugging Face Hub (no key needed)."""
    from huggingface_hub import HfApi

    bounded = max(1, min(limit, 20))
    clean_q = query.strip() or None
    api = HfApi()
    try:
        if kind == "datasets":
            items = list(api.list_datasets(search=clean_q, sort="downloads", limit=bounded))
            results = [
                {
                    "id": ds.id,
                    "downloads": getattr(ds, "downloads", 0) or 0,
                    "likes": getattr(ds, "likes", 0) or 0,
                    "url": f"https://huggingface.co/datasets/{ds.id}",
                }
                for ds in items
            ]
        else:
            items = list(api.list_models(search=clean_q, sort="downloads", limit=bounded))
            results = [
                {
                    "id": m.id,
                    "pipeline_tag": getattr(m, "pipeline_tag", None) or "general",
                    "downloads": getattr(m, "downloads", 0) or 0,
                    "likes": getattr(m, "likes", 0) or 0,
                    "url": f"https://huggingface.co/{m.id}",
                }
                for m in items
            ]
        return {"source": "huggingface_hub", "kind": kind, "count": len(results), "items": results}
    except Exception as exc:  # noqa: BLE001 — graceful offline/rate-limit fallback for live hub
        return {"source": "huggingface_hub", "kind": kind, "count": 0, "items": [], "error": str(exc)}


def search_github_repos(query: str = "ai agent", limit: int = 8) -> dict[str, Any]:
    """Search top open-source GitHub repositories via the free public REST API."""
    bounded = max(1, min(limit, 20))
    clean_q = query.strip() or "ai agent"
    try:
        with httpx.Client(timeout=8.0, headers={"User-Agent": DEFAULT_UA}) as client:
            resp = client.get(
                "https://api.github.com/search/repositories",
                params={"q": clean_q, "sort": "stars", "order": "desc", "per_page": bounded},
            )
            resp.raise_for_status()
            payload = resp.json()
        items = [
            {
                "name": repo["full_name"],
                "stars": repo.get("stargazers_count", 0),
                "language": repo.get("language") or "mixed",
                "license": (repo.get("license") or {}).get("spdx_id") or "check-repo",
                "description": (repo.get("description") or "")[:140],
                "url": repo["html_url"],
            }
            for repo in payload.get("items", [])
        ]
        return {"source": "github_public_api", "query": clean_q, "count": len(items), "items": items}
    except httpx.HTTPError as exc:
        return {"source": "github_public_api", "query": clean_q, "count": 0, "items": [], "error": str(exc)}


def get_open_apis(category: str = "", search: str = "") -> dict[str, Any]:
    """Load the repo's 24 live-verified zero-key Open APIs catalog + official free-tier signup links."""
    if not OPEN_APIS_CATALOG.exists():
        return {"count": 0, "no_key_open_apis": [], "free_tier_key_apis": []}
    data = json.loads(OPEN_APIS_CATALOG.read_text(encoding="utf-8"))
    cat_q = category.strip().lower()
    text_q = search.strip().lower()

    no_key = [
        item
        for item in data.get("no_key_open_apis", [])
        if (not cat_q or cat_q in str(item["category"]).lower())
        and (
            not text_q
            or text_q in f"{item['name']} {item['category']} {item['use_case']}".lower()
        )
    ]
    return {
        "source_repo": data.get("source_repo"),
        "verified_on": data.get("verified_on"),
        "count": len(no_key),
        "no_key_open_apis": no_key,
        "free_tier_key_apis": data.get("free_tier_key_apis", []),
    }
