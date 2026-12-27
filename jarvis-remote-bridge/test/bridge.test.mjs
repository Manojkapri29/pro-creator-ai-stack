import test from "node:test";
import assert from "node:assert/strict";
import { createServer } from "node:http";
import { mkdtemp, readFile, rm, writeFile } from "node:fs/promises";
import { tmpdir } from "node:os";
import { dirname, join } from "node:path";
import { fileURLToPath } from "node:url";
import { createJarvisRemoteServer } from "../server/http.mjs";
import { escapeSendKeysLiteral, resolveUserPath } from "../server/windows.mjs";
import { extractYouTubeId, parseCaptionXml } from "../server/video.mjs";

const __dirname = dirname(fileURLToPath(import.meta.url));
const ROOT = join(__dirname, "..");

const FAKE_JPEG_B64 = Buffer.from([0xff, 0xd8, 0xff, 0xe0, 0x00, 0x10, 0x4a, 0x46, 0x49, 0x46]).toString("base64");

async function startMockOllama() {
  const server = createServer((req, res) => {
    if (req.url === "/api/tags" && req.method === "GET") {
      res.writeHead(200, { "Content-Type": "application/json" });
      res.end(
        JSON.stringify({
          models: [
            { name: "nomic-embed-text:latest", size: 274_000_000 },
            { name: "gemma3:4b", size: 3_300_000_000 },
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
        const last = parsed.messages[parsed.messages.length - 1]?.content || "";
        res.writeHead(200, { "Content-Type": "application/json" });
        res.end(JSON.stringify({ model: parsed.model, message: { role: "assistant", content: `Reply(${parsed.model}): ${last}` } }));
      });
      return;
    }
    res.writeHead(404);
    res.end("not found");
  });
  await new Promise((r) => server.listen(0, "127.0.0.1", r));
  return { server, url: `http://127.0.0.1:${server.address().port}` };
}

function makeMockRunPs(log = []) {
  return async (script, extraEnv = {}) => {
    log.push({ scriptHint: script.slice(0, 60), env: extraEnv });
    if (script.includes("JrbScreen")) {
      return {
        stdout: JSON.stringify({
          base64: FAKE_JPEG_B64,
          mimeType: "image/jpeg",
          width: Number(extraEnv.JRB_MAX_WIDTH || 1280),
          height: 720,
          screenWidth: 1920,
          screenHeight: 1080,
          activeWindowTitle: "YouTube - Google Chrome",
          activeProcess: "chrome",
          mode: extraEnv.JRB_MODE || "full",
        }),
        stderr: "",
      };
    }
    if (script.includes("JrbWinEnum")) {
      return {
        stdout: JSON.stringify([
          { pid: 101, processName: "chrome", title: "YouTube - Google Chrome", isForeground: true, x: 0, y: 0, width: 1920, height: 1080 },
          { pid: 202, processName: "Code", title: "pro-creator-ai-stack - Visual Studio Code", isForeground: false, x: 100, y: 100, width: 1200, height: 800 },
        ]),
        stderr: "",
      };
    }
    if (script.includes("Win32_OperatingSystem")) {
      return {
        stdout: JSON.stringify({
          hostname: "MANOJ-LAPTOP",
          username: "Manoj",
          os: "Microsoft Windows 11 Home",
          ramTotalGB: 16,
          ramFreeGB: 8.5,
          battery: { percent: 84, status: 2 },
        }),
        stderr: "",
      };
    }
    if (script.includes("Clipboard]::GetText")) {
      return { stdout: JSON.stringify({ text: "copied-link-123" }), stderr: "" };
    }
    if (script.includes("Clipboard]::SetText")) {
      return { stdout: JSON.stringify({ ok: true, length: (extraEnv.JRB_TEXT || "").length }), stderr: "" };
    }
    if (script.includes("Start-Process")) {
      return { stdout: JSON.stringify({ ok: true, target: extraEnv.JRB_TARGET }), stderr: "" };
    }
    if (script.includes("JrbFocus")) {
      return { stdout: JSON.stringify({ ok: true, title: `Focused:${extraEnv.JRB_QUERY || extraEnv.JRB_PID}` }), stderr: "" };
    }
    if (script.includes("JrbMouse")) {
      return {
        stdout: JSON.stringify({
          ok: true,
          x: Number(extraEnv.JRB_X),
          y: Number(extraEnv.JRB_Y),
          button: extraEnv.JRB_BUTTON,
          doubleClick: extraEnv.JRB_DOUBLE === "1",
        }),
        stderr: "",
      };
    }
    if (script.includes("SendKeys")) {
      return { stdout: JSON.stringify({ ok: true, sentLength: (extraEnv.JRB_KEYS || "").length, keys: extraEnv.JRB_KEYS }), stderr: "" };
    }
    if (script.includes("JrbScroll")) {
      return { stdout: JSON.stringify({ ok: true, delta: Number(extraEnv.JRB_DELTA) }), stderr: "" };
    }
    throw new Error("Unexpected PowerShell script in mock");
  };
}

async function rpc(baseUrl, token, payload, headers = {}) {
  const res = await fetch(`${baseUrl}/mcp/${token}`, {
    method: "POST",
    headers: { "Content-Type": "application/json", ...headers },
    body: JSON.stringify(payload),
  });
  return { status: res.status, headers: res.headers, text: await res.text() };
}

test("Helper functions: YouTube ID extraction, caption XML parsing, SendKeys escaping, path shortcuts", () => {
  assert.equal(extractYouTubeId("https://www.youtube.com/watch?v=dQw4w9WgXcQ"), "dQw4w9WgXcQ");
  assert.equal(extractYouTubeId("https://youtu.be/dQw4w9WgXcQ?t=42"), "dQw4w9WgXcQ");
  assert.equal(extractYouTubeId("https://youtube.com/shorts/dQw4w9WgXcQ"), "dQw4w9WgXcQ");
  assert.equal(extractYouTubeId("https://www.youtube.com/live/dQw4w9WgXcQ"), "dQw4w9WgXcQ");
  assert.equal(extractYouTubeId("C:\\Users\\Manoj\\Videos\\demo.mp4"), null);

  const xml = '<transcript><text start="5.2" dur="2.1">Hello &amp; welcome!</text><text start="65.0">Next &quot;step&quot;</text></transcript>';
  assert.equal(parseCaptionXml(xml), '[0:05] Hello & welcome!\n[1:05] Next "step"');

  assert.equal(escapeSendKeysLiteral("a+b^(c)\n"), "a{+}b{^}{(}c{)}{ENTER}");

  assert.equal(resolveUserPath("desktop", "/fake/home"), join("/fake/home", "Desktop"));
  assert.equal(resolveUserPath("downloads", "/fake/home"), join("/fake/home", "Downloads"));
  assert.throws(() => resolveUserPath("bad\0path", "/fake/home"), /null bytes/i);
});

test("Read-Only mode enforces auth, exposes 10 safe tools, and blocks control tools", async (t) => {
  const mockOllama = await startMockOllama();
  const token = "ro-secret-token-999";
  const bridge = createJarvisRemoteServer({
    ollamaUrl: mockOllama.url,
    bridgeToken: token,
    allowControl: false,
    runPs: makeMockRunPs(),
    onAudit: () => {},
  });
  await new Promise((r) => bridge.listen(0, "127.0.0.1", r));
  const baseUrl = `http://127.0.0.1:${bridge.address().port}`;
  t.after(async () => {
    await new Promise((r) => bridge.close(r));
    await new Promise((r) => mockOllama.server.close(r));
  });

  // Health
  const health = await (await fetch(`${baseUrl}/health`)).json();
  assert.equal(health.ok, true);
  assert.equal(health.mode, "read-only");
  assert.equal(health.toolsCount, 10);

  // Unauthorized rejected
  assert.equal((await fetch(`${baseUrl}/mcp`, { method: "POST", body: "{}" })).status, 401);
  assert.equal((await fetch(`${baseUrl}/mcp/wrong`, { method: "POST", body: "{}" })).status, 401);
  assert.equal((await fetch(`${baseUrl}/mcp/${token}`, { method: "GET" })).status, 405);

  // Initialize + notification
  const init = await rpc(baseUrl, token, {
    jsonrpc: "2.0",
    id: 1,
    method: "initialize",
    params: { protocolVersion: "2025-06-18" },
  });
  assert.equal(init.status, 200);
  assert.ok(init.headers.get("mcp-session-id"));
  assert.equal(JSON.parse(init.text).result.serverInfo.name, "jarvis-remote-bridge");

  const notif = await rpc(baseUrl, token, { jsonrpc: "2.0", method: "notifications/initialized" });
  assert.equal(notif.status, 202);

  // List tools -> only 10 read-only tools
  const listRes = await fetch(`${baseUrl}/mcp`, {
    method: "POST",
    headers: { "Content-Type": "application/json", Authorization: `Bearer ${token}` },
    body: JSON.stringify({ jsonrpc: "2.0", id: 2, method: "tools/list" }),
  });
  const toolList = (await listRes.json()).result.tools;
  assert.equal(toolList.length, 10);
  for (const tool of toolList) {
    assert.equal(tool.annotations.readOnlyHint, true, `${tool.name} should be readOnlyHint=true`);
  }
  assert.ok(!toolList.some((x) => x.name === "run_command"));
  assert.ok(!toolList.some((x) => x.name === "gui_click"));

  // Calling a control tool in read-only mode returns actionable isError
  const blocked = await rpc(baseUrl, token, {
    jsonrpc: "2.0",
    id: 3,
    method: "tools/call",
    params: { name: "run_command", arguments: { command: "whoami" } },
  });
  const blockedJson = JSON.parse(blocked.text);
  assert.equal(blockedJson.result.isError, true);
  assert.match(blockedJson.result.content[0].text, /-FullControl/);
});

test("Full-Control mode executes screen, video, Ollama, file, GUI, and shell tools with audit log & SSE", async (t) => {
  const mockOllama = await startMockOllama();
  const tempHome = await mkdtemp(join(tmpdir(), "jrb-home-"));
  const auditEvents = [];
  const psCalls = [];

  const mockFetch = async (url, init) => {
    const s = String(url);
    if (s.startsWith(mockOllama.url)) return globalThis.fetch(url, init);
    if (s.includes("youtube.com/oembed")) {
      return new Response(JSON.stringify({ title: "Demo AI Video", author_name: "Manoj Studio" }), { status: 200 });
    }
    if (s.includes("youtube.com/watch?v=")) {
      const html = '{"lengthSeconds":"125","captionTracks":[{"languageCode":"en","baseUrl":"https://captions.mock/en"}]}';
      return new Response(html, { status: 200 });
    }
    if (s === "https://captions.mock/en") {
      return new Response('<transcript><text start="1.0">Welcome to Jarvis Bridge</text></transcript>', { status: 200 });
    }
    if (s.includes("i.ytimg.com/vi/")) {
      return new Response(Buffer.from(FAKE_JPEG_B64, "base64"), { status: 200 });
    }
    return new Response("not found", { status: 404 });
  };

  const mockExecFile = async (cmd, args) => {
    if (cmd === "ffprobe") {
      return {
        stdout: JSON.stringify({
          format: { duration: "12.0" },
          streams: [{ codec_type: "video", width: 1280, height: 720, codec_name: "h264" }],
        }),
        stderr: "",
      };
    }
    if (cmd === "ffmpeg") {
      const outPath = args[args.length - 1];
      await writeFile(outPath, Buffer.from(FAKE_JPEG_B64, "base64"));
      return { stdout: "", stderr: "" };
    }
    throw new Error(`Unexpected exec: ${cmd}`);
  };

  const token = "fc-secret-token-777";
  const bridge = createJarvisRemoteServer({
    ollamaUrl: mockOllama.url,
    bridgeToken: token,
    allowControl: true,
    homeDir: tempHome,
    runPs: makeMockRunPs(psCalls),
    runRawCommand: async (command, { timeoutMs }) => ({
      exitCode: 0,
      timedOut: false,
      stdout: `ran:${command} (${timeoutMs}ms)`,
      stderr: "",
    }),
    fetchImpl: mockFetch,
    execFileImpl: mockExecFile,
    sleepImpl: async () => {},
    keepaliveMs: 25,
    onAudit: (ev) => auditEvents.push(ev),
  });
  await new Promise((r) => bridge.listen(0, "127.0.0.1", r));
  const baseUrl = `http://127.0.0.1:${bridge.address().port}`;
  t.after(async () => {
    await new Promise((r) => bridge.close(r));
    await new Promise((r) => mockOllama.server.close(r));
    await rm(tempHome, { recursive: true, force: true });
  });

  // 18 tools listed
  const listRes = JSON.parse((await rpc(baseUrl, token, { jsonrpc: "2.0", id: 1, method: "tools/list" })).text);
  assert.equal(listRes.result.tools.length, 18);

  // screen_capture returns text + JPEG image
  const shot = JSON.parse(
    (await rpc(baseUrl, token, { jsonrpc: "2.0", id: 2, method: "tools/call", params: { name: "screen_capture", arguments: {} } })).text,
  );
  assert.equal(shot.result.content[0].type, "text");
  assert.match(shot.result.content[0].text, /YouTube - Google Chrome/);
  assert.equal(shot.result.content[1].type, "image");
  assert.equal(shot.result.content[1].mimeType, "image/jpeg");
  assert.equal(shot.result.content[1].data, FAKE_JPEG_B64);

  // watch_screen_video returns 3 sequential images
  const watch = JSON.parse(
    (
      await rpc(baseUrl, token, {
        jsonrpc: "2.0",
        id: 3,
        method: "tools/call",
        params: { name: "watch_screen_video", arguments: { count: 3, intervalSec: 1 } },
      })
    ).text,
  );
  const images = watch.result.content.filter((c) => c.type === "image");
  assert.equal(images.length, 3);

  // inspect_video (YouTube) returns transcript + thumbnail image
  const yt = JSON.parse(
    (
      await rpc(baseUrl, token, {
        jsonrpc: "2.0",
        id: 4,
        method: "tools/call",
        params: { name: "inspect_video", arguments: { source: "https://youtu.be/dQw4w9WgXcQ" } },
      })
    ).text,
  );
  assert.match(yt.result.content[0].text, /Demo AI Video/);
  assert.match(yt.result.content[0].text, /Welcome to Jarvis Bridge/);
  assert.equal(yt.result.content[1].type, "image");

  // inspect_video (Local file with mocked ffmpeg)
  const localVid = join(tempHome, "clip.mp4");
  await writeFile(localVid, Buffer.from("fake-mp4-bytes"));
  const loc = JSON.parse(
    (
      await rpc(baseUrl, token, {
        jsonrpc: "2.0",
        id: 5,
        method: "tools/call",
        params: { name: "inspect_video", arguments: { source: localVid, frameCount: 2 } },
      })
    ).text,
  );
  assert.match(loc.result.content[0].text, /1280x720/);
  assert.equal(loc.result.content.filter((c) => c.type === "image").length, 2);

  // write_file + read_file + list_files
  await rpc(baseUrl, token, {
    jsonrpc: "2.0",
    id: 6,
    method: "tools/call",
    params: { name: "write_file", arguments: { path: "notes/hello.txt", content: "line1\nline2\nline3" } },
  });
  const rd = JSON.parse(
    (
      await rpc(baseUrl, token, {
        jsonrpc: "2.0",
        id: 7,
        method: "tools/call",
        params: { name: "read_file", arguments: { path: "notes/hello.txt", startLine: 2, endLine: 3 } },
      })
    ).text,
  );
  assert.match(rd.result.content[0].text, /line2\nline3/);

  // Binary file guard
  await writeFile(join(tempHome, "bin.dat"), Buffer.from([0x01, 0x00, 0x02]));
  const binErr = JSON.parse(
    (
      await rpc(baseUrl, token, {
        jsonrpc: "2.0",
        id: 8,
        method: "tools/call",
        params: { name: "read_file", arguments: { path: "bin.dat" } },
      })
    ).text,
  );
  assert.equal(binErr.result.isError, true);
  assert.match(binErr.result.content[0].text, /Binary/i);

  // Ollama + GUI + Shell + SSE response
  const ol = JSON.parse(
    (
      await rpc(baseUrl, token, {
        jsonrpc: "2.0",
        id: 9,
        method: "tools/call",
        params: { name: "ollama_ask", arguments: { prompt: "namaste" } },
      })
    ).text,
  );
  assert.equal(ol.result.content[0].text, "Reply(gemma3:4b): namaste");

  const gui = JSON.parse(
    (
      await rpc(baseUrl, token, {
        jsonrpc: "2.0",
        id: 10,
        method: "tools/call",
        params: { name: "gui_click", arguments: { x: 640, y: 360, fromWidth: 1280, fromHeight: 720 } },
      })
    ).text,
  );
  assert.equal(JSON.parse(gui.result.content[0].text).ok, true);

  const sseRes = await rpc(
    baseUrl,
    token,
    { jsonrpc: "2.0", id: 11, method: "tools/call", params: { name: "run_command", arguments: { command: "Get-Date" } } },
    { Accept: "application/json, text/event-stream" },
  );
  assert.equal(sseRes.status, 200);
  assert.match(sseRes.headers.get("content-type"), /text\/event-stream/);
  assert.match(sseRes.text, /ran:Get-Date/);

  // Audit events recorded
  assert.ok(auditEvents.length >= 10);
  assert.ok(auditEvents.some((e) => e.name === "screen_capture" && e.ok === true));
  assert.ok(auditEvents.some((e) => e.name === "read_file" && e.ok === false));
});

test("start-jarvis-remote.ps1 enforces zero-admin safety and pure ASCII for PowerShell 5.1", async () => {
  const ps1 = await readFile(join(ROOT, "start-jarvis-remote.ps1"), "utf8");
  assert.equal(ps1.charCodeAt(0) === 0xfeff, false, "Must not contain UTF-8 BOM");
  assert.equal(/[^\x00-\x7F]/.test(ps1), false, "Must be pure ASCII for Windows PowerShell 5.1");
  assert.doesNotMatch(ps1, /#Requires\s+-RunAsAdministrator/i, "Must never require Administrator");
  assert.doesNotMatch(ps1, /-Verb\s+RunAs/i, "Must never trigger UAC elevation");
  assert.match(ps1, /UTF8Encoding\(\$false\)/, "Must write BOM-free UTF-8 token file");
  assert.match(ps1, /trycloudflare\\\.com/, "Must extract Cloudflare Quick Tunnel URL");

  const winMjs = await readFile(join(ROOT, "server", "windows.mjs"), "utf8");
  assert.doesNotMatch(winMjs, /\[[a-z]+\]\(if\s*\(/i, "PowerShell 5.1 rejects [type](if (...)); use plain if assignment");
});

test("inspect_video degrades gracefully when YouTube captions or local ffmpeg are missing", async (t) => {
  const tempHome = await mkdtemp(join(tmpdir(), "jrb-fallback-"));
  const localVid = join(tempHome, "movie.mp4");
  await writeFile(localVid, Buffer.from("0123456789"));

  const token = "fallback-token-555";
  const bridge = createJarvisRemoteServer({
    bridgeToken: token,
    allowControl: false,
    homeDir: tempHome,
    runPs: makeMockRunPs(),
    fetchImpl: async (url) => {
      const s = String(url);
      if (s.includes("oembed")) return new Response(JSON.stringify({ title: "No Captions Clip", author_name: "Test" }), { status: 200 });
      if (s.includes("watch?v=")) return new Response("<html>no tracks</html>", { status: 200 });
      if (s.includes("i.ytimg.com")) return new Response(Buffer.from(FAKE_JPEG_B64, "base64"), { status: 200 });
      return new Response("not found", { status: 404 });
    },
    execFileImpl: async () => {
      throw new Error("spawn ffprobe ENOENT");
    },
    onAudit: () => {},
  });
  await new Promise((r) => bridge.listen(0, "127.0.0.1", r));
  const baseUrl = `http://127.0.0.1:${bridge.address().port}`;
  t.after(async () => {
    await new Promise((r) => bridge.close(r));
    await rm(tempHome, { recursive: true, force: true });
  });

  const yt = JSON.parse(
    (
      await rpc(baseUrl, token, {
        jsonrpc: "2.0",
        id: 1,
        method: "tools/call",
        params: { name: "inspect_video", arguments: { source: "https://www.youtube.com/shorts/dQw4w9WgXcQ" } },
      })
    ).text,
  );
  assert.equal(yt.result.isError, undefined);
  assert.match(yt.result.content[0].text, /No Captions Clip/);
  assert.match(yt.result.content[0].text, /No public caption tracks/);
  assert.equal(yt.result.content[1].type, "image");

  const loc = JSON.parse(
    (
      await rpc(baseUrl, token, {
        jsonrpc: "2.0",
        id: 2,
        method: "tools/call",
        params: { name: "inspect_video", arguments: { source: localVid } },
      })
    ).text,
  );
  assert.equal(loc.result.isError, undefined);
  assert.match(loc.result.content[0].text, /ffprobe\/ffmpeg is not installed/i);
  assert.match(loc.result.content[0].text, /watch_screen_video/);
});

test("jarvis-ctl client calls screen_capture over HTTP and saves JPEG image to disk", async (t) => {
  const { invokeBridgeTool } = await import("../client/jarvis-ctl.mjs");
  const outDir = await mkdtemp(join(tmpdir(), "jrb-cli-out-"));
  const token = "cli-secret-token-321";
  const bridge = createJarvisRemoteServer({
    bridgeToken: token,
    allowControl: false,
    runPs: makeMockRunPs(),
    onAudit: () => {},
  });
  await new Promise((r) => bridge.listen(0, "127.0.0.1", r));
  const bridgeUrl = `http://127.0.0.1:${bridge.address().port}/mcp/${token}`;
  t.after(async () => {
    await new Promise((r) => bridge.close(r));
    await rm(outDir, { recursive: true, force: true });
  });

  const out = await invokeBridgeTool({ bridgeUrl, name: "screen_capture", args: {}, outDir });
  assert.equal(out.isError, false);
  assert.equal(out.savedFiles.length, 1);
  assert.match(out.texts[0], /YouTube - Google Chrome/);
  const savedBytes = await readFile(out.savedFiles[0]);
  assert.equal(savedBytes.toString("base64"), FAKE_JPEG_B64);
});
