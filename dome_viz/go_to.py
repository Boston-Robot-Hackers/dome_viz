#!/usr/bin/env python3
# go_to — sends a page's Go to click to Nav2, and cancels it on a stop
# Author: Pito Salas and Claude Code
# Version: 1
# Created: 2026-12-16
# Updated: 2026-12-16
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
  2026-12-14). Only a goal sent from here is cancelled, so a stop leaves the
  explorer as it was.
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
