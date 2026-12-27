"""Native Windows Desktop App runner for IRC Traffic Survey Counter.

Starts the local FastAPI backend on localhost, waits until healthy, opens a clean
standalone native app window (Edge/Chrome --app mode with isolated profile, zero
browser tabs or address bar), and shuts down the backend cleanly when the window closes.
"""
from __future__ import annotations

import os
import shutil
import socket
import subprocess
import sys
import threading
import time
import urllib.request
import webbrowser
from pathlib import Path

APP_ROOT = Path(__file__).resolve().parent.parent
if str(APP_ROOT) not in sys.path:
    sys.path.insert(0, str(APP_ROOT))


def pick_available_port(preferred: int = 8795) -> int:
    for port in (preferred, 0):
        with socket.socket(socket.AF_INET, socket.SOCK_STREAM) as s:
            try:
                s.bind(("127.0.0.1", port))
                return int(s.getsockname()[1])
            except OSError:
                continue
    raise RuntimeError("Could not bind a local port for IRC Traffic Counter")


def wait_for_health(url: str, timeout_sec: float = 20.0) -> bool:
    deadline = time.monotonic() + timeout_sec
    while time.monotonic() < deadline:
        try:
            with urllib.request.urlopen(url, timeout=1.5) as resp:
                if resp.status == 200:
                    return True
        except Exception:
            pass
        time.sleep(0.2)
    return False


def find_chromium_app_browser() -> str | None:
    candidates: list[str] = []
    if sys.platform == "win32":
        pf = os.environ.get("PROGRAMFILES", r"C:\Program Files")
        pf86 = os.environ.get("PROGRAMFILES(X86)", r"C:\Program Files (x86)")
        local = os.environ.get("LOCALAPPDATA", "")
        candidates.extend(
            [
                str(Path(pf86) / "Microsoft" / "Edge" / "Application" / "msedge.exe"),
                str(Path(pf) / "Microsoft" / "Edge" / "Application" / "msedge.exe"),
                str(Path(pf) / "Google" / "Chrome" / "Application" / "chrome.exe"),
                str(Path(pf86) / "Google" / "Chrome" / "Application" / "chrome.exe"),
                str(Path(local) / "Google" / "Chrome" / "Application" / "chrome.exe"),
            ]
        )
    for exe in ("msedge", "microsoft-edge", "google-chrome", "chromium", "chromium-browser"):
        found = shutil.which(exe)
        if found:
            candidates.append(found)

    for path in candidates:
        if path and Path(path).is_file():
            return path
    return None


def main() -> int:
    import uvicorn
    from backend.app import create_app

    preferred_port = int(os.environ.get("IRC_COUNTER_PORT", "8795"))
    port = pick_available_port(preferred_port)
    data_dir = APP_ROOT / "data"
    profile_dir = data_dir / "desktop_window_profile"
    profile_dir.mkdir(parents=True, exist_ok=True)

    app = create_app(data_dir=data_dir)
    config = uvicorn.Config(app, host="127.0.0.1", port=port, log_level="warning", access_log=False)
    server = uvicorn.Server(config)

    server_thread = threading.Thread(target=server.run, daemon=True)
    server_thread.start()

    base_url = f"http://127.0.0.1:{port}"
    if not wait_for_health(f"{base_url}/api/meta", timeout_sec=20.0):
        server.should_exit = True
        return 1

    browser = find_chromium_app_browser()
    try:
        if browser:
            cmd = [
                browser,
                f"--app={base_url}",
                f"--user-data-dir={profile_dir}",
                "--window-size=1440,900",
                "--no-first-run",
                "--no-default-browser-check",
                "--disable-features=TranslateUI",
            ]
            proc = subprocess.Popen(cmd)
            proc.wait()
        else:
            webbrowser.open(base_url)
            while server_thread.is_alive():
                time.sleep(0.5)
    except KeyboardInterrupt:
        pass
    finally:
        # Pause any active survey cleanly so exact SQLite checkpoint + live Excel flush before exit
        try:
            runner = app.state.runner
            for survey in app.state.store.list_surveys():
                state = runner.get_runtime_state(survey["id"])
                if state.get("status") == "running":
                    runner.pause_survey(survey["id"])
        except Exception:
            pass
        server.should_exit = True
        server_thread.join(timeout=5.0)

    return 0


if __name__ == "__main__":
    raise SystemExit(main())
