#!/usr/bin/env python3
# bridge_node — ROS adapter that feeds the dome_viz web page
# Author: Pito Salas and Claude Code
# Version: 23
# Created: 2026-11-14
# Updated: 2026-12-14
# Open Source Under MIT license
"""ROS 2 node that turns the robot's topics into messages for the web page.

One `ViewState` holds everything the page shows and this node is its only
adapter. Subscriptions and timers run on `rclpy`'s executor while the web
server runs on its own thread, so **every `ViewState` call is made under
`self.lock`** — including `on_connect`, which the server calls from its own
thread the moment a page opens.

- `/map` uses slam_toolbox's QoS (reliable, transient local), so a page
  opened late still receives the current map.
- The robot pose is a TF lookup on a timer rather than a topic:
  `odom -> ROBOT_FRAME` and `map -> odom`, composed into the robot's pose in
  `map`. A lookup that fails, **or that answers only with
  a transform older than TF_STALE_S**, is skipped rather than guessed at — see
  `tf_poses`.
- **Until this run's first map, `odom` stands in for `map`**, so the robot,
  trail and laser show from the first odometry rather than once SLAM is up.
  After a map has arrived a missing `map -> odom` hides the robot again; see
  `lookup_in_map`.
- **A scan waits for its transform.** `/scan` is stamped ~45 ms ahead of
  the newest `map -> laser` transform, so looking it up at its own stamp at
  once almost always extrapolates. The newest scan is held in `pending_scan`
  and retried on the pose timer until TF reaches its stamp; a newer scan
  replaces it. A blocking wait cannot work: the TF listener shares this
  single-threaded executor.
- **The camera costs the Pi nothing while nobody watches it.** Each page
  picks its own picture (F10), and a topic is subscribed only while some page
  with the panel on has picked it. The server's callback merely records the
  topics wanted; `reconcile_pictures` on the pose timer creates and destroys
  the subscriptions, so that work happens on the executor's thread rather
  than the server's. The 1 s tick reads the list of pictures off the graph
  and tells the pages when it changes. **A picked topic that nobody publishes
  waits**: it is subscribed once it is in that list, and then kept through
  its publisher's restarts until no page wants it.
- **Teleop is the node's only output to the robot, and off unless asked
  for.** With the `teleop` parameter on (and never with `replay`, when there
  is no robot to drive) the pages may send drive directions. Sim time alone
  does not turn it off: the Gazebo sim runs on sim time and has a robot
  (dome2 F06). As with the
  camera, the server's callback only updates `Teleop`'s rules under the lock;
  `push_drive`, on its own timer, publishes whatever is then due on
  `/cmd_vel_page`, one of dome2's `twist_mux` inputs (F06). With it off there
  is no drive publisher at all. **`main` handles
  SIGINT and SIGTERM itself** rather than leaving them to `rclpy`, whose
  handler invalidates the context first: `destroy_node` could not then
  publish the stop it owes a robot that was being driven. `Teleop` is timed by
  the monotonic clock, not the node's, so a stopped `/clock` cannot hold off
  its stop-on-silence.
- **The master stop (F06) is on whatever `teleop` says**, and off only on
  a replay. The node hears `/stop`, tells every page its value, and
  `push_stop`, on its own timer, publishes what `MasterStop` says is due:
  `/stop` itself, and the zeros on `/cmd_vel_stop`. The server's callback
  only presses the button under the lock, as with drive. The node never
  releases by itself: a stop holds when it shuts down.
- **Nav2 (F04)**: the action status, `/plan` and the
  explorer's status feed `view.nav` directly, never `heard`, so a goal
  cannot start a run. `nav_inputs` does the converting. The explorer's
  markers feed `view.frontiers` the same way (F08).
- **Function lights (F05) add no subscription.** Evidence the view does not
  already get goes to `view.saw`: a raw `/scan` (before TF places it), a
  fresh `map -> odom` on the pose timer, any explorer status, and, on the
  1 s tick, a publisher on the graph for Nav2's status or `/oak/detections`
  and the ESP32's node on the graph (F09). Reading the graph sends nothing to
  the Pi.
- Pushes are rate-limited inside `ViewState` already (the laser to ~5 Hz, the
  run graphs to ~1 point per 2 s) and it returns nothing when there is
  nothing new, so a fast topic cannot flood the browser.
"""

import math
import signal
import threading
import time
from dataclasses import asdict
from functools import partial
from pathlib import Path

import rclpy
from action_msgs.msg import GoalStatusArray
from ament_index_python.packages import get_package_share_directory
from dome_semantic_msgs.msg import SemanticTargetArray
from dome_telemetry_msgs.msg import BatteryStats
from geometry_msgs.msg import Twist
from nav_msgs.msg import OccupancyGrid, Odometry
from nav_msgs.msg import Path as PlanPath
from rclpy.executors import ExternalShutdownException
from rclpy.node import Node
from rclpy.qos import (
    QoSDurabilityPolicy,
    QoSProfile,
    QoSReliabilityPolicy,
    qos_profile_sensor_data,
)
from rclpy.signals import SignalHandlerOptions
from rclpy.time import Time
from sensor_msgs.msg import CompressedImage, LaserScan
from std_msgs.msg import Bool, String
from visualization_msgs.msg import MarkerArray

from dome_viz.class_labels import (
    PROFILE_PACKAGE,
    PROFILE_RELATIVE,
    default_profile_path,
    profiles_by_label,
)
from dome_viz.function_lights import is_esp32_listed
from dome_viz.master_stop import MasterStop
from dome_viz.nav_inputs import (
    explore_state_of,
    frontier_points_of,
    goals_of,
    plan_points_of,
)
from dome_viz.pictures import pictures_message, pictures_of
from dome_viz.robot_inputs import occupancy_of, scan_of, targets_of
from dome_viz.run_history import Pose2D
from dome_viz.teleop import STOPPED, Direction, DriveLimits, Teleop, Velocity
from dome_viz.tf_poses import TfPoses
from dome_viz.view_state import ViewState
from dome_viz.web_server import ServerConfig, WebServer

MAP_FRAME = "map"
ODOM_FRAME = "odom"
ROBOT_FRAME = "base_footprint"
CMD_VEL_TOPIC = "/cmd_vel_page"
STOP_TOPIC = "/stop"
STOP_ZEROS_TOPIC = "/cmd_vel_stop"
NAV_STATUS_TOPIC = "/navigate_to_pose/_action/status"
PLAN_TOPIC = "/plan"
LOCAL_COSTMAP_TOPIC = "/local_costmap/costmap"
EXPLORE_TOPIC = "/explore/status"
EXPLORE_MARKERS_TOPIC = "/explore/markers"
VISION_TOPIC = "/oak/detections"  # only its publisher is checked, never received
POSE_PERIOD_S = 0.1
# Twice the page's 10 Hz, so a command or a stop waits at most 50 ms.
DRIVE_PERIOD_S = 0.05
# Half the zeros' 0.1 s spacing, so each goes out within 50 ms of its time.
STOP_PERIOD_S = 0.05
TICK_PERIOD_S = 1.0

MAP_QOS = QoSProfile(
    depth=1,
    reliability=QoSReliabilityPolicy.RELIABLE,
    durability=QoSDurabilityPolicy.TRANSIENT_LOCAL,
)
# An action's status is latched like the map, so a late subscriber gets it.
NAV_STATUS_QOS = MAP_QOS


class BridgeNode(Node):
    """Topics in, page messages out; see the module docstring."""

    def __init__(self, parameter_overrides: list | None = None):
        super().__init__("dome_viz_bridge", parameter_overrides=parameter_overrides)
        host = self.declare_parameter("host", "0.0.0.0").value
        port = self.declare_parameter("port", 8080).value
        profile_path = self.declare_parameter(
            "class_profile_path", default_profile_path()
        ).value

        self.lock = threading.Lock()
        self.view = ViewState(self.profiles(profile_path))
        self.pictures: list = []
        self.wanted_pictures: frozenset = frozenset()
        self.picture_subscriptions: dict = {}
        self.pending_scan: LaserScan | None = None
        self.pending_costmap: OccupancyGrid | None = None
        self.is_replay = self.declare_parameter("replay", False).value
        self.teleop = self.teleop_if_on()
        self.master_stop = self.master_stop_if_on()

        self.tf_poses = TfPoses(self)

        static_dir = Path(get_package_share_directory("dome_viz")) / "static"
        self.server = WebServer(
            ServerConfig(static_dir, host, port),
            self.on_connect,
            self.on_camera_change,
            None if self.teleop is None else self.on_drive,
            None if self.master_stop is None else self.on_stop,
        )
        self.subscribe()
        if self.teleop is not None:
            self.cmd_vel = self.create_publisher(Twist, CMD_VEL_TOPIC, 10)
            self.create_timer(DRIVE_PERIOD_S, self.push_drive)
            self.get_logger().info(f"teleop is on: the page can drive {CMD_VEL_TOPIC}")
        if self.master_stop is not None:
            self.stop_publisher = self.create_publisher(Bool, STOP_TOPIC, 10)
            self.stop_zeros = self.create_publisher(Twist, STOP_ZEROS_TOPIC, 10)
            self.create_subscription(Bool, STOP_TOPIC, self.take_stop, 10)
            self.create_timer(STOP_PERIOD_S, self.push_stop)
        self.create_timer(POSE_PERIOD_S, self.push_pose)
        self.create_timer(TICK_PERIOD_S, self.push_tick)
        self.server.start()
        self.get_logger().info(f"page at http://{host}:{port}/")

    def profiles(self, path: str) -> dict:
        if not path:
            self.get_logger().warning(
                f"no class profiles found: looked for {PROFILE_PACKAGE}'s "
                f"{PROFILE_RELATIVE}; targets will show raw labels"
            )
            return {}
        return profiles_by_label(path)

    def teleop_if_on(self) -> Teleop | None:
        """The drive rules, or None when the page must not drive the robot.

        Off unless the `teleop` parameter asks for it, and off on a replay
        whatever it says: a replay has no robot, and a command published then
        would reach any real one that happened to be on the network. Sim
        time alone does not count: the Gazebo sim has a robot to drive.
        """
        is_wanted = self.declare_parameter("teleop", False).value
        limits = DriveLimits(
            self.declare_parameter("teleop_linear_mps", 0.15).value,
            self.declare_parameter("teleop_angular_radps", 0.35).value,
        )
        fast_limits = DriveLimits(
            self.declare_parameter("teleop_fast_linear_mps", 0.25).value,
            self.declare_parameter("teleop_fast_angular_radps", 0.45).value,
        )
        if not is_wanted:
            return None
        if self.is_replay:
            self.get_logger().warning("teleop stays off: this is a replay")
            return None
        return Teleop(limits, fast_limits)

    def master_stop_if_on(self) -> MasterStop | None:
        """The stop's rules, or None on a replay, for the reason teleop is off."""
        if self.is_replay:
            return None
        return MasterStop()

    def subscribe(self) -> None:
        self.create_subscription(OccupancyGrid, "/map", self.take_map, MAP_QOS)
        self.create_subscription(
            LaserScan, "/scan", self.take_scan, qos_profile_sensor_data
        )
        self.create_subscription(
            SemanticTargetArray, "/semantic/targets", self.take_targets, 10
        )
        self.create_subscription(
            BatteryStats, "/telemetry/battery", self.take_battery, 10
        )
        self.create_subscription(Odometry, "/odom", self.take_odom, 10)
        self.create_subscription(
            OccupancyGrid, LOCAL_COSTMAP_TOPIC, self.take_costmap, 10
        )
        self.subscribe_nav()

    def subscribe_nav(self) -> None:
        """Nav2 and the explorer (F04). Not the action's feedback: it comes at
        100 Hz, and subscribing would make the Pi send it (see `nav_state`)."""
        self.create_subscription(
            GoalStatusArray, NAV_STATUS_TOPIC, self.take_nav_status, NAV_STATUS_QOS
        )
        self.create_subscription(PlanPath, PLAN_TOPIC, self.take_plan, 10)
        self.create_subscription(String, EXPLORE_TOPIC, self.take_explore, 10)
        self.create_subscription(
            MarkerArray, EXPLORE_MARKERS_TOPIC, self.take_explore_markers, 10
        )

    def now_s(self) -> float:
        """Node time, so `use_sim_time` carries through to bag replay."""
        return self.get_clock().now().nanoseconds * 1e-9

    def feed(self, method, *view_args) -> None:
        """One `ViewState` call under the lock, and its messages to the pages."""
        with self.lock:
            messages = method(*view_args, self.now_s())
        if messages:
            self.server.broadcast(messages)

    def lookup_in_map(self, child: str, when: Time) -> Pose2D | None:
        """`child`'s pose in `map`, with `odom` standing in until a map exists.

        Before SLAM is up nothing places `odom` in `map`, and the robot starts
        at the map's origin anyway, so the two are taken to coincide. Once this
        run has a map the stand-in stops: a missing `map -> odom` then means
        SLAM has died, and the robot must not be drawn in the wrong place.
        """
        pose = self.tf_poses.lookup(MAP_FRAME, child, when)
        if pose is not None:
            return pose
        with self.lock:
            has_map = self.view.has_run_map
        if has_map:
            return None
        if child == ODOM_FRAME:
            return Pose2D(0.0, 0.0, 0.0)
        return self.tf_poses.lookup(ODOM_FRAME, child, when)

    def take_map(self, grid: OccupancyGrid) -> None:
        self.feed(self.view.on_map, occupancy_of(grid))

    def take_targets(self, array: SemanticTargetArray) -> None:
        self.feed(self.view.on_targets, targets_of(array))

    def take_battery(self, stats: BatteryStats) -> None:
        self.feed(self.view.on_battery, stats.percent, stats.power_w)

    def take_nav_status(self, array: GoalStatusArray) -> None:
        self.feed(self.view.nav.on_status, goals_of(array))

    def take_plan(self, path: PlanPath) -> None:
        points = plan_points_of(path)
        if points is None:
            self.get_logger().warning(
                f"plan dropped: frame {path.header.frame_id!r}, not map", once=True
            )
            return
        self.feed(self.view.nav.on_plan, points)

    def take_explore(self, message: String) -> None:
        self.feed(self.view.saw, "explore")
        try:
            state = explore_state_of(message)
        except ValueError as error:
            self.get_logger().warning(f"explorer status skipped: {error}", once=True)
            return
        self.feed(self.view.nav.on_explore, state)

    def take_explore_markers(self, array: MarkerArray) -> None:
        points = frontier_points_of(array)
        if points is None:
            self.get_logger().warning("frontiers dropped: not in map", once=True)
            return
        self.feed(self.view.frontiers.on_points, points)

    def take_odom(self, odometry: Odometry) -> None:
        linear = odometry.twist.twist.linear
        self.feed(self.view.on_speed, math.hypot(linear.x, linear.y))

    def take_scan(self, scan: LaserScan) -> None:
        self.feed(self.view.saw, "scan")
        self.pending_scan = scan
        self.resolve_scan()

    def resolve_scan(self) -> None:
        """Send the pending scan once TF can place the laser at its stamp."""
        scan = self.pending_scan
        if scan is None:
            return
        lidar_in_map = self.lookup_in_map(
            scan.header.frame_id, Time.from_msg(scan.header.stamp)
        )
        if lidar_in_map is None:
            return
        self.pending_scan = None
        self.feed(self.view.on_scan, lidar_in_map, scan_of(scan))

    def take_costmap(self, grid: OccupancyGrid) -> None:
        self.pending_costmap = grid
        self.resolve_costmap()

    def resolve_costmap(self) -> None:
        """Send the pending costmap once TF can place its frame at its stamp."""
        grid = self.pending_costmap
        if grid is None:
            return
        map_from_costmap = self.lookup_in_map(
            grid.header.frame_id, Time.from_msg(grid.header.stamp)
        )
        if map_from_costmap is None:
            return
        self.pending_costmap = None
        self.feed(
            self.view.local_costmap.on_costmap, occupancy_of(grid), map_from_costmap
        )

    def take_picture(self, topic: str, image: CompressedImage) -> None:
        self.feed(self.view.on_camera)
        self.server.send_camera(topic, bytes(image.data))

    def push_pose(self) -> None:
        self.reconcile_pictures()
        self.resolve_scan()
        self.resolve_costmap()
        latest = Time()
        robot_in_odom = self.tf_poses.lookup(ODOM_FRAME, ROBOT_FRAME, latest)
        map_from_odom = self.tf_poses.lookup(MAP_FRAME, ODOM_FRAME, latest)
        if map_from_odom is not None:
            self.feed(self.view.saw, "localized")
        else:
            map_from_odom = self.lookup_in_map(ODOM_FRAME, latest)
        if robot_in_odom is None or map_from_odom is None:
            return
        self.feed(self.view.on_pose, robot_in_odom, map_from_odom)

    def push_tick(self) -> None:
        for light, topic in (("nav2", NAV_STATUS_TOPIC), ("vision", VISION_TOPIC)):
            if self.count_publishers(topic):
                self.feed(self.view.saw, light)
        if is_esp32_listed(self.get_node_names_and_namespaces()):
            self.feed(self.view.saw, "esp32")
        self.take_pictures(
            pictures_of(self.get_topic_names_and_types(), self.count_publishers)
        )
        self.feed(self.view.tick)

    def take_pictures(self, pictures: list) -> None:
        """The pictures published now; the pages hear of it only on a change."""
        if pictures == self.pictures:
            return
        with self.lock:
            self.pictures = pictures
        self.server.broadcast([pictures_message(pictures)])

    def on_connect(self) -> list:
        """A page opened; runs on the web server's thread, hence the lock."""
        with self.lock:
            snapshot = self.view.snapshot(self.now_s())
            stop_message = self.stop_message()
            pictures = pictures_message(self.pictures)
        return [self.teleop_message(), stop_message, pictures, *snapshot]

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
        self.get_logger().info(f"a page pressed {'Stop' if is_stop else 'Release'}")

    def take_stop(self, message: Bool) -> None:
        with self.lock:
            is_changed = self.master_stop.on_heard(message.data, time.monotonic())
            stop_message = self.stop_message()
        if is_changed:
            self.server.broadcast([stop_message])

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

    def on_camera_change(self, topics: frozenset) -> None:
        """Also the server's thread: only record the wish, never subscribe."""
        with self.lock:
            self.wanted_pictures = topics

    def reconcile_pictures(self) -> None:
        """Match the subscriptions to what the pages want, on our thread."""
        with self.lock:
            wanted = self.wanted_pictures
        for topic in self.picture_subscriptions.keys() - wanted:
            self.destroy_subscription(self.picture_subscriptions.pop(topic))
            self.get_logger().info(f"no page wants {topic}: subscription dropped")
        for topic in (wanted & set(self.pictures)) - self.picture_subscriptions.keys():
            self.picture_subscriptions[topic] = self.create_subscription(
                CompressedImage,
                topic,
                partial(self.take_picture, topic),
                qos_profile_sensor_data,
            )
            self.get_logger().info(f"a page wants {topic}: subscribed")

    def destroy_node(self) -> None:
        self.server.stop()
        if self.teleop is not None and self.teleop.needs_stop():
            self.publish_velocity(STOPPED)
        super().destroy_node()


def stop_on_sigterm(signal_number, frame) -> None:
    raise KeyboardInterrupt


def main():
    rclpy.init(signal_handler_options=SignalHandlerOptions.NO)
    signal.signal(signal.SIGTERM, stop_on_sigterm)
    node = BridgeNode()
    try:
        rclpy.spin(node)
    except (KeyboardInterrupt, ExternalShutdownException):
        pass  # Ctrl-C or the launcher's SIGTERM: a normal stop
    finally:
        node.destroy_node()
        rclpy.try_shutdown()
