---
name: app-api-key-builder
description: Build a 100% free, self-hosted API key management system for any app (FastAPI, Python, Node/Next.js) with 256-bit CSPRNG key generation, readable prefixes, SHA-256 hash-only storage in SQLite WAL/Postgres, constant-time validation, scopes, expiry, per-minute rate limiting, revocation, rotation, and admin endpoints. Use whenever the user asks to create API keys for their own app, protect/monetize API routes, or add API key auth without paid SaaS.
---
# App API Key Builder (100% Free, Self-Hosted)

Use this skill whenever the user wants to **generate, store, validate, rate-limit, revoke, or rotate API keys for an app they are building** — with zero paid auth services required.

> **Important Distinction:** This creates **your own app's API keys** (like `myapp_live_<token>`) so users, frontends, or agents can authenticate to your backend. It does **not** fetch third-party provider keys (like Gemini/OpenAI/Groq) from GitHub — for third-party APIs, link the official free-tier signup page and store the user's own key in `.env` or environment variables.

## 1. Non-Negotiable Security Rules
1. **Generate with CSPRNG**: Use `secrets.token_urlsafe(32)` (Python) or `crypto.randomBytes(32).toString("base64url")` (Node.js) — never `random`, timestamps, or sequential IDs.
2. **Readable Prefixes**: Format keys as `<app>_<env>_<token>` (e.g., `myapp_live_...`, `myapp_test_...`) so leaked keys are immediately identifiable and revocable.
3. **Show Once, Hash Forever**: Store **only** the SHA-256 hex digest (`hashlib.sha256`) + short `key_prefix` in the database. Never store or log the raw API key, and never return it from `GET /keys`.
4. **Constant-Time Verification**: Always compare digests and admin keys using `hmac.compare_digest` (Python) or `crypto.timingSafeEqual` (Node.js).
5. **Fail Closed on Admin Routes**: Gate `POST /keys`, `GET /keys`, `POST /keys/{id}/revoke`, and `POST /keys/{id}/rotate` behind an `ADMIN_API_KEY` environment variable (return `503` when unset, `401` when missing/invalid).
6. **Least Privilege & Abuse Controls**: Attach explicit `scopes` (e.g., `["app:read"]`), optional `expires_at`, and per-key rate limits (`429 Too Many Requests`).
7. **Git Hygiene**: Always add `.env`, `.env.*`, `*.db`, `*.db-wal`, and `*.db-shm` to `.gitignore`.

## 2. Ready-to-Reuse Reference Implementation
In `pro-creator-ai-stack/ai-engineer-kit/`:
- **`auth/api_keys.py`** — Complete SQLite WAL `APIKeyStore` (SHA-256 hash-only, `hmac.compare_digest`, scopes, expiry, revocation, rotation, sliding-window rate limits)
- **`auth/cli.py`** — Terminal CLI to create, list, revoke, and rotate keys for any app
- **`api/app.py`** — FastAPI routes (`POST /keys`, `GET /keys`, `POST /keys/{key_id}/revoke`, `POST /keys/{key_id}/rotate`, `GET /protected/ping`)

### Quick CLI Commands
```bash
# Issue a new app API key (shown once!)
python3 ai-engineer-kit/auth/cli.py create --name "web-frontend" --owner "manoj" --prefix "myapp_live" --scopes "app:read,app:write" --rate-limit 60

# List active/revoked key metadata (no raw keys or hashes)
python3 ai-engineer-kit/auth/cli.py list

# Rotate (revokes old key and issues replacement)
python3 ai-engineer-kit/auth/cli.py rotate <key_id>

# Revoke immediately
python3 ai-engineer-kit/auth/cli.py revoke <key_id>
```

## 3. Free Packages to Install (When Needed)
- **Python (FastAPI):** `fastapi uvicorn pydantic slowapi cryptography python-dotenv` (SQLite3 + `secrets` + `hashlib` + `hmac` are built into Python stdlib!)
- **Node.js / Next.js:** `crypto` (built-in) + `better-sqlite3` or Postgres/Supabase + `express-rate-limit`

## 4. Mandatory Verification Checklist Before Completing
Write and run automated tests proving:
1. Raw key is returned **only** at creation and **never** exists anywhere in the SQLite file or `list_keys()` output.
2. Admin routes return `503` if `ADMIN_API_KEY` is unset and `401` if wrong.
3. Valid key passes (`200`), missing scope fails (`403`), exceeding rate limit returns `429`.
4. Revoked key immediately returns `401`.
5. Rotated old key fails (`401`) while replacement key succeeds (`200`).
