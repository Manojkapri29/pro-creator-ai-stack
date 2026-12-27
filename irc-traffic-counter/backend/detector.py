"""Pluggable vehicle detector supporting Ultralytics YOLO (COCO + custom Indian weights) and OpenCV MOG2 motion fallback."""
from __future__ import annotations

from pathlib import Path
from typing import Any

import cv2
import numpy as np

from .tracker import Detection

COCO_VEHICLE_LABELS = {"bicycle", "motorcycle", "car", "bus", "truck"}

STANDARD_YOLO_MODELS = {
    "auto": "yolov8n.pt",
    "yolov8n": "yolov8n.pt",
    "yolo11n": "yolo11n.pt",
    "yolov8s": "yolov8s.pt",
    "yolo11s": "yolo11s.pt",
}


def _classify_motion_area_ratio(area_ratio: float) -> str:
    """Map foreground vehicle bounding-box area ratio to motion size classes for Indian IRC mapping."""
    if area_ratio < 0.0045:
        return "motion_small"   # 2W
    if area_ratio < 0.0085:
        return "motion_auto"    # 3W Auto
    if area_ratio < 0.0150:
        return "motion_medium"  # Car / Jeep / Van
    if area_ratio < 0.0230:
        return "motion_lcv"     # LCV
    if area_ratio < 0.0360:
        return "motion_large"   # Bus
    if area_ratio < 0.0550:
        return "motion_heavy"   # 2-Axle Truck
    return "motion_mav"         # Multi-Axle Vehicle


def _is_coco_model(names: dict[int, str] | list[str]) -> bool:
    """Detect whether a loaded YOLO model uses standard COCO 80-class labels."""
    if isinstance(names, dict):
        lower_names = {str(v).strip().lower() for v in names.values()}
    else:
        lower_names = {str(v).strip().lower() for v in names}
    return (
        len(lower_names) >= 60
        and "person" in lower_names
        and COCO_VEHICLE_LABELS.issubset(lower_names)
    )


class VehicleDetector:
    """Unified vehicle detector supporting Ultralytics YOLO and zero-download OpenCV MOG2 motion mode."""

    def __init__(
        self,
        model_name: str = "auto",
        conf_threshold: float = 0.30,
        custom_weights: str | None = None,
    ) -> None:
        self.model_name = (model_name or "auto").strip()
        self.conf_threshold = float(conf_threshold)
        self.custom_weights = custom_weights.strip() if custom_weights else None

        self.active_backend: str = "opencv_motion"
        self._yolo_model: Any | None = None
        self._yolo_is_coco: bool = True
        self._bg_subtractor: Any | None = None
        self._open_kernel = cv2.getStructuringElement(cv2.MORPH_ELLIPSE, (3, 3))
        self._close_kernel = cv2.getStructuringElement(cv2.MORPH_RECT, (9, 9))
        self._frames_seen: int = 0

        self._initialize_backend()

    def _init_opencv_motion(self, fallback: bool = False) -> None:
        self._yolo_model = None
        self._bg_subtractor = cv2.createBackgroundSubtractorMOG2(
            history=200,
            varThreshold=36,
            detectShadows=True,
        )
        self._frames_seen = 0
        self.active_backend = "opencv_motion_fallback" if fallback else "opencv_motion"

    def _initialize_backend(self) -> None:
        requested = self.model_name.lower()
        if requested == "opencv_motion" and not self.custom_weights:
            self._init_opencv_motion(fallback=False)
            return

        weights_target = self.custom_weights or STANDARD_YOLO_MODELS.get(requested, self.model_name)

        try:
            from ultralytics import YOLO  # type: ignore[import-not-found]
        except Exception as exc:
            if requested == "auto" and not self.custom_weights:
                self._init_opencv_motion(fallback=True)
                return
            raise RuntimeError(
                f"Ultralytics YOLO is not installed for model '{self.model_name}'. "
                "Install ultralytics or use model_name='auto' or 'opencv_motion'."
            ) from exc

        try:
            model = YOLO(weights_target)
            self._yolo_model = model
            names = getattr(model, "names", {})
            self._yolo_is_coco = _is_coco_model(names)
            weights_label = Path(str(weights_target)).name
            self.active_backend = f"ultralytics:{weights_label}"
        except Exception as exc:
            if requested == "auto" and not self.custom_weights:
                self._init_opencv_motion(fallback=True)
                return
            raise RuntimeError(f"Failed to load YOLO weights '{weights_target}': {exc}") from exc

    def reset(self) -> None:
        """Reset stateful background subtractor when starting a new video file."""
        if self._yolo_model is None:
            fallback = self.active_backend == "opencv_motion_fallback"
            self._init_opencv_motion(fallback=fallback)

    def info(self) -> dict[str, Any]:
        return {
            "requested_model": self.model_name,
            "active_backend": self.active_backend,
            "conf_threshold": self.conf_threshold,
        }

    def detect(self, frame_bgr: np.ndarray) -> list[Detection]:
        """Run vehicle detection on a single BGR frame."""
        if frame_bgr is None or frame_bgr.size == 0:
            return []
        if self._yolo_model is not None:
            return self._detect_yolo(frame_bgr)
        return self._detect_opencv_motion(frame_bgr)

    def _detect_yolo(self, frame_bgr: np.ndarray) -> list[Detection]:
        assert self._yolo_model is not None
        results = self._yolo_model.predict(
            frame_bgr,
            conf=self.conf_threshold,
            verbose=False,
        )
        if not results:
            return []

        result = results[0]
        boxes = getattr(result, "boxes", None)
        if boxes is None or len(boxes) == 0:
            return []

        names = getattr(result, "names", None) or getattr(self._yolo_model, "names", {})
        detections: list[Detection] = []

        xyxy_arr = boxes.xyxy.cpu().numpy()
        conf_arr = boxes.conf.cpu().numpy()
        cls_arr = boxes.cls.cpu().numpy()

        for xyxy, conf, cls_id in zip(xyxy_arr, conf_arr, cls_arr):
            conf_f = float(conf)
            if conf_f < self.conf_threshold:
                continue
            cls_idx = int(cls_id)
            if isinstance(names, dict):
                raw_label = str(names.get(cls_idx, str(cls_idx))).strip()
            elif isinstance(names, list) and 0 <= cls_idx < len(names):
                raw_label = str(names[cls_idx]).strip()
            else:
                raw_label = str(cls_idx)

            lower_label = raw_label.lower()
            if self._yolo_is_coco and lower_label not in COCO_VEHICLE_LABELS:
                continue

            x1, y1, x2, y2 = (float(xyxy[0]), float(xyxy[1]), float(xyxy[2]), float(xyxy[3]))
            if x2 <= x1 or y2 <= y1:
                continue

            detections.append(
                Detection(
                    x1=x1,
                    y1=y1,
                    x2=x2,
                    y2=y2,
                    confidence=conf_f,
                    raw_label=lower_label if self._yolo_is_coco else raw_label,
                )
            )
        return detections

    def _detect_opencv_motion(self, frame_bgr: np.ndarray) -> list[Detection]:
        if self._bg_subtractor is None:
            self._init_opencv_motion(fallback=(self.active_backend == "opencv_motion_fallback"))

        frame_h, frame_w = frame_bgr.shape[:2]
        frame_area = float(max(1, frame_w * frame_h))
        min_area = max(250.0, frame_area * 0.0005)

        fg_mask = self._bg_subtractor.apply(frame_bgr)
        self._frames_seen += 1

        # Drop MOG2 grey shadows (value 127) and keep only true foreground (> 200)
        _, binary = cv2.threshold(fg_mask, 200, 255, cv2.THRESH_BINARY)

        # Ignore initial background-learning flash or full-frame illumination spikes
        fg_ratio = float(cv2.countNonZero(binary)) / frame_area
        if self._frames_seen <= 1 or fg_ratio > 0.60:
            return []

        cleaned = cv2.morphologyEx(binary, cv2.MORPH_OPEN, self._open_kernel, iterations=1)
        cleaned = cv2.morphologyEx(cleaned, cv2.MORPH_CLOSE, self._close_kernel, iterations=2)

        contours, _ = cv2.findContours(cleaned, cv2.RETR_EXTERNAL, cv2.CHAIN_APPROX_SIMPLE)
        detections: list[Detection] = []

        for contour in contours:
            contour_area = float(cv2.contourArea(contour))
            if contour_area < min_area:
                continue

            x, y, w, h = cv2.boundingRect(contour)
            bbox_area = float(w * h)
            if bbox_area < min_area:
                continue
            # Filter full-frame artifacts (> 45% of entire frame)
            area_ratio = bbox_area / frame_area
            if area_ratio > 0.45:
                continue

            fill_ratio = min(1.0, contour_area / max(bbox_area, 1.0))
            confidence = min(0.92, max(0.45, 0.52 + 0.35 * fill_ratio))

            # Slightly discount confidence while vehicle is still partially entering/exiting edge
            if y <= 4 or (y + h) >= (frame_h - 4) or x <= 4 or (x + w) >= (frame_w - 4):
                confidence *= 0.85

            if confidence < self.conf_threshold:
                continue

            raw_label = _classify_motion_area_ratio(area_ratio)
            detections.append(
                Detection(
                    x1=float(x),
                    y1=float(y),
                    x2=float(x + w),
                    y2=float(y + h),
                    confidence=round(confidence, 4),
                    raw_label=raw_label,
                )
            )

        return detections
