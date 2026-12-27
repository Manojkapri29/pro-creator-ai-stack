// Jarvis Remote Bridge (Streamable HTTP MCP server) for Antigravity Remote.
// Zero npm packages required, zero admin privileges required. Requires Node.js 18+.
import { createServer } from "node:http";
import { randomUUID, timingSafeEqual } from "node:crypto";
import { resolve } from "node:path";
import { fileURLToPath } from "node:url";
import { createOllamaClient } from "./ollama.mjs";
import { createWindowsAdapter } from "./windows.mjs";
import { createVideoTools } from "./video.mjs";

const MAX_BODY_BYTES = 4 * 1024 * 1024;
const SUPPORTED_VERSIONS = new Set(["2025-06-18", "2025-03-26", "2024-11-05"]);

function safeTokenMatch(actual, expected) {
  if (typeof actual !== "string" || typeof expected !== "string") return false;
  const a = Buffer.from(actual, "utf8");
  const b = Buffer.from(expected, "utf8");
  if (a.length !== b.length) return false;
  return timingSafeEqual(a, b);
}

function summarizeArgs(args) {
  if (!args || typeof args !== "object") return "";
  const pairs = [];
  for (const [k, v] of Object.entries(args)) {
    if (v === undefined || v === null) continue;
    let s = typeof v === "string" ? v : JSON.stringify(v);
    if (s.length > 60) s = s.slice(0, 57) + "...";
    pairs.push(`${k}=${JSON.stringify(s)}`);
  }
  return pairs.join(" ");
}

function defaultAudit({ name, args, ok, durationMs, error }) {
  const ts = new Date().toTimeString().slice(0, 8);
  const argText = summarizeArgs(args);
  const status = ok ? "OK" : `ERR: ${error}`;
  console.log(`[${ts}] TOOL ${name}${argText ? " " + argText : ""} -> ${status} (${durationMs}ms)`);
}

function normalizeContent(result) {
  if (Array.isArray(result)) return result;
  return [{ type: "text", text: typeof result === "string" ? result : JSON.stringify(result, null, 2) }];
}

export function createJarvisRemoteServer(config = {}) {
  const BRIDGE_TOKEN = config.bridgeToken ?? process.env.BRIDGE_TOKEN ?? "";
  const ALLOW_CONTROL =
    config.allowControl ?? /^(1|true|yes)$/i.test(process.env.ALLOW_CONTROL || "");
  const KEEPALIVE_MS = config.keepaliveMs ?? Number(process.env.BRIDGE_KEEPALIVE_MS || 15_000);
  const onAudit = config.onAudit ?? defaultAudit;

  const ollama = config.ollama || createOllamaClient({
    baseUrl: config.ollamaUrl,
    defaultModel: config.defaultModel,
    fetchImpl: config.fetchImpl,
  });
  const windows = config.windows || createWindowsAdapter({
    homeDir: config.homeDir,
    platform: config.platform,
    runPs: config.runPs,
    runRawCommand: config.runRawCommand,
  });
  const video = config.video || createVideoTools({
    windows,
    homeDir: config.homeDir,
    fetchImpl: config.fetchImpl,
    execFileImpl: config.execFileImpl,
    sleepImpl: config.sleepImpl,
  });

  const readOnlyTools = {
    screen_capture: {
      description:
        "Capture a live screenshot of the user's Windows laptop screen (or active window) and return it as a JPEG image along with active window title and screen dimensions.",
      annotations: { readOnlyHint: true, destructiveHint: false, idempotentHint: true, openWorldHint: false },
      inputSchema: {
        type: "object",
        properties: {
          mode: {
            type: "string",
            enum: ["full", "active_window", "all_monitors"],
            description: 'Capture scope: "full" (primary monitor, default), "active_window", or "all_monitors".',
          },
          maxWidth: { type: "number", description: "Max output width in pixels (320-2560, default 1280)." },
          quality: { type: "number", description: "JPEG quality (30-95, default 75)." },
        },
      },
      run: async (a) => {
        const shot = await windows.screenCapture(a);
        return [
          {
            type: "text",
            text:
              `Captured ${shot.mode || "full"} screen (${shot.width}x${shot.height}, ` +
              `physical screen: ${shot.screenWidth}x${shot.screenHeight}). ` +
              `Active window: "${shot.activeWindowTitle || "(none)"}" (${shot.activeProcess || "unknown"}).`,
          },
          {
            type: "image",
            data: shot.base64,
            mimeType: shot.mimeType || "image/jpeg",
          },
        ];
      },
    },

    list_windows: {
      description: "List all currently open visible windows on the laptop with title, process name, PID, foreground flag, and bounds.",
      annotations: { readOnlyHint: true, destructiveHint: false, idempotentHint: true, openWorldHint: false },
      inputSchema: { type: "object", properties: {} },
      run: async () => {
        const wins = await windows.listWindows();
        if (!Array.isArray(wins) || !wins.length) return "No visible windows found.";
        return JSON.stringify(wins, null, 2);
      },
    },

    watch_screen_video: {
      description:
        "Watch a video or live activity playing on the laptop screen by capturing a sequence of 2 to 8 timed screenshots.",
      annotations: { readOnlyHint: true, destructiveHint: false, idempotentHint: true, openWorldHint: false },
      inputSchema: {
        type: "object",
        properties: {
          count: { type: "number", description: "Number of frames to capture (2-8, default 4)." },
          intervalSec: { type: "number", description: "Seconds between frames (0.5-10, default 2)." },
          maxWidth: { type: "number", description: "Max frame width in pixels (320-1920, default 1024)." },
          quality: { type: "number", description: "JPEG quality (30-90, default 70)." },
          mode: { type: "string", enum: ["full", "active_window"], description: 'Capture "full" (default) or "active_window".' },
        },
      },
      run: async (a) => video.watchScreenVideo(a),
    },

    inspect_video: {
      description:
        "Inspect a YouTube URL (returns title, channel, duration, transcript/captions, and thumbnail) or a local video file path on the laptop (returns metadata and ffmpeg keyframes if installed).",
      annotations: { readOnlyHint: true, destructiveHint: false, idempotentHint: true, openWorldHint: true },
      inputSchema: {
        type: "object",
        properties: {
          source: { type: "string", description: "YouTube URL or local video file path (supports shortcuts like Downloads/video.mp4)." },
          frameCount: { type: "number", description: "Keyframes to extract for local video files (1-6, default 4)." },
          lang: { type: "string", description: 'Preferred caption language code for YouTube (e.g. "en", "hi").' },
          maxTranscriptChars: { type: "number", description: "Max transcript characters to return (500-40000, default 12000)." },
        },
        required: ["source"],
      },
      run: async (a) => video.inspectVideo(a),
    },

    system_info: {
      description: "Get laptop system status: hostname, OS, CPU load, RAM usage, disk free space, battery level, uptime, and monitors.",
      annotations: { readOnlyHint: true, destructiveHint: false, idempotentHint: true, openWorldHint: false },
      inputSchema: { type: "object", properties: {} },
      run: async () => JSON.stringify(await windows.systemInfo(), null, 2),
    },

    list_files: {
      description: 'List files and folders in a directory on the laptop. Supports shortcuts: "desktop", "downloads", "documents", "pictures", "videos", "home".',
      annotations: { readOnlyHint: true, destructiveHint: false, idempotentHint: true, openWorldHint: false },
      inputSchema: {
        type: "object",
        properties: {
          path: { type: "string", description: 'Directory path or shortcut (default "home").' },
          maxEntries: { type: "number", description: "Max entries to return (1-500, default 100)." },
        },
      },
      run: async (a) => JSON.stringify(await windows.listFiles(a), null, 2),
    },

    read_file: {
      description: "Read a plain-text file from the laptop (up to 64 KB; supports optional startLine and endLine).",
      annotations: { readOnlyHint: true, destructiveHint: false, idempotentHint: true, openWorldHint: false },
      inputSchema: {
        type: "object",
        properties: {
          path: { type: "string", description: "Absolute file path or relative to user home." },
          startLine: { type: "number", description: "Optional 1-based start line." },
          endLine: { type: "number", description: "Optional 1-based end line." },
        },
        required: ["path"],
      },
      run: async (a) => {
        const res = await windows.readFileText(a);
        return `File: ${res.path} (${res.size} bytes)\n\n${res.content}`;
      },
    },

    clipboard_read: {
      description: "Read the current text stored in the Windows laptop clipboard.",
      annotations: { readOnlyHint: true, destructiveHint: false, idempotentHint: true, openWorldHint: false },
      inputSchema: { type: "object", properties: {} },
      run: async () => {
        const text = await windows.clipboardRead();
        return text ? text : "(Clipboard is empty or does not contain text)";
      },
    },

    ollama_list_models: {
      description: "List the local AI models installed in Ollama on the laptop.",
      annotations: { readOnlyHint: true, destructiveHint: false, idempotentHint: true, openWorldHint: false },
      inputSchema: { type: "object", properties: {} },
      run: async () => {
        const models = await ollama.listModels();
        return models.length
          ? models.map((m) => `${m.name} (${(m.size / 1e9).toFixed(1)} GB)`).join("\n")
          : "No models installed in local Ollama.";
      },
    },

    ollama_ask: {
      description: "Send a prompt to a local Ollama model running on the laptop.",
      annotations: { readOnlyHint: true, destructiveHint: false, idempotentHint: false, openWorldHint: false },
      inputSchema: {
        type: "object",
        properties: {
          prompt: { type: "string", description: "Prompt to send to Ollama." },
          system: { type: "string", description: "Optional system instructions." },
          model: { type: "string", description: "Optional model name (defaults to first installed chat model)." },
          think: { type: "boolean", description: "Optional; set false to disable extended thinking." },
        },
        required: ["prompt"],
      },
      run: async (a) => (await ollama.ask(a)).content,
    },
  };

  const controlTools = {
    open_app_or_url: {
      description: 'Open an application (e.g. "chrome", "notepad", "code"), local file, folder, or URL (e.g. YouTube link) on the laptop.',
      annotations: { readOnlyHint: false, destructiveHint: false, idempotentHint: false, openWorldHint: true },
      inputSchema: {
        type: "object",
        properties: {
          target: { type: "string", description: "App name, executable path, file path, or URL." },
          args: { type: "string", description: "Optional command-line arguments." },
        },
        required: ["target"],
      },
      run: async (a) => JSON.stringify(await windows.openAppOrUrl(a)),
    },

    focus_window: {
      description: "Bring an open window to the foreground by window title/process substring or PID.",
      annotations: { readOnlyHint: false, destructiveHint: false, idempotentHint: true, openWorldHint: false },
      inputSchema: {
        type: "object",
        properties: {
          query: { type: "string", description: "Case-insensitive substring of window title or process name." },
          pid: { type: "number", description: "Optional exact process ID." },
        },
      },
      run: async (a) => JSON.stringify(await windows.focusWindow(a)),
    },

    gui_click: {
      description:
        "Click the mouse at (x, y) on the laptop screen. Pass fromWidth and fromHeight from screen_capture to auto-scale coordinates from a resized screenshot.",
      annotations: { readOnlyHint: false, destructiveHint: false, idempotentHint: false, openWorldHint: false },
      inputSchema: {
        type: "object",
        properties: {
          x: { type: "number", description: "X coordinate." },
          y: { type: "number", description: "Y coordinate." },
          button: { type: "string", enum: ["left", "right", "middle"], description: 'Mouse button (default "left").' },
          doubleClick: { type: "boolean", description: "Set true for double-click." },
          fromWidth: { type: "number", description: "Optional screenshot width for auto-scaling x to physical screen." },
          fromHeight: { type: "number", description: "Optional screenshot height for auto-scaling y to physical screen." },
        },
        required: ["x", "y"],
      },
      run: async (a) => JSON.stringify(await windows.guiClick(a)),
    },

    gui_type: {
      description:
        'Type literal text (via "text") or send Windows SendKeys hotkeys (via "keys", e.g. "{SPACE}" to pause/play video, "^c", "^v", "%{TAB}", "{ENTER}", "{F11}").',
      annotations: { readOnlyHint: false, destructiveHint: false, idempotentHint: false, openWorldHint: false },
      inputSchema: {
        type: "object",
        properties: {
          text: { type: "string", description: "Literal text to type (special SendKeys characters auto-escaped)." },
          keys: { type: "string", description: 'Raw SendKeys hotkey string (e.g. "{SPACE}", "^l", "%{F4}").' },
        },
      },
      run: async (a) => JSON.stringify(await windows.guiType(a)),
    },

    gui_scroll: {
      description: "Scroll the mouse wheel up (positive delta) or down (negative delta) at the current or given (x, y) position.",
      annotations: { readOnlyHint: false, destructiveHint: false, idempotentHint: false, openWorldHint: false },
      inputSchema: {
        type: "object",
        properties: {
          delta: { type: "number", description: "Scroll notches (-20 to +20; negative scrolls down, positive scrolls up)." },
          x: { type: "number", description: "Optional X position before scrolling." },
          y: { type: "number", description: "Optional Y position before scrolling." },
        },
        required: ["delta"],
      },
      run: async (a) => JSON.stringify(await windows.guiScroll(a)),
    },

    clipboard_write: {
      description: "Write text to the Windows laptop clipboard.",
      annotations: { readOnlyHint: false, destructiveHint: false, idempotentHint: true, openWorldHint: false },
      inputSchema: {
        type: "object",
        properties: {
          text: { type: "string", description: "Text to copy into the laptop clipboard." },
        },
        required: ["text"],
      },
      run: async (a) => JSON.stringify(await windows.clipboardWrite(a.text)),
    },

    write_file: {
      description: "Create or overwrite a UTF-8 text file on the laptop (max 256 KB).",
      annotations: { readOnlyHint: false, destructiveHint: true, idempotentHint: true, openWorldHint: false },
      inputSchema: {
        type: "object",
        properties: {
          path: { type: "string", description: "Absolute file path or relative to user home." },
          content: { type: "string", description: "UTF-8 file content to write." },
          createDirs: { type: "boolean", description: "Create missing parent folders (default true)." },
        },
        required: ["path", "content"],
      },
      run: async (a) => JSON.stringify(await windows.writeFileText(a)),
    },

    run_command: {
      description: "Run a PowerShell command on the laptop (timeout 1-60s, default 15s; stdout/stderr capped at 32 KB).",
      annotations: { readOnlyHint: false, destructiveHint: true, idempotentHint: false, openWorldHint: true },
      inputSchema: {
        type: "object",
        properties: {
          command: { type: "string", description: "PowerShell command to execute." },
          cwd: { type: "string", description: "Optional working directory (supports shortcuts like desktop/downloads)." },
          timeoutSec: { type: "number", description: "Timeout in seconds (1-60, default 15)." },
        },
        required: ["command"],
      },
      run: async (a) => JSON.stringify(await windows.runCommand(a), null, 2),
    },
  };

  const tools = ALLOW_CONTROL ? { ...readOnlyTools, ...controlTools } : { ...readOnlyTools };

  async function handleRpc(msg) {
    if (!msg || typeof msg !== "object" || Array.isArray(msg)) {
      return { response: { jsonrpc: "2.0", id: null, error: { code: -32600, message: "Invalid Request" } } };
    }
    const { id, method, params } = msg;
    if (id === undefined) {
      return { response: null };
    }
    if (method === "initialize") {
      const requestedVersion = params?.protocolVersion;
      const protocolVersion = SUPPORTED_VERSIONS.has(requestedVersion) ? requestedVersion : "2025-03-26";
      return {
        sessionId: randomUUID(),
        response: {
          jsonrpc: "2.0",
          id,
          result: {
            protocolVersion,
            capabilities: { tools: {} },
            serverInfo: { name: "jarvis-remote-bridge", version: "1.0.0" },
          },
        },
      };
    }
    if (method === "ping") {
      return { response: { jsonrpc: "2.0", id, result: {} } };
    }
    if (method === "tools/list") {
      return {
        response: {
          jsonrpc: "2.0",
          id,
          result: {
            tools: Object.entries(tools).map(([name, t]) => ({
              name,
              description: t.description,
              inputSchema: t.inputSchema,
              annotations: t.annotations,
            })),
          },
        },
      };
    }
    if (method === "tools/call") {
      const name = params?.name;
      const args = params?.arguments || {};
      const tool = Object.hasOwn(tools, name) ? tools[name] : null;
      if (!tool) {
        if (!ALLOW_CONTROL && Object.hasOwn(controlTools, name)) {
          return {
            response: {
              jsonrpc: "2.0",
              id,
              result: {
                content: [
                  {
                    type: "text",
                    text: `Tool "${name}" is disabled in Read-Only mode. Restart start-jarvis-remote.ps1 with -FullControl (or choose Mode 2) to enable laptop control.`,
                  },
                ],
                isError: true,
              },
            },
          };
        }
        return { response: { jsonrpc: "2.0", id, error: { code: -32602, message: `Unknown tool: ${name}` } } };
      }
      const started = Date.now();
      try {
        const rawOut = await tool.run(args);
        const content = normalizeContent(rawOut);
        onAudit({ name, args, ok: true, durationMs: Date.now() - started });
        return { response: { jsonrpc: "2.0", id, result: { content } } };
      } catch (e) {
        onAudit({ name, args, ok: false, durationMs: Date.now() - started, error: e.message });
        return {
          response: {
            jsonrpc: "2.0",
            id,
            result: { content: [{ type: "text", text: e.message }], isError: true },
          },
        };
      }
    }
    return { response: { jsonrpc: "2.0", id, error: { code: -32601, message: "Method not found" } } };
  }

  function setCors(res) {
    res.setHeader("Access-Control-Allow-Origin", "*");
    res.setHeader("Access-Control-Allow-Methods", "GET, POST, DELETE, OPTIONS");
    res.setHeader(
      "Access-Control-Allow-Headers",
      "Content-Type, Accept, Authorization, Mcp-Session-Id, MCP-Protocol-Version",
    );
    res.setHeader("Access-Control-Expose-Headers", "Mcp-Session-Id");
  }

  function writeJson(res, status, payload, extraHeaders = {}) {
    setCors(res);
    res.writeHead(status, { "Content-Type": "application/json; charset=utf-8", ...extraHeaders });
    res.end(JSON.stringify(payload));
  }

  function isAuthorizedMcpRoute(pathname, authHeader) {
    const normalized = pathname.replace(/\/+$/, "") || "/";
    if (normalized === "/mcp") {
      if (!BRIDGE_TOKEN) return true;
      const bearer =
        typeof authHeader === "string" && authHeader.startsWith("Bearer ") ? authHeader.slice(7).trim() : "";
      return safeTokenMatch(bearer, BRIDGE_TOKEN);
    }
    if (normalized.startsWith("/mcp/")) {
      const pathToken = decodeURIComponent(normalized.slice("/mcp/".length));
      if (!BRIDGE_TOKEN) return false;
      return safeTokenMatch(pathToken, BRIDGE_TOKEN);
    }
    return null;
  }

  function readBody(req) {
    return new Promise((resolveBody, rejectBody) => {
      const chunks = [];
      let total = 0;
      req.on("data", (chunk) => {
        total += chunk.length;
        if (total > MAX_BODY_BYTES) {
          rejectBody(Object.assign(new Error("Payload too large"), { statusCode: 413 }));
          req.destroy();
          return;
        }
        chunks.push(chunk);
      });
      req.on("end", () => resolveBody(Buffer.concat(chunks).toString("utf8")));
      req.on("error", rejectBody);
    });
  }

  const server = createServer(async (req, res) => {
    const url = new URL(req.url || "/", `http://${req.headers.host || "127.0.0.1"}`);
    const pathname = url.pathname.replace(/\/+$/, "") || "/";

    if (req.method === "OPTIONS") {
      setCors(res);
      res.writeHead(204);
      res.end();
      return;
    }

    if (req.method === "GET" && pathname === "/health") {
      writeJson(res, 200, {
        ok: true,
        server: "jarvis-remote-bridge",
        transport: "streamable-http",
        mode: ALLOW_CONTROL ? "full-control" : "read-only",
        toolsCount: Object.keys(tools).length,
      });
      return;
    }

    const authCheck = isAuthorizedMcpRoute(pathname, req.headers.authorization);
    if (authCheck === null) {
      writeJson(res, 404, { error: "Not found" });
      return;
    }
    if (authCheck === false) {
      writeJson(res, 401, { error: "Unauthorized: invalid or missing bridge token" });
      return;
    }

    if (req.method === "GET") {
      setCors(res);
      res.writeHead(405, { Allow: "POST, DELETE, OPTIONS" });
      res.end();
      return;
    }

    if (req.method === "DELETE") {
      setCors(res);
      res.writeHead(200);
      res.end();
      return;
    }

    if (req.method !== "POST") {
      setCors(res);
      res.writeHead(405, { Allow: "POST, DELETE, OPTIONS" });
      res.end();
      return;
    }

    let raw;
    try {
      raw = await readBody(req);
    } catch (e) {
      writeJson(res, e.statusCode || 400, {
        jsonrpc: "2.0",
        id: null,
        error: { code: -32700, message: e.message },
      });
      return;
    }

    let payload;
    try {
      payload = JSON.parse(raw);
    } catch {
      writeJson(res, 400, {
        jsonrpc: "2.0",
        id: null,
        error: { code: -32700, message: "Parse error" },
      });
      return;
    }

    if (Array.isArray(payload)) {
      if (!payload.length) {
        writeJson(res, 400, {
          jsonrpc: "2.0",
          id: null,
          error: { code: -32600, message: "Invalid Request" },
        });
        return;
      }
      const results = await Promise.all(payload.map((m) => handleRpc(m)));
      const sessionId = results.find((r) => r.sessionId)?.sessionId;
      const responses = results.map((r) => r.response).filter(Boolean);
      if (!responses.length) {
        setCors(res);
        res.writeHead(202, sessionId ? { "Mcp-Session-Id": sessionId } : {});
        res.end();
        return;
      }
      writeJson(res, 200, responses, sessionId ? { "Mcp-Session-Id": sessionId } : {});
      return;
    }

    const acceptsSse = typeof req.headers.accept === "string" && req.headers.accept.includes("text/event-stream");
    if (
      acceptsSse &&
      payload &&
      typeof payload === "object" &&
      payload.id !== undefined &&
      payload.method === "tools/call"
    ) {
      setCors(res);
      res.writeHead(200, {
        "Content-Type": "text/event-stream; charset=utf-8",
        "Cache-Control": "no-cache, no-transform",
        Connection: "keep-alive",
        "X-Accel-Buffering": "no",
      });
      res.write(": connected\n\n");
      let closed = false;
      const timer = setInterval(() => {
        if (!closed && !res.writableEnded) {
          res.write(": keepalive\n\n");
        }
      }, KEEPALIVE_MS);
      const cleanup = () => {
        closed = true;
        clearInterval(timer);
      };
      req.on("close", cleanup);
      try {
        const { response } = await handleRpc(payload);
        cleanup();
        if (!res.writableEnded) {
          if (response) {
            res.write(`event: message\ndata: ${JSON.stringify(response)}\n\n`);
          }
          res.end();
        }
      } catch (e) {
        cleanup();
        if (!res.writableEnded) {
          const errPayload = {
            jsonrpc: "2.0",
            id: payload.id ?? null,
            result: { content: [{ type: "text", text: e.message }], isError: true },
          };
          res.write(`event: message\ndata: ${JSON.stringify(errPayload)}\n\n`);
          res.end();
        }
      }
      return;
    }

    const { response, sessionId } = await handleRpc(payload);
    if (!response) {
      setCors(res);
      res.writeHead(202, sessionId ? { "Mcp-Session-Id": sessionId } : {});
      res.end();
      return;
    }
    writeJson(res, 200, response, sessionId ? { "Mcp-Session-Id": sessionId } : {});
  });

  server.requestTimeout = 0;
  return server;
}

const isMain = process.argv[1] && resolve(process.argv[1]) === fileURLToPath(import.meta.url);
if (isMain) {
  const HOST = process.env.BRIDGE_HOST || "127.0.0.1";
  const PORT = Number(process.env.BRIDGE_PORT || 8790);
  const ALLOW = /^(1|true|yes)$/i.test(process.env.ALLOW_CONTROL || "");
  const server = createJarvisRemoteServer();
  server.listen(PORT, HOST, () => {
    const modeLabel = ALLOW ? "FULL-CONTROL (18 tools)" : "READ-ONLY EYES (10 tools)";
    console.log(`[jarvis-remote-bridge] Listening on http://${HOST}:${PORT} | Mode: ${modeLabel}`);
  });
}
