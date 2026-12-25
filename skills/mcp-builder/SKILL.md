---
name: mcp-builder
description: Guide for creating high-quality MCP (Model Context Protocol) servers in Python (FastMCP) or TypeScript (@modelcontextprotocol/server) to connect external APIs, local tools, and databases to AI agents. Use when building, testing, or evaluating custom MCP servers.
---
# MCP Server Builder (Python & TypeScript)

Follow this 4-phase engineering process (from `anthropics/skills/mcp-builder`) whenever building a custom MCP server.

## Phase 1: Design & Protocol Planning
- **Tool Granularity**: Provide clean API coverage plus high-leverage workflow tools with consistent action-oriented names (e.g., `yt_get_metrics`, `blender_render_scene`).
- **Context Efficiency**: Support pagination, filtering, and concise responses so agents never drown in raw JSON blobs.
- **Transport**: Use `stdio` for local desktop MCP servers (`~/.gemini/config/mcp_config.json`) and stateless Streamable HTTP for remote servers.
- **SDK Choice**:
  - **Python**: `mcp.server.fastmcp.FastMCP` + Pydantic input models.
  - **TypeScript**: `@modelcontextprotocol/server` (v2) + Zod input/output schemas.

## Phase 2: Implementation Best Practices
- Define strict **input schemas** (Pydantic/Zod) with clear field descriptions, defaults, and bounds.
- Define **output schemas** / structured JSON responses alongside readable summaries.
- Add **MCP tool annotations**: `readOnlyHint`, `destructiveHint`, `idempotentHint`, and `openWorldHint`.
- Write **actionable error messages** that tell the calling agent exactly what failed and how to recover.
- Never hardcode API keys; read secrets from environment variables and validate them at startup.

## Phase 3: Verification & Testing
- Python: `python3 -m py_compile server.py` + unit tests (`pytest`) for every tool handler and error branch.
- TypeScript: `npm run build` + `npx tsc --noEmit`.
- Interactive verification: test tool listing and invocations via `npx @modelcontextprotocol/inspector`.

## Phase 4: Agent Evaluation
Create 5–10 realistic, read-only, verifiable test queries that require calling your MCP tools, confirm every tool returns accurate structured data, and provide the exact `mcp_config.json` entry so the user can plug the server into desktop Antigravity immediately.