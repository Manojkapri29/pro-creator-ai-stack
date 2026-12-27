---
name: auto-agent-team
description: Use when the user gives a multi-part task, project, or goal and wants specialized subagents dynamically created to divide the work into parts, execute each part cleanly, and return a merged verified result.
---

# Auto Agent Team (`auto-agent-team`)

Turn any multi-part user request into a focused team of specialized agents that divide the work cleanly, execute without collisions, verify quality, and return one unified result.

## When NOT to Spawn Agents
- If the request is a single quick question or a 1-file trivial edit, answer or do it directly. Do not over-spawn agents.

## Step 1: Decompose the Task (Divide into Parts)
Break the user's request into **2 to 5 clear, non-overlapping parts** based on what the task actually needs.

Common part splits:
| Task Type | Suggested Specialist Agents |
| :--- | :--- |
| **App / Website / Code** | `architect-planner`, `backend-builder`, `frontend-builder`, `qa-verifier` |
| **Research / Strategy / Business** | `market-researcher`, `data-analyst`, `strategy-writer`, `fact-checker` |
| **Content / YouTube / Marketing** | `topic-researcher`, `script-copywriter`, `seo-packager`, `editor-reviewer` |
| **Data / Automation / Scripts** | `data-cleaner`, `analysis-coder`, `report-visualizer`, `qa-verifier` |

Rules:
- Assign **strict file/folder ownership** to every agent so two agents NEVER edit the same file at the same time.
- Identify which parts are **independent** (can run in parallel) vs **dependent** (must wait for an earlier part).

## Step 2: Create Specialist Agents Dynamically

### In Claude Code (Local Ollama / Standard)
For reusable roles, create Markdown subagent files in `.claude/agents/<agent-name>.md`:

```markdown
---
name: <agent-name>
description: <One clear sentence stating this specialist's job and when to invoke it>
tools: Read, Write, Edit, Glob, Grep, Bash
---

You are <Role>. Focus strictly on your assigned part and owned files. Return a concise summary with exact file paths and verification results.
```

> **Local Ollama Rule:** Leave `model` **unset** in `.claude/agents/*.md` so every subagent automatically inherits the active free local Ollama model (never hardcode `opus` or `sonnet`).
> For read-only research/review agents, restrict `tools: Read, Glob, Grep`.

You can also delegate directly using Claude Code's built-in subagent tool (`Agent` / `Task`) with each specialist's prompt.

### In Antigravity
Define each needed specialist with `define_subagent` (`enable_write_tools: true` only for builders/editors; read-only for researchers/reviewers) and run them with `invoke_subagent` (`Model: "inherit"`).

## Step 3: Dispatch Using the 4-Field Brief Contract
Every delegated subagent prompt MUST include all four fields:

```text
ROLE: <Exact specialist title>
OWNERSHIP: <Exact files/folders/sections this agent owns — do NOT modify anything outside this scope>
TASK: <Clear objective, inputs, constraints, and expected output format>
DONE_CRITERIA: <Exact test/check to run + concise bullet summary to return>
```

**Hardware / Concurrency Rule:**
- **Local Ollama on a laptop:** Run **1 to 2 agents at a time** (sequential batches if RAM/VRAM <= 16GB) so the laptop does not slow down or run out of memory.
- **Cloud / High-RAM hosts:** Run up to **4–5 independent agents in parallel**.

## Step 4: Verify Before Merging
Before delivering to the user, run a `qa-verifier` agent (or final verification pass) to:
1. Confirm every part's files exist and integrate cleanly (imports, schemas, links, formatting).
2. Run real checks (`pytest`, `npm run build`, lint, or smoke tests) when code/scripts were produced.
3. Fix any broken interface or missing requirement before reporting done.

## Step 5: Deliver One Unified Final Output
Respond in the user's language (English, Hindi, or Hinglish) using this exact structure:
1. **Team Created:** Short table of `Agent -> Part Owned -> Status`
2. **Final Merged Result:** Complete integrated answer or links/paths to all created files
3. **Verification:** What was checked and confirmed working
4. **Next Step (optional):** One clear follow-up action if needed

## Common Mistakes to Avoid
- Spawning agents for tiny 1-step questions
- Letting two agents edit the same file simultaneously
- Hardcoding paid cloud model names (`sonnet`/`opus`) when running on free local Ollama
- Dumping raw unmerged subagent logs instead of one clean final result
