"""FastAPI application for the Indian IRC 60-100 Hour Traffic Survey Counter."""
from __future__ import annotations

import asyncio
from datetime import datetime, timezone
from pathlib import Path
from typing import Any

from fastapi import FastAPI, HTTPException, Query, WebSocket, WebSocketDisconnect
from fastapi.responses import FileResponse, Response, StreamingResponse
from fastapi.staticfiles import StaticFiles
from pydantic import BaseModel, Field

from .irc_standards import IRC_CLASS_BY_CODE, IRC_CLASSES, IRC_STANDARDS, compute_survey_metrics
from .pipeline import SurveyRunnerManager, discover_videos, generate_synthetic_traffic_video
from .storage import SurveyStore

APP_ROOT = Path(__file__).resolve().parent.parent
FRONTEND_DIR = APP_ROOT / "frontend"


class CreateSurveyRequest(BaseModel):
    name: str = Field(..., min_length=1, max_length=200)
    location: str = Field(default="", max_length=250)
    irc_standard: str = Field(default="IRC64_1990")
    source_paths: list[str] = Field(..., min_length=1)
    start_time_iso: str | None = None
    direction_up_label: str = Field(default="Up (Dir A)", max_length=80)
    direction_down_label: str = Field(default="Down (Dir B)", max_length=80)
    model_name: str = Field(default="auto", max_length=64)
    custom_weights: str | None = Field(default=None, max_length=500)
    frame_stride: int = Field(default=2, ge=1, le=15)


class LineSpec(BaseModel):
    id: str = Field(..., min_length=1, max_length=64)
    name: str = Field(..., min_length=1, max_length=100)
    x1: float = Field(..., ge=0.0, le=1.0)
    y1: float = Field(..., ge=0.0, le=1.0)
    x2: float = Field(..., ge=0.0, le=1.0)
    y2: float = Field(..., ge=0.0, le=1.0)
    flip_direction: bool = False


class SaveLinesRequest(BaseModel):
    lines: list[LineSpec] = Field(..., min_length=1, max_length=12)
    direction_up_label: str | None = Field(default=None, max_length=80)
    direction_down_label: str | None = Field(default=None, max_length=80)


class UpdateCrossingRequest(BaseModel):
    irc_class: str = Field(..., min_length=1, max_length=40)


def create_app(data_dir: str | Path | None = None) -> FastAPI:
    base_data_dir = Path(data_dir) if data_dir else (APP_ROOT / "data")
    base_data_dir.mkdir(parents=True, exist_ok=True)

    store = SurveyStore(base_data_dir / "irc_surveys.sqlite3")
    runner = SurveyRunnerManager(store=store, data_dir=base_data_dir)

    app = FastAPI(
        title="Indian IRC Traffic Survey Counter (60-100 Hr ATCC)",
        version="1.0.0",
    )
    app.state.store = store
    app.state.runner = runner
    app.state.data_dir = base_data_dir

    def _require_survey(survey_id: str) -> dict[str, Any]:
        survey = store.get_survey(survey_id)
        if not survey:
            raise HTTPException(status_code=404, detail=f"Survey not found: {survey_id}")
        return survey

    def _build_stats_payload(survey_id: str) -> dict[str, Any]:
        survey = _require_survey(survey_id)
        crossings = store.get_all_crossings(survey_id)
        metrics = compute_survey_metrics(crossings, standard=survey["irc_standard"])
        runtime = runner.get_runtime_state(survey_id)
        return {"survey": survey, "runtime": runtime, "metrics": metrics}

    @app.get("/api/meta")
    def get_meta() -> dict[str, Any]:
        return {
            "standards": list(IRC_STANDARDS.values()),
            "classes": IRC_CLASSES,
        }

    @app.post("/api/system/browse")
    def browse_local_paths(mode: str = Query(default="folder", pattern="^(folder|files)$")) -> dict[str, Any]:
        """Open a native Windows/OS folder or video-file picker dialog for the Desktop App."""
        import json as _json
        import subprocess as _sp
        import sys as _sys

        if mode == "folder":
            code = (
                "import json, tkinter as tk; from tkinter import filedialog; "
                "r = tk.Tk(); r.withdraw(); r.attributes('-topmost', True); "
                "p = filedialog.askdirectory(title='Select CCTV Traffic Video Folder'); "
                "r.destroy(); print(json.dumps([p] if p else []))"
            )
        else:
            code = (
                "import json, tkinter as tk; from tkinter import filedialog; "
                "r = tk.Tk(); r.withdraw(); r.attributes('-topmost', True); "
                "ps = filedialog.askopenfilenames(title='Select Traffic Survey Videos', "
                "filetypes=[('Video Files', '*.mp4 *.avi *.mkv *.mov *.ts *.m4v'), ('All Files', '*.*')]); "
                "r.destroy(); print(json.dumps(list(ps)))"
            )
        try:
            proc = _sp.run([_sys.executable, "-c", code], capture_output=True, text=True, timeout=180)
            if proc.returncode != 0 or not proc.stdout.strip():
                raise HTTPException(
                    status_code=501,
                    detail="Native file picker unavailable in this environment; paste folder/file path manually.",
                )
            paths = _json.loads(proc.stdout.strip().splitlines()[-1])
            return {"paths": paths}
        except HTTPException:
            raise
        except Exception as exc:
            raise HTTPException(
                status_code=501,
                detail=f"Native file picker unavailable ({exc}); paste folder/file path manually.",
            ) from exc

    @app.get("/api/surveys")
    def list_surveys() -> dict[str, Any]:
        items = []
        for s in store.list_surveys():
            runtime = runner.get_runtime_state(s["id"])
            crossings = store.get_all_crossings(s["id"])
            metrics = compute_survey_metrics(crossings, standard=s["irc_standard"])
            items.append(
                {
                    **s,
                    "runtime": runtime,
                    "total_vehicles": metrics["total_vehicles"],
                    "total_pcu": metrics["total_pcu"],
                }
            )
        return {"surveys": items}

    @app.post("/api/surveys")
    def create_survey(req: CreateSurveyRequest) -> dict[str, Any]:
        if req.irc_standard not in IRC_STANDARDS:
            raise HTTPException(status_code=400, detail=f"Unsupported IRC standard: {req.irc_standard}")
        videos = discover_videos(req.source_paths)
        if not videos:
            raise HTTPException(
                status_code=400,
                detail="No video files (.mp4, .avi, .mkv, .mov, .ts, .m4v) found in the provided path(s).",
            )
        start_iso = req.start_time_iso or datetime.now(timezone.utc).replace(microsecond=0).isoformat()
        survey = store.create_survey(
            name=req.name.strip(),
            location=req.location.strip(),
            irc_standard=req.irc_standard,
            video_paths=videos,
            start_time_iso=start_iso,
            direction_up_label=req.direction_up_label.strip() or "Up (Dir A)",
            direction_down_label=req.direction_down_label.strip() or "Down (Dir B)",
            model_name=req.model_name.strip() or "auto",
            custom_weights=req.custom_weights.strip() if req.custom_weights else None,
            frame_stride=req.frame_stride,
            output_dir=str(base_data_dir / "exports"),
        )
        runner.refresh_excel(survey["id"])
        return {"survey": survey}

    @app.post("/api/demo/generate-sample")
    def generate_demo_sample() -> dict[str, Any]:
        demo_dir = base_data_dir / "demo"
        demo_dir.mkdir(parents=True, exist_ok=True)
        video_path = demo_dir / "nh27_indian_highway_demo.mp4"
        generate_synthetic_traffic_video(video_path, duration_sec=8, fps=15, width=960, height=540)

        start_iso = datetime.now(timezone.utc).replace(minute=0, second=0, microsecond=0).isoformat()
        survey = store.create_survey(
            name="NH-27 Guwahati Corridor (1-Click Demo)",
            location="NH-27 Km 142+500 (4-Lane Divided)",
            irc_standard="IRC64_1990",
            video_paths=[str(video_path)],
            start_time_iso=start_iso,
            direction_up_label="Towards Guwahati (UP)",
            direction_down_label="Towards Shillong (DOWN)",
            model_name="opencv_motion",
            frame_stride=1,
            output_dir=str(base_data_dir / "exports"),
        )
        runner.refresh_excel(survey["id"])
        return {"survey": survey}

    @app.get("/api/surveys/{survey_id}")
    def get_survey(survey_id: str) -> dict[str, Any]:
        return _build_stats_payload(survey_id)

    @app.get("/api/surveys/{survey_id}/first-frame")
    def get_first_frame(survey_id: str) -> Response:
        _require_survey(survey_id)
        try:
            jpg = runner.extract_first_frame_jpeg(survey_id)
        except Exception as exc:
            raise HTTPException(status_code=500, detail=str(exc)) from exc
        return Response(content=jpg, media_type="image/jpeg")

    @app.put("/api/surveys/{survey_id}/lines")
    def save_lines(survey_id: str, req: SaveLinesRequest) -> dict[str, Any]:
        _require_survey(survey_id)
        updated = store.save_lines(
            survey_id,
            [ln.model_dump() for ln in req.lines],
            direction_up_label=req.direction_up_label,
            direction_down_label=req.direction_down_label,
        )
        return {"survey": updated}

    @app.post("/api/surveys/{survey_id}/start")
    def start_survey(survey_id: str) -> dict[str, Any]:
        _require_survey(survey_id)
        runtime = runner.start_survey(survey_id)
        return {"runtime": runtime}

    @app.post("/api/surveys/{survey_id}/pause")
    def pause_survey(survey_id: str) -> dict[str, Any]:
        _require_survey(survey_id)
        runtime = runner.pause_survey(survey_id)
        return {"runtime": runtime}

    @app.post("/api/surveys/{survey_id}/resume")
    def resume_survey(survey_id: str) -> dict[str, Any]:
        _require_survey(survey_id)
        runtime = runner.resume_survey(survey_id)
        return {"runtime": runtime}

    @app.post("/api/surveys/{survey_id}/stop")
    def stop_survey(survey_id: str) -> dict[str, Any]:
        _require_survey(survey_id)
        runtime = runner.stop_survey(survey_id)
        return {"runtime": runtime}

    @app.get("/api/surveys/{survey_id}/stats")
    def get_stats(survey_id: str) -> dict[str, Any]:
        return _build_stats_payload(survey_id)

    @app.get("/api/surveys/{survey_id}/excel")
    def download_excel(survey_id: str) -> FileResponse:
        survey = _require_survey(survey_id)
        excel_path = runner.refresh_excel(survey_id)
        safe_name = "".join(c if c.isalnum() or c in ("-", "_") else "_" for c in survey["name"])[:60]
        filename = f"IRC_Traffic_Survey_{safe_name or survey_id}.xlsx"
        return FileResponse(
            path=excel_path,
            media_type="application/vnd.openxmlformats-officedocument.spreadsheetml.sheet",
            filename=filename,
        )

    @app.get("/api/surveys/{survey_id}/crossings")
    def list_crossings(
        survey_id: str,
        limit: int = Query(default=50, ge=1, le=500),
        offset: int = Query(default=0, ge=0),
        irc_class: str | None = Query(default=None),
        direction: str | None = Query(default=None),
    ) -> dict[str, Any]:
        _require_survey(survey_id)
        data = store.list_crossings(
            survey_id,
            limit=limit,
            offset=offset,
            irc_class=irc_class or None,
            direction=direction or None,
        )
        items = []
        for item in data["items"]:
            crop_name = Path(item["crop_path"]).name if item.get("crop_path") else None
            items.append(
                {
                    **item,
                    "crop_url": f"/api/surveys/{survey_id}/crops/{crop_name}" if crop_name else None,
                }
            )
        return {"total": data["total"], "items": items}

    @app.get("/api/surveys/{survey_id}/crops/{filename}")
    def get_crop_image(survey_id: str, filename: str) -> FileResponse:
        _require_survey(survey_id)
        if "/" in filename or "\\" in filename or ".." in filename:
            raise HTTPException(status_code=400, detail="Invalid crop filename")
        crop_file = base_data_dir / survey_id / "crops" / filename
        if not crop_file.is_file():
            raise HTTPException(status_code=404, detail="Crop image not found")
        return FileResponse(path=crop_file, media_type="image/jpeg")

    @app.patch("/api/surveys/{survey_id}/crossings/{crossing_id}")
    def update_crossing(survey_id: str, crossing_id: int, req: UpdateCrossingRequest) -> dict[str, Any]:
        survey = _require_survey(survey_id)
        if req.irc_class not in IRC_CLASS_BY_CODE:
            raise HTTPException(status_code=400, detail=f"Invalid IRC class: {req.irc_class}")
        updated = store.update_crossing_class(survey_id, crossing_id, req.irc_class)
        if not updated:
            raise HTTPException(status_code=404, detail=f"Crossing not found: {crossing_id}")
        runner.refresh_excel(survey_id)
        crossings = store.get_all_crossings(survey_id)
        metrics = compute_survey_metrics(crossings, standard=survey["irc_standard"])
        return {"crossing": updated, "metrics": metrics}

    @app.get("/api/surveys/{survey_id}/preview.mjpg")
    async def preview_stream(survey_id: str) -> StreamingResponse:
        _require_survey(survey_id)

        async def frame_generator():
            while True:
                jpg = runner.get_latest_preview_jpeg(survey_id)
                if jpg is None:
                    try:
                        jpg = runner.extract_first_frame_jpeg(survey_id)
                    except Exception:
                        await asyncio.sleep(0.5)
                        continue
                yield b"--frame\r\nContent-Type: image/jpeg\r\n\r\n" + jpg + b"\r\n"
                await asyncio.sleep(0.2)

        return StreamingResponse(frame_generator(), media_type="multipart/x-mixed-replace; boundary=frame")

    @app.websocket("/api/surveys/{survey_id}/ws")
    async def survey_ws(websocket: WebSocket, survey_id: str) -> None:
        if not store.get_survey(survey_id):
            await websocket.close(code=4404)
            return
        await websocket.accept()
        try:
            while True:
                await websocket.send_json(_build_stats_payload(survey_id))
                await asyncio.sleep(1.0)
        except WebSocketDisconnect:
            return
        except Exception:
            return

    if FRONTEND_DIR.is_dir():
        @app.get("/")
        def serve_index() -> FileResponse:
            return FileResponse(FRONTEND_DIR / "index.html")

        @app.get("/styles.css")
        def serve_css() -> FileResponse:
            return FileResponse(FRONTEND_DIR / "styles.css", media_type="text/css")

        @app.get("/app.js")
        def serve_js() -> FileResponse:
            return FileResponse(FRONTEND_DIR / "app.js", media_type="application/javascript")

        app.mount("/static", StaticFiles(directory=str(FRONTEND_DIR)), name="static")

    return app


app = create_app()
