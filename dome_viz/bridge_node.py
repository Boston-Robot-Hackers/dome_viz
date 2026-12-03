#!/usr/bin/env python3
# bridge_node — ROS adapter that feeds the dome_viz web page
# Author: Pito Salas and Claude Code
# Version: 14
# Created: 2026-11-14
# Updated: 2026-12-03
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
  `lookup`.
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
- **The camera costs the Pi nothing while nobody watches it.** The
  subscription exists only while some page has the panel on. The server's
  callback merely records the wish; `reconcile_camera` on the pose timer
  creates and destroys the subscription, so that work happens on the
  executor's thread rather than the server's.
- **Teleop is the node's only output to the robot, and off unless asked
  for.** With the `teleop` parameter on (and never with `use_sim_time`, when
  there is no robot to drive) the pages may send drive directions. As with the
  camera, the server's callback only updates `Teleop`'s rules under the lock;
  `push_drive`, on its own timer, publishes whatever is then due on
  `/cmd_vel`. With it off there is no publisher at all. **`main` handles
  SIGINT and SIGTERM itself** rather than leaving them to `rclpy`, whose
  handler invalidates the context first: `destroy_node` could not then
  publish the stop it owes a robot that was being driven. `Teleop` is timed by
  the monotonic clock, not the node's, so a stopped `/clock` cannot hold off
  its stop-on-silence.
- **Nav2 (F04)**: the action status, `/plan` and the
  explorer's status feed `view.nav` directly, never `heard`, so an idle Nav2
  cannot make the robot look disconnected. `nav_inputs` does the converting.
- **Function lights (F05) add no subscription.** Evidence the view does not
  already get goes to `view.saw`: a raw `/scan` (before TF places it), a
  fresh `map -> odom` on the pose timer, any explorer status, and, on the
  1 s tick, a publisher on the graph for Nav2's status or `/oak/detections`.
  Reading the graph sends nothing to the Pi.
- Pushes are rate-limited inside `ViewState` already (the laser to ~5 Hz, the
  run graphs to ~1 point per 2 s) and it returns nothing when there is
  nothing new, so a fast topic cannot flood the browser.
"""

import math
import signal
import threading
import time
from pathlib import Path

import rclpy
from action_msgs.msg import GoalStatusArray
from ament_index_python.packages import (
    PackageNotFoundError,
    get_package_share_directory,
)
from dome_semantic.class_profiles import build_label_map, load_class_profiles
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
from std_msgs.msg import String
from tf2_ros import TransformException
from tf2_ros.buffer import Buffer
from tf2_ros.transform_listener import TransformListener

from dome_viz.floor_plan import OccupancyData
from dome_viz.nav_inputs import explore_state_of, goals_of, plan_points_of
from dome_viz.run_history import Pose2D
from dome_viz.teleop import STOPPED, Direction, DriveLimits, Teleop, Velocity
from dome_viz.view_state import ScanData, TargetData, ViewState
from dome_viz.web_server import ServerConfig, WebServer

MAP_FRAME = "map"
ODOM_FRAME = "odom"
ROBOT_FRAME = "base_footprint"
CAMERA_TOPIC = "/oak/image_annotated_compressed"
CMD_VEL_TOPIC = "/cmd_vel"
NAV_STATUS_TOPIC = "/navigate_to_pose/_action/status"
PLAN_TOPIC = "/plan"
EXPLORE_TOPIC = "/explore/status"
VISION_TOPIC = "/oak/detections"  # only its publisher is checked, never received
POSE_PERIOD_S = 0.1
# Twice the page's 10 Hz, so a command or a stop waits at most 50 ms.
DRIVE_PERIOD_S = 0.05
TICK_PERIOD_S = 1.0
# Generous against slam_toolbox's 20 Hz map -> odom (dome_nav's
# transform_publish_period is 0.05 s), tight enough that a gone robot stops
# being drawn well before QUIET_S makes the page say so.
TF_STALE_S = 2.0

MAP_QOS = QoSProfile(
    depth=1,
    reliability=QoSReliabilityPolicy.RELIABLE,
    durability=QoSDurabilityPolicy.TRANSIENT_LOCAL,
)
# An action's status is latched like the map, so a late subscriber gets it.
NAV_STATUS_QOS = MAP_QOS

# dome_semantic owns the class names and abbreviations, and the camera image
# reads them from the same file, so the viewer cannot drift from either.
PROFILE_PACKAGE = "dome_semantic"
PROFILE_RELATIVE = "config/class_profiles.yaml"


def default_profile_path() -> str:
    """The installed class profiles, or "" when that package is not here.

    Labels are optional: with no profiles a target still shows its raw label,
    which is `name_and_id`'s designed fallback.
    """
    try:
        share = get_package_share_directory(PROFILE_PACKAGE)
    except PackageNotFoundError:
        return ""
    path = Path(share) / PROFILE_RELATIVE
    return str(path) if path.is_file() else ""


def yaw_of(quaternion) -> float:
    """The yaw of a `geometry_msgs/Quaternion`, in radians."""
    along = 2.0 * (quaternion.w * quaternion.z + quaternion.x * quaternion.y)
    across = 1.0 - 2.0 * (quaternion.y**2 + quaternion.z**2)
    return math.atan2(along, across)


def pose2d_of(transform) -> Pose2D:
    """A `geometry_msgs/Transform` flattened to the floor."""
    return Pose2D(
        transform.translation.x, transform.translation.y, yaw_of(transform.rotation)
    )


def stamp_s(stamp) -> float:
    return stamp.sec + stamp.nanosec * 1e-9


def occupancy_of(grid: OccupancyGrid) -> OccupancyData:
    origin = grid.info.origin.position
    return OccupancyData(
        width=grid.info.width,
        height=grid.info.height,
        resolution_m=grid.info.resolution,
        origin_xy_m=(origin.x, origin.y),
        cells=grid.data,
    )


def targets_of(array: SemanticTargetArray) -> list:
    return [
        TargetData(
            target_id=target.target_id,
            label=target.label,
            x_m=target.pose.position.x,
            y_m=target.pose.position.y,
            observation_count=target.observation_count,
            last_seen_s=stamp_s(target.last_seen),
        )
        for target in array.targets
    ]


def scan_of(scan: LaserScan) -> ScanData:
    return ScanData(
        angle_min_rad=scan.angle_min,
        angle_increment_rad=scan.angle_increment,
        range_min_m=scan.range_min,
        range_max_m=scan.range_max,
        ranges_m=scan.ranges,
    )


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
        self.is_camera_wanted = False
        self.camera_subscription = None
        self.pending_scan: LaserScan | None = None
        self.teleop = self.teleop_if_on()

        self.tf_buffer = Buffer()
        self.tf_listener = TransformListener(self.tf_buffer, self)

        static_dir = Path(get_package_share_directory("dome_viz")) / "static"
        self.server = WebServer(
            ServerConfig(static_dir, host, port),
            self.on_connect,
            self.on_camera_change,
            None if self.teleop is None else self.on_drive,
        )
        self.subscribe()
        if self.teleop is not None:
            self.cmd_vel = self.create_publisher(Twist, CMD_VEL_TOPIC, 10)
            self.create_timer(DRIVE_PERIOD_S, self.push_drive)
            self.get_logger().info(f"teleop is on: the page can drive {CMD_VEL_TOPIC}")
        self.create_timer(POSE_PERIOD_S, self.push_pose)
        self.create_timer(TICK_PERIOD_S, self.push_tick)
        self.server.start()
        self.get_logger().info(f"page at http://{host}:{port}/")

    def profiles(self, path: str) -> dict:
        """Class profiles keyed by the detector label the robot publishes.

        `load_class_profiles` keys them by `canonical_class` ("soda can"),
        while `/semantic/targets` carries the detector label ("can"), so the
        two are joined through each profile's `detector_labels`.
        """
        if not path:
            self.get_logger().warning(
                f"no class profiles found: looked for {PROFILE_PACKAGE}'s "
                f"{PROFILE_RELATIVE}; targets will show raw labels"
            )
            return {}
        by_canonical = load_class_profiles(path)
        label_map = build_label_map(by_canonical)
        return {
            label: by_canonical[canonical] for label, canonical in label_map.items()
        }

    def teleop_if_on(self) -> Teleop | None:
        """The drive rules, or None when the page must not drive the robot.

        Off unless the `teleop` parameter asks for it, and off on sim time
        whatever it says: a replay has no robot, and a command published then
        would reach any real one that happened to be on the network.
        """
        is_wanted = self.declare_parameter("teleop", False).value
        limits = DriveLimits(
            self.declare_parameter("teleop_linear_mps", 0.15).value,
            self.declare_parameter("teleop_angular_radps", 0.35).value,
        )
        if not is_wanted:
            return None
        if self.get_parameter("use_sim_time").value:
            self.get_logger().warning("teleop stays off: this is a replay")
            return None
        return Teleop(limits)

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
        self.subscribe_nav()

    def subscribe_nav(self) -> None:
        """Nav2 and the explorer (F04). Not the action's feedback: it comes at
        100 Hz, and subscribing would make the Pi send it (see `nav_state`)."""
        self.create_subscription(
            GoalStatusArray, NAV_STATUS_TOPIC, self.take_nav_status, NAV_STATUS_QOS
        )
        self.create_subscription(PlanPath, PLAN_TOPIC, self.take_plan, 10)
        self.create_subscription(String, EXPLORE_TOPIC, self.take_explore, 10)

    def now_s(self) -> float:
        """Node time, so `use_sim_time` carries through to bag replay."""
        return self.get_clock().now().nanoseconds * 1e-9

    def feed(self, method, *view_args) -> None:
        """One `ViewState` call under the lock, and its messages to the pages."""
        with self.lock:
            messages = method(*view_args, self.now_s())
        if messages:
            self.server.broadcast(messages)

    def lookup(self, parent: str, child: str, when: Time) -> Pose2D | None:
        """`child`'s pose in `parent`, or None when TF has no fresh answer.

        A `tf2` buffer only discards old transforms as new ones are inserted,
        so once a publisher stops, its last transform keeps being returned for
        ever. Anything older than TF_STALE_S is therefore treated as absent:
        a dead publisher's final transform is not where the robot is now, and
        returning it would draw a motionless robot as though it were live.
        """
        try:
            transform = self.tf_buffer.lookup_transform(parent, child, when)
        except TransformException as error:
            self.get_logger().debug(f"no transform {parent} -> {child}: {error}")
            return None
        age_s = self.now_s() - stamp_s(transform.header.stamp)
        if age_s > TF_STALE_S:
            self.get_logger().debug(f"{parent} -> {child} is {age_s:.1f} s stale")
            return None
        return pose2d_of(transform.transform)

    def lookup_in_map(self, child: str, when: Time) -> Pose2D | None:
        """`child`'s pose in `map`, with `odom` standing in until a map exists.

        Before SLAM is up nothing places `odom` in `map`, and the robot starts
        at the map's origin anyway, so the two are taken to coincide. Once this
        run has a map the stand-in stops: a missing `map -> odom` then means
        SLAM has died, and the robot must not be drawn in the wrong place.
        """
        pose = self.lookup(MAP_FRAME, child, when)
        if pose is not None:
            return pose
        with self.lock:
            has_map = self.view.has_run_map
        if has_map:
            return None
        if child == ODOM_FRAME:
            return Pose2D(0.0, 0.0, 0.0)
        return self.lookup(ODOM_FRAME, child, when)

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

    def take_camera(self, image: CompressedImage) -> None:
        self.feed(self.view.on_camera)
        self.server.send_camera(bytes(image.data))

    def push_pose(self) -> None:
        self.reconcile_camera()
        self.resolve_scan()
        latest = Time()
        robot_in_odom = self.lookup(ODOM_FRAME, ROBOT_FRAME, latest)
        map_from_odom = self.lookup(MAP_FRAME, ODOM_FRAME, latest)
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
        self.feed(self.view.tick)

    def on_connect(self) -> list:
        """A page opened; runs on the web server's thread, hence the lock."""
        with self.lock:
            snapshot = self.view.snapshot(self.now_s())
        return [{"type": "teleop", "is_on": self.teleop is not None}, *snapshot]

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

    def on_camera_change(self, is_wanted: bool) -> None:
        """Also the server's thread: only record the wish, never subscribe."""
        with self.lock:
            self.is_camera_wanted = is_wanted

    def reconcile_camera(self) -> None:
        """Match the camera subscription to what the pages want, on our thread."""
        with self.lock:
            is_wanted = self.is_camera_wanted
        if is_wanted and self.camera_subscription is None:
            self.camera_subscription = self.create_subscription(
                CompressedImage, CAMERA_TOPIC, self.take_camera, qos_profile_sensor_data
            )
            self.get_logger().info(f"a page wants the camera: {CAMERA_TOPIC} on")
        elif not is_wanted and self.camera_subscription is not None:
            self.destroy_subscription(self.camera_subscription)
            self.camera_subscription = None
            self.get_logger().info("no page wants the camera: subscription dropped")

    def destroy_node(self) -> None:
        self.server.stop()
        if self.teleop is not None and self.teleop.driver is not None:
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
