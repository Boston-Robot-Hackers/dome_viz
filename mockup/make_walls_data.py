#!/usr/bin/env python3
# make_walls_data — the TF18.0 wall mockup's data, from a real run's /map
# Author: Pito Salas and Claude Code
# Version: 2
# Created: 2026-12-16
# Updated: 2026-12-16
# Open Source Under MIT license
"""Write mockup/walls_data.js for `walls_highlighter.html` (TF18.0).

Plays every /map in a bag through the real FloorPlanner, in order, as the
bridge does, and keeps the last plan as the page's own `floor_plan` message.

Usage: make_walls_data.py <bag_dir>
"""

import json
import pathlib
import sys

import rosbag2_py
from nav_msgs.msg import OccupancyGrid
from rclpy.serialization import deserialize_message

from dome_viz.floor_plan import FloorPlanner, OccupancyData
from dome_viz.page_messages import floor_plan_message

OUT_PATH = pathlib.Path(__file__).with_name("walls_data.js")


def occupancy_from(grid: OccupancyGrid) -> OccupancyData:
    origin = grid.info.origin.position
    return OccupancyData(
        width=grid.info.width,
        height=grid.info.height,
        resolution_m=grid.info.resolution,
        origin_xy_m=(origin.x, origin.y),
        cells=grid.data,
    )


def last_plan_message(bag_dir: str) -> dict:
    reader = rosbag2_py.SequentialReader()
    reader.open(
        rosbag2_py.StorageOptions(uri=bag_dir),
        rosbag2_py.ConverterOptions("cdr", "cdr"),
    )
    reader.set_filter(rosbag2_py.StorageFilter(topics=["/map"]))
    planner, plan = FloorPlanner(), None
    while reader.has_next():
        raw = reader.read_next()[1]  # (topic, data, time)
        plan = planner.update(occupancy_from(deserialize_message(raw, OccupancyGrid)))
    if plan is None:
        raise SystemExit(f"No /map in {bag_dir}")
    return floor_plan_message(plan)


def main() -> None:
    if len(sys.argv) != 2:
        raise SystemExit(__doc__)
    message = last_plan_message(sys.argv[1])
    message["bag"] = pathlib.Path(sys.argv[1]).name
    OUT_PATH.write_text(f"window.WALLS_PLAN = {json.dumps(message)};\n")
    print(
        f"{OUT_PATH}: {len(message['walls'])} lines, "
        f"{len(message['wall_cells'])} wall cells, {len(message['clutter'])} clutter"
    )


if __name__ == "__main__":
    main()
