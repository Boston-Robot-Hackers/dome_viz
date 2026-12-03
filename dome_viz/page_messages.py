#!/usr/bin/env python3
# page_messages — robot data as the page's JSON pieces, with no state kept
# Author: Pito Salas and Claude Code
# Version: 1
# Created: 2026-12-03
# Updated: 2026-12-03
# Open Source Under MIT license
"""What `ViewState` sends, built by plain functions of their arguments.

- **Targets**: `target_entry` adds the display name, the short ID and the
  lost flag that a `SemanticTarget` does not carry.
- **Laser**: `laser_hits` turns a scan into hit points in `map`.
- **Floor plan**: `floor_plan_message` packs the floor grid as base64 and
  wraps the walls' angle to the smallest turn that squares them.

`TargetData` and `ScanData` are the plain inputs the bridge fills from the
ROS messages. Positions are `map` metres; times are node seconds.
"""

import base64
import math
from collections.abc import Sequence
from dataclasses import dataclass

from dome_viz.floor_plan import FloorPlan
from dome_viz.run_history import Pose2D, compose

LOST_TIMEOUT_S = 5.0  # dome_semantic's lost_timeout_s default
LASER_RAY_STRIDE = 3


@dataclass(frozen=True)
class TargetData:
    """One `SemanticTarget`: `label` is the detector's class, e.g. "can".

    Not the profile's `canonical_class` ("soda can") — assuming otherwise is
    what made the label lookup silently miss every time.
    """

    target_id: str
    label: str
    x_m: float
    y_m: float
    observation_count: int
    last_seen_s: float


@dataclass(frozen=True)
class ScanData:
    """One `LaserScan`, in the lidar's own frame."""

    angle_min_rad: float
    angle_increment_rad: float
    range_min_m: float
    range_max_m: float
    ranges_m: Sequence


def name_and_id(label: str, target_id: str, profiles: dict) -> tuple:
    """("soda can", "CN1"), as dome_semantic labels the camera image.

    `profiles` must be keyed by the **detector label** the robot publishes
    ("can"), not by `canonical_class` ("soda can") — the bridge joins the two
    through each profile's `detector_labels`.

    A profile's name is its `display_name`, or its `canonical_class` when it
    has none, since the canonical class is already the readable form. With no
    profile at all: the raw label, and its first two letters as the prefix.
    """
    profile = profiles.get(label)
    name = (profile.display_name or profile.canonical_class) if profile else label
    prefix = profile.abbrev if profile and profile.abbrev else label[:2].upper()
    return name, f"{prefix}{target_id}"


def target_entry(target: TargetData, profiles: dict, now_s: float) -> dict:
    name, short_id = name_and_id(target.label, target.target_id, profiles)
    seen_ago_s = now_s - target.last_seen_s
    return {
        "id": short_id,
        "name": name,
        "label": target.label,
        "x": round(target.x_m, 3),
        "y": round(target.y_m, 3),
        "observations": target.observation_count,
        "is_lost": seen_ago_s > LOST_TIMEOUT_S,
        "seen_ago_s": round(seen_ago_s, 1),
    }


def laser_hits(lidar_in_map: Pose2D, scan: ScanData) -> list:
    """Every LASER_RAY_STRIDE-th valid range as a hit point in `map` metres."""
    hits = []
    for index in range(0, len(scan.ranges_m), LASER_RAY_STRIDE):
        range_m = scan.ranges_m[index]
        if not scan.range_min_m <= range_m <= scan.range_max_m:
            continue
        angle = scan.angle_min_rad + index * scan.angle_increment_rad
        ray_end = Pose2D(range_m * math.cos(angle), range_m * math.sin(angle), 0.0)
        hit = compose(lidar_in_map, ray_end)
        hits.append([round(hit.x_m, 3), round(hit.y_m, 3)])
    return hits


def view_angle_rad(wall_angle_rad: float) -> float:
    """The smallest turn that squares the walls: a 0 to pi/2 angle wrapped to
    plus or minus pi/4, so a room at 80 degrees turns by -10, not 80."""
    if wall_angle_rad > math.pi / 4:
        return wall_angle_rad - math.pi / 2
    return wall_angle_rad


def floor_plan_message(plan: FloorPlan) -> dict:
    height, width = plan.floor.shape
    return {
        "type": "floor_plan",
        "width": width,
        "height": height,
        "resolution_m": plan.resolution_m,
        "origin": [round(value, 3) for value in plan.origin_xy_m],
        "floor": base64.b64encode(plan.floor.tobytes()).decode("ascii"),
        "walls": plan.walls,
        "wall_cells": plan.wall_cells_xy_m.round(3).tolist(),
        "clutter": plan.clutter_xy_m.round(3).tolist(),
        "angle_rad": round(view_angle_rad(plan.angle_rad), 4),
    }
