#!/usr/bin/env python3
# test_local_costmap — the blocked cells of Nav2's local costmap, placed in map
# Author: Pito Salas and Claude Code
# Version: 2
# Created: 2026-12-14
# Updated: 2026-12-14
# Open Source Under MIT license

import math

import pytest

from dome_viz.floor_plan import OccupancyData
from dome_viz.local_costmap import (
    LETHAL_COST,
    STALE_S,
    LocalCostmap,
    blocked_cells_in_map,
)
from dome_viz.run_history import Pose2D

ORIGIN = Pose2D(0.0, 0.0, 0.0)
CENTIMETRE_M = 0.011  # the cells are rounded to a centimetre


def costmap(cells: list, width: int = 3, origin_xy_m=(-0.15, -0.15)) -> OccupancyData:
    return OccupancyData(width, len(cells) // width, 0.05, origin_xy_m, cells)


def test_only_lethal_cells_are_blocked():
    cells = [0, 99, LETHAL_COST, -1, 50, 98, 0, 0, 0]
    (cell,) = blocked_cells_in_map(costmap(cells), ORIGIN)
    assert cell == pytest.approx([-0.025, -0.125], abs=CENTIMETRE_M)


def test_cell_centres_follow_the_window_origin():
    cells = [0] * 6 + [0, 0, LETHAL_COST]
    (cell,) = blocked_cells_in_map(costmap(cells, origin_xy_m=(1.0, 2.0)), ORIGIN)
    assert cell == pytest.approx([1.125, 2.125], abs=CENTIMETRE_M)


def test_the_pose_of_the_costmap_frame_places_the_cells():
    cells = [LETHAL_COST] + [0] * 8
    turned = Pose2D(10.0, 20.0, math.pi / 2)
    ((x_m, y_m),) = blocked_cells_in_map(costmap(cells, origin_xy_m=(1.0, 0.0)), turned)
    assert (x_m, y_m) == pytest.approx((9.975, 21.025), abs=CENTIMETRE_M)


def test_no_blocked_cell_gives_no_cells():
    assert blocked_cells_in_map(costmap([0] * 9), ORIGIN) == []


def blocked() -> OccupancyData:
    return costmap([LETHAL_COST] + [0] * 8)


def test_a_new_costmap_is_sent_once_while_unchanged():
    state = LocalCostmap()
    (message,) = state.on_costmap(blocked(), ORIGIN, 0.0)
    assert message["type"] == "local_costmap"
    assert message["cells"][0] == pytest.approx([-0.125, -0.125], abs=CENTIMETRE_M)
    assert message["resolution_m"] == pytest.approx(0.05)
    assert state.on_costmap(blocked(), ORIGIN, 0.5) == []


def test_a_costmap_frame_that_turned_is_sent_again():
    state = LocalCostmap()
    state.on_costmap(blocked(), ORIGIN, 0.0)
    (message,) = state.on_costmap(blocked(), Pose2D(0.0, 0.0, 0.2), 0.5)
    assert message["yaw"] == pytest.approx(0.2)


def test_cells_clear_when_no_costmap_comes():
    state = LocalCostmap()
    state.on_costmap(blocked(), ORIGIN, 0.0)
    assert state.tick(STALE_S - 0.1) == []
    (message,) = state.tick(STALE_S + 0.1)
    assert message["cells"] == []
    assert state.tick(STALE_S + 5.0) == []


def test_a_fresh_state_has_nothing_to_clear():
    assert LocalCostmap().tick(100.0) == []
    assert LocalCostmap().message()["cells"] == []
