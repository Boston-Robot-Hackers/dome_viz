#!/usr/bin/env python3
# tf_poses — poses from TF, refusing the stale ones
# Author: Pito Salas and Claude Code
# Version: 1
# Created: 2026-12-03
# Updated: 2026-12-03
# Open Source Under MIT license
"""The robot's TF tree as flat poses, judged by their own stamps.

`tf2` has no idea of "too old", so `TfPoses.lookup` adds it: a transform
past TF_STALE_S is treated as absent. One past WRONG_CLOCK_S earns a single
warning, since a viewer on the wrong clock otherwise shows no robot and
gives no reason.
"""

from rclpy.node import Node
from rclpy.time import Time
from tf2_ros import TransformException
from tf2_ros.buffer import Buffer
from tf2_ros.transform_listener import TransformListener

from dome_viz.robot_inputs import pose2d_of, stamp_s
from dome_viz.run_history import Pose2D

# Generous against slam_toolbox's 20 Hz map -> odom (dome_nav's
# transform_publish_period is 0.05 s), tight enough that a gone robot stops
# being drawn well before QUIET_S makes the page say so.
TF_STALE_S = 2.0
# Long past a robot that just stopped: a transform this old usually means the
# viewer is not on the publisher's clock.
WRONG_CLOCK_S = 3600.0


class TfPoses:
    """`node`'s view of TF; see the module docstring."""

    def __init__(self, node: Node):
        self.node = node
        # With the node's clock, the buffer empties itself when a replay restarts.
        self.buffer = Buffer(node=node)
        self.listener = TransformListener(self.buffer, node)
        self.has_warned_of_clock = False

    def now_s(self) -> float:
        return self.node.get_clock().now().nanoseconds * 1e-9

    def lookup(self, parent: str, child: str, when: Time) -> Pose2D | None:
        """`child`'s pose in `parent`, or None when TF has no fresh answer.

        A `tf2` buffer only discards old transforms as new ones are inserted,
        so once a publisher stops, its last transform keeps being returned for
        ever. Anything older than TF_STALE_S is therefore treated as absent:
        a dead publisher's final transform is not where the robot is now, and
        returning it would draw a motionless robot as though it were live.
        """
        try:
            transform = self.buffer.lookup_transform(parent, child, when)
        except TransformException as error:
            self.node.get_logger().debug(f"no transform {parent} -> {child}: {error}")
            return None
        age_s = self.now_s() - stamp_s(transform.header.stamp)
        if age_s > TF_STALE_S:
            self.node.get_logger().debug(f"{parent} -> {child} is {age_s:.1f} s stale")
            self.warn_of_wrong_clock(f"{parent} -> {child}", age_s)
            return None
        return pose2d_of(transform.transform)

    def warn_of_wrong_clock(self, transform_name: str, age_s: float) -> None:
        """Say once why no robot shows: 10 Hz lookups would repeat it."""
        if age_s <= WRONG_CLOCK_S or self.has_warned_of_clock:
            return
        self.has_warned_of_clock = True
        self.node.get_logger().warning(
            f"{transform_name} is {age_s / 3600.0:.1f} hours old, so it is ignored. "
            "If a bag is playing, this viewer is on the wrong clock: use make replay"
        )
