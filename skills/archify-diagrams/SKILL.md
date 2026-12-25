---
name: archify-diagrams
description: Turn any idea, system design, PR, or codebase into clear, executive-ready architecture, workflow, sequence, ERD, or data-flow diagrams (inspired by tt-a1i/archify) using Graphviz, Mermaid, or interactive standalone HTML with explicit roles, guardrails, and failure paths.
---

# Architecture & Visual Walkthroughs

Use this skill when explaining complex codebases, system architectures, AI pipelines, or PRs:
1. **Ground in Real Code**: Trace real modules, entrypoints, guards, and error paths—never draw hand-wavy boxes.
2. **Show Complete Behavior**: Always include the happy path AND the key guard/failure/retry path with distinct visual roles.
3. **Choose the Right Output**:
   - Fast inline explanation: Valid Mermaid (`flowchart`, `sequenceDiagram`, `erDiagram`, `stateDiagram-v2`).
   - High-DPI slide/video graphic: Graphviz (`dot -Tpng -Gdpi=200`) visually verified with `view_file`.
   - Interactive walkthrough: Standalone HTML artifact via `generative_ui`.
4. Full upstream templates live in `~/tools/repos/tt-a1i__archify/`.
