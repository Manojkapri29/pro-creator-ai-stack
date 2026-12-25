---
name: systematic-debugging
description: Use when encountering any bug, test failure, or unexpected behavior, before proposing fixes
---
# Systematic Debugging

## Overview

**Core principle:** ALWAYS find root cause before attempting fixes. Symptom fixes are failure.

## The Iron Law

```
NO FIXES WITHOUT ROOT CAUSE INVESTIGATION FIRST
```

If you haven't completed Phase 1, you cannot propose fixes.

## When to Use

Use for ANY technical issue: test failures, production bugs, unexpected behavior, performance problems, build failures, or integration issues — especially under time pressure or when previous fixes failed.

## The Four Phases

### Phase 1: Root Cause Investigation
1. **Read Error Messages Carefully** — Read full stack traces, line numbers, file paths, and error codes.
2. **Reproduce Consistently** — Identify exact steps. If not reproducible, gather data instead of guessing.
3. **Check Recent Changes** — Inspect `git diff`, recent commits, dependency updates, and environment differences.
4. **Gather Evidence in Multi-Component Systems** — Log inputs, outputs, and config at each component boundary to pinpoint WHERE it breaks before touching code.
5. **Trace Data Flow Backward** — Trace bad values up the call stack to their origin and fix at the source, not at the symptom.

### Phase 2: Pattern Analysis
1. Find working examples of similar logic in the codebase.
2. Read reference implementations completely before adapting them.
3. List every difference between working and broken paths.
4. Verify all dependencies, configs, and assumptions.

### Phase 3: Hypothesis and Testing
1. State one clear, specific hypothesis ("I think X is the root cause because Y").
2. Make the smallest possible single-variable change to test it.
3. Verify before continuing. If it fails, form a new hypothesis — never stack fixes blindly.

### Phase 4: Implementation
1. Write a minimal failing test reproducing the bug first (use `test-driven-development`).
2. Implement a single clean fix targeting the root cause (no bundled refactoring).
3. Verify the fix and full test suite pass (use `verification-before-completion`).
4. **3-Strike Rule**: If 3+ fixes fail or each fix causes new symptoms elsewhere, STOP and question the underlying architecture with the user instead of attempting Fix #4.