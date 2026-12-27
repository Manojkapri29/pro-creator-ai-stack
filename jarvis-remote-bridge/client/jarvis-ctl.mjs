#!/usr/bin/env node
// Zero-dependency Streamable HTTP MCP CLI client for Jarvis Remote Bridge.
// Connects from Antigravity Remote VM directly to the user's running laptop bridge
// using JARVIS_BRIDGE_URL (never printed to stdout/stderr).
import { mkdir, writeFile } from "node:fs/promises";
import { join, resolve } from "node:path";
import { fileURLToPath } from "node:url";

export async function callBridgeRpc({ bridgeUrl, method, params, token, fetchImpl = globalThis.fetch }) {
  if (!bridgeUrl || !/^https?:\/\//i.test(bridgeUrl.trim())) {
    throw new Error("Missing or invalid JARVIS_BRIDGE_URL (expected https://<tunnel>.trycloudflare.com/mcp/<token>)");
  }
  const headers = {
    "Content-Type": "application/json",
    Accept: "application/json",
  };
  if (token) headers.Authorization = `Bearer ${token}`;

  const res = await fetchImpl(bridgeUrl.trim(), {
    method: "POST",
    headers,
    body: JSON.stringify({ jsonrpc: "2.0", id: 1, method, ...(params !== undefined ? { params } : {}) }),
  });

  if (res.status === 401) {
    throw new Error("Bridge rejected token (HTTP 401). Check JARVIS_BRIDGE_URL.");
  }
  if (!res.ok) {
    const body = (await res.text()).slice(0, 300);
    throw new Error(`Bridge HTTP ${res.status}: ${body}`);
  }
  const json = await res.json();
  if (json.error) {
    throw new Error(`MCP error ${json.error.code}: ${json.error.message}`);
  }
  return json.result;
}

export async function invokeBridgeTool({ bridgeUrl, name, args = {}, outDir, fetchImpl = globalThis.fetch }) {
  const result = await callBridgeRpc({
    bridgeUrl,
    method: "tools/call",
    params: { name, arguments: args },
    fetchImpl,
  });

  const savedFiles = [];
  const texts = [];
  const content = Array.isArray(result?.content) ? result.content : [];
  let imgIdx = 0;

  for (const block of content) {
    if (block?.type === "text") {
      texts.push(block.text || "");
    } else if (block?.type === "image" && block.data) {
      imgIdx++;
      const ext = (block.mimeType || "").includes("png") ? "png" : "jpg";
      const targetDir = outDir || "/tmp/jarvis-captures";
      await mkdir(targetDir, { recursive: true });
      const filePath = join(targetDir, `${name}_${Date.now()}_${imgIdx}.${ext}`);
      await writeFile(filePath, Buffer.from(block.data, "base64"));
      savedFiles.push(filePath);
    }
  }

  return {
    isError: Boolean(result?.isError),
    texts,
    savedFiles,
  };
}

function parseCliArgs(argv) {
  const args = argv.slice(2);
  const cmd = args[0];
  let toolName = null;
  let jsonArg = "{}";
  let outDir = "/tmp/jarvis-captures";

  if (cmd === "call") {
    toolName = args[1];
    for (let i = 2; i < args.length; i++) {
      if (args[i] === "--json" && args[i + 1]) {
        jsonArg = args[++i];
      } else if (args[i] === "--out-dir" && args[i + 1]) {
        outDir = args[++i];
      }
    }
  }
  return { cmd, toolName, jsonArg, outDir };
}

const isMain = process.argv[1] && resolve(process.argv[1]) === fileURLToPath(import.meta.url);
if (isMain) {
  const bridgeUrl = process.env.JARVIS_LAPTOP_URL || process.env.JARVIS_BRIDGE_URL || "";
  const { cmd, toolName, jsonArg, outDir } = parseCliArgs(process.argv);

  try {
    if (cmd === "list") {
      const res = await callBridgeRpc({ bridgeUrl, method: "tools/list" });
      for (const t of res.tools || []) {
        console.log(`- ${t.name}: ${t.description}`);
      }
    } else if (cmd === "call" && toolName) {
      const parsedArgs = JSON.parse(jsonArg);
      const out = await invokeBridgeTool({ bridgeUrl, name: toolName, args: parsedArgs, outDir });
      for (const t of out.texts) console.log(t);
      for (const f of out.savedFiles) console.log(`SAVED_IMAGE: ${f}`);
      if (out.isError) process.exit(1);
    } else {
      console.error("Usage:\n  node jarvis-ctl.mjs list\n  node jarvis-ctl.mjs call <tool_name> [--json '{...}'] [--out-dir /path]");
      process.exit(2);
    }
  } catch (e) {
    console.error(`ERROR: ${e.message}`);
    process.exit(1);
  }
}
