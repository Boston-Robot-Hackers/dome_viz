#!/usr/bin/env python3
# go_to — sends a page's Go to click to Nav2, and cancels it on a stop
# Author: Pito Salas and Claude Code
# Version: 2
# Created: 2026-12-16
# Updated: 2026-12-29
# Open Source Under MIT license
"""Publishes a clicked point on `/goal_pose`, on the bridge's node (F17).

- **Built only with teleop on**, for teleop's reason: the page has no login.
- **`/goal_pose` is the topic rviz2's 2D Goal Pose uses**; Nav2's `bt_navigator`
  turns each pose into a goal, replacing the one before.
- **The goal's stamp is zero**, "the latest transform", so the viewer's clock and
  the robot's need not agree.
- **A goal is refused** while stopped, and before there is a map with the robot
  placed in it.
- **A stop cancels the goal**, whoever pressed it. twist_mux only holds the wheels:
  without the cancel, Nav2 drives on to the goal after Release (seen in the sim,
  2026-12-14).
- **Only while our goal runs.** The cancel request is empty, which means every
  goal, so it must not go out once ours has ended, or a stop would end the
  explorer's goal too (I04). `/goal_pose` gives no id back, so ours is found in
  Nav2's status list: the newest goal not listed before we sent, seen within
  `IN_FLIGHT_S`. When that goal is no longer active there is nothing of ours
  to cancel; nor if no new goal showed in that time. **With no status heard
  the stop cancels as before**: one cancel too many is safer than a robot
  that drives on.
- **The cancel is repeated** at each `/stop` true heard, about once a second while
  stopped, until Nav2 answers that it cancelled something. So one lost, or one
  that overtook its goal on the way to Nav2, is made good. An empty answer ends
  it too once the goal is `IN_FLIGHT_S` old: that goal had already ended.

The server's callback only leaves the point under the lock; `push_goal`, on its
own timer, publishes it.
"""

import math
import threading
import time
from collections.abc import Callable

from action_msgs.srv import CancelGoal
from geometry_msgs.msg import PoseStamped
from rclpy.node import Node
from std_msgs.msg import Bool

from dome_viz.goal_point import heading_towards
from dome_viz.nav_state import ACTIVE
from dome_viz.robot_controls import STOP_TOPIC

GOAL_TOPIC = "/goal_pose"
CANCEL_SERVICE = "/navigate_to_pose/_action/cancel_goal"
GOAL_PERIOD_S = 0.05
IN_FLIGHT_S = 2.0


class GoTo:
    """Goals from the pages; see the module docstring.

    `lock` is the bridge's. `robot_xy` gives the robot's place in `map`, or None
    while that is not known; it is called under the lock.
    """

    def __init__(
        self,
        node: Node,
        lock: threading.Lock,
        robot_xy: Callable[[], tuple | None],
    ):
        self.node = node
        self.lock = lock
        self.robot_xy = robot_xy
        self.wanted_xy: tuple | None = None
        self.is_stopped = False
        self.sent_s: float | None = None  # when our goal went out; None: none to cancel
        self.goal_id: str | None = None  # our goal in Nav2's status, once seen there
        self.listed_ids: set = set()  # Nav2's goals at the last status
        self.ids_before: set = set()  # and when our goal went out
        self.publisher = node.create_publisher(PoseStamped, GOAL_TOPIC, 10)
        self.canceller = node.create_client(CancelGoal, CANCEL_SERVICE)
        node.create_subscription(Bool, STOP_TOPIC, self.take_stop, 10)
        node.create_timer(GOAL_PERIOD_S, self.push_goal)

    def on_goto(self, page: object, goal_xy: tuple) -> None:
        """The server's thread: only leave the point, never publish."""
        with self.lock:
            self.wanted_xy = goal_xy

    def push_goal(self) -> None:
        with self.lock:
            goal_xy, self.wanted_xy = self.wanted_xy, None
            robot_xy = self.robot_xy()
        if goal_xy is None:
            return
        if self.is_stopped or robot_xy is None:
            why = (
                "the robot is stopped" if self.is_stopped else "it is not on a map yet"
            )
            self.node.get_logger().warning(f"ignoring a Go to: {why}")
            return
        self.sent_s = time.monotonic()
        self.goal_id, self.ids_before = None, self.listed_ids
        self.publisher.publish(goal_pose(goal_xy, heading_towards(goal_xy, robot_xy)))
        self.node.get_logger().info(f"a page sent the robot to {goal_xy}")

    def take_stop(self, message: Bool) -> None:
        self.is_stopped = message.data
        if not self.is_stopped or self.sent_s is None:
            return
        if not self.canceller.service_is_ready():
            self.node.get_logger().warning(
                "cannot cancel the goal: Nav2 is not answering. "
                "The robot may drive on to it after Release"
            )
            return
        # An empty request, zero id and zero stamp, means every goal.
        answer = self.canceller.call_async(CancelGoal.Request())
        answer.add_done_callback(self.take_cancel_answer)

    def on_goals(self, goals: list) -> None:
        """Nav2's status list, as `GoalData`: drop our goal once it has ended."""
        self.listed_ids = {goal.goal_id for goal in goals}
        if self.sent_s is None:
            return
        if self.goal_id is None:
            new = [goal for goal in goals if goal.goal_id not in self.ids_before]
            if time.monotonic() - self.sent_s >= IN_FLIGHT_S:
                self.sent_s = None  # ours never showed; a new goal now is another's
                return
            if not new:
                return
            self.goal_id = max(new, key=lambda goal: goal.stamp_s).goal_id
        is_running = any(
            goal.goal_id == self.goal_id and goal.state == ACTIVE for goal in goals
        )
        if not is_running:
            self.sent_s = None

    def take_cancel_answer(self, answer) -> None:
        if self.sent_s is None:
            return
        is_in_flight = time.monotonic() - self.sent_s < IN_FLIGHT_S
        if answer.result().goals_canceling or not is_in_flight:
            self.sent_s = None


def goal_pose(goal_xy: tuple, heading_rad: float) -> PoseStamped:
    pose = PoseStamped()
    pose.header.frame_id = "map"
    pose.pose.position.x, pose.pose.position.y = map(float, goal_xy)
    pose.pose.orientation.z = math.sin(heading_rad / 2)
    pose.pose.orientation.w = math.cos(heading_rad / 2)
    return pose
