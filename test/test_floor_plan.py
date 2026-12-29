#!/usr/bin/env python3
# test_floor_plan — occupancy grid cleanup and steady wall segments
# Author: Pito Salas and Claude Code
# Version: 5
# Created: 2026-11-14
# Updated: 2026-12-29
# Open Source Under MIT license

import pathlib

import numpy as np
import pytest
import yaml

from dome_viz.floor_plan import (
    FREE,
    OCCUPIED,
    UNKNOWN,
    OccupancyData,
    classify,
    fill_single_holes,
    floor_plan_of,
)

RESOLUTION_M = 0.05
FIXTURES = pathlib.Path(__file__).parent / "fixtures"


def occupancy(percent: np.ndarray, origin_xy_m=(0.0, 0.0)) -> OccupancyData:
    height, width = percent.shape
    return OccupancyData(
        width, height, RESOLUTION_M, origin_xy_m, percent.ravel().tolist()
    )


def free_grid(rows: int, cols: int) -> np.ndarray:
    return np.zeros((rows, cols), dtype=int)


def load_pgm_map(name: str) -> OccupancyData:
    """A map_saver .pgm + .yaml (trinary) as OccupancyGrid data."""
    meta = yaml.safe_load((FIXTURES / f"{name}.yaml").read_text())
    _, width, height, _, pixels = (
        (FIXTURES / f"{name}.pgm").read_bytes().split(maxsplit=4)
    )
    shape = (int(height), int(width))
    darkness = (255 - np.frombuffer(pixels, np.uint8).reshape(shape)) / 255.0
    percent = np.full(shape, -1, dtype=int)
    percent[darkness > meta["occupied_thresh"]] = 100
    percent[darkness < meta["free_thresh"]] = 0
    return occupancy(np.flipud(percent), tuple(meta["origin"][:2]))


def dots(plan) -> set:
    return {(round(x, 3), round(y, 3)) for x, y in plan.occupied_xy_m.tolist()}


def test_classify_thresholds():
    percent = np.array([[-1, 0, 24, 25, 65, 66, 100]])
    grid = classify(occupancy(percent))
    expected = [UNKNOWN, FREE, FREE, UNKNOWN, UNKNOWN, OCCUPIED, OCCUPIED]
    assert grid[0].tolist() == expected


def test_classify_rejects_wrong_cell_count():
    bad = OccupancyData(3, 3, RESOLUTION_M, (0.0, 0.0), [0] * 8)
    with pytest.raises(ValueError, match="8 cells, expected 9"):
        classify(bad)


def test_unknown_stays_unknown():
    percent = np.full((10, 10), -1)
    grid = classify(occupancy(percent))
    fill_single_holes(grid)
    assert (grid == UNKNOWN).all()


def test_single_hole_is_filled():
    percent = free_grid(5, 5)
    percent[2, 2] = -1
    grid = classify(occupancy(percent))
    fill_single_holes(grid)
    assert grid[2, 2] == FREE


def test_floor_marks_occupied_cells_as_seen():
    percent = free_grid(10, 10)
    percent[5, 1:9] = 100
    percent[0, :] = -1
    plan = floor_plan_of(occupancy(percent))
    assert set(np.unique(plan.floor)) == {UNKNOWN, FREE}
    assert (plan.floor[5, 1:9] == FREE).all()


def test_a_dot_is_at_its_cells_centre_from_the_maps_origin():
    percent = free_grid(4, 6)
    percent[1, 4] = 100
    plan = floor_plan_of(occupancy(percent, origin_xy_m=(-1.0, 2.0)))
    assert dots(plan) == {(-0.775, 2.075)}


def test_a_lone_occupied_cell_is_kept():
    """F27: the dots are the map's cells; a speck is not cleaned away."""
    percent = free_grid(10, 10)
    percent[5, 5] = 100
    assert len(floor_plan_of(occupancy(percent)).occupied_xy_m) == 1


def test_an_occupied_cell_among_unknown_ones_is_kept():
    percent = np.full((5, 5), -1)
    percent[2, 2] = 100
    assert len(floor_plan_of(occupancy(percent)).occupied_xy_m) == 1


def test_a_map_with_nothing_occupied_gives_no_dots():
    plan = floor_plan_of(occupancy(free_grid(4, 4)))
    assert plan.occupied_xy_m.shape == (0, 2)


def test_a_real_map_gives_one_dot_for_every_occupied_cell():
    real = load_pgm_map("f36run6")
    occupied = sum(1 for percent in real.cells if percent > 65)
    plan = floor_plan_of(real)
    assert occupied > 0
    assert len(dots(plan)) == len(plan.occupied_xy_m) == occupied
