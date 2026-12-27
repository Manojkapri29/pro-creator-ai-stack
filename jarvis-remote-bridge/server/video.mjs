// Video watching & inspection module for Jarvis Remote Bridge.
// Zero npm dependencies: supports sequential screen capture while a video plays,
// YouTube metadata + transcript + thumbnail fetching, and local video ffmpeg keyframes.
import { execFile } from "node:child_process";
import { mkdtemp, readFile, rm, stat } from "node:fs/promises";
import { tmpdir } from "node:os";
import { basename, join } from "node:path";
import { resolveUserPath } from "./windows.mjs";

function clamp(n, min, max, fallback) {
  const num = Number(n);
  if (!Number.isFinite(num)) return fallback;
  return Math.min(max, Math.max(min, num));
}

function defaultSleep(ms) {
  return new Promise((r) => setTimeout(r, ms));
}

function defaultExecFile(cmd, args, opts = {}) {
  return new Promise((resolveExec, rejectExec) => {
    execFile(cmd, args, { timeout: 20_000, maxBuffer: 8 * 1024 * 1024, windowsHide: true, ...opts }, (err, stdout, stderr) => {
      if (err) {
        err.stdout = stdout;
        err.stderr = stderr;
        rejectExec(err);
        return;
      }
      resolveExec({ stdout, stderr });
    });
  });
}

export function extractYouTubeId(input) {
  if (typeof input !== "string") return null;
  const trimmed = input.trim();
  if (!/^https?:\/\//i.test(trimmed)) return null;
  let url;
  try {
    url = new URL(trimmed);
  } catch {
    return null;
  }
  const host = url.hostname.replace(/^www\./i, "").toLowerCase();
  let id = null;
  if (host === "youtu.be") {
    id = url.pathname.split("/").filter(Boolean)[0] || null;
  } else if (host === "youtube.com" || host === "m.youtube.com" || host === "music.youtube.com") {
    if (url.pathname === "/watch") {
      id = url.searchParams.get("v");
    } else {
      const m = url.pathname.match(/^\/(?:shorts|live|embed|v)\/([A-Za-z0-9_-]{11})/);
      if (m) id = m[1];
    }
  }
  return id && /^[A-Za-z0-9_-]{11}$/.test(id) ? id : null;
}

function decodeXmlEntities(text) {
  return text
    .replace(/&amp;/g, "&")
    .replace(/&lt;/g, "<")
    .replace(/&gt;/g, ">")
    .replace(/&quot;/g, '"')
    .replace(/&#39;/g, "'")
    .replace(/&#x27;/gi, "'")
    .replace(/&#(\d+);/g, (_, code) => {
      const n = Number(code);
      return Number.isFinite(n) ? String.fromCodePoint(n) : "";
    })
    .replace(/&#x([0-9a-f]+);/gi, (_, hex) => {
      const n = parseInt(hex, 16);
      return Number.isFinite(n) ? String.fromCodePoint(n) : "";
    });
}

export function parseCaptionXml(xml) {
  if (typeof xml !== "string" || !xml.trim()) return "";
  const lines = [];
  const regex = /<text\b[^>]*start="([^"]+)"[^>]*>([\s\S]*?)<\/text>/gi;
  let match;
  while ((match = regex.exec(xml)) !== null) {
    const startSec = Number(match[1]);
    const clean = decodeXmlEntities(match[2].replace(/<[^>]+>/g, " "))
      .replace(/\s+/g, " ")
      .trim();
    if (!clean) continue;
    if (Number.isFinite(startSec)) {
      const mm = Math.floor(startSec / 60);
      const ss = String(Math.floor(startSec % 60)).padStart(2, "0");
      lines.push(`[${mm}:${ss}] ${clean}`);
    } else {
      lines.push(clean);
    }
  }
  if (lines.length > 0) return lines.join("\n");
  // Fallback for srv3 <p t="..."><s>...</s></p>
  const pRegex = /<p\b[^>]*t="(\d+)"[^>]*>([\s\S]*?)<\/p>/gi;
  while ((match = pRegex.exec(xml)) !== null) {
    const startSec = Number(match[1]) / 1000;
    const clean = decodeXmlEntities(match[2].replace(/<[^>]+>/g, " "))
      .replace(/\s+/g, " ")
      .trim();
    if (!clean) continue;
    const mm = Math.floor(startSec / 60);
    const ss = String(Math.floor(startSec % 60)).padStart(2, "0");
    lines.push(`[${mm}:${ss}] ${clean}`);
  }
  return lines.join("\n");
}

function extractCaptionTracksFromHtml(html) {
  const idx = html.indexOf('"captionTracks":[');
  if (idx === -1) return [];
  const arrStart = html.indexOf("[", idx);
  if (arrStart === -1) return [];
  let depth = 0;
  let inStr = false;
  let escaped = false;
  let end = -1;
  for (let i = arrStart; i < html.length && i < arrStart + 200_000; i++) {
    const ch = html[i];
    if (inStr) {
      if (escaped) {
        escaped = false;
      } else if (ch === "\\") {
        escaped = true;
      } else if (ch === '"') {
        inStr = false;
      }
      continue;
    }
    if (ch === '"') inStr = true;
    else if (ch === "[") depth++;
    else if (ch === "]") {
      depth--;
      if (depth === 0) {
        end = i + 1;
        break;
      }
    }
  }
  if (end === -1) return [];
  try {
    const parsed = JSON.parse(html.slice(arrStart, end));
    return Array.isArray(parsed) ? parsed : [];
  } catch {
    return [];
  }
}

export function createVideoTools(config = {}) {
  const { windows } = config;
  const fetchImpl = config.fetchImpl || globalThis.fetch;
  const execFileImpl = config.execFileImpl || defaultExecFile;
  const sleepImpl = config.sleepImpl || defaultSleep;
  const homeDir = config.homeDir;

  async function watchScreenVideo({ count = 4, intervalSec = 2, maxWidth = 1024, quality = 70, mode = "full" } = {}) {
    const frames = Math.round(clamp(count, 2, 8, 4));
    const interval = clamp(intervalSec, 0.5, 10, 2);
    const width = Math.round(clamp(maxWidth, 320, 1920, 1024));
    const qual = Math.round(clamp(quality, 30, 90, 70));

    const content = [];
    const captured = [];
    const startTs = Date.now();

    for (let i = 0; i < frames; i++) {
      if (i > 0) await sleepImpl(Math.round(interval * 1000));
      const elapsedSec = ((Date.now() - startTs) / 1000).toFixed(1);
      const shot = await windows.screenCapture({ mode, maxWidth: width, quality: qual });
      captured.push({ index: i + 1, elapsedSec, shot });
    }

    const first = captured[0]?.shot;
    content.push({
      type: "text",
      text: `Captured ${captured.length} screen frames (${interval}s interval). Screen: ${first?.screenWidth}x${first?.screenHeight}, Frame size: ${first?.width}x${first?.height}.`,
    });

    for (const item of captured) {
      content.push({
        type: "text",
        text: `Frame ${item.index}/${captured.length} (+${item.elapsedSec}s) | Active window: ${item.shot.activeWindowTitle || "(none)"} (${item.shot.activeProcess || "unknown"})`,
      });
      content.push({
        type: "image",
        data: item.shot.base64,
        mimeType: item.shot.mimeType || "image/jpeg",
      });
    }
    return content;
  }

  async function inspectYouTube(url, videoId, { lang, maxTranscriptChars }) {
    const metadata = {
      sourceType: "youtube",
      videoId,
      url: `https://www.youtube.com/watch?v=${videoId}`,
      title: null,
      author: null,
      durationSeconds: null,
      captionLanguage: null,
    };

    try {
      const oembedRes = await fetchImpl(
        `https://www.youtube.com/oembed?url=${encodeURIComponent(metadata.url)}&format=json`,
      );
      if (oembedRes.ok) {
        const oembed = await oembedRes.json();
        metadata.title = oembed.title || null;
        metadata.author = oembed.author_name || null;
      }
    } catch {}

    let transcript = "";
    let transcriptNote = "";
    try {
      const watchRes = await fetchImpl(metadata.url, {
        headers: {
          "User-Agent": "Mozilla/5.0 (Windows NT 10.0; Win64; x64) AppleWebKit/537.36 (KHTML, like Gecko) Chrome/125.0.0.0 Safari/537.36",
          "Accept-Language": "en-US,en;q=0.9,hi;q=0.8",
        },
      });
      if (watchRes.ok) {
        const html = await watchRes.text();
        const durMatch = html.match(/"lengthSeconds":"(\d+)"/);
        if (durMatch) metadata.durationSeconds = Number(durMatch[1]);
        const tracks = extractCaptionTracksFromHtml(html);
        if (tracks.length > 0) {
          const preferredLangs = [lang, "en", "hi"].filter(Boolean).map((l) => String(l).toLowerCase());
          let track = null;
          for (const pref of preferredLangs) {
            track = tracks.find((t) => String(t.languageCode || "").toLowerCase().startsWith(pref));
            if (track) break;
          }
          track = track || tracks[0];
          if (track?.baseUrl) {
            metadata.captionLanguage = track.languageCode || "unknown";
            const capRes = await fetchImpl(track.baseUrl);
            if (capRes.ok) {
              const xml = await capRes.text();
              transcript = parseCaptionXml(xml);
            }
          }
        } else {
          transcriptNote = "No public caption tracks found on this video.";
        }
      }
    } catch (e) {
      transcriptNote = `Could not fetch captions (${e.message}).`;
    }

    const content = [];
    const summaryLines = [
      `YouTube Video: ${metadata.title || videoId}`,
      metadata.author ? `Channel: ${metadata.author}` : null,
      metadata.durationSeconds !== null ? `Duration: ${metadata.durationSeconds}s` : null,
      `URL: ${metadata.url}`,
    ].filter(Boolean);

    if (transcript) {
      const clipped =
        transcript.length > maxTranscriptChars
          ? transcript.slice(0, maxTranscriptChars) + "\n... [transcript truncated]"
          : transcript;
      summaryLines.push(`\nTranscript (${metadata.captionLanguage}):\n${clipped}`);
    } else if (transcriptNote) {
      summaryLines.push(`\nTranscript status: ${transcriptNote}`);
    }

    content.push({ type: "text", text: summaryLines.join("\n") });

    try {
      const thumbRes = await fetchImpl(`https://i.ytimg.com/vi/${videoId}/hqdefault.jpg`);
      if (thumbRes.ok) {
        const arr = await thumbRes.arrayBuffer();
        if (arr.byteLength > 0) {
          content.push({
            type: "image",
            data: Buffer.from(arr).toString("base64"),
            mimeType: "image/jpeg",
          });
        }
      }
    } catch {}

    return content;
  }

  async function inspectLocalVideo(sourcePath, { frameCount }) {
    const resolved = resolveUserPath(sourcePath, homeDir);
    const info = await stat(resolved);
    if (!info.isFile()) throw new Error(`Not a file: ${resolved}`);

    const sizeMB = (info.size / (1024 * 1024)).toFixed(2);
    const lines = [
      `Local Video: ${basename(resolved)}`,
      `Path: ${resolved}`,
      `Size: ${sizeMB} MB`,
    ];

    let durationSec = null;
    try {
      const { stdout } = await execFileImpl("ffprobe", [
        "-v",
        "error",
        "-show_entries",
        "format=duration:stream=width,height,codec_name,codec_type",
        "-of",
        "json",
        resolved,
      ]);
      const probe = JSON.parse(stdout);
      const dur = Number(probe?.format?.duration);
      if (Number.isFinite(dur) && dur > 0) {
        durationSec = dur;
        lines.push(`Duration: ${dur.toFixed(1)}s`);
      }
      const vStream = (probe?.streams || []).find((s) => s.codec_type === "video");
      if (vStream) {
        lines.push(`Video Stream: ${vStream.width}x${vStream.height} (${vStream.codec_name})`);
      }
    } catch {
      return [
        {
          type: "text",
          text:
            lines.join("\n") +
            "\n\nNote: ffprobe/ffmpeg is not installed on PATH on this laptop. " +
            "To watch this video right now, open it on screen and call watch_screen_video (or install portable ffmpeg).",
        },
      ];
    }

    const content = [{ type: "text", text: lines.join("\n") }];
    const count = Math.round(clamp(frameCount, 1, 6, 4));
    const tmp = await mkdtemp(join(tmpdir(), "jrb-vid-"));
    try {
      const timestamps = [];
      if (durationSec && durationSec > 1) {
        for (let i = 0; i < count; i++) {
          const pct = (i + 0.5) / count;
          timestamps.push(Number((durationSec * pct).toFixed(2)));
        }
      } else {
        timestamps.push(0);
      }

      for (let i = 0; i < timestamps.length; i++) {
        const ts = timestamps[i];
        const outImg = join(tmp, `frame_${i}.jpg`);
        try {
          await execFileImpl("ffmpeg", [
            "-y",
            "-ss",
            String(ts),
            "-i",
            resolved,
            "-frames:v",
            "1",
            "-vf",
            "scale='min(960,iw)':-2",
            "-q:v",
            "5",
            outImg,
          ]);
          const buf = await readFile(outImg);
          content.push({ type: "text", text: `Keyframe ${i + 1}/${timestamps.length} at ${ts}s` });
          content.push({ type: "image", data: buf.toString("base64"), mimeType: "image/jpeg" });
        } catch {}
      }
    } finally {
      await rm(tmp, { recursive: true, force: true }).catch(() => {});
    }

    return content;
  }

  async function inspectVideo({ source, frameCount = 4, lang, maxTranscriptChars = 12_000 } = {}) {
    if (typeof source !== "string" || !source.trim()) {
      throw new Error('"source" must be a YouTube URL or a local video file path');
    }
    const ytId = extractYouTubeId(source);
    if (ytId) {
      return inspectYouTube(source.trim(), ytId, {
        lang,
        maxTranscriptChars: Math.round(clamp(maxTranscriptChars, 500, 40_000, 12_000)),
      });
    }
    return inspectLocalVideo(source.trim(), { frameCount });
  }

  return { watchScreenVideo, inspectVideo };
}
