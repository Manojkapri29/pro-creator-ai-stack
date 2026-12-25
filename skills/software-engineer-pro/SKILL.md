---
name: software-engineer-pro
description: Full-lifecycle software engineering workflows including system design, clean architecture, automated testing (pytest, vitest/jest), linting and static analysis (ruff, mypy, eslint), debugging, performance profiling, Dockerization, CI/CD (GitHub Actions), and Git/GitHub PR workflows via gh CLI. Use when building production software, refactoring codebases, reviewing PRs, setting up CI/CD, or debugging complex backend/frontend issues.
---
# Software Engineer Pro

Use this skill to ship maintainable, well-tested, production-grade software.

## 1. Environment Check & Dev Tools

Check available developer tooling:

```bash
which git gh docker rg jq python3 node go rustc ruff pytest 2>&1 || true
```

If Python quality tools are missing in a fresh VM:

```bash
pip install -q ruff pytest pytest-cov mypy httpx
```

## 2. Engineering Execution Checklist

### A. Design & Architecture (Before Writing Code)
- Clarify functional requirements, data contracts (schemas/API types), error-handling boundaries, and non-functional targets (latency, concurrency, auth).
- Favor simple, modular boundaries: separate pure business logic from I/O (DB, HTTP, filesystem) so core logic is trivial to unit test.
- Keep functions small, typed (Python type hints / TypeScript strict mode), and explicit about failure modes.

### B. Implementation & Code Quality
- Follow existing repo conventions, formatting, and naming styles.
- Validate all external inputs at system boundaries (Pydantic / Zod).
- Never hardcode secrets, tokens, or environment-specific URLs; use env vars + `.env.example`.
- Run linters and type checks after edits:
  - Python: `ruff check . && ruff format --check . && mypy .`
  - Node/TS: `npm run lint && npx tsc --noEmit`

### C. Testing & Debugging
- Follow Red -> Green -> Refactor for bug fixes: write a minimal failing test reproducing the bug first, fix the root cause, then verify the entire suite passes.
- Test happy paths, edge cases (empty/null/boundary values), and error paths.
- Use `pytest -q` (Python) or `npm test` (JS/TS) and verify zero regressions before finishing.

### D. Git & GitHub Workflow (`gh`)
- Use atomic commits with clear Conventional Commit messages (`feat:`, `fix:`, `refactor:`, `test:`, `chore:`).
- Use `gh` CLI for GitHub workflows:
  - Inspect PRs & CI: `gh pr view`, `gh pr diff`, `gh pr checks`, `gh run view --log-failed`
  - Create clean PRs: `gh pr create --title "..." --body "..."` (include Summary, Key Changes, Verification steps).
- When reviewing code, prioritize: 1) Correctness & edge cases, 2) Security (injection, authz, secrets), 3) Concurrency/data integrity, 4) Maintainability & test coverage.

### E. Containerization & CI/CD
- Use multi-stage Dockerfiles, pin base image tags, run as non-root user, and add `.dockerignore`.
- In GitHub Actions workflows, cache dependencies, pin action versions, and run lint + typecheck + tests on every PR.