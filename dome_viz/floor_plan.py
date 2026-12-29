#!/usr/bin/env python3
# floor_plan — an occupancy grid as the floor and occupied cells the page draws
# Author: Pito Salas and Claude Code
# Version: 5
# Created: 2026-11-14
# Updated: 2026-12-29
# Open Source Under MIT license
"""Turn slam_toolbox's `/map` into what the page draws.

1. `classify`: occupancy percent -> occupied / free / unknown, by threshold.
2. `fill_single_holes`: an unknown cell with three or four free neighbours
   becomes free. This touches the floor only, never an occupied cell.
3. **Every occupied cell goes out as one point**, at its centre in `map`
   metres. The dots on the page are the map's own cells: none dropped, none
   sorted into walls and clutter, no lines fitted (F27).

Grids are in `OccupancyGrid` order: row-major, row 0 at the lowest y. The
map's origin is taken to have zero yaw, as slam_toolbox publishes it.
"""

from collections.abc import Sequence
from dataclasses import dataclass

import numpy as np

UNKNOWN, FREE, OCCUPIED = 0, 1, 2
FREE_BELOW_PCT = 25
OCCUPIED_ABOVE_PCT = 65


@dataclass(frozen=True)
class OccupancyData:
    """`OccupancyGrid` contents; `cells` are -1 (unknown) or 0-100 percent."""

    width: int
    height: int
    resolution_m: float
    origin_xy_m: tuple
    cells: Sequence


@dataclass
class FloorPlan:
    """`floor` is height x width uint8, FREE or UNKNOWN (occupied cells are
    FREE: they have been seen). `occupied_xy_m` is every occupied cell's
    centre, N x 2 in `map` metres."""

    floor: np.ndarray
    occupied_xy_m: np.ndarray
    origin_xy_m: tuple
    resolution_m: float


def classify(occupancy: OccupancyData) -> np.ndarray:
    expected = occupancy.width * occupancy.height
    if len(occupancy.cells) != expected:
        raise ValueError(
            f"map has {len(occupancy.cells)} cells, expected {expected} "
            f"({occupancy.width} x {occupancy.height})"
        )
    shape = (occupancy.height, occupancy.width)
    values = np.asarray(occupancy.cells, dtype=np.int16).reshape(shape)
    grid = np.full(shape, UNKNOWN, dtype=np.uint8)
    grid[(values >= 0) & (values < FREE_BELOW_PCT)] = FREE
    grid[values > OCCUPIED_ABOVE_PCT] = OCCUPIED
    return grid


def fill_single_holes(grid: np.ndarray) -> None:
    """An unknown cell with at least three free neighbours (of four) is free."""
    padded = np.pad(grid, 1, constant_values=UNKNOWN)
    free_neighbours = (
        (padded[:-2, 1:-1] == FREE).astype(int)
        + (padded[2:, 1:-1] == FREE)
        + (padded[1:-1, :-2] == FREE)
        + (padded[1:-1, 2:] == FREE)
    )
    grid[(grid == UNKNOWN) & (free_neighbours >= 3)] = FREE


def floor_plan_of(occupancy: OccupancyData) -> FloorPlan:
    grid = classify(occupancy)
    fill_single_holes(grid)
    rows, cols = np.nonzero(grid == OCCUPIED)
    origin_x, origin_y = occupancy.origin_xy_m
    resolution = occupancy.resolution_m
    return FloorPlan(
        floor=np.where(grid == UNKNOWN, UNKNOWN, FREE).astype(np.uint8),
        occupied_xy_m=np.column_stack(
            (origin_x + (cols + 0.5) * resolution, origin_y + (rows + 0.5) * resolution)
        ),
        origin_xy_m=tuple(occupancy.origin_xy_m),
        resolution_m=resolution,
    )
