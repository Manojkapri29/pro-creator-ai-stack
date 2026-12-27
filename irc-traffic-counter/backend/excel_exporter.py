"""Formula-driven 6-sheet IRC traffic survey Excel exporter using openpyxl."""

from __future__ import annotations

import os
from pathlib import Path
from typing import Any

from openpyxl import Workbook
from openpyxl.styles import Alignment, Border, Font, PatternFill, Side
from openpyxl.utils import get_column_letter
from openpyxl.worksheet.worksheet import Worksheet

from .irc_standards import (
    IRC_CLASSES,
    IRC_STANDARDS,
    compute_survey_metrics,
    get_pcu_map,
)

# Palette & reusable styles (corporate traffic engineering report aesthetic)
_NAVY_FILL = PatternFill("solid", fgColor="1B365D")
_SLATE_FILL = PatternFill("solid", fgColor="2C5282")
_ICE_FILL = PatternFill("solid", fgColor="EBF4FF")
_SUBHEADER_FILL = PatternFill("solid", fgColor="D9E6F2")
_ZEBRA_FILL = PatternFill("solid", fgColor="F8FAFC")
_WHITE_FILL = PatternFill("solid", fgColor="FFFFFF")
_TOTAL_FILL = PatternFill("solid", fgColor="E2E8F0")
_EDITABLE_FILL = PatternFill("solid", fgColor="FEFCE8")
_PEAK_FILL = PatternFill("solid", fgColor="FEF3C7")

_FONT_FAMILY = "Calibri"
_TITLE_FONT = Font(name=_FONT_FAMILY, size=14, bold=True, color="FFFFFF")
_SUBTITLE_FONT = Font(name=_FONT_FAMILY, size=10, italic=True, color="1E293B")
_HEADER_FONT = Font(name=_FONT_FAMILY, size=10, bold=True, color="FFFFFF")
_META_LABEL_FONT = Font(name=_FONT_FAMILY, size=10, bold=True, color="1B365D")
_META_VAL_FONT = Font(name=_FONT_FAMILY, size=10, bold=False, color="0F172A")
_KPI_LABEL_FONT = Font(name=_FONT_FAMILY, size=9, bold=True, color="1E3A5F")
_KPI_VAL_FONT = Font(name=_FONT_FAMILY, size=12, bold=True, color="0F172A")
_BODY_FONT = Font(name=_FONT_FAMILY, size=10, color="0F172A")
_BODY_BOLD_FONT = Font(name=_FONT_FAMILY, size=10, bold=True, color="0F172A")
_EDITABLE_FONT = Font(name=_FONT_FAMILY, size=10, bold=True, color="1D4ED8")
_TOTAL_FONT = Font(name=_FONT_FAMILY, size=10, bold=True, color="0F172A")
_PCU_ROW_FONT = Font(name=_FONT_FAMILY, size=9, bold=True, color="1D4ED8")

_THIN_SIDE = Side(border_style="thin", color="CBD5E1")
_DARK_SIDE = Side(border_style="thin", color="475569")
_DOUBLE_SIDE = Side(border_style="double", color="1B365D")

_GRID_BORDER = Border(left=_THIN_SIDE, right=_THIN_SIDE, top=_THIN_SIDE, bottom=_THIN_SIDE)
_HEADER_BORDER = Border(left=_THIN_SIDE, right=_THIN_SIDE, top=_DARK_SIDE, bottom=_DARK_SIDE)
_TOTAL_BORDER = Border(left=_THIN_SIDE, right=_THIN_SIDE, top=_DARK_SIDE, bottom=_DOUBLE_SIDE)

_ALIGN_LEFT = Alignment(horizontal="left", vertical="center", wrap_text=False)
_ALIGN_CENTER = Alignment(horizontal="center", vertical="center", wrap_text=True)
_ALIGN_RIGHT = Alignment(horizontal="right", vertical="center", wrap_text=False)

_FMT_INT = "#,##0"
_FMT_DEC = "#,##0.00"
_FMT_PCT = "0.0%"
_FMT_FACTOR = "0.00"
_FMT_PHF = "0.000"


def _style_range(
    ws: Worksheet,
    min_col: int,
    min_row: int,
    max_col: int,
    max_row: int,
    *,
    font: Font | None = None,
    fill: PatternFill | None = None,
    border: Border | None = None,
    alignment: Alignment | None = None,
) -> None:
    for r in range(min_row, max_row + 1):
        for c in range(min_col, max_col + 1):
            cell = ws.cell(row=r, column=c)
            if font is not None:
                cell.font = font
            if fill is not None:
                cell.fill = fill
            if border is not None:
                cell.border = border
            if alignment is not None:
                cell.alignment = alignment


def _configure_print(ws: Worksheet, landscape: bool = True) -> None:
    ws.views.sheetView[0].showGridLines = True
    ws.page_setup.orientation = ws.ORIENTATION_LANDSCAPE if landscape else ws.ORIENTATION_PORTRAIT
    ws.page_setup.paperSize = ws.PAPERSIZE_A4
    ws.sheet_properties.pageSetUpPr.fitToPage = True
    ws.page_setup.fitToWidth = 1
    ws.page_setup.fitToHeight = 0


def _set_col_widths(ws: Worksheet, widths: dict[int, float]) -> None:
    for col_idx, width in widths.items():
        ws.column_dimensions[get_column_letter(col_idx)].width = width


def _build_pcu_ref_sheet(ws: Worksheet, standard: str) -> None:
    pcu_map = get_pcu_map(standard)
    headers = [
        "IRC Code",
        "Vehicle Category",
        "Active PCU Factor",
        "IRC:64-1990 (Rural)",
        "IRC:106-1990 (Urban <=5%)",
        "IRC:106-1990 (Urban >=10%)",
        "Commercial",
        "Heavy (HCV)",
    ]
    ws.row_dimensions[1].height = 28
    for col_idx, text in enumerate(headers, start=1):
        cell = ws.cell(row=1, column=col_idx, value=text)
        cell.font = _HEADER_FONT
        cell.fill = _NAVY_FILL
        cell.alignment = _ALIGN_CENTER
        cell.border = _HEADER_BORDER

    for idx, cls in enumerate(IRC_CLASSES, start=2):
        ws.row_dimensions[idx].height = 20
        row_fill = _ZEBRA_FILL if idx % 2 == 1 else _WHITE_FILL
        values = [
            cls["code"],
            cls["label"],
            pcu_map[cls["code"]],
            float(cls["pcu_irc64"]),
            float(cls["pcu_irc106_5"]),
            float(cls["pcu_irc106_10"]),
            "Yes" if cls["commercial"] else "No",
            "Yes" if cls["heavy"] else "No",
        ]
        for col_idx, val in enumerate(values, start=1):
            cell = ws.cell(row=idx, column=col_idx, value=val)
            cell.border = _GRID_BORDER
            if col_idx == 3:
                cell.fill = _EDITABLE_FILL
                cell.font = _EDITABLE_FONT
                cell.alignment = _ALIGN_RIGHT
                cell.number_format = _FMT_FACTOR
            elif col_idx in (4, 5, 6):
                cell.fill = row_fill
                cell.font = _BODY_FONT
                cell.alignment = _ALIGN_RIGHT
                cell.number_format = _FMT_FACTOR
            elif col_idx in (1, 7, 8):
                cell.fill = row_fill
                cell.font = _BODY_BOLD_FONT if col_idx == 1 else _BODY_FONT
                cell.alignment = _ALIGN_CENTER
            else:
                cell.fill = row_fill
                cell.font = _BODY_FONT
                cell.alignment = _ALIGN_LEFT

    note_row = len(IRC_CLASSES) + 3
    ws.merge_cells(start_row=note_row, start_column=1, end_row=note_row, end_column=8)
    note_cell = ws.cell(
        row=note_row,
        column=1,
        value=(
            f"Active Standard: {standard}. Column C (shaded yellow) is live-linked to Summary_ADT_PCU, "
            "15Min_Direction_Up, and 15Min_Direction_Down — edit any factor here to recalculate PCU workbook-wide."
        ),
    )
    note_cell.font = _SUBTITLE_FONT
    note_cell.fill = _ICE_FILL
    note_cell.alignment = _ALIGN_LEFT
    ws.row_dimensions[note_row].height = 22

    ws.freeze_panes = "A2"
    _set_col_widths(ws, {1: 18, 2: 38, 3: 18, 4: 20, 5: 24, 6: 25, 7: 13, 8: 13})
    _configure_print(ws, landscape=True)


def _build_15min_sheet(
    ws: Worksheet,
    survey: dict[str, Any],
    metrics: dict[str, Any],
    direction: str,
) -> int:
    """Build 15Min_Direction_Up or 15Min_Direction_Down sheet. Returns the row index of the bottom TOTAL row."""
    is_up = direction.upper() == "UP"
    dir_label = (
        survey.get("direction_up_label", "Up (Dir A)")
        if is_up
        else survey.get("direction_down_label", "Down (Dir B)")
    )
    counts_key = "up_counts" if is_up else "down_counts"
    std_code = metrics["standard"]

    # Row 1: Title banner
    ws.merge_cells("A1:R1")
    ws["A1"] = f"15-MINUTE CLASSIFIED TRAFFIC COUNT — {'UP' if is_up else 'DOWN'} DIRECTION ({dir_label})"
    ws["A1"].font = _TITLE_FONT
    ws["A1"].fill = _NAVY_FILL
    ws["A1"].alignment = _ALIGN_LEFT
    ws.row_dimensions[1].height = 30

    # Row 2: Subtitle
    ws.merge_cells("A2:R2")
    ws["A2"] = (
        f"Survey: {survey.get('name', 'Traffic Survey')}  |  "
        f"Location: {survey.get('location', '-')}  |  Standard: {std_code}"
    )
    ws["A2"].font = _SUBTITLE_FONT
    ws["A2"].fill = _ICE_FILL
    ws["A2"].alignment = _ALIGN_LEFT
    ws.row_dimensions[2].height = 20

    # Row 3: Live PCU factor links (=PCU_Factors_Ref!C2..C16 across columns B..P)
    ws.row_dimensions[3].height = 20
    ws.cell(row=3, column=1, value="PCU Factor").font = _META_LABEL_FONT
    ws.cell(row=3, column=1).fill = _SUBHEADER_FILL
    ws.cell(row=3, column=1).alignment = _ALIGN_CENTER
    ws.cell(row=3, column=1).border = _GRID_BORDER

    for idx in range(len(IRC_CLASSES)):
        col_idx = 2 + idx  # B..P
        ref_row = 2 + idx  # C2..C16
        cell = ws.cell(row=3, column=col_idx, value=f"=PCU_Factors_Ref!C{ref_row}")
        cell.font = _PCU_ROW_FONT
        cell.fill = _EDITABLE_FILL
        cell.alignment = _ALIGN_RIGHT
        cell.number_format = _FMT_FACTOR
        cell.border = _GRID_BORDER

    for col_idx in (17, 18):
        c = ws.cell(row=3, column=col_idx, value="")
        c.fill = _SUBHEADER_FILL
        c.border = _GRID_BORDER

    # Row 4: Column headers
    ws.row_dimensions[4].height = 28
    headers = ["15-Min Interval"] + [cls["short_label"] for cls in IRC_CLASSES] + ["Total Veh", "Total PCU"]
    for col_idx, text in enumerate(headers, start=1):
        cell = ws.cell(row=4, column=col_idx, value=text)
        cell.font = _HEADER_FONT
        cell.fill = _SLATE_FILL
        cell.alignment = _ALIGN_CENTER
        cell.border = _HEADER_BORDER

    # Row 5+: 15-min interval rows
    intervals = metrics.get("intervals_15m", [])
    start_row = 5
    if intervals:
        for offset, interval in enumerate(intervals):
            r = start_row + offset
            ws.row_dimensions[r].height = 19
            row_fill = _ZEBRA_FILL if offset % 2 == 1 else _WHITE_FILL

            lbl_cell = ws.cell(row=r, column=1, value=interval["bucket_label"])
            lbl_cell.font = _BODY_BOLD_FONT
            lbl_cell.fill = row_fill
            lbl_cell.alignment = _ALIGN_CENTER
            lbl_cell.border = _GRID_BORDER

            counts = interval[counts_key]
            for idx, cls in enumerate(IRC_CLASSES):
                col_idx = 2 + idx
                val_cell = ws.cell(row=r, column=col_idx, value=int(counts.get(cls["code"], 0)))
                val_cell.font = _BODY_FONT
                val_cell.fill = row_fill
                val_cell.alignment = _ALIGN_RIGHT
                val_cell.number_format = _FMT_INT
                val_cell.border = _GRID_BORDER

            veh_cell = ws.cell(row=r, column=17, value=f"=SUM(B{r}:P{r})")
            veh_cell.font = _BODY_BOLD_FONT
            veh_cell.fill = row_fill
            veh_cell.alignment = _ALIGN_RIGHT
            veh_cell.number_format = _FMT_INT
            veh_cell.border = _GRID_BORDER

            pcu_cell = ws.cell(row=r, column=18, value=f"=SUMPRODUCT(B{r}:P{r},$B$3:$P$3)")
            pcu_cell.font = _BODY_BOLD_FONT
            pcu_cell.fill = row_fill
            pcu_cell.alignment = _ALIGN_RIGHT
            pcu_cell.number_format = _FMT_DEC
            pcu_cell.border = _GRID_BORDER

        last_data_row = start_row + len(intervals) - 1
    else:
        r = start_row
        ws.row_dimensions[r].height = 19
        lbl_cell = ws.cell(row=r, column=1, value="No intervals recorded")
        lbl_cell.font = _SUBTITLE_FONT
        lbl_cell.alignment = _ALIGN_CENTER
        lbl_cell.border = _GRID_BORDER
        for col_idx in range(2, 17):
            c = ws.cell(row=r, column=col_idx, value=0)
            c.font = _BODY_FONT
            c.alignment = _ALIGN_RIGHT
            c.number_format = _FMT_INT
            c.border = _GRID_BORDER
        c17 = ws.cell(row=r, column=17, value=f"=SUM(B{r}:P{r})")
        c17.font = _BODY_BOLD_FONT
        c17.alignment = _ALIGN_RIGHT
        c17.number_format = _FMT_INT
        c17.border = _GRID_BORDER
        c18 = ws.cell(row=r, column=18, value=f"=SUMPRODUCT(B{r}:P{r},$B$3:$P$3)")
        c18.font = _BODY_BOLD_FONT
        c18.alignment = _ALIGN_RIGHT
        c18.number_format = _FMT_DEC
        c18.border = _GRID_BORDER
        last_data_row = r

    # Bottom TOTAL row
    total_row = last_data_row + 1
    ws.row_dimensions[total_row].height = 22
    t_lbl = ws.cell(row=total_row, column=1, value="TOTAL")
    t_lbl.font = _TOTAL_FONT
    t_lbl.fill = _TOTAL_FILL
    t_lbl.alignment = _ALIGN_CENTER
    t_lbl.border = _TOTAL_BORDER

    for col_idx in range(2, 19):
        col_let = get_column_letter(col_idx)
        t_cell = ws.cell(row=total_row, column=col_idx, value=f"=SUM({col_let}{start_row}:{col_let}{last_data_row})")
        t_cell.font = _TOTAL_FONT
        t_cell.fill = _TOTAL_FILL
        t_cell.alignment = _ALIGN_RIGHT
        t_cell.number_format = _FMT_DEC if col_idx == 18 else _FMT_INT
        t_cell.border = _TOTAL_BORDER

    ws.freeze_panes = "B5"
    widths = {1: 20, 17: 12, 18: 13}
    for col_idx in range(2, 17):
        widths[col_idx] = 10
    _set_col_widths(ws, widths)
    _configure_print(ws, landscape=True)
    return total_row


def _build_hourly_sheet(ws: Worksheet, survey: dict[str, Any], metrics: dict[str, Any]) -> None:
    up_label = survey.get("direction_up_label", "Up (Dir A)")
    down_label = survey.get("direction_down_label", "Down (Dir B)")
    peak_label = metrics["peak_hour"]["hour_label"]

    ws.merge_cells("A1:H1")
    ws["A1"] = "HOURLY COMBINED TRAFFIC VOLUME & PCU SUMMARY"
    ws["A1"].font = _TITLE_FONT
    ws["A1"].fill = _NAVY_FILL
    ws["A1"].alignment = _ALIGN_LEFT
    ws.row_dimensions[1].height = 30

    ws.merge_cells("A2:H2")
    ws["A2"] = (
        f"Survey: {survey.get('name', 'Traffic Survey')}  |  "
        f"Location: {survey.get('location', '-')}  |  "
        f"Peak Hour: {peak_label} (PHF: {metrics['peak_hour']['phf']:.3f})"
    )
    ws["A2"].font = _SUBTITLE_FONT
    ws["A2"].fill = _ICE_FILL
    ws["A2"].alignment = _ALIGN_LEFT
    ws.row_dimensions[2].height = 20

    headers = [
        "Hour",
        f"Up Veh ({up_label})",
        f"Down Veh ({down_label})",
        "Total Veh",
        "Up PCU",
        "Down PCU",
        "Total PCU",
        "HCV %",
    ]
    ws.row_dimensions[3].height = 28
    for col_idx, text in enumerate(headers, start=1):
        cell = ws.cell(row=3, column=col_idx, value=text)
        cell.font = _HEADER_FONT
        cell.fill = _SLATE_FILL
        cell.alignment = _ALIGN_CENTER
        cell.border = _HEADER_BORDER

    hourly = metrics.get("hourly", [])
    start_row = 4
    if hourly:
        for offset, hr in enumerate(hourly):
            r = start_row + offset
            ws.row_dimensions[r].height = 20
            is_peak = hr["hour_label"] == peak_label and hr["total_vehicles"] > 0
            row_fill = _PEAK_FILL if is_peak else (_ZEBRA_FILL if offset % 2 == 1 else _WHITE_FILL)

            values = [
                hr["hour_label"],
                int(hr["up_vehicles"]),
                int(hr["down_vehicles"]),
                f"=B{r}+C{r}",
                float(hr["up_pcu"]),
                float(hr["down_pcu"]),
                f"=E{r}+F{r}",
                float(hr["hcv_pct"]) / 100.0,
            ]
            for col_idx, val in enumerate(values, start=1):
                cell = ws.cell(row=r, column=col_idx, value=val)
                cell.fill = row_fill
                cell.border = _GRID_BORDER
                cell.font = _BODY_BOLD_FONT if (is_peak or col_idx in (1, 4, 7)) else _BODY_FONT
                if col_idx == 1:
                    cell.alignment = _ALIGN_CENTER
                else:
                    cell.alignment = _ALIGN_RIGHT
                    if col_idx in (2, 3, 4):
                        cell.number_format = _FMT_INT
                    elif col_idx in (5, 6, 7):
                        cell.number_format = _FMT_DEC
                    else:
                        cell.number_format = _FMT_PCT
        last_data_row = start_row + len(hourly) - 1
    else:
        r = start_row
        ws.row_dimensions[r].height = 20
        defaults = ["No hourly data", 0, 0, f"=B{r}+C{r}", 0.0, 0.0, f"=E{r}+F{r}", 0.0]
        for col_idx, val in enumerate(defaults, start=1):
            cell = ws.cell(row=r, column=col_idx, value=val)
            cell.border = _GRID_BORDER
            cell.font = _SUBTITLE_FONT if col_idx == 1 else _BODY_FONT
            cell.alignment = _ALIGN_CENTER if col_idx == 1 else _ALIGN_RIGHT
            if col_idx in (2, 3, 4):
                cell.number_format = _FMT_INT
            elif col_idx in (5, 6, 7):
                cell.number_format = _FMT_DEC
            elif col_idx == 8:
                cell.number_format = _FMT_PCT
        last_data_row = r

    total_row = last_data_row + 1
    ws.row_dimensions[total_row].height = 22
    t_lbl = ws.cell(row=total_row, column=1, value="TOTAL")
    t_lbl.font = _TOTAL_FONT
    t_lbl.fill = _TOTAL_FILL
    t_lbl.alignment = _ALIGN_CENTER
    t_lbl.border = _TOTAL_BORDER

    for col_idx in range(2, 8):
        col_let = get_column_letter(col_idx)
        c = ws.cell(row=total_row, column=col_idx, value=f"=SUM({col_let}{start_row}:{col_let}{last_data_row})")
        c.font = _TOTAL_FONT
        c.fill = _TOTAL_FILL
        c.alignment = _ALIGN_RIGHT
        c.number_format = _FMT_INT if col_idx <= 4 else _FMT_DEC
        c.border = _TOTAL_BORDER

    hcv_total_cell = ws.cell(row=total_row, column=8, value=float(metrics["hcv_pct"]) / 100.0)
    hcv_total_cell.font = _TOTAL_FONT
    hcv_total_cell.fill = _TOTAL_FILL
    hcv_total_cell.alignment = _ALIGN_RIGHT
    hcv_total_cell.number_format = _FMT_PCT
    hcv_total_cell.border = _TOTAL_BORDER

    ws.freeze_panes = "A4"
    _set_col_widths(ws, {1: 22, 2: 18, 3: 18, 4: 14, 5: 14, 6: 14, 7: 14, 8: 12})
    _configure_print(ws, landscape=True)


def _build_summary_sheet(
    ws: Worksheet,
    survey: dict[str, Any],
    metrics: dict[str, Any],
    up_total_row: int,
    down_total_row: int,
) -> None:
    std_code = metrics["standard"]
    std_info = IRC_STANDARDS.get(std_code, IRC_STANDARDS["IRC64_1990"])
    up_label = survey.get("direction_up_label", "Up (Dir A)")
    down_label = survey.get("direction_down_label", "Down (Dir B)")
    video_paths = survey.get("video_paths") or []

    # Row 1: Title Banner
    ws.merge_cells("A1:H1")
    ws["A1"] = "IRC CLASSIFIED TRAFFIC VOLUME & PCU SUMMARY REPORT"
    ws["A1"].font = _TITLE_FONT
    ws["A1"].fill = _NAVY_FILL
    ws["A1"].alignment = _ALIGN_LEFT
    ws.row_dimensions[1].height = 32

    # Rows 2..4: Survey Metadata block
    meta_rows = [
        ("Survey Name:", survey.get("name", "Untitled Survey"), "IRC Standard:", std_info["name"]),
        ("Location:", survey.get("location", "-"), "Start Time:", survey.get("start_time_iso", "-")),
        (
            "Directions:",
            f"Up: {up_label}  |  Down: {down_label}",
            "Status / Videos:",
            f"{str(survey.get('status', 'completed')).upper()} ({len(video_paths)} video file(s))",
        ),
    ]
    for r_idx, (l1, v1, l2, v2) in enumerate(meta_rows, start=2):
        ws.row_dimensions[r_idx].height = 20
        ws.merge_cells(start_row=r_idx, start_column=2, end_row=r_idx, end_column=4)
        ws.merge_cells(start_row=r_idx, start_column=6, end_row=r_idx, end_column=8)

        c_l1 = ws.cell(row=r_idx, column=1, value=l1)
        c_v1 = ws.cell(row=r_idx, column=2, value=v1)
        c_l2 = ws.cell(row=r_idx, column=5, value=l2)
        c_v2 = ws.cell(row=r_idx, column=6, value=v2)

        c_l1.font = _META_LABEL_FONT
        c_l2.font = _META_LABEL_FONT
        c_v1.font = _META_VAL_FONT
        c_v2.font = _META_VAL_FONT

        _style_range(ws, 1, r_idx, 8, r_idx, fill=_ZEBRA_FILL, border=_GRID_BORDER, alignment=_ALIGN_LEFT)
        c_l1.fill = _ICE_FILL
        c_l2.fill = _ICE_FILL

    # Rows 5..6: KPI Strip
    kpi_headers = [
        "Total Vehicles",
        "Total PCU",
        "ADT (Vehicles)",
        "ADT (PCU)",
        "Peak Hour",
        "Peak Hour PCU",
        "Peak Hour Factor",
        "HCV Share (%)",
    ]
    ws.row_dimensions[5].height = 20
    ws.row_dimensions[6].height = 26
    for col_idx, label in enumerate(kpi_headers, start=1):
        hc = ws.cell(row=5, column=col_idx, value=label)
        hc.font = _KPI_LABEL_FONT
        hc.fill = _SUBHEADER_FILL
        hc.alignment = _ALIGN_CENTER
        hc.border = _GRID_BORDER

    kpi_values: list[tuple[Any, str]] = [
        ("=E24", _FMT_INT),
        ("=G24", _FMT_DEC),
        (float(metrics["adt_vehicles"]), _FMT_DEC),
        (float(metrics["adt_pcu"]), _FMT_DEC),
        (metrics["peak_hour"]["hour_label"], "@"),
        (float(metrics["peak_hour"]["pcu"]), _FMT_DEC),
        (float(metrics["peak_hour"]["phf"]), _FMT_PHF),
        (float(metrics["hcv_pct"]) / 100.0, _FMT_PCT),
    ]
    for col_idx, (val, num_fmt) in enumerate(kpi_values, start=1):
        vc = ws.cell(row=6, column=col_idx, value=val)
        vc.font = _KPI_VAL_FONT
        vc.fill = _WHITE_FILL
        vc.alignment = _ALIGN_CENTER
        vc.number_format = num_fmt
        vc.border = _GRID_BORDER

    # Row 7: Spacer
    ws.row_dimensions[7].height = 10

    # Row 8: 15-Class Classified Table Header (Rows 9..23 = 15 classes, Row 24 = TOTAL with $E$24!)
    ws.row_dimensions[8].height = 28
    table_headers = [
        "IRC Code",
        "Vehicle Category",
        f"Up ({up_label})",
        f"Down ({down_label})",
        "Total Vehicles",
        "PCU Factor",
        "Total PCU",
        "% Share",
    ]
    for col_idx, text in enumerate(table_headers, start=1):
        cell = ws.cell(row=8, column=col_idx, value=text)
        cell.font = _HEADER_FONT
        cell.fill = _SLATE_FILL
        cell.alignment = _ALIGN_CENTER
        cell.border = _HEADER_BORDER

    by_class = metrics["by_class"]
    for idx, cls in enumerate(IRC_CLASSES):
        r = 9 + idx       # 9..23
        ref_r = 2 + idx   # PCU_Factors_Ref!C2..C16
        code = cls["code"]
        stats = by_class[code]
        ws.row_dimensions[r].height = 20
        row_fill = _ZEBRA_FILL if idx % 2 == 1 else _WHITE_FILL

        row_cells = [
            (code, _ALIGN_CENTER, "@", _BODY_BOLD_FONT),
            (cls["label"], _ALIGN_LEFT, "@", _BODY_FONT),
            (int(stats["up"]), _ALIGN_RIGHT, _FMT_INT, _BODY_FONT),
            (int(stats["down"]), _ALIGN_RIGHT, _FMT_INT, _BODY_FONT),
            (f"=C{r}+D{r}", _ALIGN_RIGHT, _FMT_INT, _BODY_BOLD_FONT),
            (f"=PCU_Factors_Ref!C{ref_r}", _ALIGN_RIGHT, _FMT_FACTOR, _PCU_ROW_FONT),
            (f"=E{r}*F{r}", _ALIGN_RIGHT, _FMT_DEC, _BODY_BOLD_FONT),
            (f"=IF($E$24>0,E{r}/$E$24,0)", _ALIGN_RIGHT, _FMT_PCT, _BODY_FONT),
        ]
        for col_idx, (val, align, num_fmt, font) in enumerate(row_cells, start=1):
            c = ws.cell(row=r, column=col_idx, value=val)
            c.alignment = align
            c.number_format = num_fmt
            c.font = font
            c.fill = row_fill
            c.border = _GRID_BORDER

    # Row 24: Totals Row ($E$24 = Total Vehicles)
    ws.row_dimensions[24].height = 24
    totals_spec = [
        ("TOTAL", _ALIGN_CENTER, "@"),
        ("All 15 IRC Vehicle Classes", _ALIGN_LEFT, "@"),
        ("=SUM(C9:C23)", _ALIGN_RIGHT, _FMT_INT),
        ("=SUM(D9:D23)", _ALIGN_RIGHT, _FMT_INT),
        ("=SUM(E9:E23)", _ALIGN_RIGHT, _FMT_INT),
        ("—", _ALIGN_CENTER, "@"),
        ("=SUM(G9:G23)", _ALIGN_RIGHT, _FMT_DEC),
        ("=IF($E$24>0,SUM(H9:H23),0)", _ALIGN_RIGHT, _FMT_PCT),
    ]
    for col_idx, (val, align, num_fmt) in enumerate(totals_spec, start=1):
        c = ws.cell(row=24, column=col_idx, value=val)
        c.font = _TOTAL_FONT
        c.fill = _TOTAL_FILL
        c.alignment = align
        c.number_format = num_fmt
        c.border = _TOTAL_BORDER

    # Rows 26..28: Directional Split Summary (live-linked to sheet totals)
    ws.row_dimensions[25].height = 10
    ws.row_dimensions[26].height = 24
    dir_headers = ["Direction", "Movement Label", "Vehicles", "PCU", "% Share"]
    for col_idx, text in enumerate(dir_headers, start=1):
        c = ws.cell(row=26, column=col_idx, value=text)
        c.font = _HEADER_FONT
        c.fill = _NAVY_FILL
        c.alignment = _ALIGN_CENTER
        c.border = _HEADER_BORDER

    dir_rows = [
        ("UP", up_label, "=C24", f"='15Min_Direction_Up'!R{up_total_row}", "=IF($E$24>0,C27/$E$24,0)"),
        ("DOWN", down_label, "=D24", f"='15Min_Direction_Down'!R{down_total_row}", "=IF($E$24>0,C28/$E$24,0)"),
    ]
    for offset, (d_code, d_lbl, veh_f, pcu_f, pct_f) in enumerate(dir_rows):
        r = 27 + offset
        ws.row_dimensions[r].height = 20
        fill = _ZEBRA_FILL if offset % 2 == 1 else _WHITE_FILL
        vals = [
            (d_code, _ALIGN_CENTER, "@", _BODY_BOLD_FONT),
            (d_lbl, _ALIGN_LEFT, "@", _BODY_FONT),
            (veh_f, _ALIGN_RIGHT, _FMT_INT, _BODY_BOLD_FONT),
            (pcu_f, _ALIGN_RIGHT, _FMT_DEC, _BODY_BOLD_FONT),
            (pct_f, _ALIGN_RIGHT, _FMT_PCT, _BODY_FONT),
        ]
        for col_idx, (val, align, num_fmt, font) in enumerate(vals, start=1):
            c = ws.cell(row=r, column=col_idx, value=val)
            c.alignment = align
            c.number_format = num_fmt
            c.font = font
            c.fill = fill
            c.border = _GRID_BORDER

    ws.freeze_panes = "A9"
    _set_col_widths(ws, {1: 18, 2: 38, 3: 18, 4: 18, 5: 16, 6: 14, 7: 16, 8: 14})
    _configure_print(ws, landscape=True)


def _build_raw_log_sheet(ws: Worksheet, crossings: list[dict[str, Any]]) -> None:
    headers = [
        "ID",
        "Timestamp",
        "Video File",
        "Frame",
        "Track ID",
        "Line",
        "Direction",
        "IRC Class",
        "Original Class",
        "Confidence",
        "QC Verified",
        "Crop File",
    ]
    ws.row_dimensions[1].height = 26
    for col_idx, text in enumerate(headers, start=1):
        cell = ws.cell(row=1, column=col_idx, value=text)
        cell.font = _HEADER_FONT
        cell.fill = _NAVY_FILL
        cell.alignment = _ALIGN_CENTER
        cell.border = _HEADER_BORDER

    for idx, row in enumerate(crossings, start=2):
        ws.row_dimensions[idx].height = 19
        row_fill = _ZEBRA_FILL if idx % 2 == 1 else _WHITE_FILL
        qc_flag = "Yes" if row.get("qc_verified") else "No"
        conf_val = float(row.get("confidence", 0.0) or 0.0)
        values = [
            row.get("id", idx - 1),
            row.get("event_time_iso", ""),
            row.get("video_file", ""),
            int(row.get("frame_number", 0) or 0),
            int(row.get("track_id", 0) or 0),
            row.get("line_name", ""),
            row.get("direction", ""),
            row.get("irc_class", ""),
            row.get("original_class", row.get("irc_class", "")),
            conf_val,
            qc_flag,
            row.get("crop_path") or "",
        ]
        for col_idx, val in enumerate(values, start=1):
            cell = ws.cell(row=idx, column=col_idx, value=val)
            cell.font = _BODY_BOLD_FONT if col_idx == 8 else _BODY_FONT
            cell.fill = row_fill
            cell.border = _GRID_BORDER
            if col_idx in (1, 4, 5):
                cell.alignment = _ALIGN_RIGHT
                cell.number_format = _FMT_INT
            elif col_idx == 10:
                cell.alignment = _ALIGN_RIGHT
                cell.number_format = _FMT_PHF
            elif col_idx in (7, 8, 9, 11):
                cell.alignment = _ALIGN_CENTER
            else:
                cell.alignment = _ALIGN_LEFT

    last_row = max(1, len(crossings) + 1)
    ws.auto_filter.ref = f"A1:L{last_row}"
    ws.freeze_panes = "A2"
    _set_col_widths(
        ws,
        {
            1: 8,
            2: 24,
            3: 26,
            4: 10,
            5: 10,
            6: 18,
            7: 11,
            8: 16,
            9: 16,
            10: 12,
            11: 12,
            12: 32,
        },
    )
    _configure_print(ws, landscape=True)


def export_irc_excel(
    survey: dict[str, Any],
    crossings: list[dict[str, Any]],
    output_path: str | Path,
) -> Path:
    """Export an IRC-compliant, formula-driven 6-sheet Excel report atomically."""
    out_path = Path(output_path)
    out_path.parent.mkdir(parents=True, exist_ok=True)
    tmp_path = out_path.parent / f".{out_path.stem}.tmp.xlsx"

    standard = str(survey.get("irc_standard") or "IRC64_1990").strip().upper()
    if standard not in IRC_STANDARDS:
        standard = "IRC64_1990"
    metrics = compute_survey_metrics(crossings, standard=standard)

    wb = Workbook()
    ws_summary = wb.active
    assert ws_summary is not None
    ws_summary.title = "Summary_ADT_PCU"
    ws_15m_up = wb.create_sheet("15Min_Direction_Up")
    ws_15m_down = wb.create_sheet("15Min_Direction_Down")
    ws_hourly = wb.create_sheet("Hourly_Combined_PCU")
    ws_pcu_ref = wb.create_sheet("PCU_Factors_Ref")
    ws_raw = wb.create_sheet("Raw_Crossings_Log")

    # Build reference & directional sheets first so Summary can link exact total rows
    _build_pcu_ref_sheet(ws_pcu_ref, standard)
    up_total_row = _build_15min_sheet(ws_15m_up, survey, metrics, direction="UP")
    down_total_row = _build_15min_sheet(ws_15m_down, survey, metrics, direction="DOWN")
    _build_hourly_sheet(ws_hourly, survey, metrics)
    _build_summary_sheet(ws_summary, survey, metrics, up_total_row=up_total_row, down_total_row=down_total_row)
    _build_raw_log_sheet(ws_raw, crossings)

    # Atomic write
    try:
        wb.save(str(tmp_path))
        os.replace(str(tmp_path), str(out_path))
    finally:
        if tmp_path.exists():
            try:
                tmp_path.unlink()
            except OSError:
                pass

    return out_path
