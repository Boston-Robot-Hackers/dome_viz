#!/usr/bin/env python3
# local_costmap — Nav2's blocked cells near the robot, as one page message
# Author: Pito Salas and Claude Code
# Version: 2
# Created: 2026-12-14
# Updated: 2026-12-14
# Open Source Under MIT license
"""The cells Nav2 treats as blocked right now, placed in `map` for the page (F12).

`/local_costmap/costmap` is a small window (3 m by 3 m at 5 cm) that follows
the robot, in the `odom` frame. Only the **lethal** cells (cost 100) are shown:
the margins around them (inscribed and inflated cost) cover most of the window
and would drown the map.

**Placed by the costmap's own frame and time.** The bridge looks up the pose of
the costmap's frame in `map` at the costmap's stamp and passes it here, so the
cells stay put on the map when the robot moves or SLAM's `map -> odom` jumps.

**Nothing old stays.** If no costmap has come for over STALE_S (Nav2 stopped, or
the link dropped), `tick` clears the cells; a new run starts with none. A
message goes out only when the cells changed.

Message: `{"type": "local_costmap", "resolution_m": 0.05, "yaw": rad,
"cells": [[x, y], ...]}`, the cell centres in `map` metres rounded to the
centimetre; the page draws each as a square turned by `yaw`.
"""

import numpy as np

from dome_viz.floor_plan import OccupancyData
from dome_viz.run_history import Pose2D

LETHAL_COST = 100
STALE_S = 5.0


def blocked_cells_in_map(costmap: OccupancyData, map_from_costmap: Pose2D) -> list:
    """Centres of the lethal cells, `[x, y]` in `map` metres, rounded to 1 cm."""
    shape = (costmap.height, costmap.width)
    rows, cols = np.nonzero(np.asarray(costmap.cells).reshape(shape) == LETHAL_COST)
    origin_x, origin_y = costmap.origin_xy_m
    local_x = origin_x + (cols + 0.5) * costmap.resolution_m
    local_y = origin_y + (rows + 0.5) * costmap.resolution_m
    cos, sin = np.cos(map_from_costmap.yaw_rad), np.sin(map_from_costmap.yaw_rad)
    map_x = map_from_costmap.x_m + cos * local_x - sin * local_y
    map_y = map_from_costmap.y_m + sin * local_x + cos * local_y
    return np.column_stack((map_x, map_y)).round(2).tolist()


class LocalCostmap:
    """The latest blocked cells and when they came; see the module docstring."""

    def __init__(self):
        self.cells: list = []
        self.resolution_m = 0.05
        self.yaw_rad = 0.0
        self.received_s: float | None = None

    def on_costmap(
        self, costmap: OccupancyData, map_from_costmap: Pose2D, now_s: float
    ) -> list:
        self.received_s = now_s
        cells = blocked_cells_in_map(costmap, map_from_costmap)
        yaw_rad = round(map_from_costmap.yaw_rad, 3)
        if cells == self.cells and yaw_rad == self.yaw_rad:
            return []
        self.cells, self.yaw_rad = cells, yaw_rad
        self.resolution_m = costmap.resolution_m
        return [self.message()]

    def tick(self, now_s: float) -> list:
        if not self.cells or now_s - self.received_s <= STALE_S:
            return []
        self.cells = []
        return [self.message()]

    def message(self) -> dict:
        return {
            "type": "local_costmap",
            "resolution_m": self.resolution_m,
            "yaw": self.yaw_rad,
            "cells": self.cells,
        }
