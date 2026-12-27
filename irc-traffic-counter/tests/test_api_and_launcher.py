"""FastAPI end-to-end API tests and Windows PowerShell launcher safety verification."""
from __future__ import annotations

from pathlib import Path

import openpyxl
from fastapi.testclient import TestClient

from backend.app import create_app

APP_ROOT = Path(__file__).resolve().parent.parent


def test_api_end_to_end_demo_qc_and_live_excel(tmp_path: Path):
    app = create_app(data_dir=tmp_path / "app_data")
    client = TestClient(app)

    # 1. Frontend & Meta
    assert client.get("/").status_code == 200
    meta = client.get("/api/meta").json()
    assert len(meta["classes"]) == 15
    assert len(meta["standards"]) == 3

    # 2. 1-Click Demo Survey
    demo_res = client.post("/api/demo/generate-sample")
    assert demo_res.status_code == 200
    sid = demo_res.json()["survey"]["id"]

    # 3. First frame extraction
    ff = client.get(f"/api/surveys/{sid}/first-frame")
    assert ff.status_code == 200
    assert ff.headers["content-type"].startswith("image/jpeg")
    assert len(ff.content) > 1000

    # 4. Save custom counting line
    put_res = client.put(
        f"/api/surveys/{sid}/lines",
        json={
            "lines": [
                {"id": "line-main", "name": "NH-27 Midblock", "x1": 0.05, "y1": 0.5, "x2": 0.95, "y2": 0.5, "flip_direction": False}
            ],
            "direction_up_label": "Towards Guwahati",
            "direction_down_label": "Towards Shillong",
        },
    )
    assert put_res.status_code == 200

    # 5. Process deterministically via runner & verify live stats + crossings + QC re-tag + Excel
    app.state.runner.process_survey_sync(sid, max_frames=None, flush_interval_sec=0.1)

    stats = client.get(f"/api/surveys/{sid}/stats").json()
    assert stats["metrics"]["total_vehicles"] >= 3
    assert stats["metrics"]["total_pcu"] > 0

    crossings_res = client.get(f"/api/surveys/{sid}/crossings?limit=20").json()
    assert crossings_res["total"] >= 3
    first = crossings_res["items"][0]
    if first["crop_url"]:
        crop_res = client.get(first["crop_url"])
        assert crop_res.status_code == 200

    # 6. QC 1-click re-tag updates both SQLite and live Excel
    patch_res = client.patch(f"/api/surveys/{sid}/crossings/{first['id']}", json={"irc_class": "MAV"})
    assert patch_res.status_code == 200
    assert patch_res.json()["crossing"]["irc_class"] == "MAV"
    assert patch_res.json()["crossing"]["qc_verified"] == 1

    # 7. Download live Excel and verify MAV count & sheets
    xlsx_res = client.get(f"/api/surveys/{sid}/excel")
    assert xlsx_res.status_code == 200
    saved = tmp_path / "downloaded.xlsx"
    saved.write_bytes(xlsx_res.content)
    wb = openpyxl.load_workbook(saved, data_only=False)
    assert "Summary_ADT_PCU" in wb.sheetnames
    raw_ws = wb["Raw_Crossings_Log"]
    classes_in_raw = [raw_ws.cell(r, 8).value for r in range(2, raw_ws.max_row + 1)]
    assert "MAV" in classes_in_raw


def test_windows_launcher_is_pure_ascii_and_zero_admin(tmp_path: Path):
    for rel in ("start-irc-counter.ps1", "install-desktop-app.ps1", "desktop/launch-hidden.vbs"):
        text = (APP_ROOT / rel).read_text(encoding="utf-8")
        assert not text.startswith("\ufeff"), f"{rel} must not contain UTF-8 BOM"
        assert all(ord(ch) < 128 for ch in text), f"{rel} must be pure ASCII for Windows PowerShell 5.1"
        assert "#Requires -RunAsAdministrator" not in text
        assert "-Verb RunAs" not in text

    installer = (APP_ROOT / "install-desktop-app.ps1").read_text(encoding="utf-8")
    assert "IRC Traffic Counter.lnk" in installer
    assert "UTF8Encoding($false)" in installer

    from desktop.desktop_app import pick_available_port
    from desktop.make_icon import generate_ico

    port = pick_available_port(preferred=0)
    assert port > 0

    ico_path = generate_ico(tmp_path / "test_icon.ico")
    raw = ico_path.read_bytes()
    assert raw[:6] == b"\x00\x00\x01\x00\x06\x00"  # ICO magic + 6 embedded PNG sizes
    assert len(raw) > 2000

