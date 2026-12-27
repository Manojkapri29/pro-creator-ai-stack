// Windows laptop adapter for Jarvis Remote Bridge.
// Zero npm dependencies: uses Node fs/promises + PowerShell/.NET built into Windows 10/11.
// All dynamic parameters are passed via environment variables (never interpolated into PowerShell code).
import { execFile } from "node:child_process";
import { mkdir, readdir, readFile, stat, writeFile } from "node:fs/promises";
import { homedir } from "node:os";
import { dirname, isAbsolute, join, resolve } from "node:path";

const MAX_READ_BYTES = 64 * 1024;
const MAX_WRITE_BYTES = 256 * 1024;
const MAX_CMD_OUTPUT_BYTES = 32 * 1024;
const DEFAULT_PS_TIMEOUT_MS = 20_000;

export function encodePowerShell(script) {
  return Buffer.from(script, "utf16le").toString("base64");
}

export function resolveUserPath(inputPath, homeDir = homedir()) {
  if (inputPath === undefined || inputPath === null || String(inputPath).trim() === "") {
    return homeDir;
  }
  const raw = String(inputPath).trim();
  if (raw.includes("\0")) {
    throw new Error("Path must not contain null bytes");
  }
  const lower = raw.toLowerCase();
  const shortcuts = {
    home: homeDir,
    "~": homeDir,
    desktop: join(homeDir, "Desktop"),
    downloads: join(homeDir, "Downloads"),
    documents: join(homeDir, "Documents"),
    pictures: join(homeDir, "Pictures"),
    videos: join(homeDir, "Videos"),
  };
  if (Object.hasOwn(shortcuts, lower)) return shortcuts[lower];
  if (raw.startsWith("~/") || raw.startsWith("~\\")) {
    return resolve(homeDir, raw.slice(2));
  }
  if (isAbsolute(raw) || /^[a-zA-Z]:[\\/]/.test(raw)) {
    return resolve(raw);
  }
  return resolve(homeDir, raw);
}

export function escapeSendKeysLiteral(text) {
  return String(text)
    .replace(/\r\n/g, "\n")
    .replace(/\r/g, "\n")
    .replace(/([+^%~(){}[\]])/g, "{$1}")
    .replace(/\n/g, "{ENTER}");
}

function clamp(n, min, max, fallback) {
  const num = Number(n);
  if (!Number.isFinite(num)) return fallback;
  return Math.min(max, Math.max(min, num));
}

function truncateText(text, maxBytes = MAX_CMD_OUTPUT_BYTES) {
  const str = String(text ?? "");
  const buf = Buffer.from(str, "utf8");
  if (buf.length <= maxBytes) return str;
  return buf.subarray(0, maxBytes).toString("utf8") + "\n... [truncated]";
}

const PS_SCREEN_CAPTURE = `
$ErrorActionPreference = 'Stop'
Add-Type -AssemblyName System.Windows.Forms
Add-Type -AssemblyName System.Drawing
Add-Type @"
using System;
using System.Runtime.InteropServices;
using System.Text;
public static class JrbScreen {
  [DllImport("user32.dll")] public static extern bool SetProcessDPIAware();
  [DllImport("user32.dll")] public static extern IntPtr GetForegroundWindow();
  [DllImport("user32.dll", CharSet = CharSet.Unicode)] public static extern int GetWindowText(IntPtr hWnd, StringBuilder text, int count);
  [DllImport("user32.dll")] public static extern bool GetWindowRect(IntPtr hWnd, out RECT rect);
  [DllImport("user32.dll")] public static extern uint GetWindowThreadProcessId(IntPtr hWnd, out uint pid);
  [StructLayout(LayoutKind.Sequential)] public struct RECT { public int Left; public int Top; public int Right; public int Bottom; }
}
"@
[void][JrbScreen]::SetProcessDPIAware()

$mode = 'full'
if ($env:JRB_MODE) { $mode = $env:JRB_MODE }
$maxWidth = 1280
if ($env:JRB_MAX_WIDTH) { $maxWidth = [int]$env:JRB_MAX_WIDTH }
$quality = [long]75
if ($env:JRB_QUALITY) { $quality = [long]$env:JRB_QUALITY }

$fg = [JrbScreen]::GetForegroundWindow()
$sb = New-Object System.Text.StringBuilder 512
[void][JrbScreen]::GetWindowText($fg, $sb, 512)
$fgTitle = $sb.ToString()
[uint32]$fgPid = 0
[void][JrbScreen]::GetWindowThreadProcessId($fg, [ref]$fgPid)
$fgProc = ''
try { if ($fgPid -gt 0) { $fgProc = (Get-Process -Id $fgPid -ErrorAction SilentlyContinue).ProcessName } } catch {}

$primary = [System.Windows.Forms.Screen]::PrimaryScreen.Bounds
$capX = $primary.X; $capY = $primary.Y; $capW = $primary.Width; $capH = $primary.Height

if ($mode -eq 'all_monitors') {
  $v = [System.Windows.Forms.SystemInformation]::VirtualScreen
  $capX = $v.X; $capY = $v.Y; $capW = $v.Width; $capH = $v.Height
} elseif ($mode -eq 'active_window' -and $fg -ne [IntPtr]::Zero) {
  $rect = New-Object JrbScreen+RECT
  if ([JrbScreen]::GetWindowRect($fg, [ref]$rect)) {
    $rw = $rect.Right - $rect.Left
    $rh = $rect.Bottom - $rect.Top
    if ($rw -gt 40 -and $rh -gt 40) {
      $capX = $rect.Left; $capY = $rect.Top; $capW = $rw; $capH = $rh
    }
  }
}

$bmp = New-Object System.Drawing.Bitmap($capW, $capH)
$g = [System.Drawing.Graphics]::FromImage($bmp)
$g.CopyFromScreen($capX, $capY, 0, 0, (New-Object System.Drawing.Size($capW, $capH)))
$g.Dispose()

$outW = $capW; $outH = $capH
$outBmp = $bmp
if ($capW -gt $maxWidth) {
  $outW = $maxWidth
  $outH = [int][Math]::Max(1, [Math]::Round($capH * ($maxWidth / [double]$capW)))
  $resized = New-Object System.Drawing.Bitmap($outW, $outH)
  $rg = [System.Drawing.Graphics]::FromImage($resized)
  $rg.InterpolationMode = [System.Drawing.Drawing2D.InterpolationMode]::HighQualityBicubic
  $rg.DrawImage($bmp, 0, 0, $outW, $outH)
  $rg.Dispose()
  $bmp.Dispose()
  $outBmp = $resized
}

$ms = New-Object System.IO.MemoryStream
$jpegCodec = [System.Drawing.Imaging.ImageCodecInfo]::GetImageEncoders() | Where-Object { $_.MimeType -eq 'image/jpeg' } | Select-Object -First 1
$encParams = New-Object System.Drawing.Imaging.EncoderParameters(1)
$encParams.Param[0] = New-Object System.Drawing.Imaging.EncoderParameter([System.Drawing.Imaging.Encoder]::Quality, $quality)
$outBmp.Save($ms, $jpegCodec, $encParams)
$outBmp.Dispose()
$b64 = [Convert]::ToBase64String($ms.ToArray())
$ms.Dispose()

[PSCustomObject]@{
  base64 = $b64
  mimeType = 'image/jpeg'
  width = $outW
  height = $outH
  captureX = $capX
  captureY = $capY
  captureWidth = $capW
  captureHeight = $capH
  screenWidth = $primary.Width
  screenHeight = $primary.Height
  activeWindowTitle = $fgTitle
  activeProcess = $fgProc
  mode = $mode
} | ConvertTo-Json -Compress
`;

const PS_LIST_WINDOWS = `
$ErrorActionPreference = 'Stop'
Add-Type @"
using System;
using System.Collections.Generic;
using System.Diagnostics;
using System.Runtime.InteropServices;
using System.Text;
public static class JrbWinEnum {
  public delegate bool EnumWindowsProc(IntPtr hWnd, IntPtr lParam);
  [DllImport("user32.dll")] public static extern bool SetProcessDPIAware();
  [DllImport("user32.dll")] public static extern bool EnumWindows(EnumWindowsProc lpEnumFunc, IntPtr lParam);
  [DllImport("user32.dll")] public static extern bool IsWindowVisible(IntPtr hWnd);
  [DllImport("user32.dll")] public static extern IntPtr GetForegroundWindow();
  [DllImport("user32.dll", CharSet = CharSet.Unicode)] public static extern int GetWindowText(IntPtr hWnd, StringBuilder lpString, int nMaxCount);
  [DllImport("user32.dll")] public static extern int GetWindowTextLength(IntPtr hWnd);
  [DllImport("user32.dll")] public static extern uint GetWindowThreadProcessId(IntPtr hWnd, out uint lpdwProcessId);
  [DllImport("user32.dll")] public static extern bool GetWindowRect(IntPtr hWnd, out RECT rect);
  [StructLayout(LayoutKind.Sequential)] public struct RECT { public int Left; public int Top; public int Right; public int Bottom; }
  public static List<Dictionary<string, object>> List() {
    SetProcessDPIAware();
    var fg = GetForegroundWindow();
    var list = new List<Dictionary<string, object>>();
    EnumWindows((hWnd, lParam) => {
      if (!IsWindowVisible(hWnd)) return true;
      int len = GetWindowTextLength(hWnd);
      if (len <= 0) return true;
      var sb = new StringBuilder(len + 1);
      GetWindowText(hWnd, sb, sb.Capacity);
      string title = sb.ToString().Trim();
      if (string.IsNullOrEmpty(title)) return true;
      uint pid = 0;
      GetWindowThreadProcessId(hWnd, out pid);
      string procName = "";
      try { procName = Process.GetProcessById((int)pid).ProcessName; } catch {}
      RECT r;
      GetWindowRect(hWnd, out r);
      int w = r.Right - r.Left;
      int h = r.Bottom - r.Top;
      if (w <= 0 || h <= 0) return true;
      list.Add(new Dictionary<string, object> {
        { "pid", (int)pid },
        { "processName", procName },
        { "title", title },
        { "isForeground", hWnd == fg },
        { "x", r.Left },
        { "y", r.Top },
        { "width", w },
        { "height", h }
      });
      return true;
    }, IntPtr.Zero);
    return list;
  }
}
"@
$wins = [JrbWinEnum]::List()
if ($wins.Count -eq 0) { '[]' } else { ConvertTo-Json -InputObject @($wins) -Depth 4 -Compress }
`;

const PS_SYSTEM_INFO = `
$ErrorActionPreference = 'Stop'
Add-Type -AssemblyName System.Windows.Forms
$os = Get-CimInstance Win32_OperatingSystem
$cpu = Get-CimInstance Win32_Processor | Select-Object -First 1
$battery = Get-CimInstance Win32_Battery -ErrorAction SilentlyContinue | Select-Object -First 1
$disks = @(Get-CimInstance Win32_LogicalDisk -Filter "DriveType=3" | ForEach-Object {
  [PSCustomObject]@{
    drive = $_.DeviceID
    freeGB = [Math]::Round($_.FreeSpace / 1GB, 2)
    totalGB = [Math]::Round($_.Size / 1GB, 2)
  }
})
$monitors = @([System.Windows.Forms.Screen]::AllScreens | ForEach-Object {
  [PSCustomObject]@{
    device = $_.DeviceName
    primary = $_.Primary
    width = $_.Bounds.Width
    height = $_.Bounds.Height
  }
})
$uptimeHours = [Math]::Round(((Get-Date) - $os.LastBootUpTime).TotalHours, 1)
$totalRamGB = [Math]::Round($os.TotalVisibleMemorySize / 1MB, 2)
$freeRamGB = [Math]::Round($os.FreePhysicalMemory / 1MB, 2)
[PSCustomObject]@{
  hostname = $env:COMPUTERNAME
  username = $env:USERNAME
  os = $os.Caption
  osVersion = $os.Version
  cpuName = $cpu.Name
  cpuLoadPercent = $cpu.LoadPercentage
  ramTotalGB = $totalRamGB
  ramUsedGB = [Math]::Round($totalRamGB - $freeRamGB, 2)
  ramFreeGB = $freeRamGB
  uptimeHours = $uptimeHours
  battery = if ($battery) { [PSCustomObject]@{ percent = $battery.EstimatedChargeRemaining; status = $battery.BatteryStatus } } else { $null }
  disks = $disks
  monitors = $monitors
} | ConvertTo-Json -Depth 5 -Compress
`;

const PS_CLIPBOARD_READ = `
$ErrorActionPreference = 'Stop'
Add-Type -AssemblyName System.Windows.Forms
if ([System.Windows.Forms.Clipboard]::ContainsText()) {
  $t = [System.Windows.Forms.Clipboard]::GetText()
} else {
  $t = ''
}
[PSCustomObject]@{ text = $t } | ConvertTo-Json -Compress
`;

const PS_CLIPBOARD_WRITE = `
$ErrorActionPreference = 'Stop'
Add-Type -AssemblyName System.Windows.Forms
$text = if ($null -ne $env:JRB_TEXT) { $env:JRB_TEXT } else { '' }
[System.Windows.Forms.Clipboard]::SetText($text)
[PSCustomObject]@{ ok = $true; length = $text.Length } | ConvertTo-Json -Compress
`;

const PS_OPEN_APP_OR_URL = `
$ErrorActionPreference = 'Stop'
$target = $env:JRB_TARGET
$argStr = $env:JRB_ARGS
if (-not $target) { throw 'Missing target' }
if ($argStr) {
  Start-Process -FilePath $target -ArgumentList $argStr
} else {
  Start-Process -FilePath $target
}
[PSCustomObject]@{ ok = $true; target = $target } | ConvertTo-Json -Compress
`;

const PS_FOCUS_WINDOW = `
$ErrorActionPreference = 'Stop'
Add-Type @"
using System;
using System.Diagnostics;
using System.Runtime.InteropServices;
using System.Text;
public static class JrbFocus {
  public delegate bool EnumWindowsProc(IntPtr hWnd, IntPtr lParam);
  [DllImport("user32.dll")] public static extern bool EnumWindows(EnumWindowsProc lpEnumFunc, IntPtr lParam);
  [DllImport("user32.dll")] public static extern bool IsWindowVisible(IntPtr hWnd);
  [DllImport("user32.dll", CharSet = CharSet.Unicode)] public static extern int GetWindowText(IntPtr hWnd, StringBuilder lpString, int nMaxCount);
  [DllImport("user32.dll")] public static extern int GetWindowTextLength(IntPtr hWnd);
  [DllImport("user32.dll")] public static extern uint GetWindowThreadProcessId(IntPtr hWnd, out uint lpdwProcessId);
  [DllImport("user32.dll")] public static extern bool ShowWindow(IntPtr hWnd, int nCmdShow);
  [DllImport("user32.dll")] public static extern bool SetForegroundWindow(IntPtr hWnd);
  public static string Focus(string query, int targetPid) {
    IntPtr match = IntPtr.Zero;
    string matchTitle = "";
    string q = (query ?? "").ToLowerInvariant();
    EnumWindows((hWnd, lParam) => {
      if (!IsWindowVisible(hWnd)) return true;
      int len = GetWindowTextLength(hWnd);
      if (len <= 0) return true;
      var sb = new StringBuilder(len + 1);
      GetWindowText(hWnd, sb, sb.Capacity);
      string title = sb.ToString();
      uint pid = 0;
      GetWindowThreadProcessId(hWnd, out pid);
      string procName = "";
      try { procName = Process.GetProcessById((int)pid).ProcessName; } catch {}
      bool ok = (targetPid > 0 && (int)pid == targetPid) ||
                (!string.IsNullOrEmpty(q) && (title.ToLowerInvariant().Contains(q) || procName.ToLowerInvariant().Contains(q)));
      if (ok) {
        match = hWnd;
        matchTitle = title;
        return false;
      }
      return true;
    }, IntPtr.Zero);
    if (match == IntPtr.Zero) return null;
    ShowWindow(match, 9);
    SetForegroundWindow(match);
    return matchTitle;
  }
}
"@
$q = if ($env:JRB_QUERY) { $env:JRB_QUERY } else { '' }
$p = if ($env:JRB_PID) { [int]$env:JRB_PID } else { 0 }
$focused = [JrbFocus]::Focus($q, $p)
if (-not $focused) { throw "No matching visible window found" }
[PSCustomObject]@{ ok = $true; title = $focused } | ConvertTo-Json -Compress
`;

const PS_GUI_CLICK = `
$ErrorActionPreference = 'Stop'
Add-Type -AssemblyName System.Windows.Forms
Add-Type @"
using System;
using System.Runtime.InteropServices;
public static class JrbMouse {
  [DllImport("user32.dll")] public static extern bool SetProcessDPIAware();
  [DllImport("user32.dll")] public static extern bool SetCursorPos(int X, int Y);
  [DllImport("user32.dll")] public static extern void mouse_event(uint dwFlags, uint dx, uint dy, int dwData, UIntPtr dwExtraInfo);
}
"@
[void][JrbMouse]::SetProcessDPIAware()
$x = [double]$env:JRB_X
$y = [double]$env:JRB_Y
$fromW = if ($env:JRB_FROM_W) { [double]$env:JRB_FROM_W } else { 0 }
$fromH = if ($env:JRB_FROM_H) { [double]$env:JRB_FROM_H } else { 0 }
$primary = [System.Windows.Forms.Screen]::PrimaryScreen.Bounds
if ($fromW -gt 0 -and $fromH -gt 0) {
  $x = $x * ($primary.Width / $fromW)
  $y = $y * ($primary.Height / $fromH)
}
$ix = [int][Math]::Round($x)
$iy = [int][Math]::Round($y)
$btn = if ($env:JRB_BUTTON) { $env:JRB_BUTTON } else { 'left' }
$dbl = ($env:JRB_DOUBLE -eq '1')
[void][JrbMouse]::SetCursorPos($ix, $iy)
Start-Sleep -Milliseconds 40
$down = 0x0002; $up = 0x0004
if ($btn -eq 'right') { $down = 0x0008; $up = 0x0010 }
elseif ($btn -eq 'middle') { $down = 0x0020; $up = 0x0040 }
[JrbMouse]::mouse_event($down, 0, 0, 0, [UIntPtr]::Zero)
[JrbMouse]::mouse_event($up, 0, 0, 0, [UIntPtr]::Zero)
if ($dbl) {
  Start-Sleep -Milliseconds 60
  [JrbMouse]::mouse_event($down, 0, 0, 0, [UIntPtr]::Zero)
  [JrbMouse]::mouse_event($up, 0, 0, 0, [UIntPtr]::Zero)
}
[PSCustomObject]@{ ok = $true; x = $ix; y = $iy; button = $btn; doubleClick = $dbl } | ConvertTo-Json -Compress
`;

const PS_GUI_TYPE = `
$ErrorActionPreference = 'Stop'
Add-Type -AssemblyName System.Windows.Forms
$payload = $env:JRB_KEYS
if (-not $payload) { throw 'Nothing to send' }
[System.Windows.Forms.SendKeys]::SendWait($payload)
[PSCustomObject]@{ ok = $true; sentLength = $payload.Length } | ConvertTo-Json -Compress
`;

const PS_GUI_SCROLL = `
$ErrorActionPreference = 'Stop'
Add-Type @"
using System;
using System.Runtime.InteropServices;
public static class JrbScroll {
  [DllImport("user32.dll")] public static extern bool SetProcessDPIAware();
  [DllImport("user32.dll")] public static extern bool SetCursorPos(int X, int Y);
  [DllImport("user32.dll")] public static extern void mouse_event(uint dwFlags, uint dx, uint dy, int dwData, UIntPtr dwExtraInfo);
}
"@
[void][JrbScroll]::SetProcessDPIAware()
if ($env:JRB_X -and $env:JRB_Y) {
  [void][JrbScroll]::SetCursorPos([int]$env:JRB_X, [int]$env:JRB_Y)
  Start-Sleep -Milliseconds 30
}
$delta = [int]$env:JRB_DELTA
[JrbScroll]::mouse_event(0x0800, 0, 0, ($delta * 120), [UIntPtr]::Zero)
[PSCustomObject]@{ ok = $true; delta = $delta } | ConvertTo-Json -Compress
`;

function defaultRunPs(script, extraEnv = {}, timeoutMs = DEFAULT_PS_TIMEOUT_MS, cwd = undefined) {
  return new Promise((resolveRun, rejectRun) => {
    const encoded = encodePowerShell(script);
    execFile(
      "powershell.exe",
      ["-NoProfile", "-NonInteractive", "-STA", "-ExecutionPolicy", "Bypass", "-EncodedCommand", encoded],
      {
        env: { ...process.env, ...extraEnv },
        timeout: timeoutMs,
        maxBuffer: 12 * 1024 * 1024,
        windowsHide: true,
        ...(cwd ? { cwd } : {}),
      },
      (err, stdout, stderr) => {
        if (err) {
          const msg = (stderr || stdout || err.message || "PowerShell execution failed").trim();
          rejectRun(new Error(msg));
          return;
        }
        resolveRun({ stdout: stdout.trim(), stderr: stderr.trim() });
      },
    );
  });
}

function defaultRunRawCommand(command, { cwd, timeoutMs }) {
  return new Promise((resolveRun) => {
    const encoded = encodePowerShell(command);
    execFile(
      "powershell.exe",
      ["-NoProfile", "-NonInteractive", "-ExecutionPolicy", "Bypass", "-EncodedCommand", encoded],
      {
        timeout: timeoutMs,
        maxBuffer: 4 * 1024 * 1024,
        windowsHide: true,
        ...(cwd ? { cwd } : {}),
      },
      (err, stdout, stderr) => {
        resolveRun({
          exitCode: err ? (typeof err.code === "number" ? err.code : 1) : 0,
          timedOut: Boolean(err && err.killed),
          stdout: truncateText(stdout),
          stderr: truncateText(stderr || (err && !stderr ? err.message : "")),
        });
      },
    );
  });
}

export function createWindowsAdapter(config = {}) {
  const platform = config.platform ?? process.platform;
  const homeDir = config.homeDir ?? homedir();
  const runPs = config.runPs || defaultRunPs;
  const runRawCommand = config.runRawCommand || defaultRunRawCommand;

  function ensureWindows(action) {
    if (!config.runPs && platform !== "win32") {
      throw new Error(`"${action}" requires a Windows laptop host (current OS: ${platform})`);
    }
  }

  async function runPsJson(action, script, extraEnv = {}, timeoutMs = DEFAULT_PS_TIMEOUT_MS) {
    ensureWindows(action);
    const { stdout } = await runPs(script, extraEnv, timeoutMs);
    if (!stdout) throw new Error(`${action} returned empty output`);
    try {
      return JSON.parse(stdout);
    } catch {
      throw new Error(`${action} returned invalid JSON: ${stdout.slice(0, 300)}`);
    }
  }

  return {
    async screenCapture({ mode = "full", maxWidth = 1280, quality = 75 } = {}) {
      const safeMode = ["full", "active_window", "all_monitors"].includes(mode) ? mode : "full";
      const safeW = Math.round(clamp(maxWidth, 320, 2560, 1280));
      const safeQ = Math.round(clamp(quality, 30, 95, 75));
      return runPsJson("screen_capture", PS_SCREEN_CAPTURE, {
        JRB_MODE: safeMode,
        JRB_MAX_WIDTH: String(safeW),
        JRB_QUALITY: String(safeQ),
      });
    },

    async listWindows() {
      return runPsJson("list_windows", PS_LIST_WINDOWS);
    },

    async systemInfo() {
      return runPsJson("system_info", PS_SYSTEM_INFO);
    },

    async clipboardRead() {
      const res = await runPsJson("clipboard_read", PS_CLIPBOARD_READ);
      return res.text ?? "";
    },

    async clipboardWrite(text) {
      if (typeof text !== "string") throw new Error('"text" must be a string');
      return runPsJson("clipboard_write", PS_CLIPBOARD_WRITE, { JRB_TEXT: text });
    },

    async listFiles({ path: inputPath, maxEntries = 100 } = {}) {
      const target = resolveUserPath(inputPath, homeDir);
      const limit = Math.round(clamp(maxEntries, 1, 500, 100));
      const entries = await readdir(target, { withFileTypes: true });
      const sliced = entries.slice(0, limit);
      const items = await Promise.all(
        sliced.map(async (d) => {
          let size = null;
          if (d.isFile()) {
            try {
              size = (await stat(join(target, d.name))).size;
            } catch {}
          }
          return {
            name: d.name,
            type: d.isDirectory() ? "dir" : d.isFile() ? "file" : "other",
            size,
          };
        }),
      );
      return {
        path: target,
        totalEntries: entries.length,
        truncated: entries.length > limit,
        items,
      };
    },

    async readFileText({ path: inputPath, startLine, endLine } = {}) {
      if (typeof inputPath !== "string" || !inputPath.trim()) {
        throw new Error('"path" must be a non-empty string');
      }
      const target = resolveUserPath(inputPath, homeDir);
      const info = await stat(target);
      if (!info.isFile()) throw new Error(`Not a file: ${target}`);
      if (info.size > MAX_READ_BYTES && startLine === undefined && endLine === undefined) {
        throw new Error(`File is too large (${info.size} bytes; max ${MAX_READ_BYTES} bytes without startLine/endLine)`);
      }
      const buf = await readFile(target);
      if (buf.subarray(0, 8192).includes(0)) {
        throw new Error("Binary file cannot be read as text");
      }
      let content = buf.toString("utf8");
      if (startLine !== undefined || endLine !== undefined) {
        const lines = content.split(/\r?\n/);
        const s = Math.max(1, Math.round(Number(startLine) || 1));
        const e = Math.min(lines.length, Math.round(Number(endLine) || lines.length));
        content = lines.slice(s - 1, e).join("\n");
      }
      return { path: target, size: info.size, content: truncateText(content, MAX_READ_BYTES) };
    },

    async writeFileText({ path: inputPath, content, createDirs = true } = {}) {
      if (typeof inputPath !== "string" || !inputPath.trim()) {
        throw new Error('"path" must be a non-empty string');
      }
      if (typeof content !== "string") {
        throw new Error('"content" must be a string');
      }
      const bytes = Buffer.byteLength(content, "utf8");
      if (bytes > MAX_WRITE_BYTES) {
        throw new Error(`Content too large (${bytes} bytes; max ${MAX_WRITE_BYTES} bytes)`);
      }
      const target = resolveUserPath(inputPath, homeDir);
      if (createDirs) {
        await mkdir(dirname(target), { recursive: true });
      }
      await writeFile(target, content, "utf8");
      return { ok: true, path: target, bytes };
    },

    async openAppOrUrl({ target, args } = {}) {
      if (typeof target !== "string" || !target.trim()) {
        throw new Error('"target" must be a non-empty string');
      }
      return runPsJson("open_app_or_url", PS_OPEN_APP_OR_URL, {
        JRB_TARGET: target.trim(),
        ...(args ? { JRB_ARGS: String(args) } : {}),
      });
    },

    async focusWindow({ query, pid } = {}) {
      if (!query && !pid) throw new Error('Provide either "query" (title/process substring) or "pid"');
      return runPsJson("focus_window", PS_FOCUS_WINDOW, {
        ...(query ? { JRB_QUERY: String(query) } : {}),
        ...(pid ? { JRB_PID: String(Math.round(Number(pid))) } : {}),
      });
    },

    async guiClick({ x, y, button = "left", doubleClick = false, fromWidth, fromHeight } = {}) {
      if (!Number.isFinite(Number(x)) || !Number.isFinite(Number(y))) {
        throw new Error('"x" and "y" must be valid numbers');
      }
      const safeBtn = ["left", "right", "middle"].includes(button) ? button : "left";
      return runPsJson("gui_click", PS_GUI_CLICK, {
        JRB_X: String(Number(x)),
        JRB_Y: String(Number(y)),
        JRB_BUTTON: safeBtn,
        JRB_DOUBLE: doubleClick ? "1" : "0",
        ...(fromWidth && fromHeight ? { JRB_FROM_W: String(Number(fromWidth)), JRB_FROM_H: String(Number(fromHeight)) } : {}),
      });
    },

    async guiType({ text, keys } = {}) {
      let payload = "";
      if (typeof keys === "string" && keys.length > 0) {
        payload = keys;
      } else if (typeof text === "string" && text.length > 0) {
        payload = escapeSendKeysLiteral(text);
      } else {
        throw new Error('Provide either "text" (literal string) or "keys" (SendKeys hotkey syntax like "^c" or "{SPACE}")');
      }
      return runPsJson("gui_type", PS_GUI_TYPE, { JRB_KEYS: payload });
    },

    async guiScroll({ delta, x, y } = {}) {
      const safeDelta = Math.round(clamp(delta, -20, 20, -3));
      const env = { JRB_DELTA: String(safeDelta) };
      if (Number.isFinite(Number(x)) && Number.isFinite(Number(y))) {
        env.JRB_X = String(Math.round(Number(x)));
        env.JRB_Y = String(Math.round(Number(y)));
      }
      return runPsJson("gui_scroll", PS_GUI_SCROLL, env);
    },

    async runCommand({ command, cwd, timeoutSec = 15 } = {}) {
      if (typeof command !== "string" || !command.trim()) {
        throw new Error('"command" must be a non-empty string');
      }
      if (!config.runRawCommand && platform !== "win32") {
        throw new Error(`"run_command" requires a Windows laptop host (current OS: ${platform})`);
      }
      const timeoutMs = Math.round(clamp(timeoutSec, 1, 60, 15) * 1000);
      const resolvedCwd = cwd ? resolveUserPath(cwd, homeDir) : undefined;
      return runRawCommand(command, { cwd: resolvedCwd, timeoutMs });
    },
  };
}
