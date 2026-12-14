#!/usr/bin/env python3
# wall_fit — fit straight wall segments to occupancy-grid wall cells
# Author: Pito Salas and Claude Code
# Version: 2
# Created: 2026-11-14
# Updated: 2026-12-14
# Open Source Under MIT license
"""Turn scattered wall cells into a few straight lines, floor-plan style.

1. `main_direction`: the rotation (0-90 degrees) at which the wall points pile
   up most sharply into rows and columns, i.e. the room's own axes. It is
   flat on ragged maps (on one real map 45 degrees scores within 3 % of the
   true 37), so it is only used for the first, small maps. `edge_direction`
   reads the direction of the wall edges instead, then refines it by a few
   degrees on the same score; the planner re-picks the direction with it.
2. `fit_lines`: in that rotated frame, take horizontal then vertical lines
   greedily: the densest row of points, split into runs at gaps wider than a
   doorway, keeping runs long enough to be walls. Points a line uses are
   marked, and the rest are clutter.
3. `snap_corners`: an end that stops just short of (or overshoots) a crossing
   wall is moved onto it, so corners close.

Lines live in the rotated frame as `Line(axis, level, start, end)`, axis being
the coordinate held constant; `to_segment` rotates one back to `map` metres.
numpy only, no ROS.
"""

import math
from dataclasses import dataclass

import numpy as np

ANGLE_STEP_DEG = 1.0
LINE_BAND_M = 0.12  # points within this of a line belong to it
MIN_LINE_POINTS = 6
MIN_SEGMENT_M = 0.30
MAX_GAP_M = 0.30  # a gap wider than this splits a wall (doorways)
CORNER_SNAP_M = 0.30
HORIZONTAL, VERTICAL = 1, 0  # the axis a line holds constant
EDGE_BLUR_PASSES = 3
REFINE_SPAN_DEG = 3.0
REFINE_STEP_DEG = 0.25


@dataclass
class Line:
    axis: int
    level: float
    start: float
    end: float

    def snap_end(self, value: float) -> None:
        if abs(self.start - value) <= CORNER_SNAP_M:
            self.start = value
        if abs(self.end - value) <= CORNER_SNAP_M:
            self.end = value

    def spans(self, value: float, margin_m: float) -> bool:
        return self.start - margin_m <= value <= self.end + margin_m


def rotate(points: np.ndarray, angle_rad: float) -> np.ndarray:
    """Rotate N x 2 points counter-clockwise by `angle_rad` about the origin."""
    cos, sin = math.cos(angle_rad), math.sin(angle_rad)
    return points @ np.array([[cos, sin], [-sin, cos]])


def pile_up_score(points: np.ndarray, angle_rad: float, resolution_m: float) -> float:
    """How sharply the points pile into rows and columns when turned back."""
    turned = rotate(points, -angle_rad)
    score = 0.0
    for axis in (0, 1):
        bins = np.floor(turned[:, axis] / resolution_m).astype(int)
        counts = np.bincount(bins - bins.min()).astype(float)
        score += float((counts**2).sum())
    return score


def main_direction(points: np.ndarray, resolution_m: float) -> float:
    """Rotation (rad, 0 to pi/2) that best lines the points up with x and y."""
    best_angle, best_score = 0.0, -1.0
    for degrees in np.arange(0.0, 90.0, ANGLE_STEP_DEG):
        angle_rad = math.radians(degrees)
        score = pile_up_score(points, angle_rad, resolution_m)
        if score > best_score:
            best_angle, best_score = angle_rad, score
    return best_angle


def edge_direction(points: np.ndarray, resolution_m: float) -> float:
    """Rotation (rad, 0 to pi/2) of the walls, from the direction of their edges.

    The points become a blurred mask; the gradient directions, weighted by
    strength and averaged four-fold (so a wall and the one square to it agree),
    give the room's direction; REFINE_SPAN_DEG either way is then searched on
    `pile_up_score` for the sharpest rows. Needs at least a few points.
    """
    low = points.min(axis=0) - 0.5
    size = np.ceil((points.max(axis=0) - low) / resolution_m).astype(int) + 2
    mask = np.zeros((size[1], size[0]))
    cells = ((points - low) / resolution_m).astype(int)
    mask[cells[:, 1], cells[:, 0]] = 1.0
    for _ in range(EDGE_BLUR_PASSES):
        mask = (mask + np.roll(mask, 1, 0) + np.roll(mask, -1, 0)) / 3
        mask = (mask + np.roll(mask, 1, 1) + np.roll(mask, -1, 1)) / 3
    grad_y, grad_x = np.gradient(mask)
    weight = np.hypot(grad_x, grad_y)
    fourfold = (weight * np.exp(4j * np.arctan2(grad_y, grad_x))).sum()
    coarse_rad = (np.angle(fourfold) / 4) % (math.pi / 2)
    offsets = np.arange(-REFINE_SPAN_DEG, REFINE_SPAN_DEG + 1e-9, REFINE_STEP_DEG)
    candidates = [coarse_rad + math.radians(offset) for offset in offsets]
    scores = [pile_up_score(points, angle, resolution_m) for angle in candidates]
    return candidates[int(np.argmax(scores))] % (math.pi / 2)


def runs_along(values: np.ndarray) -> list:
    """Split 1-D positions into (start, end, indices) runs at gaps > MAX_GAP_M."""
    order = np.argsort(values)
    ordered = values[order]
    breaks = np.nonzero(np.diff(ordered) > MAX_GAP_M)[0]
    starts = np.concatenate(([0], breaks + 1))
    ends = np.concatenate((breaks, [len(ordered) - 1]))
    return [
        (float(ordered[first]), float(ordered[last]), order[first : last + 1])
        for first, last in zip(starts, ends, strict=True)
    ]


def take_lines(
    points: np.ndarray, used: np.ndarray, axis: int, resolution_m: float
) -> list:
    """Greedy lines holding coordinate `axis` constant.

    Points in a kept line are marked in `used`. Points in a band whose runs are
    too short are skipped only for the rest of this pass, so the other
    direction can still use them; otherwise they end up as clutter.
    """
    lines = []
    along = 1 - axis
    tried = np.zeros(len(points), dtype=bool)
    while True:
        free = ~used & ~tried
        if free.sum() < MIN_LINE_POINTS:
            return lines
        bins = np.round(points[free, axis] / resolution_m).astype(int)
        values, counts = np.unique(bins, return_counts=True)
        if counts.max() < MIN_LINE_POINTS:
            return lines
        centre = values[counts.argmax()] * resolution_m
        near_centre = free & (np.abs(points[:, axis] - centre) <= LINE_BAND_M)
        level = float(np.median(points[near_centre, axis]))
        band = np.nonzero(free & (np.abs(points[:, axis] - level) <= LINE_BAND_M))[0]
        tried[band] = True
        for start, end, members in runs_along(points[band, along]):
            if end - start >= MIN_SEGMENT_M and len(members) >= MIN_LINE_POINTS:
                lines.append(Line(axis, level, start, end))
                used[band[members]] = True


def fit_lines(points: np.ndarray, resolution_m: float) -> tuple:
    """Rotated-frame points (N x 2) -> (lines, mask of points the lines use)."""
    used = np.zeros(len(points), dtype=bool)
    if len(points) < MIN_LINE_POINTS:
        return [], used
    lines = take_lines(points, used, HORIZONTAL, resolution_m)
    lines += take_lines(points, used, VERTICAL, resolution_m)
    return lines, used


def snap_corners(lines: list) -> None:
    """Close corners: move ends near a crossing perpendicular line onto it."""
    horizontal = [line for line in lines if line.axis == HORIZONTAL]
    vertical = [line for line in lines if line.axis == VERTICAL]
    for across in horizontal:
        for upright in vertical:
            if upright.spans(across.level, CORNER_SNAP_M) and across.spans(
                upright.level, CORNER_SNAP_M
            ):
                across.snap_end(upright.level)
                upright.snap_end(across.level)


def to_segment(line: Line, angle_rad: float) -> list:
    """A rotated-frame line -> [x1, y1, x2, y2] in `map` metres."""
    if line.axis == HORIZONTAL:
        ends = np.array([[line.start, line.level], [line.end, line.level]])
    else:
        ends = np.array([[line.level, line.start], [line.level, line.end]])
    (x1, y1), (x2, y2) = rotate(ends, angle_rad)
    return [round(float(value), 3) for value in (x1, y1, x2, y2)]
