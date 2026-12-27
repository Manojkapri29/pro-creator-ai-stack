import test from "node:test";
import assert from "node:assert/strict";
import { readdir, readFile } from "node:fs/promises";
import { dirname, join } from "node:path";
import { fileURLToPath } from "node:url";

const __dirname = dirname(fileURLToPath(import.meta.url));
const REPO_ROOT = join(__dirname, "..", "..");
const AGENTS_DIR = join(REPO_ROOT, ".agents", "agents");

const EXPECTED_AGENTS = [
  "backend-engineer",
  "code-security-reviewer",
  "debugger-pro",
  "dev-lead",
  "devops-deployer",
  "frontend-engineer",
  "qa-test-engineer",
  "software-architect",
];

function parseFrontmatter(md) {
  const match = md.match(/^---\r?\n([\s\S]*?)\r?\n---\r?\n([\s\S]*)$/);
  assert.ok(match, "Agent file must start with YAML frontmatter delimited by ---");
  const yaml = match[1];
  const body = match[2];
  const meta = {};
  for (const line of yaml.split(/\r?\n/)) {
    const m = line.match(/^([a-zA-Z0-9_]+):\s*(.*)$/);
    if (m) meta[m[1]] = m[2].trim();
  }
  return { meta, body };
}

test("All 8 software development agents exist in .agents/agents/ with valid Antigravity frontmatter", async () => {
  const files = (await readdir(AGENTS_DIR)).filter((f) => f.endsWith(".md")).sort();
  assert.deepEqual(
    files,
    EXPECTED_AGENTS.map((n) => `${n}.md`),
  );

  for (const name of EXPECTED_AGENTS) {
    const raw = await readFile(join(AGENTS_DIR, `${name}.md`), "utf8");
    assert.equal(raw.charCodeAt(0) === 0xfeff, false, `${name}.md must not contain UTF-8 BOM`);
    const { meta, body } = parseFrontmatter(raw);
    assert.equal(meta.name, name, `${name}.md frontmatter name must match filename`);
    assert.ok(meta.description && meta.description.length > 30, `${name}.md needs a clear description`);
    assert.equal(meta.subagent, "true", `${name}.md must set subagent: true`);
    assert.ok(["true", "false"].includes(meta.mainAgent), `${name}.md must set boolean mainAgent`);
    assert.ok(["inherit", "flash", "pro"].includes(meta.model), `${name}.md must set valid model tier`);
    assert.ok(["off", "auto", "eager", "sandbox"].includes(meta.commandExecutionPolicy), `${name}.md valid policy`);
    assert.equal(meta.tools, undefined, `${name}.md omits raw tools list to inherit safe default tools without unmapped tool hangs`);
    assert.match(body, /^#\s+System Prompt/m, `${name}.md must contain # System Prompt heading`);
  }
});

test("dev-agents/install-dev-agents.ps1 is pure ASCII, zero-admin, and installs all 8 agents", async () => {
  const ps1 = await readFile(join(REPO_ROOT, "dev-agents", "install-dev-agents.ps1"), "utf8");
  assert.equal(ps1.charCodeAt(0) === 0xfeff, false, "Must not contain UTF-8 BOM");
  assert.equal(/[^\x00-\x7F]/.test(ps1), false, "Must be pure ASCII for Windows PowerShell 5.1");
  assert.doesNotMatch(ps1, /#Requires\s+-RunAsAdministrator/i, "Must never require Administrator");
  assert.doesNotMatch(ps1, /-Verb\s+RunAs/i, "Must never trigger UAC elevation");
  assert.match(ps1, /\.gemini\\config\\agents/, "Must install to global Antigravity agents directory");
  for (const name of EXPECTED_AGENTS) {
    assert.match(ps1, new RegExp(`"${name}\\.md"`), `Installer must include ${name}.md`);
  }
});
