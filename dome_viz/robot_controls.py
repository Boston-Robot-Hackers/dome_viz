#!/usr/bin/env python3
# robot_controls — the bridge's only outputs to the robot: drive and master stop
# Author: Pito Salas and Claude Code
# Version: 3
# Created: 2026-12-16
# Updated: 2026-12-23
# Open Source Under MIT license
"""Publishes what `Teleop` and `MasterStop` decide, on the bridge's node.

- **Teleop is off unless asked for.** With the `teleop` parameter on (and
  never with `replay`, when there is no robot to drive) the pages may send
  drive directions. Sim time alone does not turn it off: the Gazebo sim runs
  on sim time and has a robot (dome2 F06). The server's callback only updates
  `Teleop`'s rules under the lock; `push_drive`, on its own timer, publishes
  whatever is then due on `/cmd_vel_page`, one of dome2's `twist_mux` inputs
  (F06). With it off there is no drive publisher at all. `Teleop` is timed by
  the monotonic clock, not the node's, so a stopped `/clock` cannot hold off
  its stop-on-silence.
- **The master stop (F06) is on whatever `teleop` says**, and off only on
  a replay. It hears `/stop`, tells every page its value, and `push_stop`, on
  its own timer, publishes what `MasterStop` says is due: `/stop` itself, and
  the zeros on `/cmd_vel_stop`. The server's callback only presses the button
  under the lock, as with drive. **It releases once, at startup**
  (`MasterStop.released_at_start`), so the state is known and a lock left by a
  viewer that died while stopped is cleared. After that nothing here releases
  by itself: a stop holds when the bridge shuts down.
- **At shutdown** `stop_if_driving` publishes the zero still owed to a robot
  that was being driven.
"""

import threading
import time
from collections.abc import Callable
from dataclasses import asdict

from geometry_msgs.msg import Twist
from rclpy.node import Node
from std_msgs.msg import Bool

from dome_viz.master_stop import MasterStop
from dome_viz.teleop import STOPPED, Direction, DriveLimits, Teleop, Velocity

CMD_VEL_TOPIC = "/cmd_vel_page"
STOP_TOPIC = "/stop"
STOP_ZEROS_TOPIC = "/cmd_vel_stop"
# Twice the page's 10 Hz, so a command or a stop waits at most 50 ms.
DRIVE_PERIOD_S = 0.05
# Half the zeros' 0.1 s spacing, so each goes out within 50 ms of its time.
STOP_PERIOD_S = 0.05


class RobotControls:
    """Drive and stop, each present or not; see the module docstring.

    `lock` is the bridge's; `broadcast` sends messages to every page.
    """

    def __init__(
        self,
        node: Node,
        lock: threading.Lock,
        broadcast: Callable[[list], None],
        is_replay: bool,
    ):
        self.node = node
        self.lock = lock
        self.broadcast = broadcast
        self.is_replay = is_replay
        self.teleop = self.teleop_if_on()
        self.master_stop = self.master_stop_if_on()
        if self.teleop is not None:
            self.cmd_vel = node.create_publisher(Twist, CMD_VEL_TOPIC, 10)
            node.create_timer(DRIVE_PERIOD_S, self.push_drive)
            node.get_logger().info(f"teleop is on: the page can drive {CMD_VEL_TOPIC}")
        if self.master_stop is not None:
            self.stop_publisher = node.create_publisher(Bool, STOP_TOPIC, 10)
            self.stop_zeros = node.create_publisher(Twist, STOP_ZEROS_TOPIC, 10)
            node.create_subscription(Bool, STOP_TOPIC, self.take_stop, 10)
            node.create_timer(STOP_PERIOD_S, self.push_stop)

    @property
    def can_drive(self) -> bool:
        return self.teleop is not None

    @property
    def can_stop(self) -> bool:
        return self.master_stop is not None

    def teleop_if_on(self) -> Teleop | None:
        """The drive rules, or None when the page must not drive the robot.

        Off unless the `teleop` parameter asks for it, and off on a replay
        whatever it says: a replay has no robot, and a command published then
        would reach any real one that happened to be on the network. Sim
        time alone does not count: the Gazebo sim has a robot to drive.
        """
        is_wanted = self.node.declare_parameter("teleop", False).value
        limits = DriveLimits(
            self.node.declare_parameter("teleop_linear_mps", 0.15).value,
            self.node.declare_parameter("teleop_angular_radps", 0.35).value,
        )
        fast_limits = DriveLimits(
            self.node.declare_parameter("teleop_fast_linear_mps", 0.25).value,
            self.node.declare_parameter("teleop_fast_angular_radps", 0.45).value,
        )
        if not is_wanted:
            return None
        if self.is_replay:
            self.node.get_logger().warning("teleop stays off: this is a replay")
            return None
        return Teleop(limits, fast_limits)

    def master_stop_if_on(self) -> MasterStop | None:
        """The stop's rules, or None on a replay, for the reason teleop is off.

        It starts by releasing, so the state is known from the first tick (I03).
        """
        if self.is_replay:
            return None
        return MasterStop.released_at_start(time.monotonic())

    def teleop_message(self) -> dict:
        """Whether the page may drive, and each arrow's speeds for its legend."""
        if self.teleop is None:
            return {"type": "teleop", "is_on": False}
        return {
            "type": "teleop",
            "is_on": True,
            "speeds": {
                "normal": asdict(self.teleop.limits),
                "fast": asdict(self.teleop.fast_limits),
            },
        }

    def stop_message(self) -> dict:
        """The stop's state for the pages; call under the lock."""
        if self.master_stop is None:
            return {"type": "master_stop", "is_on": False, "state": None}
        return {"type": "master_stop", "is_on": True, "state": self.master_stop.state}

    def on_stop(self, is_stop: bool) -> None:
        """The server's thread: press the button, never publish."""
        with self.lock:
            if is_stop:
                self.master_stop.press_stop(time.monotonic())
            else:
                self.master_stop.press_release(time.monotonic())
        self.node.get_logger().info(
            f"a page pressed {'Stop' if is_stop else 'Release'}"
        )

    def take_stop(self, message: Bool) -> None:
        with self.lock:
            is_changed = self.master_stop.on_heard(message.data, time.monotonic())
            stop_message = self.stop_message()
        if is_changed:
            self.broadcast([stop_message])

    def push_stop(self) -> None:
        with self.lock:
            due = self.master_stop.due(time.monotonic())
        if due is None:
            return
        if due.stop is not None:
            self.stop_publisher.publish(Bool(data=due.stop))
        if due.is_zero:
            self.stop_zeros.publish(Twist())

    def on_drive(self, page: object, direction: Direction | None) -> None:
        """The server's thread: only update the rules, never publish.

        `direction` is None when `page` has closed.
        """
        with self.lock:
            if direction is None:
                self.teleop.on_page_closed(page)
            else:
                self.teleop.on_drive(page, direction, time.monotonic())

    def push_drive(self) -> None:
        with self.lock:
            velocity = self.teleop.due(time.monotonic())
        if velocity is not None:
            self.publish_velocity(velocity)

    def publish_velocity(self, velocity: Velocity) -> None:
        twist = Twist()
        twist.linear.x = velocity.linear_mps
        twist.angular.z = velocity.angular_radps
        self.cmd_vel.publish(twist)

    def stop_if_driving(self) -> None:
        """At shutdown: the zero still owed to a robot that was being driven."""
        if self.teleop is not None and self.teleop.needs_stop():
            self.publish_velocity(STOPPED)
