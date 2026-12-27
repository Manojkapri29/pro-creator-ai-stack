"""IRC (Indian Roads Congress) vehicle classification, PCU standards, and survey analytics."""

from __future__ import annotations

from collections import defaultdict
from datetime import datetime, timedelta
from typing import Any

IRC_CLASSES: list[dict[str, Any]] = [
    {
        "code": "2W",
        "label": "Two-Wheeler (Motorcycle/Scooter)",
        "short_label": "2W",
        "pcu_irc64": 0.5,
        "pcu_irc106_5": 0.5,
        "pcu_irc106_10": 0.75,
        "commercial": False,
        "heavy": False,
    },
    {
        "code": "3W_AUTO",
        "label": "Auto-Rickshaw (3W)",
        "short_label": "3W Auto",
        "pcu_irc64": 1.0,
        "pcu_irc106_5": 1.2,
        "pcu_irc106_10": 2.0,
        "commercial": True,
        "heavy": False,
    },
    {
        "code": "E_RICKSHAW",
        "label": "E-Rickshaw",
        "short_label": "E-Rick",
        "pcu_irc64": 1.0,
        "pcu_irc106_5": 1.2,
        "pcu_irc106_10": 1.5,
        "commercial": True,
        "heavy": False,
    },
    {
        "code": "CAR_JEEP",
        "label": "Car / Jeep / Van / Taxi",
        "short_label": "Car/Jeep",
        "pcu_irc64": 1.0,
        "pcu_irc106_5": 1.0,
        "pcu_irc106_10": 1.0,
        "commercial": False,
        "heavy": False,
    },
    {
        "code": "LCV",
        "label": "LCV (Mini-Truck / Tempo / Pick-up)",
        "short_label": "LCV",
        "pcu_irc64": 1.5,
        "pcu_irc106_5": 1.4,
        "pcu_irc106_10": 2.0,
        "commercial": True,
        "heavy": True,
    },
    {
        "code": "MINI_BUS",
        "label": "Mini Bus",
        "short_label": "Mini Bus",
        "pcu_irc64": 1.5,
        "pcu_irc106_5": 1.5,
        "pcu_irc106_10": 2.0,
        "commercial": True,
        "heavy": True,
    },
    {
        "code": "BUS",
        "label": "Standard Bus",
        "short_label": "Bus",
        "pcu_irc64": 3.0,
        "pcu_irc106_5": 2.2,
        "pcu_irc106_10": 3.7,
        "commercial": True,
        "heavy": True,
    },
    {
        "code": "TRUCK_2A",
        "label": "2-Axle Truck",
        "short_label": "2A Truck",
        "pcu_irc64": 3.0,
        "pcu_irc106_5": 2.2,
        "pcu_irc106_10": 3.7,
        "commercial": True,
        "heavy": True,
    },
    {
        "code": "TRUCK_3A",
        "label": "3-Axle Truck",
        "short_label": "3A Truck",
        "pcu_irc64": 3.0,
        "pcu_irc106_5": 2.2,
        "pcu_irc106_10": 3.7,
        "commercial": True,
        "heavy": True,
    },
    {
        "code": "MAV",
        "label": "Multi-Axle Vehicle (4-6+ Axle / Trailer)",
        "short_label": "MAV",
        "pcu_irc64": 4.5,
        "pcu_irc106_5": 4.0,
        "pcu_irc106_10": 4.5,
        "commercial": True,
        "heavy": True,
    },
    {
        "code": "TRACTOR",
        "label": "Agricultural Tractor",
        "short_label": "Tractor",
        "pcu_irc64": 1.5,
        "pcu_irc106_5": 1.5,
        "pcu_irc106_10": 2.0,
        "commercial": True,
        "heavy": True,
    },
    {
        "code": "TRACTOR_TRAILER",
        "label": "Tractor with Trailer",
        "short_label": "Trac+Trl",
        "pcu_irc64": 4.5,
        "pcu_irc106_5": 4.0,
        "pcu_irc106_10": 5.0,
        "commercial": True,
        "heavy": True,
    },
    {
        "code": "BICYCLE",
        "label": "Bicycle",
        "short_label": "Cycle",
        "pcu_irc64": 0.5,
        "pcu_irc106_5": 0.4,
        "pcu_irc106_10": 0.5,
        "commercial": False,
        "heavy": False,
    },
    {
        "code": "CYCLE_RICKSHAW",
        "label": "Cycle Rickshaw",
        "short_label": "Cyc-Rick",
        "pcu_irc64": 2.0,
        "pcu_irc106_5": 1.5,
        "pcu_irc106_10": 2.0,
        "commercial": False,
        "heavy": False,
    },
    {
        "code": "ANIMAL_HAND_CART",
        "label": "Animal-Drawn / Hand Cart",
        "short_label": "Cart",
        "pcu_irc64": 6.0,
        "pcu_irc106_5": 3.0,
        "pcu_irc106_10": 4.0,
        "commercial": False,
        "heavy": False,
    },
]

IRC_CLASS_CODES: list[str] = [c["code"] for c in IRC_CLASSES]
IRC_CLASS_BY_CODE: dict[str, dict[str, Any]] = {c["code"]: c for c in IRC_CLASSES}

IRC_STANDARDS: dict[str, dict[str, str]] = {
    "IRC64_1990": {
        "code": "IRC64_1990",
        "name": "IRC:64-1990 (Rural Highways)",
        "description": "Guidelines for Capacity of Roads in Rural Areas (Passenger Car Units for highways and inter-urban roads).",
    },
    "IRC106_1990_5PCT": {
        "code": "IRC106_1990_5PCT",
        "name": "IRC:106-1990 (Urban <= 5% Composition)",
        "description": "Guidelines for Capacity of Urban Roads in Plain Areas when the vehicle type constitutes 5% or less of traffic stream.",
    },
    "IRC106_1990_10PCT": {
        "code": "IRC106_1990_10PCT",
        "name": "IRC:106-1990 (Urban >= 10% Composition)",
        "description": "Guidelines for Capacity of Urban Roads in Plain Areas when the vehicle type constitutes 10% or more of traffic stream.",
    },
}

_STANDARD_PCU_FIELD: dict[str, str] = {
    "IRC64_1990": "pcu_irc64",
    "IRC106_1990_5PCT": "pcu_irc106_5",
    "IRC106_1990_10PCT": "pcu_irc106_10",
}

_DIRECT_LABEL_MAP: dict[str, str] = {
    # OpenCV motion detector labels
    "motion_small": "2W",
    "motion_auto": "3W_AUTO",
    "motion_medium": "CAR_JEEP",
    "motion_lcv": "LCV",
    "motion_large": "BUS",
    "motion_heavy": "TRUCK_2A",
    "motion_mav": "MAV",
    # Two-wheelers
    "2w": "2W",
    "two_wheeler": "2W",
    "twowheeler": "2W",
    "motorcycle": "2W",
    "motorbike": "2W",
    "scooter": "2W",
    "scooty": "2W",
    "moped": "2W",
    # Three-wheelers / Auto-rickshaw
    "3w": "3W_AUTO",
    "3w_auto": "3W_AUTO",
    "auto": "3W_AUTO",
    "autorickshaw": "3W_AUTO",
    "auto_rickshaw": "3W_AUTO",
    "three_wheeler": "3W_AUTO",
    "threewheeler": "3W_AUTO",
    "tuk_tuk": "3W_AUTO",
    "tuktuk": "3W_AUTO",
    "rickshaw": "3W_AUTO",
    # E-Rickshaw
    "e_rickshaw": "E_RICKSHAW",
    "erickshaw": "E_RICKSHAW",
    "e_rick": "E_RICKSHAW",
    "electric_rickshaw": "E_RICKSHAW",
    "toto": "E_RICKSHAW",
    # Car / Jeep / Van / Taxi
    "car": "CAR_JEEP",
    "jeep": "CAR_JEEP",
    "van": "CAR_JEEP",
    "suv": "CAR_JEEP",
    "taxi": "CAR_JEEP",
    "cab": "CAR_JEEP",
    "sedan": "CAR_JEEP",
    "hatchback": "CAR_JEEP",
    "mpv": "CAR_JEEP",
    "car_jeep": "CAR_JEEP",
    # LCV
    "lcv": "LCV",
    "mini_truck": "LCV",
    "minitruck": "LCV",
    "tempo": "LCV",
    "pickup": "LCV",
    "pick_up": "LCV",
    "pickup_truck": "LCV",
    "light_commercial_vehicle": "LCV",
    # Mini Bus
    "mini_bus": "MINI_BUS",
    "minibus": "MINI_BUS",
    "tempo_traveller": "MINI_BUS",
    # Explicit truck axle classes
    "truck_2a": "TRUCK_2A",
    "2a_truck": "TRUCK_2A",
    "2_axle_truck": "TRUCK_2A",
    "two_axle_truck": "TRUCK_2A",
    "truck_3a": "TRUCK_3A",
    "3a_truck": "TRUCK_3A",
    "3_axle_truck": "TRUCK_3A",
    "three_axle_truck": "TRUCK_3A",
    # MAV / Multi-axle
    "mav": "MAV",
    "multi_axle": "MAV",
    "multiaxle": "MAV",
    "multi_axle_vehicle": "MAV",
    "trailer": "MAV",
    "container_truck": "MAV",
    "semi_truck": "MAV",
    "articulated_truck": "MAV",
    # Tractors
    "tractor": "TRACTOR",
    "agri_tractor": "TRACTOR",
    "agricultural_tractor": "TRACTOR",
    "tractor_trailer": "TRACTOR_TRAILER",
    "tractor_trolley": "TRACTOR_TRAILER",
    "tractor_with_trailer": "TRACTOR_TRAILER",
    # Non-motorized
    "bicycle": "BICYCLE",
    "cycle": "BICYCLE",
    "cycle_rickshaw": "CYCLE_RICKSHAW",
    "cyclerickshaw": "CYCLE_RICKSHAW",
    "pedal_rickshaw": "CYCLE_RICKSHAW",
    "cart": "ANIMAL_HAND_CART",
    "hand_cart": "ANIMAL_HAND_CART",
    "handcart": "ANIMAL_HAND_CART",
    "animal_cart": "ANIMAL_HAND_CART",
    "bullock_cart": "ANIMAL_HAND_CART",
    "horse_cart": "ANIMAL_HAND_CART",
    "animal_hand_cart": "ANIMAL_HAND_CART",
}


def get_pcu_map(standard: str = "IRC64_1990") -> dict[str, float]:
    """Return a mapping of IRC class code -> PCU factor for the requested IRC standard."""
    std_key = (standard or "IRC64_1990").strip().upper()
    field = _STANDARD_PCU_FIELD.get(std_key, "pcu_irc64")
    return {c["code"]: float(c[field]) for c in IRC_CLASSES}


def map_detection_to_irc(
    raw_label: str,
    bbox_w: float,
    bbox_h: float,
    frame_w: int,
    frame_h: int,
) -> str:
    """Map a raw YOLO / COCO / OpenCV motion label and bounding box geometry to one of the 15 IRC classes."""
    cleaned = (raw_label or "").strip()
    if cleaned in IRC_CLASS_BY_CODE:
        return cleaned

    norm = cleaned.lower().replace("-", "_").replace("/", "_").replace(" ", "_")
    while "__" in norm:
        norm = norm.replace("__", "_")

    frame_area = max(1, int(frame_w) * int(frame_h))
    bw = max(0.0, float(bbox_w))
    bh = max(0.0, float(bbox_h))
    area_ratio = (bw * bh) / frame_area
    aspect_ratio = bw / max(1.0, bh)

    # Generic COCO 'bus' refined by relative bounding box footprint
    if norm == "bus":
        if area_ratio < 0.045 and aspect_ratio < 2.2:
            return "MINI_BUS"
        return "BUS"

    # Generic COCO 'truck' refined by relative bounding box area & aspect ratio
    if norm == "truck":
        if area_ratio < 0.032 and aspect_ratio < 2.2:
            return "LCV"
        if area_ratio >= 0.14 or (area_ratio >= 0.09 and aspect_ratio >= 2.3):
            return "MAV"
        if area_ratio >= 0.075 or (area_ratio >= 0.055 and aspect_ratio >= 1.9):
            return "TRUCK_3A"
        return "TRUCK_2A"

    # Case-insensitive match for remaining canonical IRC class codes
    if cleaned.upper() in IRC_CLASS_BY_CODE:
        return cleaned.upper()

    # Direct match for custom Indian YOLO labels, COCO (bicycle/motorcycle/car), and OpenCV motion labels
    if norm in _DIRECT_LABEL_MAP:
        return _DIRECT_LABEL_MAP[norm]

    # Substring fallbacks for custom model label variations
    if "tractor" in norm:
        return "TRACTOR_TRAILER" if ("trailer" in norm or "trolley" in norm) else "TRACTOR"
    if "rickshaw" in norm:
        if "cycle" in norm:
            return "CYCLE_RICKSHAW"
        if "e_" in norm or norm.startswith("e") or "electric" in norm:
            return "E_RICKSHAW"
        return "3W_AUTO"
    if "bus" in norm:
        return "MINI_BUS" if "mini" in norm else "BUS"
    if "truck" in norm or "lorry" in norm:
        if "mini" in norm or "lcv" in norm or "pickup" in norm:
            return "LCV"
        if "mav" in norm or "multi" in norm or "trailer" in norm:
            return "MAV"
        if "3a" in norm or "3_axle" in norm:
            return "TRUCK_3A"
        return "TRUCK_2A"
    if "cart" in norm:
        return "ANIMAL_HAND_CART"
    if "cycle" in norm or "bike" in norm:
        return "BICYCLE" if "bi" in norm or norm == "cycle" else "2W"

    # Area-based fallback for unrecognized motion labels
    if norm.startswith("motion"):
        if area_ratio < 0.012:
            return "2W"
        if area_ratio < 0.025:
            return "3W_AUTO"
        if area_ratio < 0.055:
            return "CAR_JEEP"
        if area_ratio < 0.095:
            return "LCV"
        if area_ratio < 0.15:
            return "TRUCK_2A"
        return "MAV"

    return "CAR_JEEP"


def _parse_iso_dt(value: str | None) -> datetime:
    """Parse an ISO-8601 timestamp string into a datetime object (graceful fallback on edge inputs)."""
    if not value:
        return datetime(1970, 1, 1, 0, 0, 0)
    raw = str(value).strip()
    if raw.endswith("Z"):
        raw = raw[:-1] + "+00:00"
    try:
        return datetime.fromisoformat(raw)
    except ValueError:
        # Handle space separator or fractional truncation if needed
        try:
            return datetime.strptime(raw[:19], "%Y-%m-%d %H:%M:%S")
        except ValueError:
            return datetime(1970, 1, 1, 0, 0, 0)


def _floor_15m(dt: datetime) -> datetime:
    return dt.replace(minute=(dt.minute // 15) * 15, second=0, microsecond=0)


def _floor_hour(dt: datetime) -> datetime:
    return dt.replace(minute=0, second=0, microsecond=0)


def compute_survey_metrics(
    crossings: list[dict[str, Any]],
    standard: str = "IRC64_1990",
) -> dict[str, Any]:
    """Compute IRC classified traffic volume, PCU, directional split, 15-min/hourly profiles, PHF, and ADT."""
    std_key = (standard or "IRC64_1990").strip().upper()
    if std_key not in IRC_STANDARDS:
        std_key = "IRC64_1990"
    pcu_map = get_pcu_map(std_key)

    up_by_class: dict[str, int] = {code: 0 for code in IRC_CLASS_CODES}
    down_by_class: dict[str, int] = {code: 0 for code in IRC_CLASS_CODES}

    # Accumulators keyed by floored datetime
    buckets_15m: dict[datetime, dict[str, Any]] = {}
    buckets_hourly: dict[datetime, dict[str, Any]] = {}
    hour_to_15m_totals: dict[datetime, dict[datetime, int]] = defaultdict(lambda: defaultdict(int))

    total_vehicles = 0
    total_pcu = 0.0
    up_vehicles_total = 0
    down_vehicles_total = 0
    up_pcu_total = 0.0
    down_pcu_total = 0.0
    hcv_count = 0

    parsed_dates: set[str] = set()

    for row in crossings:
        code = str(row.get("irc_class", "CAR_JEEP")).strip().upper()
        if code not in IRC_CLASS_BY_CODE:
            code = "CAR_JEEP"
        direction = "UP" if str(row.get("direction", "UP")).strip().upper() == "UP" else "DOWN"
        pcu_val = pcu_map[code]
        is_heavy = bool(IRC_CLASS_BY_CODE[code]["heavy"])

        total_vehicles += 1
        total_pcu += pcu_val
        if is_heavy:
            hcv_count += 1

        if direction == "UP":
            up_by_class[code] += 1
            up_vehicles_total += 1
            up_pcu_total += pcu_val
        else:
            down_by_class[code] += 1
            down_vehicles_total += 1
            down_pcu_total += pcu_val

        dt = _parse_iso_dt(row.get("event_time_iso"))
        parsed_dates.add(dt.strftime("%Y-%m-%d"))

        b15 = _floor_15m(dt)
        if b15 not in buckets_15m:
            buckets_15m[b15] = {
                "up_counts": {c: 0 for c in IRC_CLASS_CODES},
                "down_counts": {c: 0 for c in IRC_CLASS_CODES},
                "up_vehicles": 0,
                "down_vehicles": 0,
                "up_pcu": 0.0,
                "down_pcu": 0.0,
            }
        b15_entry = buckets_15m[b15]
        if direction == "UP":
            b15_entry["up_counts"][code] += 1
            b15_entry["up_vehicles"] += 1
            b15_entry["up_pcu"] += pcu_val
        else:
            b15_entry["down_counts"][code] += 1
            b15_entry["down_vehicles"] += 1
            b15_entry["down_pcu"] += pcu_val

        bhr = _floor_hour(dt)
        if bhr not in buckets_hourly:
            buckets_hourly[bhr] = {
                "up_vehicles": 0,
                "down_vehicles": 0,
                "up_pcu": 0.0,
                "down_pcu": 0.0,
                "hcv_count": 0,
            }
        bhr_entry = buckets_hourly[bhr]
        if direction == "UP":
            bhr_entry["up_vehicles"] += 1
            bhr_entry["up_pcu"] += pcu_val
        else:
            bhr_entry["down_vehicles"] += 1
            bhr_entry["down_pcu"] += pcu_val
        if is_heavy:
            bhr_entry["hcv_count"] += 1

        hour_to_15m_totals[bhr][b15] += 1

    multi_day = len(parsed_dates) > 1

    # By-class summary
    by_class: dict[str, dict[str, Any]] = {}
    for cls in IRC_CLASSES:
        code = cls["code"]
        up_cnt = up_by_class[code]
        down_cnt = down_by_class[code]
        cnt = up_cnt + down_cnt
        factor = pcu_map[code]
        cls_pcu = round(cnt * factor, 2)
        share = round((cnt / total_vehicles) * 100.0, 2) if total_vehicles > 0 else 0.0
        by_class[code] = {
            "label": cls["label"],
            "short_label": cls["short_label"],
            "pcu_factor": factor,
            "up": up_cnt,
            "down": down_cnt,
            "count": cnt,
            "pcu": cls_pcu,
            "share_pct": share,
        }

    # Directional summary
    by_direction = {
        "UP": {
            "vehicles": up_vehicles_total,
            "pcu": round(up_pcu_total, 2),
            "share_pct": round((up_vehicles_total / total_vehicles) * 100.0, 2) if total_vehicles > 0 else 0.0,
        },
        "DOWN": {
            "vehicles": down_vehicles_total,
            "pcu": round(down_pcu_total, 2),
            "share_pct": round((down_vehicles_total / total_vehicles) * 100.0, 2) if total_vehicles > 0 else 0.0,
        },
    }

    # 15-minute intervals sorted chronologically
    intervals_15m: list[dict[str, Any]] = []
    for b15 in sorted(buckets_15m.keys()):
        entry = buckets_15m[b15]
        b15_end = b15 + timedelta(minutes=15)
        if multi_day:
            label = f"{b15.strftime('%Y-%m-%d %H:%M')}-{b15_end.strftime('%H:%M')}"
        else:
            label = f"{b15.strftime('%H:%M')}-{b15_end.strftime('%H:%M')}"
        up_v = entry["up_vehicles"]
        dn_v = entry["down_vehicles"]
        up_p = round(entry["up_pcu"], 2)
        dn_p = round(entry["down_pcu"], 2)
        intervals_15m.append(
            {
                "bucket_start": b15.isoformat(),
                "bucket_label": label,
                "up_counts": entry["up_counts"],
                "down_counts": entry["down_counts"],
                "up_vehicles": up_v,
                "down_vehicles": dn_v,
                "total_vehicles": up_v + dn_v,
                "up_pcu": up_p,
                "down_pcu": dn_p,
                "total_pcu": round(up_p + dn_p, 2),
            }
        )

    # Hourly intervals sorted chronologically + peak hour identification
    hourly: list[dict[str, Any]] = []
    peak_hour_dt: datetime | None = None
    peak_hour_label = "N/A"
    peak_hour_vehicles = 0
    peak_hour_pcu = 0.0

    for bhr in sorted(buckets_hourly.keys()):
        entry = buckets_hourly[bhr]
        bhr_end = bhr + timedelta(hours=1)
        if multi_day:
            label = f"{bhr.strftime('%Y-%m-%d %H:%M')}-{bhr_end.strftime('%H:%M')}"
        else:
            label = f"{bhr.strftime('%H:%M')}-{bhr_end.strftime('%H:%M')}"
        up_v = entry["up_vehicles"]
        dn_v = entry["down_vehicles"]
        tot_v = up_v + dn_v
        up_p = round(entry["up_pcu"], 2)
        dn_p = round(entry["down_pcu"], 2)
        tot_p = round(up_p + dn_p, 2)
        hr_hcv = entry["hcv_count"]
        hr_hcv_pct = round((hr_hcv / tot_v) * 100.0, 2) if tot_v > 0 else 0.0

        hourly.append(
            {
                "hour_start": bhr.isoformat(),
                "hour_label": label,
                "up_vehicles": up_v,
                "down_vehicles": dn_v,
                "total_vehicles": tot_v,
                "up_pcu": up_p,
                "down_pcu": dn_p,
                "total_pcu": tot_p,
                "hcv_count": hr_hcv,
                "hcv_pct": hr_hcv_pct,
            }
        )

        if (tot_v > peak_hour_vehicles) or (tot_v == peak_hour_vehicles and tot_p > peak_hour_pcu):
            peak_hour_dt = bhr
            peak_hour_label = label
            peak_hour_vehicles = tot_v
            peak_hour_pcu = tot_p

    # Peak Hour Factor (PHF = V_peak_hour / (4 * max_15min_volume_in_peak_hour))
    phf = 0.0
    if peak_hour_dt is not None and peak_hour_vehicles > 0:
        max_15m_in_peak = max(hour_to_15m_totals[peak_hour_dt].values(), default=0)
        if max_15m_in_peak > 0:
            phf = round(min(1.0, peak_hour_vehicles / (4.0 * max_15m_in_peak)), 3)

    hcv_pct = round((hcv_count / total_vehicles) * 100.0, 2) if total_vehicles > 0 else 0.0

    # ADT: average per 24-hour day across observed hours (minimum 1 day so short samples report observed total cleanly)
    survey_days = max(1.0, len(hourly) / 24.0) if hourly else 1.0
    adt_vehicles = round(total_vehicles / survey_days, 2) if total_vehicles > 0 else 0.0
    adt_pcu = round(total_pcu / survey_days, 2) if total_vehicles > 0 else 0.0

    return {
        "standard": std_key,
        "total_vehicles": total_vehicles,
        "total_pcu": round(total_pcu, 2),
        "by_class": by_class,
        "by_direction": by_direction,
        "hcv_count": hcv_count,
        "hcv_pct": hcv_pct,
        "intervals_15m": intervals_15m,
        "hourly": hourly,
        "peak_hour": {
            "hour_label": peak_hour_label,
            "vehicles": peak_hour_vehicles,
            "pcu": round(peak_hour_pcu, 2),
            "phf": phf,
        },
        "adt_vehicles": adt_vehicles,
        "adt_pcu": adt_pcu,
    }
