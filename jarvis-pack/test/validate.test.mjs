import test from "node:test";
import assert from "node:assert/strict";
import { readFile } from "node:fs/promises";
import { dirname, join } from "node:path";
import { fileURLToPath } from "node:url";

const __dirname = dirname(fileURLToPath(import.meta.url));
const ROOT = join(__dirname, "..");

test("mcp_config.jarvis.json has valid schema and verified MCP servers", async () => {
  const raw = await readFile(join(ROOT, "mcp_config.jarvis.json"), "utf8");
  assert.equal(raw.charCodeAt(0) === 0xfeff, false, "Config must not contain UTF-8 BOM");
  const parsed = JSON.parse(raw);
  assert.equal(typeof parsed.mcpServers, "object");

  const required = [
    "windows-mcp",
    "desktop-commander",
    "playwright",
    "context7",
    "memory",
    "voicemode",
    "ollama-bridge",
  ];
  for (const name of required) {
    const entry = parsed.mcpServers[name];
    assert.ok(entry, `Missing MCP server entry: ${name}`);
    assert.equal(typeof entry.command, "string");
    assert.ok(Array.isArray(entry.args) && entry.args.length > 0, `${name} must specify args`);
  }

  assert.deepEqual(parsed.mcpServers["windows-mcp"].args, ["windows-mcp", "serve"]);
  assert.deepEqual(parsed.mcpServers["desktop-commander"].args, ["-y", "@wonderwhy-er/desktop-commander@latest"]);
  assert.deepEqual(parsed.mcpServers["playwright"].args, ["-y", "@playwright/mcp@latest"]);
  assert.deepEqual(parsed.mcpServers["context7"].args, ["-y", "@upstash/context7-mcp@latest"]);
  assert.deepEqual(parsed.mcpServers["memory"].args, ["-y", "@modelcontextprotocol/server-memory"]);
  assert.deepEqual(parsed.mcpServers["voicemode"].args, ["--from", "voice-mode", "voicemode-mcp-launcher"]);
});

test("install-jarvis-pack.ps1 enforces zero-admin safety, backup, and BOM-free UTF-8", async () => {
  const ps1 = await readFile(join(ROOT, "install-jarvis-pack.ps1"), "utf8");
  assert.doesNotMatch(ps1, /#Requires\s+-RunAsAdministrator/i, "Must never require Administrator");
  assert.doesNotMatch(ps1, /-Verb\s+RunAs/i, "Must never trigger UAC elevation");
  assert.match(ps1, /mcp_config\.backup\./, "Must back up existing mcp_config.json");
  assert.match(ps1, /UTF8Encoding\(\$false\)/, "Must write BOM-free UTF-8 JSON");
  assert.match(ps1, /windows-mcp.*serve/, "Must use official windows-mcp serve command");
  assert.match(ps1, /@wonderwhy-er\/desktop-commander@latest/);
  assert.match(ps1, /@playwright\/mcp@latest/);
  assert.match(ps1, /@upstash\/context7-mcp@latest/);
  assert.match(ps1, /@modelcontextprotocol\/server-memory/);
  assert.match(ps1, /voicemode-mcp-launcher/);
  assert.match(ps1, /GetFullPath\(\$RepoOllamaEntry\)\s+-ieq\s+\[System\.IO\.Path\]::GetFullPath\(\$OllamaEntry\)/, "Must guard against self-copy on re-run");

  // Windows PowerShell 5.1 reads BOM-less UTF-8 .ps1 files as Windows-1252,
  // where UTF-8 em-dash (E2 80 94) turns into a closing smart-quote (0x94) and breaks parsing.
  for (const rel of [
    "install-jarvis-pack.ps1",
    "../ollama-bridge/start-remote-bridge.ps1",
    "../ollama-bridge/setup-local-antigravity.ps1",
  ]) {
    const content = await readFile(join(ROOT, rel), "utf8");
    assert.equal(
      /[^\x00-\x7F]/.test(content),
      false,
      `${rel} must be pure ASCII for Windows PowerShell 5.1 compatibility`,
    );
  }
});
