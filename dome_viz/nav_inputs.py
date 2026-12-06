#!/usr/bin/env python3
# nav_inputs — Nav2 and explorer messages converted to plain values
# Author: Pito Salas and Claude Code
# Version: 2
# Created: 2026-12-02
# Updated: 2026-12-06
# Open Source Under MIT license
"""The ROS side of F04: message types in, `nav_state` inputs out.

Kept apart from `bridge_node` so that file does not grow further, and so the
conversions can be tested with hand-built messages and no running node.

- `goals_of`: the action status list. Accepted, executing and canceling all
  count as active: the robot is still on that goal. STATUS_UNKNOWN carries no
  goal state, so such an entry is left out.
- `plan_points_of`: `/plan` as (x, y) in `map`, or None if it is in another
  frame. Nav2's plan was seen in `map` (TF04.0); a plan in any other frame is
  refused rather than transformed by guess.
- `explore_state_of`: the explorer's JSON `state`. A message that is not that
  JSON raises ValueError, for the bridge to log.
- `frontier_points_of` (F08): the `frontiers` marker of `/explore/markers`
  as (x, y) in `map`. The explorer sends it every tick, as DELETE when not
  exploring, which gives an empty list. A marker in another frame gives
  None, as for the plan.
"""

import json

from action_msgs.msg import GoalStatus, GoalStatusArray
from nav_msgs.msg import Path
from std_msgs.msg import String
from visualization_msgs.msg import Marker, MarkerArray

from dome_viz.nav_state import ACTIVE, GoalData

MAP_FRAME = "map"
FRONTIER_NAMESPACE = "frontiers"
STATE_OF_STATUS = {
    GoalStatus.STATUS_ACCEPTED: ACTIVE,
    GoalStatus.STATUS_EXECUTING: ACTIVE,
    GoalStatus.STATUS_CANCELING: ACTIVE,
    GoalStatus.STATUS_SUCCEEDED: "succeeded",
    GoalStatus.STATUS_CANCELED: "cancelled",
    GoalStatus.STATUS_ABORTED: "aborted",
}


def goals_of(array: GoalStatusArray) -> list:
    return [
        GoalData(
            goal_id=bytes(entry.goal_info.goal_id.uuid).hex(),
            stamp_s=entry.goal_info.stamp.sec + entry.goal_info.stamp.nanosec * 1e-9,
            state=STATE_OF_STATUS[entry.status],
        )
        for entry in array.status_list
        if entry.status != GoalStatus.STATUS_UNKNOWN
    ]


def plan_points_of(path: Path) -> list | None:
    if path.poses and path.header.frame_id != MAP_FRAME:
        return None
    return [(pose.pose.position.x, pose.pose.position.y) for pose in path.poses]


def explore_state_of(message: String) -> str:
    try:
        return json.loads(message.data)["state"]
    except (json.JSONDecodeError, KeyError, TypeError) as error:
        raise ValueError(f"not explorer status JSON: {message.data!r}") from error


def frontier_points_of(array: MarkerArray) -> list | None:
    for marker in array.markers:
        if marker.ns != FRONTIER_NAMESPACE:
            continue
        if marker.action != Marker.ADD:
            return []
        if marker.header.frame_id != MAP_FRAME:
            return None
        return [(point.x, point.y) for point in marker.points]
    return []
