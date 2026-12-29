#!/usr/bin/env python3
# test_go_to — goals sent and refused, and the cancel on a stop
# Author: Pito Salas and Claude Code
# Version: 2
# Created: 2026-12-16
# Updated: 2026-12-29
# Open Source Under MIT license
"""`GoTo` alone, with its publisher and cancel client swapped for recorders.

The last tests use the whole bridge with a stand-in Nav2 on the tests' own ROS
domain (`conftest.py`), so a goal cannot reach the real robot.
"""

import math
import threading
import time
from types import SimpleNamespace

import pytest
import rclpy
from action_msgs.msg import GoalInfo
from action_msgs.srv import CancelGoal
from geometry_msgs.msg import PoseStamped
from rclpy.executors import SingleThreadedExecutor
from rclpy.parameter import Parameter
from std_msgs.msg import Bool

from dome_viz import bridge_node, go_to
from dome_viz.bridge_node import BridgeNode
from dome_viz.go_to import CANCEL_SERVICE, GOAL_TOPIC, IN_FLIGHT_S, GoTo
from dome_viz.nav_state import ACTIVE, GoalData
from dome_viz.run_history import Pose2D

PAGE = object()


class FakeAnswer:
    """A future that is answered when the test says so."""

    def __init__(self):
        self.callbacks: list = []

    def add_done_callback(self, callback) -> None:
        self.callbacks.append(callback)

    def give(self, cancelled: int) -> None:
        self.goals = [GoalInfo()] * cancelled
        for callback in self.callbacks:
            callback(self)

    def result(self):
        return SimpleNamespace(goals_canceling=self.goals)


class FakeCanceller:
    def __init__(self):
        self.is_ready = True
        self.answers: list = []

    def service_is_ready(self) -> bool:
        return self.is_ready

    def call_async(self, request) -> FakeAnswer:
        self.answers.append(FakeAnswer())
        return self.answers[-1]


@pytest.fixture(scope="module", autouse=True)
def ros():
    rclpy.init()
    yield
    rclpy.shutdown()


@pytest.fixture
def goer():
    node = rclpy.create_node("go_to_under_test")
    place = SimpleNamespace(xy=(1.0, 1.0))
    subject = GoTo(node, threading.Lock(), lambda: place.xy)
    subject.place = place
    subject.poses = []
    subject.publisher = SimpleNamespace(publish=subject.poses.append)
    subject.canceller = FakeCanceller()
    yield subject
    node.destroy_node()


def send(goer: GoTo, goal_xy: tuple = (1.0, 3.0)) -> None:
    goer.on_goto(PAGE, goal_xy)
    goer.push_goal()


def test_a_click_is_published_once_facing_away_from_the_robot(goer):
    send(goer)
    goer.push_goal()
    (pose,) = goer.poses
    assert pose.header.frame_id == "map"
    assert (pose.header.stamp.sec, pose.header.stamp.nanosec) == (0, 0)
    assert (pose.pose.position.x, pose.pose.position.y) == (1.0, 3.0)
    turn = 2 * math.atan2(pose.pose.orientation.z, pose.pose.orientation.w)
    assert turn == pytest.approx(math.pi / 2)


def test_nothing_is_published_on_the_servers_thread(goer):
    goer.on_goto(PAGE, (1.0, 3.0))
    assert not goer.poses


def test_a_goal_while_stopped_is_refused_and_not_kept_for_later(goer):
    goer.take_stop(Bool(data=True))
    send(goer)
    goer.take_stop(Bool(data=False))
    goer.push_goal()
    assert not goer.poses


def test_a_goal_before_the_robot_is_on_a_map_is_refused(goer):
    goer.place.xy = None
    send(goer)
    assert not goer.poses


def test_a_stop_cancels_until_nav2_says_it_did(goer):
    send(goer)
    goer.take_stop(Bool(data=True))
    goer.canceller.answers[0].give(cancelled=1)
    goer.take_stop(Bool(data=True))
    assert len(goer.canceller.answers) == 1


def test_a_cancel_that_overtook_its_goal_is_repeated(goer):
    send(goer)
    goer.take_stop(Bool(data=True))
    goer.canceller.answers[0].give(cancelled=0)
    goer.take_stop(Bool(data=True))
    assert len(goer.canceller.answers) == 2


def test_an_empty_answer_for_an_old_goal_ends_the_cancelling(goer, monkeypatch):
    send(goer)
    later_s = time.monotonic() + IN_FLIGHT_S
    monkeypatch.setattr(go_to, "time", SimpleNamespace(monotonic=lambda: later_s))
    goer.take_stop(Bool(data=True))
    goer.canceller.answers[0].give(cancelled=0)
    goer.take_stop(Bool(data=True))
    assert len(goer.canceller.answers) == 1


def test_a_stop_leaves_goals_that_were_not_ours(goer):
    goer.take_stop(Bool(data=True))
    assert not goer.canceller.answers


def stops_cancelled(goer: GoTo) -> int:
    goer.take_stop(Bool(data=True))
    return len(goer.canceller.answers)


def test_a_stop_after_our_goal_has_ended_cancels_nothing(goer):
    """I04: the cancel means every goal, so it would end the explorer's."""
    send(goer)
    goer.on_goals([GoalData("ours", 5.0, ACTIVE)])
    goer.on_goals([GoalData("ours", 5.0, "succeeded")])
    goer.on_goals([GoalData("ours", 5.0, "succeeded"), GoalData("its", 9.0, ACTIVE)])
    assert stops_cancelled(goer) == 0


def test_a_stop_while_our_goal_runs_still_cancels_it(goer):
    send(goer)
    goer.on_goals([GoalData("ours", 5.0, ACTIVE)])
    goer.on_goals([GoalData("ours", 5.0, ACTIVE)])
    assert stops_cancelled(goer) == 1


def test_a_goal_that_replaced_ours_is_not_cancelled(goer):
    goer.on_goals([GoalData("old", 1.0, "succeeded")])
    send(goer)
    goer.on_goals([GoalData("old", 1.0, "succeeded"), GoalData("ours", 5.0, ACTIVE)])
    goer.on_goals([GoalData("ours", 5.0, "aborted"), GoalData("its", 9.0, ACTIVE)])
    assert stops_cancelled(goer) == 0


def test_a_goal_running_before_ours_is_not_taken_for_ours(goer):
    """The explorer's goal is still listed when ours goes out, then ends."""
    goer.on_goals([GoalData("its", 1.0, ACTIVE)])
    send(goer)
    goer.on_goals([GoalData("its", 1.0, "aborted")])
    assert stops_cancelled(goer) == 1


def test_our_second_goal_is_cancelled_though_the_first_has_ended(goer):
    send(goer)
    goer.on_goals([GoalData("first", 5.0, ACTIVE)])
    send(goer, (2.0, 2.0))
    goer.on_goals([GoalData("first", 5.0, "aborted"), GoalData("second", 6.0, ACTIVE)])
    assert stops_cancelled(goer) == 1


def test_a_goal_nav2_never_listed_is_not_cancelled_later(goer, monkeypatch):
    """Sent with Nav2 away: the goal listed long after is another's."""
    send(goer)
    later_s = time.monotonic() + IN_FLIGHT_S
    monkeypatch.setattr(go_to, "time", SimpleNamespace(monotonic=lambda: later_s))
    goer.on_goals([GoalData("its", 9.0, ACTIVE)])
    assert stops_cancelled(goer) == 0


def test_a_release_cancels_nothing(goer):
    send(goer)
    goer.take_stop(Bool(data=False))
    assert not goer.canceller.answers


def test_with_nav2_away_the_cancel_is_tried_again(goer):
    send(goer)
    goer.canceller.is_ready = False
    goer.take_stop(Bool(data=True))
    goer.canceller.is_ready = True
    goer.take_stop(Bool(data=True))
    assert len(goer.canceller.answers) == 1


class FakeServer:
    """Keeps the callbacks the bridge gives its server; serves nothing."""

    def __init__(self, config, on_connect, on_camera_change, robot):
        self.on_stop, self.on_goto = robot.on_stop, robot.on_goto

    def start(self) -> None: ...

    def stop(self) -> None: ...

    def broadcast(self, messages: list) -> None: ...


def a_bridge(monkeypatch, **parameters) -> BridgeNode:
    monkeypatch.setattr(bridge_node, "WebServer", FakeServer)
    return BridgeNode([Parameter(name, value=v) for name, v in parameters.items()])


def test_without_teleop_the_bridge_can_send_no_goal(monkeypatch):
    bridge = a_bridge(monkeypatch)
    try:
        assert bridge.server.on_goto is None
        assert GOAL_TOPIC not in [p.topic_name for p in bridge.publishers]
    finally:
        bridge.destroy_node()


def test_the_bridge_knows_the_robots_place_only_once_there_is_a_map(monkeypatch):
    bridge = a_bridge(monkeypatch)
    try:
        bridge.feed(bridge.view.on_pose, Pose2D(2.0, 1.0, 0.0), Pose2D(0.0, 0.0, 0.0))
        assert bridge.robot_xy() is None
        bridge.view.has_run_map = True
        assert bridge.robot_xy() == (2.0, 1.0)
    finally:
        bridge.destroy_node()


def test_a_goal_reaches_nav2_and_the_pages_stop_cancels_it(monkeypatch):
    """Over real topics and the real service, with a stand-in for Nav2."""
    bridge = a_bridge(monkeypatch, teleop=True)
    monkeypatch.setattr(bridge.view, "has_run_map", True)
    monkeypatch.setattr(bridge.view, "robot", {"x": 0.0, "y": 0.0})
    nav2 = rclpy.create_node("stand_in_nav2")
    goals, cancels = [], []
    nav2.create_subscription(PoseStamped, GOAL_TOPIC, goals.append, 10)

    def cancel(request, response):
        cancels.append(request)
        response.goals_canceling = [GoalInfo()]
        return response

    nav2.create_service(CancelGoal, CANCEL_SERVICE, cancel)
    executor = SingleThreadedExecutor()
    executor.add_node(bridge)
    executor.add_node(nav2)

    def spin_until(condition) -> None:
        end_s = time.monotonic() + 5.0
        while not condition():
            assert time.monotonic() < end_s, "timed out"
            executor.spin_once(timeout_sec=0.02)

    try:
        spin_until(lambda: bridge.count_subscribers(GOAL_TOPIC))
        bridge.server.on_goto(PAGE, (2.0, 0.0))
        spin_until(lambda: goals)
        assert goals[0].pose.position.x == 2.0
        bridge.server.on_stop(True)
        spin_until(lambda: cancels)
        assert not any(cancels[0].goal_info.goal_id.uuid)
    finally:
        executor.shutdown()
        nav2.destroy_node()
        bridge.destroy_node()
