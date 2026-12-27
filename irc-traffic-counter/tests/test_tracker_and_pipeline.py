"""End-to-end tests for tracker geometry, synthetic traffic video processing, and crash/resume safety."""
from __future__ import annotations

from pathlib import Path

from backend.pipeline import SurveyRunnerManager, discover_videos, generate_synthetic_traffic_video
from backend.storage import SurveyStore
from backend.tracker import check_line_crossing


def test_check_line_crossing_up_down_and_flip():
    p1 = (100.0, 270.0)
    p2 = (860.0, 270.0)
    assert check_line_crossing((300.0, 310.0), (300.0, 230.0), p1, p2, flip_direction=False) == "UP"
    assert check_line_crossing((300.0, 230.0), (300.0, 310.0), p1, p2, flip_direction=False) == "DOWN"
    assert check_line_crossing((300.0, 310.0), (300.0, 230.0), p1, p2, flip_direction=True) == "DOWN"
    assert check_line_crossing((300.0, 100.0), (300.0, 150.0), p1, p2, flip_direction=False) is None


def test_end_to_end_synthetic_highway_video_and_crash_resume(tmp_path: Path):
    vid_dir = tmp_path / "cctv_clips"
    vid_dir.mkdir()
    clip1 = generate_synthetic_traffic_video(vid_dir / "cam1_hr01.mp4", duration_sec=6, fps=15, width=960, height=540)
    assert clip1.is_file()
    assert discover_videos([str(vid_dir)]) == [str(clip1)]

    store = SurveyStore(tmp_path / "db.sqlite3")
    runner = SurveyRunnerManager(store=store, data_dir=tmp_path / "data")
    survey = store.create_survey(
        name="Synthetic Highway Resume Test",
        location="NH-27 Test",
        irc_standard="IRC64_1990",
        video_paths=[str(clip1)],
        start_time_iso="2026-12-27T09:00:00+00:00",
        model_name="opencv_motion",
        frame_stride=1,
        output_dir=str(tmp_path / "exports"),
    )
    sid = survey["id"]

    # First run: stop midway after 40 frames (simulating pause/crash in a 100-hr job)
    mid_state = runner.process_survey_sync(sid, max_frames=40, flush_interval_sec=0.1, checkpoint_interval_frames=20)
    assert mid_state["status"] == "paused"
    reloaded_mid = store.get_survey(sid)
    assert reloaded_mid["checkpoint_frame"] >= 40

    # Resume to completion from exact saved checkpoint
    end_state = runner.process_survey_sync(sid, max_frames=None, flush_interval_sec=0.1, checkpoint_interval_frames=20)
    assert end_state["status"] == "completed"
    assert end_state["progress_pct"] >= 99.0

    crossings = store.get_all_crossings(sid)
    assert len(crossings) >= 3, f"Expected multiple detected synthetic vehicles crossing line, got {len(crossings)}"
    directions = {c["direction"] for c in crossings}
    assert "UP" in directions or "DOWN" in directions

    excel_path = runner.get_excel_path(sid)
    assert excel_path.is_file()
    assert runner.get_latest_preview_jpeg(sid) is not None
