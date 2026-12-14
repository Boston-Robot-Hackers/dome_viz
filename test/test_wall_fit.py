#!/usr/bin/env python3
# test_wall_fit — straight-line fitting of wall points
# Author: Pito Salas and Claude Code
# Version: 2
# Created: 2026-11-14
# Updated: 2026-12-14
# Open Source Under MIT license

import math

import numpy as np
import pytest

from dome_viz.wall_fit import (
    HORIZONTAL,
    VERTICAL,
    Line,
    edge_direction,
    fit_lines,
    main_direction,
    snap_corners,
    to_segment,
)

RESOLUTION_M = 0.05


def wall_run(start_xy_m, end_xy_m):
    """Cell-centre points every RESOLUTION_M from start to end, inclusive."""
    start, end = np.array(start_xy_m), np.array(end_xy_m)
    count = round(np.linalg.norm(end - start) / RESOLUTION_M) + 1
    return np.linspace(start, end, count)


def test_straight_run_gives_one_line():
    lines, used = fit_lines(wall_run((0.0, 1.0), (2.0, 1.0)), RESOLUTION_M)
    assert len(lines) == 1
    assert lines[0].axis == HORIZONTAL
    assert math.isclose(lines[0].level, 1.0)
    assert used.all()


def test_gap_wider_than_doorway_splits_wall():
    points = np.vstack(
        (wall_run((0.0, 0.0), (1.0, 0.0)), wall_run((1.4, 0.0), (2.4, 0.0)))
    )
    lines, _ = fit_lines(points, RESOLUTION_M)
    assert len(lines) == 2


def test_gap_narrower_than_doorway_keeps_wall_whole():
    points = np.vstack(
        (wall_run((0.0, 0.0), (1.0, 0.0)), wall_run((1.2, 0.0), (2.2, 0.0)))
    )
    lines, _ = fit_lines(points, RESOLUTION_M)
    assert len(lines) == 1


def test_too_few_points_is_all_clutter():
    lines, used = fit_lines(wall_run((0.0, 0.0), (0.1, 0.0)), RESOLUTION_M)
    assert lines == []
    assert not used.any()


def test_snap_closes_a_corner():
    across = Line(HORIZONTAL, level=0.0, start=0.1, end=2.0)
    upright = Line(VERTICAL, level=0.0, start=0.15, end=2.0)
    snap_corners([across, upright])
    assert across.start == 0.0
    assert upright.start == 0.0


def test_snap_leaves_far_ends_alone():
    across = Line(HORIZONTAL, level=0.0, start=1.0, end=2.0)
    upright = Line(VERTICAL, level=0.0, start=1.0, end=2.0)
    snap_corners([across, upright])
    assert (across.start, upright.start) == (1.0, 1.0)


def test_main_direction_finds_rotation():
    angle = math.radians(30)
    square = np.vstack(
        [
            wall_run((0.0, 0.0), (3.0, 0.0)),
            wall_run((0.0, 2.0), (3.0, 2.0)),
            wall_run((0.0, 0.0), (0.0, 2.0)),
            wall_run((3.0, 0.0), (3.0, 2.0)),
        ]
    )
    cos, sin = math.cos(angle), math.sin(angle)
    turned = square @ np.array([[cos, sin], [-sin, cos]])
    assert math.isclose(main_direction(turned, RESOLUTION_M), angle, abs_tol=0.02)


def test_to_segment_rotates_back():
    line = Line(HORIZONTAL, level=0.0, start=0.0, end=1.0)
    x1, y1, x2, y2 = to_segment(line, math.pi / 2)
    assert (x1, y1) == (0.0, 0.0)
    assert math.isclose(x2, 0.0, abs_tol=1e-3)
    assert math.isclose(y2, 1.0)


def turned_room_points(angle_deg: float, clutter_count: int = 0) -> np.ndarray:
    """A 6 by 4 m room turned by `angle_deg`, on a 5 cm grid, as cell centres."""
    angle = math.radians(angle_deg)
    corners = np.array([[0.0, 0.0], [6.0, 0.0], [6.0, 4.0], [0.0, 4.0]])
    cos, sin = math.cos(angle), math.sin(angle)
    corners = corners @ np.array([[cos, sin], [-sin, cos]])
    walls = [wall_run(corners[i], corners[(i + 1) % 4]) for i in range(4)]
    random = np.random.default_rng(3)
    for _ in range(clutter_count):
        start = random.uniform(-1.0, 1.0, 2) + corners.mean(axis=0)
        walls.append(wall_run(start, start + 0.4 * np.array([1.0, 1.0]) / math.sqrt(2)))
    cells = np.floor(np.vstack(walls) / RESOLUTION_M)
    return (np.unique(cells, axis=0) + 0.5) * RESOLUTION_M


@pytest.mark.parametrize("angle_deg", [0, 12, 20, 37, 45])
def test_edge_direction_finds_a_turned_room(angle_deg):
    points = turned_room_points(angle_deg, clutter_count=40)
    found = math.degrees(edge_direction(points, RESOLUTION_M))
    assert abs((found - angle_deg + 45) % 90 - 45) < 1.5


def test_edge_direction_is_within_a_quarter_turn():
    found = edge_direction(turned_room_points(80), RESOLUTION_M)
    assert 0.0 <= found < math.pi / 2
