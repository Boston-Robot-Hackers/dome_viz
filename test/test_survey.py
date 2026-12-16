#!/usr/bin/env python3
# test_survey — Start and Stop survey against a stand-in explorer (F19)
# Author: Pito Salas and Claude Code
# Version: 2
# Created: 2026-12-16
# Updated: 2026-12-16
# Open Source Under MIT license
"""`Survey` with a stand-in explorer on the tests' own ROS domain (`conftest.py`),
so no goal can reach the real robot. Like the real one (TF19.1), the stand-in
runs one goal at a time and refuses a second."""

import threading
import time

import pytest
import rclpy
from dome_nav_msgs.action import ExploreArea
from rclpy.action import ActionClient, ActionServer, CancelResponse, GoalResponse
from rclpy.callback_groups import ReentrantCallbackGroup
from rclpy.executors import MultiThreadedExecutor
from std_msgs.msg import Bool

from dome_viz import survey
from dome_viz.robot_controls import STOP_TOPIC
from dome_viz.survey import ACTION_NAME, Survey

PAGE = object()
WAIT_S = 5.0


def wait_until(condition, timeout_s: float = WAIT_S) -> bool:
    end = time.monotonic() + timeout_s
    while time.monotonic() < end:
        if condition():
            return True
        time.sleep(0.02)
    return False


class FakeExplorer:
    """One goal at a time; feedback until cancelled, or until `finish_with`."""

    def __init__(self, node):
        self.goals_seen = 0
        self.active = 0
        self.finish_with: int | None = None
        self.is_closing = False  # the test is over: end any goal still running
        self.server = ActionServer(
            node,
            ExploreArea,
            ACTION_NAME,
            self.execute,
            goal_callback=self.take_goal,
            cancel_callback=lambda goal: CancelResponse.ACCEPT,
            callback_group=ReentrantCallbackGroup(),
        )

    def take_goal(self, goal) -> GoalResponse:
        self.goals_seen += 1
        return GoalResponse.REJECT if self.active else GoalResponse.ACCEPT

    def execute(self, goal):
        self.active += 1
        try:
            while not goal.is_cancel_requested:
                if self.is_closing:
                    goal.abort()
                    return ExploreArea.Result(outcome=ExploreArea.Result.STOPPED)
                if self.finish_with is not None:
                    goal.succeed()
                    return ExploreArea.Result(outcome=self.finish_with)
                feedback = ExploreArea.Feedback(
                    frontiers_remaining=5, explored_area_m2=12.5
                )
                goal.publish_feedback(feedback)
                time.sleep(0.05)
            goal.canceled()
            return ExploreArea.Result(outcome=ExploreArea.Result.STOPPED)
        finally:
            self.active -= 1


@pytest.fixture(scope="module", autouse=True)
def ros():
    rclpy.init()
    yield
    rclpy.shutdown()


@pytest.fixture
def world(monkeypatch):
    monkeypatch.setattr(survey, "TICK_PERIOD_S", 0.05)
    node = rclpy.create_node("survey_under_test")
    other = rclpy.create_node("survey_world")
    explorer = FakeExplorer(other)
    stop = other.create_publisher(Bool, STOP_TOPIC, 10)
    # Made early: a client made just before it sends can lose its first goal
    # while discovery settles.
    elsewhere = ActionClient(other, ExploreArea, ACTION_NAME)
    told: list = []
    subject = Survey(node, threading.Lock(), told.extend)
    executor = MultiThreadedExecutor()
    executor.add_node(node)
    executor.add_node(other)
    thread = threading.Thread(target=executor.spin, daemon=True)
    thread.start()
    assert wait_until(lambda: subject.state.is_server_up)
    assert elsewhere.wait_for_server(timeout_sec=WAIT_S)
    yield type(
        "World",
        (),
        {
            "survey": subject,
            "explorer": explorer,
            "stop": stop,
            "told": told,
            "elsewhere": elsewhere,
        },
    )
    explorer.is_closing = True
    executor.shutdown()
    node.destroy_node()
    other.destroy_node()


def last(told: list) -> dict:
    return told[-1]


def press_stop(world, is_stop: bool) -> None:
    world.stop.publish(Bool(data=is_stop))


def start(world) -> None:
    world.survey.on_command(PAGE, "start_survey")


def test_start_sends_one_survey_and_the_page_sees_it_run(world):
    start(world)
    assert wait_until(lambda: world.explorer.active == 1)
    assert wait_until(lambda: (last(world.told)["run"] or {}).get("frontiers") == 5)
    run = last(world.told)["run"]
    assert run["is_ours"]
    assert run["area_m2"] == 12.5
    assert last(world.told)["start_refusal"] == "running"


def test_a_second_start_while_running_sends_nothing(world):
    start(world)
    assert wait_until(lambda: world.explorer.active == 1)
    assert wait_until(lambda: world.survey.state.run is not None)
    start(world)
    time.sleep(0.3)
    assert world.explorer.goals_seen == 1


def test_stop_survey_ends_it_and_the_page_hears_it_stopped(world):
    start(world)
    assert wait_until(lambda: world.survey.state.is_ours())
    world.survey.on_command(PAGE, "stop_survey")
    assert wait_until(lambda: world.explorer.active == 0)
    assert wait_until(
        lambda: (last(world.told)["ending"] or {}).get("outcome") == "stopped"
    )
    assert last(world.told)["run"] is None


def test_a_finished_survey_reports_blocked_from_its_result(world):
    start(world)
    assert wait_until(lambda: world.survey.state.run is not None)
    world.explorer.finish_with = ExploreArea.Result.NO_TARGETS_BLOCKED
    assert wait_until(
        lambda: (last(world.told)["ending"] or {}).get("outcome") == "blocked"
    )
    assert last(world.told)["ending"]["frontiers"] == 5


def test_the_master_stop_cancels_a_survey_started_here(world):
    start(world)
    assert wait_until(lambda: world.survey.state.is_ours())
    press_stop(world, True)
    assert wait_until(lambda: world.explorer.active == 0)
    press_stop(world, False)
    time.sleep(0.3)
    assert world.explorer.goals_seen == 1


def test_start_is_refused_while_stopped(world):
    press_stop(world, True)
    assert wait_until(lambda: world.survey.state.is_stopped)
    start(world)
    time.sleep(0.3)
    assert world.explorer.goals_seen == 0
    assert last(world.told)["start_refusal"] == "stopped"


def test_a_survey_started_elsewhere_shows_survives_the_stop_and_can_be_ended(world):
    world.elsewhere.send_goal_async(ExploreArea.Goal(map_name=""))
    assert wait_until(lambda: world.told and last(world.told)["run"] is not None)
    assert not last(world.told)["run"]["is_ours"]
    press_stop(world, True)
    time.sleep(0.3)
    assert world.explorer.active == 1
    world.survey.on_command(PAGE, "stop_survey")
    assert wait_until(lambda: world.explorer.active == 0)
