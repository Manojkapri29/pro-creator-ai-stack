"""Generate a crisp multi-size Windows .ico icon for IRC Traffic Survey Counter.
Uses OpenCV + NumPy (already in requirements.txt) — zero Pillow dependency required.
"""
from __future__ import annotations

import struct
from pathlib import Path

import cv2
import numpy as np


def render_icon_rgba(size: int = 256) -> np.ndarray:
    """Render a high-contrast highway traffic counter emblem as BGRA numpy array."""
    img = np.zeros((size, size, 4), dtype=np.uint8)
    s = size / 256.0

    # Rounded navy engineering badge background (#0F172A)
    radius = int(round(44 * s))
    pad = int(round(10 * s))
    x0, y0, x1, y1 = pad, pad, size - pad, size - pad

    mask = np.zeros((size, size), dtype=np.uint8)
    cv2.rectangle(mask, (x0 + radius, y0), (x1 - radius, y1), 255, -1)
    cv2.rectangle(mask, (x0, y0 + radius), (x1, y1 - radius), 255, -1)
    for cx, cy in [
        (x0 + radius, y0 + radius),
        (x1 - radius, y0 + radius),
        (x0 + radius, y1 - radius),
        (x1 - radius, y1 - radius),
    ]:
        cv2.circle(mask, (cx, cy), radius, 255, -1)

    img[mask > 0] = (42, 23, 15, 255)  # BGRA for #0F172A

    # Perspective highway trapezoid (slate asphalt #334155)
    road_pts = np.array(
        [
            [int(82 * s), int(34 * s)],
            [int(174 * s), int(34 * s)],
            [int(224 * s), int(224 * s)],
            [int(32 * s), int(224 * s)],
        ],
        dtype=np.int32,
    )
    cv2.fillConvexPoly(img, road_pts, (85, 65, 51, 255), lineType=cv2.LINE_AA)

    # Road edge lines (crisp white)
    edge_t = max(2, int(round(4 * s)))
    cv2.line(img, (int(82 * s), int(34 * s)), (int(32 * s), int(224 * s)), (248, 250, 252, 255), edge_t, cv2.LINE_AA)
    cv2.line(img, (int(174 * s), int(34 * s)), (int(224 * s), int(224 * s)), (248, 250, 252, 255), edge_t, cv2.LINE_AA)

    # Center dashed divider (amber gold #F59E0B)
    dash_t = max(2, int(round(6 * s)))
    for y_start, y_end in [(46, 74), (94, 128), (150, 194)]:
        cv2.line(
            img,
            (int(128 * s), int(y_start * s)),
            (int(128 * s), int(y_end * s)),
            (11, 158, 245, 255),
            dash_t,
            cv2.LINE_AA,
        )

    # Glowing horizontal screenline (counting line in emerald #10B981)
    line_y = int(140 * s)
    cv2.line(
        img,
        (int(36 * s), line_y),
        (int(220 * s), line_y),
        (129, 185, 16, 255),
        max(3, int(round(9 * s))),
        cv2.LINE_AA,
    )

    # UP arrow (right lane, emerald #10B981)
    up_arrow = np.array(
        [
            [int(176 * s), int(64 * s)],
            [int(202 * s), int(104 * s)],
            [int(186 * s), int(104 * s)],
            [int(186 * s), int(126 * s)],
            [int(166 * s), int(126 * s)],
            [int(166 * s), int(104 * s)],
            [int(150 * s), int(104 * s)],
        ],
        dtype=np.int32,
    )
    cv2.fillPoly(img, [up_arrow], (129, 185, 16, 255), lineType=cv2.LINE_AA)

    # DOWN arrow (left lane, amber #F59E0B)
    dn_arrow = np.array(
        [
            [int(80 * s), int(214 * s)],
            [int(54 * s), int(174 * s)],
            [int(70 * s), int(174 * s)],
            [int(70 * s), int(154 * s)],
            [int(90 * s), int(154 * s)],
            [int(90 * s), int(174 * s)],
            [int(106 * s), int(174 * s)],
        ],
        dtype=np.int32,
    )
    cv2.fillPoly(img, [dn_arrow], (11, 158, 245, 255), lineType=cv2.LINE_AA)

    # Apply outer rounded mask cleanly
    img[mask == 0] = (0, 0, 0, 0)
    return img


def generate_ico(output_path: str | Path, sizes: tuple[int, ...] = (16, 32, 48, 64, 128, 256)) -> Path:
    """Write a standard multi-size PNG-compressed Windows .ico file."""
    out = Path(output_path)
    out.parent.mkdir(parents=True, exist_ok=True)

    png_blobs: list[tuple[int, bytes]] = []
    for sz in sizes:
        bgra = render_icon_rgba(sz)
        ok, buf = cv2.imencode(".png", bgra)
        if not ok:
            raise RuntimeError(f"Failed to encode icon PNG at size {sz}")
        png_blobs.append((sz, buf.tobytes()))

    count = len(png_blobs)
    header = struct.pack("<HHH", 0, 1, count)
    entries = bytearray()
    payload = bytearray()
    offset = 6 + 16 * count

    for sz, blob in png_blobs:
        w = 0 if sz >= 256 else sz
        h = 0 if sz >= 256 else sz
        entries += struct.pack("<BBBBHHII", w, h, 0, 0, 1, 32, len(blob), offset)
        payload += blob
        offset += len(blob)

    out.write_bytes(header + bytes(entries) + bytes(payload))
    return out


if __name__ == "__main__":
    default_out = Path(__file__).resolve().parent / "irc_counter.ico"
    generated = generate_ico(default_out)
    print(f"Generated icon: {generated} ({generated.stat().st_size} bytes)")
