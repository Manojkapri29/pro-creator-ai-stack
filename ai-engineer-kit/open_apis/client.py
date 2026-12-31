"""Safe Open API catalog loader and allow-listed HTTPS client (SSRF-safe)."""

from __future__ import annotations

import json
from pathlib import Path
from typing import Any
from urllib.parse import urlparse

import httpx

CATALOG_PATH = Path(__file__).resolve().parent / "catalog.json"
DEFAULT_UA = "pro-creator-ai-stack/1.0 (+https://github.com/Manojkapri29/pro-creator-ai-stack)"


def load_catalog(path: Path | None = None) -> dict[str, Any]:
    target = path or CATALOG_PATH
    return json.loads(target.read_text(encoding="utf-8"))


def get_allowed_hosts(catalog: dict[str, Any] | None = None) -> set[str]:
    data = catalog or load_catalog()
    return {str(item["allowed_host"]).lower() for item in data.get("no_key_open_apis", [])}


def filter_open_apis(
    category: str = "",
    search: str = "",
    include_free_key_apis: bool = True,
) -> dict[str, Any]:
    data = load_catalog()
    cat_q = category.strip().lower()
    text_q = search.strip().lower()

    no_key = []
    for item in data.get("no_key_open_apis", []):
        if cat_q and cat_q not in str(item["category"]).lower():
            continue
        haystack = f"{item['name']} {item['category']} {item['use_case']} {item['sample_url']}".lower()
        if text_q and text_q not in haystack:
            continue
        no_key.append(item)

    result: dict[str, Any] = {
        "source_repo": data.get("source_repo"),
        "verified_on": data.get("verified_on"),
        "count": len(no_key),
        "no_key_open_apis": no_key,
    }
    if include_free_key_apis:
        key_apis = []
        for item in data.get("free_tier_key_apis", []):
            haystack = f"{item['name']} {item['env_var']} {item['free_tier_note']}".lower()
            if text_q and text_q not in haystack:
                continue
            key_apis.append(item)
        result["free_tier_key_apis"] = key_apis
    return result


def validate_catalog_url(url: str, catalog: dict[str, Any] | None = None) -> str:
    parsed = urlparse(url.strip())
    if parsed.scheme != "https":
        raise ValueError("Only https:// URLs are allowed.")
    host = (parsed.hostname or "").lower()
    if host not in get_allowed_hosts(catalog):
        raise ValueError(f"Host '{host}' is not in the verified Open APIs allowlist.")
    return url.strip()


def fetch_open_api_json(url: str, timeout: float = 8.0) -> dict[str, Any]:
    safe_url = validate_catalog_url(url)
    with httpx.Client(timeout=timeout, follow_redirects=True, headers={"User-Agent": DEFAULT_UA}) as client:
        resp = client.get(safe_url)
        resp.raise_for_status()
        content_type = resp.headers.get("content-type", "")
        if "json" not in content_type.lower():
            return {"url": safe_url, "status_code": resp.status_code, "content_type": content_type, "preview": resp.text[:500]}
        return {"url": safe_url, "status_code": resp.status_code, "data": resp.json()}
