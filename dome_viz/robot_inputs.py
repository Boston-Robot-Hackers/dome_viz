#!/usr/bin/env python3
# robot_inputs — the robot's ROS messages as the viewer's plain data
# Author: Pito Salas and Claude Code
# Version: 2
# Created: 2026-12-03
# Updated: 2026-12-22
# Open Source Under MIT license
"""Conversions from ROS messages, as free functions that need no node.

The counterpart of `nav_inputs` for the map, the scan, the targets, the
discovered objects and TF. Each returns the plain type `ViewState` takes, so
no ROS type gets past the bridge.

**Discovered objects are checked here**, at the boundary: an unknown
`schema_version` or status raises ValueError, since a changed layout reads as
garbage rather than failing (dome_semantic_msgs `10df697` added two fields
and kept version 1).
"""

import math

from dome_semantic_msgs.msg import (
    DiscoveredObject,
    DiscoveredObjectArray,
    SemanticTargetArray,
)
from nav_msgs.msg import OccupancyGrid
from sensor_msgs.msg import LaserScan

from dome_viz.discovered import DiscoveredData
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


DISCOVERED_SCHEMA_VERSION = 1  # with `name` and `description`, from `10df697`
STATUS_NAMES = {
    DiscoveredObject.STATUS_CANDIDATE: "candidate",
    DiscoveredObject.STATUS_PROMOTED: "promoted",
    DiscoveredObject.STATUS_DROPPED: "dropped",
    DiscoveredObject.STATUS_WALL: "wall",
    DiscoveredObject.STATUS_UNKNOWN: "unknown",
}


def discovered_of(array: DiscoveredObjectArray) -> list:
    """The objects as `DiscoveredData`; ValueError if any is not readable."""
    return [discovered_data(found) for found in array.objects]


def discovered_data(found: DiscoveredObject) -> DiscoveredData:
    if found.schema_version != DISCOVERED_SCHEMA_VERSION:
        raise ValueError(
            f"schema_version {found.schema_version}, "
            f"built for {DISCOVERED_SCHEMA_VERSION}"
        )
    if found.status not in STATUS_NAMES:
        raise ValueError(f"object {found.object_id}: unknown status {found.status}")
    return DiscoveredData(
        object_id=found.object_id,
        status=STATUS_NAMES[found.status],
        name=found.name,
        description=found.description,
        x_m=found.center.x,
        y_m=found.center.y,
        size_m=found.size_m,
        height_m=found.height_m,
        sighting_count=found.sighting_count,
        viewpoint_count=found.viewpoint_count,
        hit_frames=found.hit_frames,
        miss_frames=found.miss_frames,
        first_seen_s=stamp_s(found.first_seen),
        last_seen_s=stamp_s(found.last_seen),
    )


def scan_of(scan: LaserScan) -> ScanData:
    return ScanData(
        angle_min_rad=scan.angle_min,
        angle_increment_rad=scan.angle_increment,
        range_min_m=scan.range_min,
        range_max_m=scan.range_max,
        ranges_m=scan.ranges,
    )
