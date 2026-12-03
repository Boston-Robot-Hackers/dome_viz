#!/usr/bin/env python3
# test_nav_inputs — Nav2 and explorer messages to nav_state's plain values
# Author: Pito Salas and Claude Code
# Version: 1
# Created: 2026-12-02
# Updated: 2026-12-02
# Open Source Under MIT license

import pytest
from action_msgs.msg import GoalStatus, GoalStatusArray
from geometry_msgs.msg import PoseStamped
from nav_msgs.msg import Path
from std_msgs.msg import String

from dome_viz.nav_inputs import explore_state_of, goals_of, plan_points_of


def a_status(uuid_byte: int, stamp_sec: int, status: int) -> GoalStatus:
    entry = GoalStatus(status=status)
    entry.goal_info.goal_id.uuid = [uuid_byte] * 16
    entry.goal_info.stamp.sec = stamp_sec
    return entry


def a_path(frame_id: str, points: list) -> Path:
    path = Path()
    path.header.frame_id = frame_id
    for x_m, y_m in points:
        pose = PoseStamped()
        pose.pose.position.x, pose.pose.position.y = x_m, y_m
        path.poses.append(pose)
    return path


@pytest.mark.parametrize(
    ("status", "state"),
    [
        (GoalStatus.STATUS_ACCEPTED, "active"),
        (GoalStatus.STATUS_EXECUTING, "active"),
        (GoalStatus.STATUS_CANCELING, "active"),
        (GoalStatus.STATUS_SUCCEEDED, "succeeded"),
        (GoalStatus.STATUS_CANCELED, "cancelled"),
        (GoalStatus.STATUS_ABORTED, "aborted"),
    ],
)
def test_each_status_maps_to_a_state(status, state):
    (goal,) = goals_of(GoalStatusArray(status_list=[a_status(1, 5, status)]))
    assert goal.state == state
    assert goal.stamp_s == 5.0
    assert goal.goal_id == "01" * 16


def test_unknown_status_is_left_out():
    array = GoalStatusArray(
        status_list=[
            a_status(1, 1, GoalStatus.STATUS_UNKNOWN),
            a_status(2, 2, GoalStatus.STATUS_EXECUTING),
        ]
    )
    assert [goal.goal_id for goal in goals_of(array)] == ["02" * 16]


def test_plan_in_map_becomes_points():
    path = a_path("map", [(0.0, 0.0), (1.0, 0.5)])
    assert plan_points_of(path) == [(0.0, 0.0), (1.0, 0.5)]


def test_plan_in_another_frame_is_refused():
    assert plan_points_of(a_path("odom", [(0.0, 0.0)])) is None


def test_empty_plan_is_no_points_whatever_its_frame():
    assert plan_points_of(a_path("", [])) == []


def test_explore_state_read_from_its_json():
    message = String(data='{"state": "EXPL", "reached": 0, "failed": 0}')
    assert explore_state_of(message) == "EXPL"


@pytest.mark.parametrize("data", ["not json", '{"reached": 0}', "[1, 2]"])
def test_bad_explore_status_raises(data):
    with pytest.raises(ValueError):
        explore_state_of(String(data=data))
