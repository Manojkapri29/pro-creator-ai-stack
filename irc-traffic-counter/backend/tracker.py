"""Multi-object vehicle tracker and exact 2D line-crossing detector for Indian IRC traffic surveys."""
from __future__ import annotations

from dataclasses import dataclass, field
import math
from typing import Any

from .irc_standards import map_detection_to_irc


@dataclass
class Detection:
    x1: float
    y1: float
    x2: float
    y2: float
    confidence: float
    raw_label: str

    @property
    def bbox(self) -> tuple[float, float, float, float]:
        return (self.x1, self.y1, self.x2, self.y2)

    @property
    def center(self) -> tuple[float, float]:
        return ((self.x1 + self.x2) * 0.5, (self.y1 + self.y2) * 0.5)

    @property
    def width(self) -> float:
        return max(0.0, self.x2 - self.x1)

    @property
    def height(self) -> float:
        return max(0.0, self.y2 - self.y1)

    @property
    def area(self) -> float:
        return self.width * self.height


@dataclass
class Track:
    track_id: int
    bbox: tuple[float, float, float, float]
    center: tuple[float, float]
    prev_center: tuple[float, float]
    velocity: tuple[float, float]
    raw_label: str
    irc_class: str
    confidence: float
    age: int
    hits: int
    missed: int
    crossed_lines: set[str] = field(default_factory=set)


@dataclass
class CrossingEvent:
    track_id: int
    line_id: str
    line_name: str
    direction: str
    irc_class: str
    raw_label: str
    confidence: float
    bbox: tuple[float, float, float, float]


def compute_iou(
    box_a: tuple[float, float, float, float],
    box_b: tuple[float, float, float, float],
) -> float:
    """Compute axis-aligned Intersection-over-Union between two (x1, y1, x2, y2) boxes."""
    ix1 = max(box_a[0], box_b[0])
    iy1 = max(box_a[1], box_b[1])
    ix2 = min(box_a[2], box_b[2])
    iy2 = min(box_a[3], box_b[3])
    iw = max(0.0, ix2 - ix1)
    ih = max(0.0, iy2 - iy1)
    inter = iw * ih
    if inter <= 0.0:
        return 0.0
    area_a = max(0.0, box_a[2] - box_a[0]) * max(0.0, box_a[3] - box_a[1])
    area_b = max(0.0, box_b[2] - box_b[0]) * max(0.0, box_b[3] - box_b[1])
    union = area_a + area_b - inter
    return inter / union if union > 0.0 else 0.0


def check_line_crossing(
    prev_pt: tuple[float, float],
    curr_pt: tuple[float, float],
    p1: tuple[float, float],
    p2: tuple[float, float],
    flip_direction: bool = False,
) -> str | None:
    """Exact 2D segment-segment intersection test between (prev_pt -> curr_pt) and (p1 -> p2).

    Returns:
        "UP" or "DOWN" if the trajectory segment intersects the counting line segment, else None.
        For a left-to-right horizontal line (p2.x > p1.x, p2.y == p1.y):
          - Moving bottom-to-top (curr_pt.y < prev_pt.y) yields cp < 0 -> "UP"
          - Moving top-to-bottom (curr_pt.y > prev_pt.y) yields cp > 0 -> "DOWN"
        Inverts UP/DOWN when flip_direction is True.
    """
    dx1 = curr_pt[0] - prev_pt[0]
    dy1 = curr_pt[1] - prev_pt[1]
    dx2 = p2[0] - p1[0]
    dy2 = p2[1] - p1[1]

    if (dx1 == 0.0 and dy1 == 0.0) or (dx2 == 0.0 and dy2 == 0.0):
        return None

    # Cross product of line vector (p2 - p1) and motion vector (curr_pt - prev_pt)
    cp = dx2 * dy1 - dy2 * dx1
    if abs(cp) < 1e-9:
        # Parallel or collinear — not a clean crossing
        return None

    # Solve prev_pt + t * (curr_pt - prev_pt) = p1 + u * (p2 - p1)
    # Note: denom = dx1 * dy2 - dy1 * dx2 = -cp
    denom = -cp
    rx = p1[0] - prev_pt[0]
    ry = p1[1] - prev_pt[1]

    t = (rx * dy2 - ry * dx2) / denom
    u = (rx * dy1 - ry * dx1) / denom

    eps = 1e-9
    if not (-eps <= t <= 1.0 + eps and -eps <= u <= 1.0 + eps):
        return None

    direction = "UP" if cp < 0.0 else "DOWN"
    if flip_direction:
        direction = "DOWN" if direction == "UP" else "UP"
    return direction


def _call_map_detection_to_irc(
    raw_label: str,
    bbox: tuple[float, float, float, float],
    frame_w: int,
    frame_h: int,
) -> str:
    """Map raw detection label and bbox geometry to one of the 15 official IRC classes."""
    bw = max(1.0, bbox[2] - bbox[0])
    bh = max(1.0, bbox[3] - bbox[1])
    fw = max(1, int(frame_w))
    fh = max(1, int(frame_h))
    return map_detection_to_irc(raw_label, bw, bh, fw, fh)


class MultiObjectTracker:
    """Centroid + IoU + constant-velocity multi-object tracker with line-crossing detection."""

    def __init__(
        self,
        iou_threshold: float = 0.20,
        max_missed: int = 15,
        max_center_dist_ratio: float = 0.18,
        min_hits_to_count: int = 2,
    ) -> None:
        self.iou_threshold = float(iou_threshold)
        self.max_missed = int(max_missed)
        self.max_center_dist_ratio = float(max_center_dist_ratio)
        self.min_hits_to_count = int(min_hits_to_count)
        self.tracks: list[Track] = []
        self._next_track_id: int = 1

    def reset(self, start_track_id: int = 1) -> None:
        self.tracks.clear()
        self._next_track_id = max(1, int(start_track_id))

    def set_next_track_id(self, next_id: int) -> None:
        self._next_track_id = max(self._next_track_id, int(next_id))

    def update(
        self,
        detections: list[Detection],
        frame_w: int,
        frame_h: int,
        lines: list[dict[str, Any]],
    ) -> tuple[list[Track], list[CrossingEvent]]:
        """Associate detections with existing tracks and detect counting-line crossings."""
        fw = max(1, int(frame_w))
        fh = max(1, int(frame_h))
        frame_diag = max(1.0, math.hypot(fw, fh))
        max_dist = self.max_center_dist_ratio * frame_diag

        # Build candidate (cost, track_idx, det_idx) pairs using combined IoU + center-distance cost
        candidates: list[tuple[float, int, int]] = []
        for t_idx, track in enumerate(self.tracks):
            vx, vy = track.velocity
            pred_cx = track.center[0] + vx
            pred_cy = track.center[1] + vy
            pred_bbox = (
                track.bbox[0] + vx,
                track.bbox[1] + vy,
                track.bbox[2] + vx,
                track.bbox[3] + vy,
            )

            for d_idx, det in enumerate(detections):
                det_cx, det_cy = det.center
                iou = max(
                    compute_iou(track.bbox, det.bbox),
                    compute_iou(pred_bbox, det.bbox),
                )
                dist = min(
                    math.hypot(det_cx - track.center[0], det_cy - track.center[1]),
                    math.hypot(det_cx - pred_cx, det_cy - pred_cy),
                )

                if iou < self.iou_threshold and dist > max_dist:
                    continue

                norm_dist = dist / max(max_dist, 1e-6)
                cost = 0.55 * (1.0 - iou) + 0.45 * min(norm_dist, 1.5)
                candidates.append((cost, t_idx, d_idx))

        # Greedy best-first matching
        candidates.sort(key=lambda item: item[0])
        matched_tracks: set[int] = set()
        matched_dets: set[int] = set()
        matches: list[tuple[int, int]] = []

        for _cost, t_idx, d_idx in candidates:
            if t_idx in matched_tracks or d_idx in matched_dets:
                continue
            matched_tracks.add(t_idx)
            matched_dets.add(d_idx)
            matches.append((t_idx, d_idx))

        events: list[CrossingEvent] = []

        # Update matched tracks and evaluate counting lines
        for t_idx, d_idx in matches:
            track = self.tracks[t_idx]
            det = detections[d_idx]

            old_center = track.center
            new_center = det.center
            track.prev_center = old_center
            track.center = new_center
            track.velocity = (new_center[0] - old_center[0], new_center[1] - old_center[1])
            track.bbox = det.bbox
            track.age += 1
            track.hits += 1
            track.missed = 0

            mapped_irc = _call_map_detection_to_irc(det.raw_label, det.bbox, fw, fh)
            if det.confidence >= track.confidence:
                track.confidence = det.confidence
                track.raw_label = det.raw_label
                track.irc_class = mapped_irc
            elif det.confidence >= track.confidence - 0.05:
                # Keep latest stabilized IRC class when confidence is comparable
                track.raw_label = det.raw_label
                track.irc_class = mapped_irc

            if track.hits >= self.min_hits_to_count and lines:
                for line in lines:
                    line_id = str(line.get("id", "line_1"))
                    if line_id in track.crossed_lines:
                        continue
                    p1 = (float(line["x1"]) * fw, float(line["y1"]) * fh)
                    p2 = (float(line["x2"]) * fw, float(line["y2"]) * fh)
                    flip = bool(line.get("flip_direction", False))
                    direction = check_line_crossing(
                        track.prev_center,
                        track.center,
                        p1,
                        p2,
                        flip_direction=flip,
                    )
                    if direction is not None:
                        track.crossed_lines.add(line_id)
                        events.append(
                            CrossingEvent(
                                track_id=track.track_id,
                                line_id=line_id,
                                line_name=str(line.get("name", line_id)),
                                direction=direction,
                                irc_class=track.irc_class,
                                raw_label=track.raw_label,
                                confidence=track.confidence,
                                bbox=track.bbox,
                            )
                        )

        # Age unmatched tracks and prune expired ones
        surviving_tracks: list[Track] = []
        for t_idx, track in enumerate(self.tracks):
            if t_idx in matched_tracks:
                surviving_tracks.append(track)
            else:
                track.age += 1
                track.missed += 1
                if track.missed <= self.max_missed:
                    surviving_tracks.append(track)

        # Create new tracks for unmatched detections
        for d_idx, det in enumerate(detections):
            if d_idx in matched_dets:
                continue
            center = det.center
            irc_class = _call_map_detection_to_irc(det.raw_label, det.bbox, fw, fh)
            surviving_tracks.append(
                Track(
                    track_id=self._next_track_id,
                    bbox=det.bbox,
                    center=center,
                    prev_center=center,
                    velocity=(0.0, 0.0),
                    raw_label=det.raw_label,
                    irc_class=irc_class,
                    confidence=det.confidence,
                    age=1,
                    hits=1,
                    missed=0,
                    crossed_lines=set(),
                )
            )
            self._next_track_id += 1

        self.tracks = surviving_tracks
        return list(self.tracks), events
