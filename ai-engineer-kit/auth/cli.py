#!/usr/bin/env python3
"""CLI to issue, list, revoke, and rotate free API keys for any app you build."""

from __future__ import annotations

import argparse
import json
import sys
from pathlib import Path

KIT_ROOT = Path(__file__).resolve().parent.parent
if str(KIT_ROOT) not in sys.path:
    sys.path.insert(0, str(KIT_ROOT))

from auth.api_keys import APIKeyError, APIKeyStore


def main() -> int:
    parser = argparse.ArgumentParser(description="Manage self-hosted API keys for your app.")
    parser.add_argument("--db", default=None, help="Path to SQLite key DB (default: auth/api_keys.db)")
    sub = parser.add_subparsers(dest="cmd", required=True)

    create_p = sub.add_parser("create", help="Create a new API key (shown once)")
    create_p.add_argument("--name", required=True, help="Label for the key (e.g., frontend-prod)")
    create_p.add_argument("--owner", default="default", help="App/user owner name")
    create_p.add_argument("--prefix", default="mk_live", help="Key prefix (e.g., myapp_live)")
    create_p.add_argument("--scopes", default="app:read,app:write", help="Comma-separated scopes")
    create_p.add_argument("--rate-limit", type=int, default=60, help="Requests per minute")
    create_p.add_argument("--expires-days", type=int, default=None, help="Optional expiry in days")

    list_p = sub.add_parser("list", help="List API key metadata (never shows raw keys)")
    list_p.add_argument("--owner", default=None, help="Filter by owner")

    revoke_p = sub.add_parser("revoke", help="Revoke an active API key")
    revoke_p.add_argument("key_id", help="Key ID (e.g., key_abc123...)")

    rotate_p = sub.add_parser("rotate", help="Revoke old key and issue a replacement")
    rotate_p.add_argument("key_id", help="Key ID to rotate")
    rotate_p.add_argument("--prefix", default=None, help="Optional new prefix")

    args = parser.parse_args()
    store = APIKeyStore(db_path=args.db)

    try:
        if args.cmd == "create":
            out = store.create_key(
                name=args.name,
                owner=args.owner,
                scopes=[s.strip() for s in args.scopes.split(",") if s.strip()],
                prefix=args.prefix,
                rate_limit_per_min=args.rate_limit,
                expires_in_days=args.expires_days,
            )
        elif args.cmd == "list":
            out = store.list_keys(owner=args.owner)
        elif args.cmd == "revoke":
            out = store.revoke_key(args.key_id)
        else:
            out = store.rotate_key(args.key_id, prefix=args.prefix)
        print(json.dumps(out, indent=2))
        return 0
    except (APIKeyError, ValueError) as exc:
        print(json.dumps({"error": str(exc)}), file=sys.stderr)
        return 1


if __name__ == "__main__":
    raise SystemExit(main())
