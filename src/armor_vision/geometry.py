# Copyright (C) 2026 JuanenRac (Electro Hobby 3D) <electrohobby3d@gmail.com>
# GPL-3.0-or-later - see LICENSE
"""Plane geometry on normalised image coordinates (0..1 on both axes)."""
from __future__ import annotations

from typing import Sequence

Point = tuple[float, float]
Box = tuple[float, float, float, float]  # x_min, y_min, x_max, y_max


def rect_polygon(rect: object) -> tuple[list[list[float]] | None, str | None]:
    """The four corners of a rectangle {x, y, w, h} (the form Studio draws and the server keeps for the zones to ignore), or why it cannot be used."""
    if not isinstance(rect, dict) or set(rect) != {"x", "y", "w", "h"}:
        return None, "a rectangle must be an object with exactly x, y, w and h"
    for name in ("x", "y", "w", "h"):
        value = rect[name]
        if isinstance(value, bool) or not isinstance(value, (int, float)) or value != value or value in (float("inf"), float("-inf")):
            return None, "the numbers of a rectangle must be finite numbers"
    x, y, w, h = (float(rect[n]) for n in ("x", "y", "w", "h"))
    if w <= 0 or h <= 0 or x < 0 or y < 0 or x + w > 1.0 + 1e-9 or y + h > 1.0 + 1e-9:
        return None, "a rectangle must have a positive size and stay inside 0..1"
    x2, y2 = min(1.0, x + w), min(1.0, y + h)
    return [[x, y], [x2, y], [x2, y2], [x, y2]], None


def valid_polygon(points: Sequence[Sequence[float]]) -> str | None:
    """Why a polygon cannot be used, or None when it can."""
    if not isinstance(points, (list, tuple)) or len(points) < 3:
        return "a polygon needs at least 3 points"
    for point in points:
        if not isinstance(point, (list, tuple)) or len(point) != 2:
            return "every point must be [x, y]"
        for value in point:
            if isinstance(value, bool) or not isinstance(value, (int, float)):
                return "coordinates must be numbers"
            if not 0.0 <= float(value) <= 1.0:
                return "coordinates must be between 0 and 1"
    if _area(points) < 1e-4:
        return "the polygon has (almost) no area"
    if _crosses_itself(points):
        return "the polygon crosses itself"
    return None


def _crosses_itself(points: Sequence[Sequence[float]]) -> bool:
    """Two edges that are not neighbours cross: a bow tie, whose inside is not what it looks like."""
    count = len(points)
    for i in range(count):
        a, b = points[i], points[(i + 1) % count]
        for j in range(i + 1, count):
            if j == i + 1 or (i == 0 and j == count - 1):
                continue
            c, d = points[j], points[(j + 1) % count]
            if _segments_cross(a, b, c, d):
                return True
    return False


def _segments_cross(a: Sequence[float], b: Sequence[float], c: Sequence[float], d: Sequence[float]) -> bool:
    def side(p: Sequence[float], q: Sequence[float], r: Sequence[float]) -> float:
        return (q[0] - p[0]) * (r[1] - p[1]) - (q[1] - p[1]) * (r[0] - p[0])
    d1, d2, d3, d4 = side(c, d, a), side(c, d, b), side(a, b, c), side(a, b, d)
    return ((d1 > 0) != (d2 > 0)) and ((d3 > 0) != (d4 > 0)) and 0 not in (d1, d2, d3, d4)


def _area(points: Sequence[Sequence[float]]) -> float:
    total = 0.0
    for index, (x1, y1) in enumerate(points):
        x2, y2 = points[(index + 1) % len(points)]
        total += x1 * y2 - x2 * y1
    return abs(total) / 2.0


def point_in_polygon(point: Point, polygon: Sequence[Sequence[float]]) -> bool:
    """Ray casting; a point exactly on an edge counts as inside."""
    x, y = point
    inside = False
    count = len(polygon)
    for index in range(count):
        x1, y1 = polygon[index]
        x2, y2 = polygon[(index + 1) % count]
        if _on_segment(x, y, x1, y1, x2, y2):
            return True
        if (y1 > y) != (y2 > y):
            crossing = (x2 - x1) * (y - y1) / (y2 - y1) + x1
            if x < crossing:
                inside = not inside
    return inside


def _on_segment(x: float, y: float, x1: float, y1: float, x2: float, y2: float) -> bool:
    cross = (x - x1) * (y2 - y1) - (y - y1) * (x2 - x1)
    if abs(cross) > 1e-12:
        return False
    return min(x1, x2) - 1e-12 <= x <= max(x1, x2) + 1e-12 and min(y1, y2) - 1e-12 <= y <= max(y1, y2) + 1e-12


def foot_point(box: Box) -> Point:
    """Bottom centre of a box: where the object touches the ground."""
    return ((box[0] + box[2]) / 2.0, box[3])


def centre(box: Box) -> Point:
    return ((box[0] + box[2]) / 2.0, (box[1] + box[3]) / 2.0)


def iou(a: Box, b: Box) -> float:
    left, top = max(a[0], b[0]), max(a[1], b[1])
    right, bottom = min(a[2], b[2]), min(a[3], b[3])
    if right <= left or bottom <= top:
        return 0.0
    inter = (right - left) * (bottom - top)
    union = (a[2] - a[0]) * (a[3] - a[1]) + (b[2] - b[0]) * (b[3] - b[1]) - inter
    return inter / union if union > 0 else 0.0


def valid_box(box: Sequence[float]) -> bool:
    if not isinstance(box, (list, tuple)) or len(box) != 4:
        return False
    if any(isinstance(v, bool) or not isinstance(v, (int, float)) for v in box):
        return False
    return 0.0 <= box[0] < box[2] <= 1.0 and 0.0 <= box[1] < box[3] <= 1.0


def segments_cross(a: Sequence[float], b: Sequence[float], c: Sequence[float], d: Sequence[float]) -> bool:
    """Segment a-b properly crosses segment c-d (touching an end does not count)."""
    return _segments_cross(a, b, c, d)
