---
name: company-os
description: Multi-agent AI Company Operating System organizing Antigravity subagents into a full 4-tier startup hierarchy (Founder -> CEO -> 5 Senior VPs -> 8 Execution Specialists across Product/Research, Engineering/AI, Marketing/Sales/YouTube, Data/Finance, and 3D/Creative Studio). Use whenever the user asks to run a company workflow, launch a startup/product, delegate across teams, or operate agents like a real organization.
---

# AI Company Operating System (`company-os`)

When the user asks to operate as a company or execute a multi-department initiative (launching a startup, building & marketing a product, creating a pitch deck + financial model + MVP + launch campaign):

## 1. Spawn the Live Org via `define_subagent` (If Not Yet Defined in Current Session)
Define the required roles from `company-os/ORG_CHART.json`:
- **Tier 1 (CEO):** `ceo-orchestrator` (`enable_subagent_tools: true`, `enable_write_tools: true`)
- **Tier 2 (VPs / Senior Heads):** `cpo-research-strategy-head`, `cto-engineering-head`, `cmo-marketing-growth-head`, `cdo-data-finance-head`, `cco-creative-studio-head` (`enable_subagent_tools: true`, `enable_write_tools: true`)
- **Tier 3 (Team Leads & Specialists):** `market-research-analyst` (read-only research), `fullstack-engineer`, `ai-mcp-engineer`, `qa-debugger-lead`, `growth-marketing-lead`, `youtube-content-lead`, `data-bi-analyst`, `blender-3d-artist` (`enable_write_tools: true`)

## 2. Execution Flow
1. For cross-department company goals, invoke `ceo-orchestrator` (or orchestrate VPs in parallel) with clear objectives, constraints, and target output folder (`company_workspace/<project>/`).
2. VPs delegate concrete deliverables to their specialists and enforce department quality bars.
3. `qa-debugger-lead` verifies code/tests/outputs before final sign-off; Creative/Data visually inspect every render/chart with `view_file`.
4. Deliver a crisp **Executive Boardroom Brief** to the Founder with clickable file links, KPIs, risks, and decisions needed.
5. Never take irreversible external actions (spending money, publishing live, deleting repos, legal filings) without explicit Founder confirmation.
