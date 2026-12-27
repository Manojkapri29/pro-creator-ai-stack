import test from "node:test";
import assert from "node:assert/strict";
import { createServer } from "node:http";
import { spawn } from "node:child_process";
import { fileURLToPath } from "node:url";
import { dirname, join } from "node:path";
import { createOllamaBridgeServer } from "../server/http.mjs";

const __dirname = dirname(fileURLToPath(import.meta.url));
const STDIO_SERVER = join(__dirname, "..", "server", "index.mjs");

async function startMockOllama() {
  const server = createServer((req, res) => {
    if (req.url === "/api/tags" && req.method === "GET") {
      res.writeHead(200, { "Content-Type": "application/json" });
      res.end(
        JSON.stringify({
          models: [
            { name: "nomic-embed-text:latest", size: 274000000 },
            { name: "llama3.2:latest", size: 2019393189 },
            { name: "qwen2.5-coder:7b", size: 4683087332 },
          ],
        }),
      );
      return;
    }
    if (req.url === "/api/chat" && req.method === "POST") {
      let body = "";
      req.on("data", (c) => (body += c));
      req.on("end", () => {
        const parsed = JSON.parse(body);
        const lastUser = parsed.messages[parsed.messages.length - 1]?.content || "";
        res.writeHead(200, { "Content-Type": "application/json" });
        res.end(
          JSON.stringify({
            model: parsed.model,
            message: { role: "assistant", content: `Namaste! (${parsed.model} received: ${lastUser})` },
          }),
        );
      });
      return;
    }
    res.writeHead(404);
    res.end("not found");
  });
  await new Promise((r) => server.listen(0, "127.0.0.1", r));
  const { port } = server.address();
  return { server, url: `http://127.0.0.1:${port}` };
}

test("Streamable HTTP MCP server end-to-end", async (t) => {
  const mock = await startMockOllama();
  const token = "test-secret-token-123456";
  const bridge = createOllamaBridgeServer({ ollamaUrl: mock.url, bridgeToken: token });
  await new Promise((r) => bridge.listen(0, "127.0.0.1", r));
  const { port } = bridge.address();
  const baseUrl = `http://127.0.0.1:${port}`;

  t.after(async () => {
    await new Promise((r) => bridge.close(r));
    await new Promise((r) => mock.server.close(r));
  });

  // 1. Health endpoint
  const health = await fetch(`${baseUrl}/health`);
  assert.equal(health.status, 200);
  assert.equal((await health.json()).ok, true);

  // 2. Rejects unauthorized calls
  const unauth1 = await fetch(`${baseUrl}/mcp`, {
    method: "POST",
    headers: { "Content-Type": "application/json" },
    body: JSON.stringify({ jsonrpc: "2.0", id: 1, method: "ping" }),
  });
  assert.equal(unauth1.status, 401);

  const unauth2 = await fetch(`${baseUrl}/mcp/wrong-token`, {
    method: "POST",
    headers: { "Content-Type": "application/json" },
    body: JSON.stringify({ jsonrpc: "2.0", id: 1, method: "ping" }),
  });
  assert.equal(unauth2.status, 401);

  // 3. GET /mcp/<token> returns 405 per Streamable HTTP spec
  const getRes = await fetch(`${baseUrl}/mcp/${token}`, { method: "GET" });
  assert.equal(getRes.status, 405);

  // 4. Initialize with path token returns session id
  const initRes = await fetch(`${baseUrl}/mcp/${token}`, {
    method: "POST",
    headers: { "Content-Type": "application/json", Accept: "application/json, text/event-stream" },
    body: JSON.stringify({
      jsonrpc: "2.0",
      id: 1,
      method: "initialize",
      params: { protocolVersion: "2025-06-18", capabilities: {}, clientInfo: { name: "test", version: "1.0" } },
    }),
  });
  assert.equal(initRes.status, 200);
  assert.ok(initRes.headers.get("mcp-session-id"));
  const initJson = await initRes.json();
  assert.equal(initJson.result.serverInfo.name, "ollama-bridge");
  assert.equal(initJson.result.protocolVersion, "2025-06-18");

  // 5. Notification returns 202 Accepted
  const notifRes = await fetch(`${baseUrl}/mcp/${token}`, {
    method: "POST",
    headers: { "Content-Type": "application/json" },
    body: JSON.stringify({ jsonrpc: "2.0", method: "notifications/initialized" }),
  });
  assert.equal(notifRes.status, 202);

  // 6. Bearer auth works on /mcp and tools/list hides file reader by default
  const listRes = await fetch(`${baseUrl}/mcp`, {
    method: "POST",
    headers: { "Content-Type": "application/json", Authorization: `Bearer ${token}` },
    body: JSON.stringify({ jsonrpc: "2.0", id: 2, method: "tools/list" }),
  });
  assert.equal(listRes.status, 200);
  const listJson = await listRes.json();
  const toolNames = listJson.result.tools.map((x) => x.name);
  assert.deepEqual(toolNames, ["ollama_list_models", "ollama_ask"]);

  // 7. ollama_list_models
  const modelsRes = await fetch(`${baseUrl}/mcp/${token}`, {
    method: "POST",
    headers: { "Content-Type": "application/json" },
    body: JSON.stringify({
      jsonrpc: "2.0",
      id: 3,
      method: "tools/call",
      params: { name: "ollama_list_models", arguments: {} },
    }),
  });
  assert.equal(modelsRes.status, 200);
  const modelsJson = await modelsRes.json();
  assert.match(modelsJson.result.content[0].text, /llama3\.2:latest \(2\.0 GB\)/);

  // 8. ollama_ask skips embed model and answers "namaste"
  const askRes = await fetch(`${baseUrl}/mcp/${token}`, {
    method: "POST",
    headers: { "Content-Type": "application/json" },
    body: JSON.stringify({
      jsonrpc: "2.0",
      id: 4,
      method: "tools/call",
      params: { name: "ollama_ask", arguments: { prompt: "namaste" } },
    }),
  });
  assert.equal(askRes.status, 200);
  const askJson = await askRes.json();
  assert.equal(askJson.result.content[0].text, "Namaste! (llama3.2:latest received: namaste)");
});

test("Stdio MCP server (server/index.mjs) end-to-end", async (t) => {
  const mock = await startMockOllama();
  t.after(() => new Promise((r) => mock.server.close(r)));

  const proc = spawn(process.execPath, [STDIO_SERVER], {
    env: { ...process.env, OLLAMA_URL: mock.url },
    stdio: ["pipe", "pipe", "pipe"],
  });
  t.after(() => proc.kill());

  const lines = [];
  let pendingResolve = null;
  let buffer = "";
  proc.stdout.on("data", (chunk) => {
    buffer += chunk.toString("utf8");
    let idx;
    while ((idx = buffer.indexOf("\n")) !== -1) {
      const line = buffer.slice(0, idx).trim();
      buffer = buffer.slice(idx + 1);
      if (line) {
        const parsed = JSON.parse(line);
        if (pendingResolve) {
          const r = pendingResolve;
          pendingResolve = null;
          r(parsed);
        } else {
          lines.push(parsed);
        }
      }
    }
  });

  const rpc = (msg) =>
    new Promise((resolve) => {
      if (lines.length) return resolve(lines.shift());
      pendingResolve = resolve;
      proc.stdin.write(JSON.stringify(msg) + "\n");
    });

  const init = await rpc({ jsonrpc: "2.0", id: 1, method: "initialize", params: {} });
  assert.equal(init.result.serverInfo.name, "ollama-bridge");

  const ask = await rpc({
    jsonrpc: "2.0",
    id: 2,
    method: "tools/call",
    params: { name: "ollama_ask", arguments: { prompt: "namaste" } },
  });
  assert.equal(ask.result.content[0].text, "Namaste! (llama3.2:latest received: namaste)");
});

test("Streamable HTTP SSE keepalive prevents idle timeouts on slow models", async (t) => {
  let receivedThink = null;
  const slowOllama = createServer((req, res) => {
    if (req.url === "/api/tags") {
      res.writeHead(200, { "Content-Type": "application/json" });
      res.end(JSON.stringify({ models: [{ name: "gemma4:12b-it-qat", size: 7200000000 }] }));
      return;
    }
    if (req.url === "/api/chat") {
      let body = "";
      req.on("data", (c) => (body += c));
      req.on("end", () => {
        const parsed = JSON.parse(body);
        receivedThink = parsed.think;
        setTimeout(() => {
          res.writeHead(200, { "Content-Type": "application/json" });
          res.end(JSON.stringify({ message: { role: "assistant", content: "Namaste slow!" } }));
        }, 120);
      });
      return;
    }
    res.writeHead(404);
    res.end();
  });
  await new Promise((r) => slowOllama.listen(0, "127.0.0.1", r));
  const { port: ollamaPort } = slowOllama.address();

  const token = "sse-test-token";
  const bridge = createOllamaBridgeServer({
    ollamaUrl: `http://127.0.0.1:${ollamaPort}`,
    bridgeToken: token,
    keepaliveMs: 25,
  });
  await new Promise((r) => bridge.listen(0, "127.0.0.1", r));
  const { port } = bridge.address();

  t.after(async () => {
    await new Promise((r) => bridge.close(r));
    await new Promise((r) => slowOllama.close(r));
  });

  const res = await fetch(`http://127.0.0.1:${port}/mcp/${token}`, {
    method: "POST",
    headers: { "Content-Type": "application/json", Accept: "application/json, text/event-stream" },
    body: JSON.stringify({
      jsonrpc: "2.0",
      id: 9,
      method: "tools/call",
      params: { name: "ollama_ask", arguments: { prompt: "namaste", think: false } },
    }),
  });
  assert.equal(res.status, 200);
  assert.match(res.headers.get("content-type") || "", /text\/event-stream/);
  const sseText = await res.text();
  assert.match(sseText, /: connected/);
  assert.match(sseText, /: keepalive/);
  const dataLine = sseText.split("\n").find((l) => l.startsWith("data: "));
  assert.ok(dataLine, "Expected SSE data line");
  const parsed = JSON.parse(dataLine.slice("data: ".length));
  assert.equal(parsed.id, 9);
  assert.equal(parsed.result.content[0].text, "Namaste slow!");
  assert.equal(receivedThink, false);
});

