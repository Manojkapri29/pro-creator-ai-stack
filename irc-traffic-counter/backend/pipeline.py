"""Video discovery, synthetic highway generator, and deterministic resumable traffic counting pipeline."""
from __future__ import annotations

from datetime import datetime, timedelta, timezone
from pathlib import Path
import re
import threading
import time
from typing import Any

import cv2
import numpy as np

from .detector import VehicleDetector
from .excel_exporter import export_irc_excel
from .irc_standards import IRC_CLASS_BY_CODE, compute_survey_metrics, map_detection_to_irc
from .storage import SurveyStore
from .tracker import MultiObjectTracker, Track

VIDEO_EXTENSIONS: set[str] = {".mp4", ".avi", ".mkv", ".mov", ".ts", ".m4v"}
MAX_CROPS_PER_SURVEY = 5000

_STANDARD_PCU_KEY: dict[str, str] = {
    "IRC64_1990": "pcu_irc64",
    "IRC106_1990_5PCT": "pcu_irc106_5",
    "IRC106_1990_10PCT": "pcu_irc106_10",
}

# Distinct BGR colors per IRC class for live preview overlays
_CLASS_COLORS_BGR: dict[str, tuple[int, int, int]] = {
    "2W": (60, 180, 255),
    "3W_AUTO": (80, 220, 120),
    "E_RICKSHAW": (120, 235, 190),
    "CAR_JEEP": (255, 190, 60),
    "LCV": (245, 235, 180),
    "MINI_BUS": (70, 210, 255),
    "BUS": (0, 195, 255),
    "TRUCK_2A": (90, 95, 255),
    "TRUCK_3A": (70, 60, 230),
    "MAV": (180, 70, 255),
    "TRACTOR": (60, 200, 170),
    "TRACTOR_TRAILER": (40, 165, 210),
    "BICYCLE": (200, 240, 120),
    "CYCLE_RICKSHAW": (170, 220, 150),
    "ANIMAL_HAND_CART": (140, 180, 210),
}


def _utc_now_iso() -> str:
    return datetime.now(timezone.utc).replace(microsecond=0).isoformat()


def _parse_iso_timestamp(value: str | None) -> datetime:
    if not value:
        return datetime.now(timezone.utc).replace(microsecond=0)
    raw = str(value).strip()
    if raw.endswith("Z"):
        raw = raw[:-1] + "+00:00"
    try:
        return datetime.fromisoformat(raw)
    except ValueError:
        return datetime.now(timezone.utc).replace(microsecond=0)


def _natural_sort_key(path_str: str) -> list[Any]:
    """Natural alphanumeric sort key so clip_2.mp4 precedes clip_10.mp4 chronologically."""
    p = Path(path_str)
    tokens: list[Any] = []
    for part in (str(p.parent), p.name):
        for chunk in re.split(r"(\d+)", part.lower()):
            if chunk.isdigit():
                tokens.append((0, int(chunk)))
            else:
                tokens.append((1, chunk))
    return tokens


def discover_videos(source_paths: list[str]) -> list[str]:
    """Discover video files from explicit files and/or recursive directory scans, naturally sorted."""
    found: set[str] = set()
    for raw_path in source_paths or []:
        cleaned = str(raw_path or "").strip()
        if not cleaned:
            continue
        p = Path(cleaned).expanduser()
        if p.is_file():
            if p.suffix.lower() in VIDEO_EXTENSIONS:
                found.add(str(p.resolve()))
        elif p.is_dir():
            for child in p.rglob("*"):
                if child.is_file() and child.suffix.lower() in VIDEO_EXTENSIONS:
                    found.add(str(child.resolve()))
    return sorted(found, key=_natural_sort_key)


def _draw_synthetic_highway_background(width: int, height: int) -> np.ndarray:
    """Render a static 4-lane Indian divided highway background (2 DOWN lanes left, 2 UP lanes right)."""
    bg = np.zeros((height, width, 3), dtype=np.uint8)
    # Roadside earthen/grass shoulders
    bg[:, :] = (46, 72, 52)

    road_left = int(width * 0.12)
    road_right = int(width * 0.88)
    # Dark grey asphalt carriageway
    cv2.rectangle(bg, (road_left, 0), (road_right, height), (56, 58, 62), thickness=-1)

    # Solid white outer edge lines
    edge_left = int(width * 0.14)
    edge_right = int(width * 0.86)
    cv2.line(bg, (edge_left, 0), (edge_left, height), (225, 225, 225), thickness=3)
    cv2.line(bg, (edge_right, 0), (edge_right, height), (225, 225, 225), thickness=3)

    # Yellow center median (double solid line)
    mid_x = width // 2
    cv2.rectangle(bg, (mid_x - 8, 0), (mid_x + 8, height), (42, 46, 50), thickness=-1)
    cv2.line(bg, (mid_x - 5, 0), (mid_x - 5, height), (0, 210, 245), thickness=3)
    cv2.line(bg, (mid_x + 5, 0), (mid_x + 5, height), (0, 210, 245), thickness=3)

    # White dashed lane dividers (left carriageway & right carriageway)
    dash_len = max(18, height // 18)
    gap_len = max(16, height // 20)
    for lane_div_x in (int(width * 0.32), int(width * 0.68)):
        y = 10
        while y < height:
            cv2.line(
                bg,
                (lane_div_x, y),
                (lane_div_x, min(height - 1, y + dash_len)),
                (215, 215, 215),
                thickness=3,
            )
            y += dash_len + gap_len

    return bg


def _draw_synthetic_vehicle(
    frame: np.ndarray,
    cx: float,
    cy: float,
    veh_w: int,
    veh_h: int,
    body_bgr: tuple[int, int, int],
    accent_bgr: tuple[int, int, int],
    moving_up: bool,
) -> None:
    """Draw a high-contrast synthetic top-down vehicle sprite so MOG2 yields clean solid contours."""
    h, w = frame.shape[:2]
    x1 = int(round(cx - veh_w / 2.0))
    y1 = int(round(cy - veh_h / 2.0))
    x2 = x1 + veh_w
    y2 = y1 + veh_h

    if x2 <= 0 or x1 >= w or y2 <= 0 or y1 >= h:
        return

    cx1, cy1 = max(0, x1), max(0, y1)
    cx2, cy2 = min(w, x2), min(h, y2)
    if cx2 <= cx1 or cy2 <= cy1:
        return

    # Main bright body (high contrast vs dark asphalt)
    cv2.rectangle(frame, (cx1, cy1), (cx2, cy2), body_bgr, thickness=-1)

    # Bright border & windshield/roof highlight (avoid dark asphalt-like grays so contour stays solid)
    cv2.rectangle(frame, (cx1, cy1), (cx2 - 1, cy2 - 1), accent_bgr, thickness=2)

    ws_margin_x = max(3, veh_w // 7)
    ws_h = max(8, veh_h // 5)
    if moving_up:
        wy1 = y1 + max(4, veh_h // 7)
        wy2 = wy1 + ws_h
        head_y = y1 + 3
        tail_y = y2 - 4
    else:
        wy2 = y2 - max(4, veh_h // 7)
        wy1 = wy2 - ws_h
        head_y = y2 - 4
        tail_y = y1 + 3

    wx1, wx2 = max(0, x1 + ws_margin_x), min(w, x2 - ws_margin_x)
    wy1_c, wy2_c = max(0, wy1), min(h, wy2)
    if wx2 > wx1 and wy2_c > wy1_c:
        cv2.rectangle(frame, (wx1, wy1_c), (wx2, wy2_c), (240, 232, 185), thickness=-1)

    # Headlights (warm white) and taillights (bright red)
    lamp_w = max(4, veh_w // 5)
    if 0 <= head_y < h:
        cv2.line(frame, (max(0, x1 + 3), head_y), (min(w - 1, x1 + 3 + lamp_w), head_y), (255, 255, 240), 3)
        cv2.line(frame, (max(0, x2 - 3 - lamp_w), head_y), (min(w - 1, x2 - 3), head_y), (255, 255, 240), 3)
    if 0 <= tail_y < h:
        cv2.line(frame, (max(0, x1 + 3), tail_y), (min(w - 1, x1 + 3 + lamp_w), tail_y), (40, 60, 255), 3)
        cv2.line(frame, (max(0, x2 - 3 - lamp_w), tail_y), (min(w - 1, x2 - 3), tail_y), (40, 60, 255), 3)


def generate_synthetic_traffic_video(
    output_path: str | Path,
    duration_sec: int = 8,
    fps: int = 15,
    width: int = 960,
    height: int = 540,
) -> Path:
    """Generate a realistic synthetic 4-lane highway MP4 with 6 distinct vehicles (3 UP, 3 DOWN).

    Vehicles are sized to cleanly trigger distinct IRC classes (2W, Auto, Car, LCV, Bus, 2A Truck)
    under OpenCV MOG2 motion detection, and all 6 smoothly cross the y = 0.5 screenline.
    """
    out_path = Path(output_path)
    out_path.parent.mkdir(parents=True, exist_ok=True)

    fps = max(5, int(fps))
    duration_sec = max(2, int(duration_sec))
    width = max(320, int(width))
    height = max(240, int(height))
    total_frames = duration_sec * fps

    sx = width / 960.0
    sy = height / 540.0

    # 6 distinct brightly colored vehicles:
    # 3 traveling UP (bottom -> top, right lanes x=0.59, 0.77)
    # 3 traveling DOWN (top -> bottom, left lanes x=0.23, 0.41)
    # First ~8% of frames stay empty so MOG2 learns a crisp highway background immediately.
    vehicles = [
        # Group 1 (4 separate lanes, zero overlap)
        {
            "name": "2W_Bike",
            "lane_x": int(width * 0.77),
            "w": max(18, int(round(28 * sx))),
            "h": max(34, int(round(54 * sy))),
            "direction": "UP",
            "start_frac": 0.08,
            "end_frac": 0.60,
            "body_bgr": (50, 140, 255),     # Bright orange
            "accent_bgr": (180, 225, 255),
        },
        {
            "name": "Car",
            "lane_x": int(width * 0.59),
            "w": max(36, int(round(66 * sx))),
            "h": max(54, int(round(98 * sy))),
            "direction": "UP",
            "start_frac": 0.10,
            "end_frac": 0.62,
            "body_bgr": (245, 180, 45),     # Bright sky blue
            "accent_bgr": (255, 230, 170),
        },
        {
            "name": "3W_Auto",
            "lane_x": int(width * 0.23),
            "w": max(26, int(round(46 * sx))),
            "h": max(40, int(round(68 * sy))),
            "direction": "DOWN",
            "start_frac": 0.09,
            "end_frac": 0.61,
            "body_bgr": (60, 215, 95),      # Auto-rickshaw green
            "accent_bgr": (40, 230, 250),   # Yellow canopy accent
        },
        {
            "name": "LCV",
            "lane_x": int(width * 0.41),
            "w": max(44, int(round(74 * sx))),
            "h": max(70, int(round(130 * sy))),
            "direction": "DOWN",
            "start_frac": 0.12,
            "end_frac": 0.66,
            "body_bgr": (240, 242, 245),    # Bright white LCV
            "accent_bgr": (190, 205, 220),
        },
        # Group 2 (well behind Group 1 in lanes 3 & 1, zero overlap)
        {
            "name": "Bus",
            "lane_x": int(width * 0.59),
            "w": max(54, int(round(88 * sx))),
            "h": max(100, int(round(172 * sy))),
            "direction": "UP",
            "start_frac": 0.44,
            "end_frac": 0.98,
            "body_bgr": (30, 200, 255),     # Bright highway yellow bus
            "accent_bgr": (150, 240, 255),
        },
        {
            "name": "Truck_2A",
            "lane_x": int(width * 0.23),
            "w": max(60, int(round(98 * sx))),
            "h": max(120, int(round(218 * sy))),
            "direction": "DOWN",
            "start_frac": 0.44,
            "end_frac": 0.98,
            "body_bgr": (115, 75, 240),     # Bright coral/red highway truck
            "accent_bgr": (180, 175, 255),
        },
    ]

    background = _draw_synthetic_highway_background(width, height)
    fourcc = cv2.VideoWriter_fourcc(*"mp4v")
    writer = cv2.VideoWriter(str(out_path), fourcc, float(fps), (width, height))
    if not writer.isOpened():
        raise RuntimeError(f"Could not open OpenCV VideoWriter for {out_path}")

    try:
        for frame_idx in range(total_frames):
            frame = background.copy()
            for v in vehicles:
                start_f = int(round(v["start_frac"] * total_frames))
                end_f = max(start_f + 10, int(round(v["end_frac"] * total_frames)))
                if not (start_f <= frame_idx <= end_f):
                    continue

                progress = (frame_idx - start_f) / float(end_f - start_f)
                vh = v["h"]
                if v["direction"] == "UP":
                    y_start = float(height + vh * 0.55)
                    y_end = float(-vh * 0.55)
                else:
                    y_start = float(-vh * 0.55)
                    y_end = float(height + vh * 0.55)

                cy = y_start + progress * (y_end - y_start)
                _draw_synthetic_vehicle(
                    frame=frame,
                    cx=float(v["lane_x"]),
                    cy=cy,
                    veh_w=v["w"],
                    veh_h=vh,
                    body_bgr=v["body_bgr"],
                    accent_bgr=v["accent_bgr"],
                    moving_up=(v["direction"] == "UP"),
                )

            writer.write(frame)
    finally:
        writer.release()

    return out_path


class SurveyRunnerManager:
    """Thread-safe manager for running, pausing, resuming, and monitoring multi-video IRC surveys."""

    def __init__(self, store: SurveyStore, data_dir: str | Path) -> None:
        self.store = store
        self.data_dir = Path(data_dir)
        self.data_dir.mkdir(parents=True, exist_ok=True)

        self._lock = threading.RLock()
        self._threads: dict[str, threading.Thread] = {}
        self._pause_events: dict[str, threading.Event] = {}
        self._stop_events: dict[str, threading.Event] = {}
        self._runtime: dict[str, dict[str, Any]] = {}
        self._latest_preview: dict[str, bytes] = {}

    def get_excel_path(self, survey_id: str) -> Path:
        survey = self.store.get_survey(survey_id)
        if not survey:
            raise ValueError(f"Survey not found: {survey_id}")
        out_dir = Path(survey["output_dir"]) if survey.get("output_dir") else (self.data_dir / "exports")
        out_dir.mkdir(parents=True, exist_ok=True)
        return out_dir / f"IRC_Traffic_Survey_{survey_id}.xlsx"

    def refresh_excel(self, survey_id: str) -> Path:
        survey = self.store.get_survey(survey_id)
        if not survey:
            raise ValueError(f"Survey not found: {survey_id}")
        crossings = self.store.get_all_crossings(survey_id)
        excel_path = self.get_excel_path(survey_id)
        export_irc_excel(survey, crossings, excel_path)
        now_iso = _utc_now_iso()
        with self._lock:
            state = self._ensure_runtime_entry_locked(survey)
            state["excel_path"] = str(excel_path)
            state["excel_updated_at"] = now_iso
        return excel_path

    def extract_first_frame_jpeg(self, survey_id: str) -> bytes:
        survey = self.store.get_survey(survey_id)
        if not survey:
            raise ValueError(f"Survey not found: {survey_id}")
        video_paths = survey.get("video_paths") or []
        if not video_paths:
            raise ValueError(f"Survey {survey_id} has no video files configured.")

        video_path = str(video_paths[0])
        cap = cv2.VideoCapture(video_path)
        if not cap.isOpened():
            raise RuntimeError(f"Unable to open video file: {video_path}")
        try:
            ok, frame = cap.read()
            if not ok or frame is None:
                raise RuntimeError(f"Unable to decode first frame from: {video_path}")
            ok_enc, buf = cv2.imencode(".jpg", frame, [cv2.IMWRITE_JPEG_QUALITY, 85])
            if not ok_enc:
                raise RuntimeError("Failed to encode first frame as JPEG.")
            return bytes(buf.tobytes())
        finally:
            cap.release()

    def get_latest_preview_jpeg(self, survey_id: str) -> bytes | None:
        with self._lock:
            return self._latest_preview.get(survey_id)

    def _ensure_runtime_entry_locked(self, survey: dict[str, Any]) -> dict[str, Any]:
        survey_id = survey["id"]
        if survey_id in self._runtime:
            return self._runtime[survey_id]

        videos = survey.get("video_paths") or []
        vi = int(survey.get("checkpoint_video_index") or 0)
        current_video = Path(videos[vi]).name if 0 <= vi < len(videos) else (Path(videos[-1]).name if videos else "")
        processed = int(survey.get("total_frames_processed") or 0)
        estimated = int(survey.get("total_frames_estimated") or 0)
        status = str(survey.get("status") or "created")
        if status == "completed":
            progress_pct = 100.0
            eta_seconds: float | None = 0.0
        elif estimated > 0:
            progress_pct = round(min(100.0, (processed / float(estimated)) * 100.0), 2)
            fps = float(survey.get("processing_fps") or 0.0)
            eta_seconds = round(max(0, estimated - processed) / fps, 1) if fps > 0.0 else None
        else:
            progress_pct = 0.0
            eta_seconds = None

        excel_path = self.get_excel_path(survey_id)
        excel_updated_at = (
            datetime.fromtimestamp(excel_path.stat().st_mtime, tz=timezone.utc).replace(microsecond=0).isoformat()
            if excel_path.is_file()
            else None
        )

        state: dict[str, Any] = {
            "status": status,
            "current_video": current_video,
            "video_index": vi,
            "total_videos": len(videos),
            "frame_number": int(survey.get("checkpoint_frame") or 0),
            "total_frames_processed": processed,
            "total_frames_estimated": estimated,
            "progress_pct": progress_pct,
            "processing_fps": round(float(survey.get("processing_fps") or 0.0), 2),
            "eta_seconds": eta_seconds,
            "detector_backend": str(survey.get("model_name") or "auto"),
            "excel_path": str(excel_path),
            "excel_updated_at": excel_updated_at,
            "error": survey.get("error_message"),
        }
        self._runtime[survey_id] = state
        return state

    def get_runtime_state(self, survey_id: str) -> dict[str, Any]:
        survey = self.store.get_survey(survey_id)
        with self._lock:
            if survey is None:
                if survey_id in self._runtime:
                    return dict(self._runtime[survey_id])
                raise ValueError(f"Survey not found: {survey_id}")
            state = self._ensure_runtime_entry_locked(survey)
            # Keep status synced if no thread is actively running
            thread = self._threads.get(survey_id)
            if thread is None or not thread.is_alive():
                db_status = str(survey.get("status") or state["status"])
                if db_status != "running":
                    state["status"] = db_status
                if survey.get("error_message") and not state.get("error"):
                    state["error"] = survey["error_message"]
            return dict(state)

    def _is_running_locked(self, survey_id: str) -> bool:
        thread = self._threads.get(survey_id)
        return thread is not None and thread.is_alive()

    def start_survey(self, survey_id: str) -> dict[str, Any]:
        survey = self.store.get_survey(survey_id)
        if not survey:
            raise ValueError(f"Survey not found: {survey_id}")

        with self._lock:
            state = self._ensure_runtime_entry_locked(survey)
            if self._is_running_locked(survey_id):
                return dict(state)

            pause_ev = threading.Event()
            stop_ev = threading.Event()
            self._pause_events[survey_id] = pause_ev
            self._stop_events[survey_id] = stop_ev

            state["status"] = "running"
            state["error"] = None
            self.store.update_survey_status(survey_id, "running", error=None)

            worker = threading.Thread(
                target=self._run_worker,
                args=(survey_id,),
                name=f"irc-survey-{survey_id}",
                daemon=True,
            )
            self._threads[survey_id] = worker
            worker.start()
            return dict(state)

    def resume_survey(self, survey_id: str) -> dict[str, Any]:
        return self.start_survey(survey_id)

    def pause_survey(self, survey_id: str) -> dict[str, Any]:
        survey = self.store.get_survey(survey_id)
        if not survey:
            raise ValueError(f"Survey not found: {survey_id}")

        with self._lock:
            state = self._ensure_runtime_entry_locked(survey)
            pause_ev = self._pause_events.get(survey_id)
            if pause_ev is not None:
                pause_ev.set()
            if not self._is_running_locked(survey_id) and state["status"] != "completed":
                state["status"] = "paused"
                self.store.update_survey_status(survey_id, "paused")
            return dict(state)

    def stop_survey(self, survey_id: str) -> dict[str, Any]:
        survey = self.store.get_survey(survey_id)
        if not survey:
            raise ValueError(f"Survey not found: {survey_id}")

        thread: threading.Thread | None = None
        with self._lock:
            state = self._ensure_runtime_entry_locked(survey)
            stop_ev = self._stop_events.get(survey_id)
            if stop_ev is not None:
                stop_ev.set()
            thread = self._threads.get(survey_id)

        if thread is not None and thread.is_alive():
            thread.join(timeout=3.0)

        with self._lock:
            state = self._ensure_runtime_entry_locked(survey)
            if not self._is_running_locked(survey_id) and state["status"] not in ("completed", "error"):
                state["status"] = "stopped"
                self.store.update_survey_status(survey_id, "stopped")
            return dict(state)

    def _run_worker(self, survey_id: str) -> None:
        try:
            self.process_survey_sync(survey_id)
        except Exception as exc:
            self.store.update_survey_status(survey_id, "error", error=str(exc))
            with self._lock:
                if survey_id in self._runtime:
                    self._runtime[survey_id]["status"] = "error"
                    self._runtime[survey_id]["error"] = str(exc)

    @staticmethod
    def _probe_videos(video_paths: list[str], frame_stride: int) -> tuple[list[dict[str, Any]], int]:
        """Inspect frame counts, FPS, and durations for all videos in a survey."""
        meta_list: list[dict[str, Any]] = []
        total_estimated_steps = 0
        stride = max(1, int(frame_stride))

        for path_str in video_paths:
            cap = cv2.VideoCapture(path_str)
            raw_frames = 0
            fps = 15.0
            if cap.isOpened():
                fc = int(cap.get(cv2.CAP_PROP_FRAME_COUNT) or 0)
                f = float(cap.get(cv2.CAP_PROP_FPS) or 0.0)
                raw_frames = max(0, fc)
                if f > 0.1 and f < 240.0:
                    fps = f
                cap.release()
            duration_sec = (raw_frames / fps) if raw_frames > 0 else 0.0
            est_steps = max(1, (raw_frames + stride - 1) // stride) if raw_frames > 0 else 0
            total_estimated_steps += est_steps
            meta_list.append(
                {
                    "path": path_str,
                    "name": Path(path_str).name,
                    "raw_frames": raw_frames,
                    "fps": fps,
                    "duration_sec": duration_sec,
                    "est_steps": est_steps,
                }
            )
        return meta_list, total_estimated_steps

    @staticmethod
    def _save_vehicle_crop(
        frame: np.ndarray,
        bbox: tuple[float, float, float, float],
        crops_dir: Path,
        video_index: int,
        frame_number: int,
        track_id: int,
    ) -> str | None:
        h, w = frame.shape[:2]
        pad = 12
        x1 = max(0, int(round(bbox[0])) - pad)
        y1 = max(0, int(round(bbox[1])) - pad)
        x2 = min(w, int(round(bbox[2])) + pad)
        y2 = min(h, int(round(bbox[3])) + pad)
        if x2 <= x1 or y2 <= y1:
            return None
        crop = frame[y1:y2, x1:x2]
        if crop.size == 0:
            return None
        crops_dir.mkdir(parents=True, exist_ok=True)
        crop_file = crops_dir / f"v{video_index}_f{frame_number}_t{track_id}.jpg"
        ok = cv2.imwrite(str(crop_file), crop, [cv2.IMWRITE_JPEG_QUALITY, 85])
        return str(crop_file) if ok else None

    @staticmethod
    def _render_preview_jpeg(
        frame: np.ndarray,
        tracks: list[Track],
        lines: list[dict[str, Any]],
        up_label: str,
        down_label: str,
        total_vehicles: int,
        total_pcu: float,
        video_index: int,
        total_videos: int,
        video_name: str,
        frame_number: int,
        raw_frames: int,
        processing_fps: float,
    ) -> bytes | None:
        canvas = frame.copy()
        fh, fw = canvas.shape[:2]

        # 1. Draw counting lines + Up/Down labels
        for line in lines:
            p1 = (int(round(float(line["x1"]) * fw)), int(round(float(line["y1"]) * fh)))
            p2 = (int(round(float(line["x2"]) * fw)), int(round(float(line["y2"]) * fh)))
            cv2.line(canvas, p1, p2, (255, 225, 0), thickness=3, lineType=cv2.LINE_AA)
            cv2.circle(canvas, p1, 5, (0, 255, 255), -1)
            cv2.circle(canvas, p2, 5, (0, 255, 255), -1)

            mx = (p1[0] + p2[0]) // 2
            my = (p1[1] + p2[1]) // 2
            line_name = str(line.get("name", line.get("id", "Line")))
            cv2.putText(
                canvas,
                line_name,
                (max(8, p1[0] + 8), max(60, p1[1] - 10)),
                cv2.FONT_HERSHEY_SIMPLEX,
                0.55,
                (255, 240, 120),
                2,
                cv2.LINE_AA,
            )
            cv2.putText(
                canvas,
                f"^ {up_label}",
                (max(8, mx + 20), max(62, my - 12)),
                cv2.FONT_HERSHEY_SIMPLEX,
                0.50,
                (120, 255, 160),
                2,
                cv2.LINE_AA,
            )
            cv2.putText(
                canvas,
                f"v {down_label}",
                (max(8, mx - 180), min(fh - 12, my + 24)),
                cv2.FONT_HERSHEY_SIMPLEX,
                0.50,
                (120, 200, 255),
                2,
                cv2.LINE_AA,
            )

        # 2. Draw active tracks (missed == 0)
        for trk in tracks:
            if trk.missed > 0:
                continue
            x1, y1, x2, y2 = (int(round(v)) for v in trk.bbox)
            color = _CLASS_COLORS_BGR.get(trk.irc_class, (80, 220, 255))
            cv2.rectangle(canvas, (x1, y1), (x2, y2), color, thickness=2)
            cx, cy = int(round(trk.center[0])), int(round(trk.center[1]))
            cv2.circle(canvas, (cx, cy), 4, (0, 255, 255), -1)

            cls_info = IRC_CLASS_BY_CODE.get(trk.irc_class)
            short_cls = cls_info["short_label"] if cls_info else trk.irc_class
            label = f"#{trk.track_id} {short_cls}"
            (tw, th), _ = cv2.getTextSize(label, cv2.FONT_HERSHEY_SIMPLEX, 0.48, 1)
            ly1 = max(46, y1 - th - 8)
            cv2.rectangle(canvas, (x1, ly1), (min(fw - 1, x1 + tw + 8), ly1 + th + 6), (20, 26, 36), -1)
            cv2.putText(
                canvas,
                label,
                (x1 + 4, ly1 + th + 2),
                cv2.FONT_HERSHEY_SIMPLEX,
                0.48,
                color,
                1,
                cv2.LINE_AA,
            )

        # 3. Top dark HUD bar with Total Veh / PCU / Video progress
        hud_h = 42
        overlay = canvas.copy()
        cv2.rectangle(overlay, (0, 0), (fw, hud_h), (18, 24, 34), thickness=-1)
        cv2.addWeighted(overlay, 0.80, canvas, 0.20, 0.0, canvas)

        frame_total_str = f"{raw_frames}" if raw_frames > 0 else "?"
        hud_left = f"Total Veh: {total_vehicles}  |  PCU: {total_pcu:.1f}"
        hud_right = f"Vid {video_index + 1}/{max(1, total_videos)}: {video_name[:26]}  |  F {frame_number}/{frame_total_str}  |  {processing_fps:.1f} fps"
        cv2.putText(canvas, hud_left, (12, 27), cv2.FONT_HERSHEY_SIMPLEX, 0.62, (110, 245, 190), 2, cv2.LINE_AA)
        cv2.putText(
            canvas,
            hud_right,
            (max(310, fw - 520), 27),
            cv2.FONT_HERSHEY_SIMPLEX,
            0.52,
            (225, 232, 242),
            1,
            cv2.LINE_AA,
        )

        ok, buf = cv2.imencode(".jpg", canvas, [cv2.IMWRITE_JPEG_QUALITY, 80])
        return bytes(buf.tobytes()) if ok else None

    def process_survey_sync(
        self,
        survey_id: str,
        max_frames: int | None = None,
        flush_interval_sec: float = 10.0,
        checkpoint_interval_frames: int = 100,
    ) -> dict[str, Any]:
        """Deterministic resumable video-processing loop used by background workers and tests."""
        survey = self.store.get_survey(survey_id)
        if not survey:
            raise ValueError(f"Survey not found: {survey_id}")

        video_paths: list[str] = list(survey.get("video_paths") or [])
        if not video_paths:
            self.store.update_survey_status(survey_id, "error", error="No video files configured.")
            raise RuntimeError("No video files configured for survey.")

        stride = max(1, int(survey.get("frame_stride") or 2))
        lines: list[dict[str, Any]] = list(survey.get("lines") or [])
        irc_standard = str(survey.get("irc_standard") or "IRC64_1990").strip().upper()
        pcu_field = _STANDARD_PCU_KEY.get(irc_standard, "pcu_irc64")
        start_dt = _parse_iso_timestamp(survey.get("start_time_iso"))
        up_label = str(survey.get("direction_up_label") or "Up (Dir A)")
        down_label = str(survey.get("direction_down_label") or "Down (Dir B)")

        start_video_idx = max(0, int(survey.get("checkpoint_video_index") or 0))
        start_frame_idx = max(0, int(survey.get("checkpoint_frame") or 0))
        total_frames_processed = max(0, int(survey.get("total_frames_processed") or 0))

        video_metas, total_frames_estimated = self._probe_videos(video_paths, stride)

        # Ensure pause/stop events exist even when invoked synchronously in tests
        with self._lock:
            pause_ev = self._pause_events.setdefault(survey_id, threading.Event())
            stop_ev = self._stop_events.setdefault(survey_id, threading.Event())
            # Clear stale flags when starting a fresh sync invocation directly
            if not self._is_running_locked(survey_id):
                pause_ev.clear()
                stop_ev.clear()

        # Already finished all videos?
        if start_video_idx >= len(video_paths):
            self.store.update_survey_status(survey_id, "completed", error=None)
            self.refresh_excel(survey_id)
            with self._lock:
                st = self._ensure_runtime_entry_locked(survey)
                st["status"] = "completed"
                st["progress_pct"] = 100.0
                st["eta_seconds"] = 0.0
                st["total_frames_estimated"] = total_frames_estimated
                return dict(st)

        # Seed running vehicle/PCU counters & max existing track_id per video from SQLite
        existing_crossings = self.store.get_all_crossings(survey_id)
        existing_metrics = compute_survey_metrics(existing_crossings, standard=irc_standard)
        running_total_vehicles = int(existing_metrics["total_vehicles"])
        running_total_pcu = float(existing_metrics["total_pcu"])

        max_track_by_video: dict[int, int] = {}
        for row in existing_crossings:
            v_i = int(row.get("video_index") or 0)
            t_i = int(row.get("track_id") or 0)
            if t_i > max_track_by_video.get(v_i, 0):
                max_track_by_video[v_i] = t_i

        crops_dir = self.data_dir / survey_id / "crops"
        crops_saved = len(list(crops_dir.glob("*.jpg"))) if crops_dir.is_dir() else 0

        # Initialize detector
        detector = VehicleDetector(
            model_name=str(survey.get("model_name") or "auto"),
            conf_threshold=0.30,
            custom_weights=survey.get("custom_weights"),
        )
        detector_backend = detector.info()["active_backend"]
        is_motion_backend = detector_backend.startswith("opencv_motion")

        self.store.update_survey_status(survey_id, "running", error=None)
        with self._lock:
            st = self._ensure_runtime_entry_locked(survey)
            st["status"] = "running"
            st["detector_backend"] = detector_backend
            st["total_videos"] = len(video_paths)
            st["total_frames_estimated"] = total_frames_estimated
            st["error"] = None

        run_start_mono = time.monotonic()
        last_flush_mono = run_start_mono
        last_preview_mono = 0.0
        frames_in_this_call = 0
        frames_since_checkpoint = 0
        processing_fps = float(survey.get("processing_fps") or 0.0)

        paused_early = False
        stopped_early = False

        for vi in range(start_video_idx, len(video_paths)):
            vmeta = video_metas[vi]
            video_path = vmeta["path"]
            video_name = vmeta["name"]
            video_fps = float(vmeta["fps"])
            raw_frames = int(vmeta["raw_frames"])
            prior_duration_sec = sum(float(m["duration_sec"]) for m in video_metas[:vi])

            cap = cv2.VideoCapture(video_path)
            if not cap.isOpened():
                err_msg = f"Failed to open video file: {video_path}"
                self.store.update_survey_status(survey_id, "error", error=err_msg)
                with self._lock:
                    st = self._ensure_runtime_entry_locked(survey)
                    st["status"] = "error"
                    st["error"] = err_msg
                raise RuntimeError(err_msg)

            detector.reset()
            tracker = MultiObjectTracker()
            tracker.set_next_track_id(max_track_by_video.get(vi, 0) + 1)

            resume_target = start_frame_idx if vi == start_video_idx else 0
            current_frame_num = 0

            try:
                if resume_target > 0:
                    # For OpenCV MOG2 resumes mid-video, seed background from frame 0 and warm up briefly
                    if is_motion_backend:
                        ok0, frame0 = cap.read()
                        if ok0 and frame0 is not None:
                            detector.detect(frame0)
                        warmup_start = max(1, resume_target - (4 * stride))
                        if warmup_start > 1:
                            cap.set(cv2.CAP_PROP_POS_FRAMES, float(warmup_start))
                        wf = warmup_start
                        while wf < resume_target:
                            ok_w, frame_w_img = cap.read()
                            if not ok_w or frame_w_img is None:
                                break
                            if (wf - warmup_start) % stride == 0:
                                fh_w, fw_w = frame_w_img.shape[:2]
                                dets_w = detector.detect(frame_w_img)
                                # Update tracker state during warmup so already-crossed tracks mark lines,
                                # without persisting duplicate crossings before resume_target.
                                tracker.update(dets_w, fw_w, fh_w, lines)
                            wf += 1
                        current_frame_num = wf
                    else:
                        cap.set(cv2.CAP_PROP_POS_FRAMES, float(resume_target))
                        current_frame_num = resume_target

                while True:
                    # Re-read lines dynamically only if needed? Keeping current survey lines for speed
                    ok, frame = cap.read()
                    if not ok or frame is None:
                        break

                    fn = current_frame_num
                    fh, fw = frame.shape[:2]
                    video_offset_sec = fn / video_fps
                    elapsed_video_sec = prior_duration_sec + video_offset_sec

                    detections = detector.detect(frame)
                    tracks, events = tracker.update(detections, fw, fh, lines)

                    for ev in events:
                        crop_path_str: str | None = None
                        if crops_saved < MAX_CROPS_PER_SURVEY:
                            crop_path_str = self._save_vehicle_crop(
                                frame=frame,
                                bbox=ev.bbox,
                                crops_dir=crops_dir,
                                video_index=vi,
                                frame_number=fn,
                                track_id=ev.track_id,
                            )
                            if crop_path_str:
                                crops_saved += 1

                        event_time_iso = (
                            start_dt + timedelta(seconds=elapsed_video_sec)
                        ).replace(microsecond=0).isoformat()

                        inserted_id = self.store.add_crossing(
                            survey_id=survey_id,
                            video_file=video_name,
                            video_index=vi,
                            frame_number=fn,
                            video_offset_sec=round(video_offset_sec, 3),
                            event_time_iso=event_time_iso,
                            track_id=ev.track_id,
                            line_name=ev.line_name,
                            direction=ev.direction,
                            irc_class=ev.irc_class,
                            raw_label=ev.raw_label,
                            confidence=ev.confidence,
                            crop_path=crop_path_str,
                        )
                        if inserted_id is not None:
                            running_total_vehicles += 1
                            cls_meta = IRC_CLASS_BY_CODE.get(ev.irc_class, IRC_CLASS_BY_CODE["CAR_JEEP"])
                            running_total_pcu += float(cls_meta.get(pcu_field, 1.0))

                    total_frames_processed += 1
                    frames_in_this_call += 1
                    frames_since_checkpoint += 1

                    now_mono = time.monotonic()
                    wall_elapsed = max(0.001, now_mono - run_start_mono)
                    processing_fps = frames_in_this_call / wall_elapsed

                    # Update preview JPEG throttled to ~6 FPS (and immediately on first frame or crossings)
                    if (
                        last_preview_mono == 0.0
                        or bool(events)
                        or (now_mono - last_preview_mono) >= (1.0 / 6.0)
                    ):
                        jpg = self._render_preview_jpeg(
                            frame=frame,
                            tracks=tracks,
                            lines=lines,
                            up_label=up_label,
                            down_label=down_label,
                            total_vehicles=running_total_vehicles,
                            total_pcu=running_total_pcu,
                            video_index=vi,
                            total_videos=len(video_paths),
                            video_name=video_name,
                            frame_number=fn,
                            raw_frames=raw_frames,
                            processing_fps=processing_fps,
                        )
                        if jpg is not None:
                            with self._lock:
                                self._latest_preview[survey_id] = jpg
                            last_preview_mono = now_mono

                    # Advance by stride using fast grab() for skipped frames
                    next_frame_num = fn + 1
                    eof_during_skip = False
                    for _ in range(stride - 1):
                        if not cap.grab():
                            eof_during_skip = True
                            break
                        next_frame_num += 1
                    current_frame_num = next_frame_num

                    # Update in-memory runtime stats
                    est_total = max(total_frames_estimated, total_frames_processed)
                    progress_pct = round(min(99.9, (total_frames_processed / float(max(1, est_total))) * 100.0), 2)
                    eta_sec = (
                        round(max(0, est_total - total_frames_processed) / processing_fps, 1)
                        if processing_fps > 0.0
                        else None
                    )
                    with self._lock:
                        st = self._ensure_runtime_entry_locked(survey)
                        st["current_video"] = video_name
                        st["video_index"] = vi
                        st["frame_number"] = fn
                        st["total_frames_processed"] = total_frames_processed
                        st["total_frames_estimated"] = est_total
                        st["progress_pct"] = progress_pct
                        st["processing_fps"] = round(processing_fps, 2)
                        st["eta_seconds"] = eta_sec
                        st["detector_backend"] = detector_backend

                    # Periodic checkpoint save
                    if frames_since_checkpoint >= max(1, int(checkpoint_interval_frames)):
                        self.store.save_checkpoint(
                            survey_id=survey_id,
                            video_index=vi,
                            frame_number=current_frame_num,
                            elapsed_video_sec=round(elapsed_video_sec, 3),
                            total_frames_processed=total_frames_processed,
                            total_frames_estimated=est_total,
                            fps=round(processing_fps, 2),
                        )
                        frames_since_checkpoint = 0

                    # Periodic atomic Excel flush
                    if flush_interval_sec > 0 and (now_mono - last_flush_mono) >= flush_interval_sec:
                        self.refresh_excel(survey_id)
                        last_flush_mono = now_mono

                    # Check stop / pause / max_frames interruption
                    if stop_ev.is_set():
                        stopped_early = True
                        self.store.save_checkpoint(
                            survey_id=survey_id,
                            video_index=vi,
                            frame_number=current_frame_num,
                            elapsed_video_sec=round(elapsed_video_sec, 3),
                            total_frames_processed=total_frames_processed,
                            total_frames_estimated=est_total,
                            fps=round(processing_fps, 2),
                        )
                        break

                    if pause_ev.is_set() or (max_frames is not None and frames_in_this_call >= int(max_frames)):
                        paused_early = True
                        self.store.save_checkpoint(
                            survey_id=survey_id,
                            video_index=vi,
                            frame_number=current_frame_num,
                            elapsed_video_sec=round(elapsed_video_sec, 3),
                            total_frames_processed=total_frames_processed,
                            total_frames_estimated=est_total,
                            fps=round(processing_fps, 2),
                        )
                        break

                    if eof_during_skip:
                        break
            finally:
                cap.release()

            if stopped_early or paused_early:
                break

            # Video vi completed cleanly — advance checkpoint to next video index
            next_vi = vi + 1
            completed_duration = sum(float(m["duration_sec"]) for m in video_metas[:next_vi])
            est_total = max(total_frames_estimated, total_frames_processed)
            self.store.save_checkpoint(
                survey_id=survey_id,
                video_index=next_vi,
                frame_number=0,
                elapsed_video_sec=round(completed_duration, 3),
                total_frames_processed=total_frames_processed,
                total_frames_estimated=est_total,
                fps=round(processing_fps, 2),
            )
            frames_since_checkpoint = 0

        # Finalize status + flush Excel on pause, stop, or full completion
        if stopped_early:
            self.store.update_survey_status(survey_id, "stopped", error=None)
            self.refresh_excel(survey_id)
            with self._lock:
                st = self._ensure_runtime_entry_locked(survey)
                st["status"] = "stopped"
                return dict(st)

        if paused_early:
            self.store.update_survey_status(survey_id, "paused", error=None)
            self.refresh_excel(survey_id)
            with self._lock:
                st = self._ensure_runtime_entry_locked(survey)
                st["status"] = "paused"
                return dict(st)

        self.store.update_survey_status(survey_id, "completed", error=None)
        self.refresh_excel(survey_id)
        with self._lock:
            st = self._ensure_runtime_entry_locked(survey)
            st["status"] = "completed"
            st["video_index"] = len(video_paths)
            st["frame_number"] = 0
            st["total_frames_processed"] = total_frames_processed
            st["total_frames_estimated"] = max(total_frames_estimated, total_frames_processed)
            st["progress_pct"] = 100.0
            st["eta_seconds"] = 0.0
            st["processing_fps"] = round(processing_fps, 2)
            st["detector_backend"] = detector_backend
            return dict(st)
