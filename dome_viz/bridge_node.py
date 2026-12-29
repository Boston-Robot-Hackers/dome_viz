#!/usr/bin/env python3
# bridge_node — ROS adapter that feeds the dome_viz web page
# Author: Pito Salas and Claude Code
# Version: 30
# Created: 2026-11-14
# Updated: 2026-12-29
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
- **The local costmap (F12) waits the same way**, in `pending_costmap`: it is
  placed by its own frame and stamp, and retried on the pose timer.
- **The camera pictures are `camera_feed`'s**, and **everything that drives
  or stops the robot is `robot_controls`'s**, except the Go to button's goals,
  which are `go_to`'s, and the command bank's survey, `survey`'s (F19), and Save
  map, `map_save`'s (F21). All work on this node, its timers and its lock.
- **`main` handles SIGINT and SIGTERM itself** rather than leaving them to
  `rclpy`, whose handler invalidates the context first: `destroy_node` could
  not then publish the stop it owes a robot that was being driven.
- **Nav2 (F04)**: the action status, `/plan` and the
  explorer's status feed `view.nav` directly, never `heard`, so a goal
  cannot start a run. `nav_inputs` does the converting. The explorer's
  markers feed `view.frontiers` the same way (F08), and dome_semantic's
  discovered objects `view.discovered` (F22); a list with a schema this
  viewer was not built for is skipped and logged once.
- **Function lights (F05) add no subscription.** Evidence the view does not
  already get goes to `view.saw`: a raw `/scan` (before TF places it), a
  fresh `map -> odom` on the pose timer, any explorer status, and, on the
  1 s tick, a publisher on the graph for Nav2's status, the camera's
  `/oak/image/compressed` (*Vision*), `/oak/detections` (*Detection*) or
  `/semantic/discovered` (*Discovery*, F26), and the ESP32's node on the graph
  (F09). Reading the graph sends nothing to the Pi.
- Pushes are rate-limited inside `ViewState` already (the laser to ~5 Hz, the
  run graphs to ~1 point per 2 s) and it returns nothing when there is
  nothing new, so a fast topic cannot flood the browser.
"""

import math
import signal
import threading
from pathlib import Path

import rclpy
from action_msgs.msg import GoalStatusArray
from ament_index_python.packages import get_package_share_directory
from dome_semantic_msgs.msg import DiscoveredObjectArray, SemanticTargetArray
from dome_telemetry_msgs.msg import BatteryStats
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
from sensor_msgs.msg import LaserScan
from std_msgs.msg import String
from visualization_msgs.msg import MarkerArray

from dome_viz.camera_feed import CameraFeed
from dome_viz.class_labels import (
    PROFILE_PACKAGE,
    PROFILE_RELATIVE,
    default_profile_path,
    profiles_by_label,
)
from dome_viz.commands import SAVE_MAP
from dome_viz.function_lights import is_esp32_listed
from dome_viz.go_to import GoTo
from dome_viz.map_save import MapSave
from dome_viz.nav_inputs import (
    explore_state_of,
    frontier_points_of,
    goals_of,
    plan_points_of,
)
from dome_viz.robot_controls import RobotControls
from dome_viz.robot_inputs import (
    discovered_of,
    occupancy_of,
    scan_of,
    targets_of,
)
from dome_viz.run_history import Pose2D
from dome_viz.survey import Survey
from dome_viz.tf_poses import TfPoses
from dome_viz.view_state import ViewState
from dome_viz.web_server import RobotCallbacks, ServerConfig, WebServer

MAP_FRAME = "map"
ODOM_FRAME = "odom"
ROBOT_FRAME = "base_footprint"
NAV_STATUS_TOPIC = "/navigate_to_pose/_action/status"
PLAN_TOPIC = "/plan"
LOCAL_COSTMAP_TOPIC = "/local_costmap/costmap"
DISCOVERED_TOPIC = "/semantic/discovered"  # dome_semantic's discovery (F22)
EXPLORE_TOPIC = "/explore/status"
EXPLORE_MARKERS_TOPIC = "/explore/markers"
NO_SURVEY = {"type": "survey", "is_on": False}
NO_MAP_SAVE = {"type": "map_save", "is_on": False}
VISION_TOPIC = "/oak/image/compressed"  # for the Vision light: publisher only
DETECTION_TOPIC = "/oak/detections"  # for the Detection light: publisher only
POSE_PERIOD_S = 0.1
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
        self.pending_scan: LaserScan | None = None
        self.pending_costmap: OccupancyGrid | None = None
        is_replay = self.declare_parameter("replay", False).value
        self.camera = CameraFeed(self, self.lock, self.broadcast, self.take_frame)
        self.controls = RobotControls(self, self.lock, self.broadcast, is_replay)

        self.go_to = (
            GoTo(self, self.lock, self.robot_xy) if self.controls.can_drive else None
        )
        self.survey = (
            Survey(self, self.lock, self.broadcast) if self.controls.can_drive else None
        )
        self.map_save = (
            MapSave(self, self.lock, self.broadcast)
            if self.controls.can_drive
            else None
        )
        self.tf_poses = TfPoses(self)

        static_dir = Path(get_package_share_directory("dome_viz")) / "static"
        self.server = WebServer(
            ServerConfig(static_dir, host, port),
            self.on_connect,
            self.camera.on_pages_change,
            RobotCallbacks(
                self.controls.on_drive if self.controls.can_drive else None,
                self.controls.on_stop if self.controls.can_stop else None,
                self.go_to.on_goto if self.go_to else None,
                self.on_command if self.controls.can_drive else None,
            ),
        )
        self.subscribe()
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

    def subscribe(self) -> None:
        self.create_subscription(OccupancyGrid, "/map", self.take_map, MAP_QOS)
        self.create_subscription(
            LaserScan, "/scan", self.take_scan, qos_profile_sensor_data
        )
        self.create_subscription(
            SemanticTargetArray, "/semantic/targets", self.take_targets, 10
        )
        self.create_subscription(
            DiscoveredObjectArray, DISCOVERED_TOPIC, self.take_discovered, 10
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

    def robot_xy(self) -> tuple | None:
        """Where the robot is in this run's map, or None; call under the lock."""
        if not self.view.has_run_map or self.view.robot is None:
            return None
        return self.view.robot["x"], self.view.robot["y"]

    def broadcast(self, messages: list) -> None:
        self.server.broadcast(messages)

    def on_command(self, page: object, name: str) -> None:
        """The server's thread: hand the command to the module it belongs to."""
        owner = self.map_save if name == SAVE_MAP else self.survey
        owner.on_command(page, name)

    def take_frame(self, topic: str, jpeg: bytes) -> None:
        self.feed(self.view.on_camera)
        self.server.send_camera(topic, jpeg)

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

    def take_discovered(self, array: DiscoveredObjectArray) -> None:
        try:
            objects = discovered_of(array)
        except ValueError as error:
            self.get_logger().warning(f"{DISCOVERED_TOPIC} skipped: {error}", once=True)
            return
        self.feed(self.view.discovered.on_objects, objects)

    def take_battery(self, stats: BatteryStats) -> None:
        self.feed(self.view.on_battery, stats.percent, stats.power_w)

    def take_nav_status(self, array: GoalStatusArray) -> None:
        goals = goals_of(array)
        self.feed(self.view.nav.on_status, goals)
        if self.go_to:
            self.go_to.on_goals(goals)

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

    def push_pose(self) -> None:
        self.camera.reconcile()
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
        for light, topic in (
            ("nav2", NAV_STATUS_TOPIC),
            ("vision", VISION_TOPIC),
            ("detection", DETECTION_TOPIC),
            ("discovery", DISCOVERED_TOPIC),
        ):
            if self.count_publishers(topic):
                self.feed(self.view.saw, light)
        if is_esp32_listed(self.get_node_names_and_namespaces()):
            self.feed(self.view.saw, "esp32")
        self.camera.look()
        self.feed(self.view.tick)

    def on_connect(self) -> list:
        """A page opened; runs on the web server's thread, hence the lock."""
        with self.lock:
            snapshot = self.view.snapshot(self.now_s())
            stop_message = self.controls.stop_message()
            pictures = self.camera.message()
            survey = self.survey.message() if self.survey else NO_SURVEY
            map_save = self.map_save.message() if self.map_save else NO_MAP_SAVE
        return [
            self.controls.teleop_message(),
            stop_message,
            pictures,
            survey,
            map_save,
            *snapshot,
        ]

    def destroy_node(self) -> None:
        self.server.stop()
        self.controls.stop_if_driving()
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
