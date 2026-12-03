#!/usr/bin/env python3
# robot_inputs — the robot's ROS messages as the viewer's plain data
# Author: Pito Salas and Claude Code
# Version: 1
# Created: 2026-12-03
# Updated: 2026-12-03
# Open Source Under MIT license
"""Conversions from ROS messages, as free functions that need no node.

The counterpart of `nav_inputs` for the map, the scan, the targets and TF.
Each returns the plain type `ViewState` takes, so no ROS type gets past the
bridge.
"""

import math

from dome_semantic_msgs.msg import SemanticTargetArray
from nav_msgs.msg import OccupancyGrid
from sensor_msgs.msg import LaserScan

from dome_viz.floor_plan import OccupancyData
from dome_viz.page_messages import ScanData, TargetData
from dome_viz.run_history import Pose2D


def yaw_of(quaternion) -> float:
    """The yaw of a `geometry_msgs/Quaternion`, in radians."""
    along = 2.0 * (quaternion.w * quaternion.z + quaternion.x * quaternion.y)
    across = 1.0 - 2.0 * (quaternion.y**2 + quaternion.z**2)
    return math.atan2(along, across)


def pose2d_of(transform) -> Pose2D:
    """A `geometry_msgs/Transform` flattened to the floor."""
    return Pose2D(
        transform.translation.x, transform.translation.y, yaw_of(transform.rotation)
    )


def stamp_s(stamp) -> float:
    return stamp.sec + stamp.nanosec * 1e-9


def occupancy_of(grid: OccupancyGrid) -> OccupancyData:
    origin = grid.info.origin.position
    return OccupancyData(
        width=grid.info.width,
        height=grid.info.height,
        resolution_m=grid.info.resolution,
        origin_xy_m=(origin.x, origin.y),
        cells=grid.data,
    )


def targets_of(array: SemanticTargetArray) -> list:
    return [
        TargetData(
            target_id=target.target_id,
            label=target.label,
            x_m=target.pose.position.x,
            y_m=target.pose.position.y,
            observation_count=target.observation_count,
            last_seen_s=stamp_s(target.last_seen),
        )
        for target in array.targets
    ]


def scan_of(scan: LaserScan) -> ScanData:
    return ScanData(
        angle_min_rad=scan.angle_min,
        angle_increment_rad=scan.angle_increment,
        range_min_m=scan.range_min,
        range_max_m=scan.range_max,
        ranges_m=scan.ranges,
    )
