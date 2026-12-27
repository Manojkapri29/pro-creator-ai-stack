"""Unit tests for Indian IRC standards, SQLite WAL storage, and formula-driven Excel exporter."""
from __future__ import annotations

from pathlib import Path

import openpyxl
import pytest

from backend.excel_exporter import export_irc_excel
from backend.irc_standards import (
    IRC_CLASS_CODES,
    IRC_CLASSES,
    compute_survey_metrics,
    get_pcu_map,
    map_detection_to_irc,
)
from backend.storage import SurveyStore


def test_irc_standards_classes_and_pcu_tables():
    assert len(IRC_CLASSES) == 15
    assert "2W" in IRC_CLASS_CODES
    assert "3W_AUTO" in IRC_CLASS_CODES
    assert "MAV" in IRC_CLASS_CODES
    assert "TRACTOR_TRAILER" in IRC_CLASS_CODES

    pcu64 = get_pcu_map("IRC64_1990")
    assert pcu64["2W"] == 0.5
    assert pcu64["3W_AUTO"] == 1.0
    assert pcu64["CAR_JEEP"] == 1.0
    assert pcu64["LCV"] == 1.5
    assert pcu64["BUS"] == 3.0
    assert pcu64["MAV"] == 4.5

    pcu106_10 = get_pcu_map("IRC106_1990_10PCT")
    assert pcu106_10["2W"] == 0.75
    assert pcu106_10["3W_AUTO"] == 2.0
    assert pcu106_10["BUS"] == 3.7


def test_map_detection_to_irc_indian_coco_and_motion_labels():
    assert map_detection_to_irc("autorickshaw", 80, 90, 1280, 720) == "3W_AUTO"
    assert map_detection_to_irc("e-rickshaw", 80, 90, 1280, 720) == "E_RICKSHAW"
    assert map_detection_to_irc("motorcycle", 40, 60, 1280, 720) == "2W"
    assert map_detection_to_irc("bicycle", 35, 55, 1280, 720) == "BICYCLE"
    assert map_detection_to_irc("car", 120, 90, 1280, 720) == "CAR_JEEP"
    assert map_detection_to_irc("truck", 90, 80, 1280, 720) == "LCV"
    assert map_detection_to_irc("truck", 420, 260, 1280, 720) == "TRUCK_3A"
    assert map_detection_to_irc("truck", 560, 240, 1280, 720) == "MAV"
    assert map_detection_to_irc("motion_small", 40, 40, 960, 540) == "2W"
    assert map_detection_to_irc("motion_medium", 90, 60, 960, 540) == "CAR_JEEP"


def test_storage_dedupe_checkpoint_and_qc_reclassify(tmp_path: Path):
    store = SurveyStore(tmp_path / "test.sqlite3")
    survey = store.create_survey(
        name="NH-27 Survey",
        location="Guwahati Km 142",
        irc_standard="IRC64_1990",
        video_paths=["/tmp/clip1.mp4", "/tmp/clip2.mp4"],
        start_time_iso="2026-12-27T08:00:00+00:00",
        output_dir=str(tmp_path / "exports"),
    )
    sid = survey["id"]
    assert len(survey["lines"]) == 1

    # Add crossing + duplicate crossing (simulating crash & resume on same frame/track)
    row_id = store.add_crossing(
        survey_id=sid,
        video_file="clip1.mp4",
        video_index=0,
        frame_number=100,
        video_offset_sec=10.0,
        event_time_iso="2026-12-27T08:00:10+00:00",
        track_id=7,
        line_name="Main Screenline",
        direction="UP",
        irc_class="CAR_JEEP",
        raw_label="car",
        confidence=0.91,
    )
    dup_id = store.add_crossing(
        survey_id=sid,
        video_file="clip1.mp4",
        video_index=0,
        frame_number=100,
        video_offset_sec=10.0,
        event_time_iso="2026-12-27T08:00:10+00:00",
        track_id=7,
        line_name="Main Screenline",
        direction="UP",
        irc_class="CAR_JEEP",
        raw_label="car",
        confidence=0.91,
    )
    assert row_id is not None
    assert dup_id is None
    assert len(store.get_all_crossings(sid)) == 1

    # QC re-tag preserves original_class and sets qc_verified=1
    updated = store.update_crossing_class(sid, row_id, "LCV")
    assert updated["irc_class"] == "LCV"
    assert updated["original_class"] == "CAR_JEEP"
    assert updated["qc_verified"] == 1

    with pytest.raises(ValueError):
        store.update_crossing_class(sid, row_id, "INVALID_CLASS")

    store.save_checkpoint(sid, 1, 450, 3630.0, 2000, 10000, 24.5)
    reloaded = store.get_survey(sid)
    assert reloaded["checkpoint_video_index"] == 1
    assert reloaded["checkpoint_frame"] == 450


def test_metrics_and_formula_driven_irc_excel(tmp_path: Path):
    store = SurveyStore(tmp_path / "excel.sqlite3")
    survey = store.create_survey(
        name="NH-27 7-Day TVC",
        location="Km 142+500",
        irc_standard="IRC64_1990",
        video_paths=["/tmp/hour1.mp4"],
        start_time_iso="2026-12-27T08:00:00+00:00",
        output_dir=str(tmp_path / "exports"),
    )
    sid = survey["id"]
    sample_events = [
        (1, "2026-12-27T08:05:00+00:00", "UP", "2W"),
        (2, "2026-12-27T08:06:00+00:00", "UP", "CAR_JEEP"),
        (3, "2026-12-27T08:07:00+00:00", "DOWN", "BUS"),
        (4, "2026-12-27T08:20:00+00:00", "DOWN", "MAV"),
    ]
    for tid, ts, direction, cls in sample_events:
        store.add_crossing(
            survey_id=sid,
            video_file="hour1.mp4",
            video_index=0,
            frame_number=tid * 10,
            video_offset_sec=float(tid * 10),
            event_time_iso=ts,
            track_id=tid,
            line_name="Main Screenline",
            direction=direction,
            irc_class=cls,
            raw_label=cls.lower(),
            confidence=0.88,
        )

    crossings = store.get_all_crossings(sid)
    metrics = compute_survey_metrics(crossings, standard="IRC64_1990")
    assert metrics["total_vehicles"] == 4
    assert metrics["total_pcu"] == pytest.approx(0.5 + 1.0 + 3.0 + 4.5)
    assert metrics["hcv_count"] == 2
    assert len(metrics["intervals_15m"]) == 2
    assert metrics["peak_hour"]["vehicles"] == 4
    assert metrics["peak_hour"]["phf"] == pytest.approx(4 / (4 * 3), rel=1e-2)

    out_xlsx = export_irc_excel(survey, crossings, tmp_path / "live_report.xlsx")
    assert out_xlsx.is_file()
    wb = openpyxl.load_workbook(out_xlsx, data_only=False)
    assert wb.sheetnames == [
        "Summary_ADT_PCU",
        "15Min_Direction_Up",
        "15Min_Direction_Down",
        "Hourly_Combined_PCU",
        "PCU_Factors_Ref",
        "Raw_Crossings_Log",
    ]
    # Verify real formulas exist (not hardcoded totals)
    up_ws = wb["15Min_Direction_Up"]
    assert str(up_ws["B3"].value).startswith("=PCU_Factors_Ref!")
    assert "SUMPRODUCT" in str(up_ws["R5"].value)
    assert "SUM(" in str(up_ws["Q5"].value)

    summary_ws = wb["Summary_ADT_PCU"]
    formulas = [
        str(cell.value)
        for row in summary_ws.iter_rows()
        for cell in row
        if isinstance(cell.value, str) and cell.value.startswith("=")
    ]
    assert len(formulas) >= 40, "Summary sheet should contain live PCU and SUM formulas"

    raw_ws = wb["Raw_Crossings_Log"]
    assert raw_ws.max_row == 5  # 1 header + 4 crossings
