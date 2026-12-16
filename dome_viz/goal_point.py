#!/usr/bin/env python3
# goal_point — reads a page's Go to click and picks the final heading, free of ROS
# Author: Pito Salas and Claude Code
# Version: 1
# Created: 2026-12-16
# Updated: 2026-12-16
# Open Source Under MIT license
"""The point a page asks the robot to go to, in `map` metres (F17).

The page sends only where. The heading the robot should end with is along the
straight line from where it is now: nobody picks it, and a fixed one would make
the robot turn to an arbitrary direction at the end of every trip.
"""

import math


def goal_point_of(message: dict) -> tuple:
    """`(x_m, y_m)` from a page's goto message; raises on anything malformed.

    `json.loads` accepts NaN and Infinity, and a bool is an int in Python, so
    both are refused here rather than sent to Nav2.
    """
    goal_xy = (message["x"], message["y"])
    for part in goal_xy:
        is_number = isinstance(part, (int, float)) and not isinstance(part, bool)
        if not is_number or not math.isfinite(part):
            raise ValueError(f"not a map coordinate: {part!r}")
    return goal_xy


def heading_towards(goal_xy: tuple, robot_xy: tuple) -> float:
    return math.atan2(goal_xy[1] - robot_xy[1], goal_xy[0] - robot_xy[0])
