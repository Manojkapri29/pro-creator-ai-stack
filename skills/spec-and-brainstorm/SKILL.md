---
name: spec-and-brainstorm
description: Structured ideation, architecture trade-offs, and spec-driven development combining obra/superpowers brainstorming and addyosmani/agent-skills spec-driven-development. Use before building complex new projects, multi-module features, or ambiguous product ideas.
---
# Spec-Driven Brainstorming & Design

Use this workflow (combining `obra/superpowers` brainstorming + `addyosmani/agent-skills` spec-driven-development) when starting a non-trivial new project, feature, or ambiguous creative/engineering build. (For tiny single-file tweaks with clear intent, execute directly and state any defaults chosen.)

## Step 1: Ground First (Look Before You Ask)
- Inspect existing files, git history, configs, and prior context first. Never ask questions the codebase already answers.
- Identify goals, non-goals, constraints, and what "done" looks like.

## Step 2: Clarify High-Impact Unknowns
- Ask at most 1–2 crisp, high-leverage questions *only* when the answer changes what gets built.
- If the user prefers speed ("just build it"), propose concrete defaults clearly and proceed.

## Step 3: Compare 2–3 Real Approaches
Before writing heavy code on a multi-part system:
1. Sketch 2–3 concrete architectural approaches with honest trade-offs (speed, cost, scalability, complexity).
2. Recommend one clearly and explain why.

## Step 4: Write a Concise Spec / Design Doc
Capture:
- **Intent & User Value** (the "why")
- **Scope**: Goals, Non-Goals, and Constraints
- **Architecture & Data Contracts**: Modules, interfaces, schemas, failure modes
- **Verification Plan**: Exact tests, renders, or metrics that prove success

Once aligned, transition cleanly to `writing-plans`, `test-driven-development`, and `verification-before-completion`.