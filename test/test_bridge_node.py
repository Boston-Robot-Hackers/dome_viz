#!/usr/bin/env python3
# test_bridge_node — topic callbacks, TF-less pose, camera subscription life
# Author: Pito Salas and Claude Code
# Version: 23
# Created: 2026-11-14
# Updated: 2026-12-29
# Open Source Under MIT license
"""The bridge with a fake web server in place of the real one.

`rclpy` is initialised for real (a node, timers and subscriptions need it)
but nothing publishes: every callback is called directly with a built
message, which is also how the pose timer is driven.
"""

import math
from pathlib import Path

import pytest
import rclpy
import yaml
from action_msgs.msg import GoalStatus, GoalStatusArray
from dome_semantic_msgs.msg import (
    DiscoveredObject,
    DiscoveredObjectArray,
    SemanticTarget,
    SemanticTargetArray,
)
from dome_telemetry_msgs.msg import BatteryStats
from geometry_msgs.msg import Point, PoseStamped, TransformStamped
from nav_msgs.msg import OccupancyGrid, Odometry
from nav_msgs.msg import Path as PlanPath
from rclpy.clock import ClockType
from rclpy.duration import Duration
from rclpy.parameter import Parameter
from rclpy.time import Time
from sensor_msgs.msg import CompressedImage, Image, LaserScan
from std_msgs.msg import Bool, String
from visualization_msgs.msg import Marker, MarkerArray

from dome_viz import bridge_node
from dome_viz.bridge_node import NAV_STATUS_TOPIC, BridgeNode
from dome_viz.class_labels import default_profile_path
from dome_viz.function_lights import NOT_SEEN, STOPPED, WORKING
from dome_viz.robot_controls import CMD_VEL_TOPIC, STOP_TOPIC, STOP_ZEROS_TOPIC
from dome_viz.teleop import Direction
from dome_viz.tf_poses import TF_STALE_S, WRONG_CLOCK_S


class FakeServer:
    """Stands in for `WebServer`: records instead of serving."""

    def __init__(self, config, on_connect, on_camera_change, robot):
        self.config = config
        self.on_connect = on_connect
        self.on_camera_change = on_camera_change
        self.on_drive = robot.on_drive
        self.on_stop = robot.on_stop
        self.on_goto = robot.on_goto
        self.messages: list = []
        self.frames: list = []
        self.is_started = False

    def start(self) -> None:
        self.is_started = True

    def stop(self) -> None:
        self.is_started = False

    def broadcast(self, messages: list) -> None:
        self.messages.extend(messages)

    def send_camera(self, topic: str, jpeg: bytes) -> None:
        self.frames.append((topic, jpeg))


@pytest.fixture(scope="module", autouse=True)
def ros():
    rclpy.init()
    yield
    rclpy.shutdown()


@pytest.fixture
def node(monkeypatch):
    monkeypatch.setattr(bridge_node, "WebServer", FakeServer)
    bridge = BridgeNode()
    yield bridge
    bridge.destroy_node()


class FakePublisher:
    """Stands in for the `/cmd_vel` publisher: records instead of publishing."""

    def __init__(self):
        self.twists: list = []

    def publish(self, twist) -> None:
        self.twists.append((twist.linear.x, twist.angular.z))


def bridge_with(monkeypatch, **parameters) -> BridgeNode:
    monkeypatch.setattr(bridge_node, "WebServer", FakeServer)
    overrides = [Parameter(name, value=value) for name, value in parameters.items()]
    return BridgeNode(parameter_overrides=overrides)


BRIDGE_YAML = Path(__file__).resolve().parent.parent / "config" / "bridge.yaml"


def test_config_yaml_matches_the_declared_parameters(monkeypatch):
    """A misspelt key in the yaml is ignored by ROS without a word, and a
    default that drifts from the yaml changes the speed without the launch
    file. Every key must be a parameter the node declares, at that default."""
    config = yaml.safe_load(BRIDGE_YAML.read_text())
    assert list(config) == ["dome_viz_bridge"]
    values = config["dome_viz_bridge"]["ros__parameters"]
    bridge = bridge_with(monkeypatch)
    try:
        for name, value in values.items():
            assert bridge.has_parameter(name), name
            assert bridge.get_parameter(name).value == value, name
    finally:
        bridge.destroy_node()


@pytest.fixture
def driving_node(monkeypatch):
    """The bridge with teleop on, its publisher swapped for a recorder."""
    bridge = bridge_with(monkeypatch, teleop=True, teleop_linear_mps=0.2)
    bridge.controls.cmd_vel = FakePublisher()
    yield bridge
    bridge.destroy_node()


def published_topics(node: BridgeNode) -> list:
    return [publisher.topic_name for publisher in node.publishers]


def types_in(server: FakeServer) -> list:
    return [message["type"] for message in server.messages]


def only(server: FakeServer, type_name: str) -> dict:
    (found,) = [m for m in server.messages if m["type"] == type_name]
    return found


def a_map(width: int = 4, height: int = 3) -> OccupancyGrid:
    grid = OccupancyGrid()
    grid.info.width = width
    grid.info.height = height
    grid.info.resolution = 0.05
    grid.info.origin.position.x = -1.0
    grid.info.origin.position.y = -2.0
    grid.data = [0] * (width * height)
    return grid


def a_target(label: str = "can", target_id: str = "7") -> SemanticTargetArray:
    target = SemanticTarget()
    target.target_id = target_id
    target.label = label
    target.pose.position.x = 1.5
    target.pose.position.y = -0.5
    target.observation_count = 4
    array = SemanticTargetArray()
    array.targets = [target]
    return array


def a_transform(
    parent: str, child: str, x_m: float, y_m: float, stamp
) -> TransformStamped:
    transform = TransformStamped()
    transform.header.frame_id = parent
    transform.child_frame_id = child
    transform.header.stamp = stamp
    transform.transform.translation.x = x_m
    transform.transform.translation.y = y_m
    transform.transform.rotation.w = 1.0
    return transform


def place_robot(
    node: BridgeNode, x_m: float = 2.0, y_m: float = 1.0, age_s: float = 0.0
) -> None:
    """A `map -> odom -> base_footprint` chain, stamped `age_s` ago.

    Dynamic transforms rather than static ones, because `lookup` judges a
    transform by its stamp and a static transform carries no useful one.
    """
    stamp = (node.get_clock().now() - Duration(seconds=age_s)).to_msg()
    node.tf_poses.buffer.set_transform(
        a_transform("map", "odom", 0.0, 0.0, stamp), "test"
    )
    node.tf_poses.buffer.set_transform(
        a_transform("odom", "base_footprint", x_m, y_m, stamp), "test"
    )


def test_map_becomes_a_floor_plan(node):
    node.take_map(a_map())
    plan = only(node.server, "floor_plan")
    assert (plan["width"], plan["height"]) == (4, 3)
    assert plan["origin"] == [-1.0, -2.0]
    assert plan["resolution_m"] == pytest.approx(0.05)


def test_targets_become_a_targets_message(node):
    """Profiles are emptied first, so this does not depend on which packages
    are installed; the labelled case is covered by `test_view_state` and
    `test_end_to_end`."""
    node.view.profiles = {}
    node.take_targets(a_target())
    entry = only(node.server, "targets")["targets"][0]
    assert entry["name"] == "can"
    assert entry["id"] == "CA7"
    assert entry["label"] == "can"
    assert (entry["x"], entry["y"]) == (1.5, -0.5)
    assert entry["observations"] == 4


def test_targets_are_labelled_from_the_installed_profiles(node):
    """End of the chain the lookup fix was for: a published `can` reads as
    "soda can · CN7". Never skipped: a skip here hid the profiles file moving
    to dome_semantic, and every target fell back to `CA7`."""
    node.take_targets(a_target())
    entry = only(node.server, "targets")["targets"][0]
    assert (entry["name"], entry["id"]) == ("soda can", "CN7")


def battery_stats(percent: float, power_w: float) -> BatteryStats:
    stats = BatteryStats()
    stats.percent = percent
    stats.power_w = power_w
    return stats


def series_in(server: FakeServer) -> dict:
    """Every `run` message's points, gathered per series name."""
    gathered: dict = {}
    for message in server.messages:
        if message["type"] == "run":
            for name, points in message["series"].items():
                gathered.setdefault(name, []).extend(points)
    return gathered


def test_battery_and_odom_feed_the_run_graphs(node):
    node.take_battery(battery_stats(percent=80.0, power_w=12.5))
    odometry = Odometry()
    odometry.twist.twist.linear.x = 0.3
    odometry.twist.twist.linear.y = 0.4
    node.take_odom(odometry)
    series = series_in(node.server)
    assert series, f"expected a run message, got {types_in(node.server)}"
    assert [value for _, value in series["battery_pct"]] == [80.0]
    assert [value for _, value in series["power_w"]] == [12.5]
    assert [value for _, value in series["speed_mps"]] == [0.5]


def test_pose_is_skipped_when_tf_has_no_transform(node):
    node.push_pose()
    assert node.server.messages == []


def test_pose_is_pushed_once_tf_answers(node):
    place_robot(node, x_m=2.0, y_m=1.0)
    node.push_pose()
    robot = only(node.server, "robot")
    assert (robot["x"], robot["y"]) == (2.0, 1.0)
    assert robot["yaw"] == pytest.approx(0.0)


def place_on_odom_only(node: BridgeNode, x_m: float, y_m: float):
    """Odometry is up but SLAM is not: `odom -> base_footprint` and
    `odom -> laser`, and no `map -> odom`. Returns their stamp."""
    stamp = node.get_clock().now().to_msg()
    for child in ("base_footprint", "laser"):
        node.tf_poses.buffer.set_transform(
            a_transform("odom", child, x_m, y_m, stamp), "test"
        )
    return stamp


def test_pose_uses_odom_as_map_before_any_map(node):
    """TF01.16: the robot shows from the first odometry, before SLAM is up."""
    place_on_odom_only(node, x_m=0.5, y_m=0.25)
    node.push_pose()
    robot = only(node.server, "robot")
    assert (robot["x"], robot["y"]) == (0.5, 0.25)


def test_laser_uses_odom_as_map_before_any_map(node):
    stamp = place_on_odom_only(node, x_m=0.5, y_m=0.25)
    node.take_scan(a_scan(stamp))
    assert only(node.server, "laser")["origin"] == [0.5, 0.25]


def test_a_missing_map_to_odom_hides_the_robot_once_a_map_has_arrived(node):
    """After a map, no `map -> odom` means SLAM has died: draw nothing rather
    than a robot in the wrong place."""
    node.take_map(a_map())
    place_on_odom_only(node, x_m=0.5, y_m=0.25)
    node.push_pose()
    assert "robot" not in types_in(node.server)


def a_scan(stamp=None) -> LaserScan:
    scan = LaserScan()
    scan.header.frame_id = "laser"
    if stamp is not None:
        scan.header.stamp = stamp
    scan.angle_increment = 0.01
    scan.range_min, scan.range_max = 0.1, 10.0
    scan.ranges = [1.0] * 10
    return scan


def test_scan_is_skipped_when_tf_has_no_transform(node):
    node.take_scan(a_scan())
    assert node.server.messages == []


def test_a_scan_ahead_of_tf_is_sent_once_tf_catches_up(node):
    """`/scan` is stamped ahead of the newest transform, as on `viz01`.

    Looked up only on arrival, almost every scan was dropped and the laser
    fell far behind the robot.
    """
    now = node.get_clock().now()
    earlier = (now - Duration(seconds=0.05)).to_msg()
    node.tf_poses.buffer.set_transform(
        a_transform("map", "laser", 1.0, 0.0, earlier), "test"
    )
    node.take_scan(a_scan(now.to_msg()))
    assert "laser" not in types_in(node.server)
    node.tf_poses.buffer.set_transform(
        a_transform("map", "laser", 1.0, 0.0, now.to_msg()), "test"
    )
    node.push_pose()
    assert only(node.server, "laser")["origin"] == [1.0, 0.0]
    assert node.pending_scan is None


def test_a_picture_is_subscribed_only_while_a_page_wants_it(node):
    node.camera.take_pictures(["/front", "/rear"])
    node.server.on_camera_change(frozenset({"/front"}))
    assert not node.camera.subscriptions, "must wait for our own thread"

    node.camera.reconcile()
    assert node.camera.subscriptions["/front"].topic_name == "/front"
    assert "/rear" not in node.camera.subscriptions

    node.server.on_camera_change(frozenset({"/rear"}))
    node.camera.reconcile()
    assert set(node.camera.subscriptions) == {"/rear"}

    node.server.on_camera_change(frozenset())
    node.camera.reconcile()
    assert not node.camera.subscriptions


def test_a_picked_picture_nobody_publishes_waits_until_it_appears(node):
    node.server.on_camera_change(frozenset({"/front"}))
    node.camera.reconcile()
    assert not node.camera.subscriptions

    node.camera.take_pictures(["/front"])
    node.camera.reconcile()
    assert set(node.camera.subscriptions) == {"/front"}


def test_a_subscribed_picture_survives_its_publisher_going_away(node):
    node.camera.take_pictures(["/front"])
    node.server.on_camera_change(frozenset({"/front"}))
    node.camera.reconcile()
    subscription = node.camera.subscriptions["/front"]

    node.camera.take_pictures([])
    node.camera.reconcile()
    assert node.camera.subscriptions["/front"] is subscription


def test_the_pages_hear_of_the_pictures_only_when_they_change(node):
    for pictures in (["/front"], ["/front"], ["/front", "/rear"]):
        node.camera.take_pictures(pictures)
    sent = [message["topics"] for message in node.server.messages]
    assert sent == [["/front"], ["/front", "/rear"]]


def test_a_new_page_is_told_the_pictures(node):
    node.camera.take_pictures(["/front"])
    told = [m for m in node.server.on_connect() if m["type"] == "pictures"]
    assert [message["topics"] for message in told] == [["/front"]]


def test_a_picked_depth_picture_is_subscribed_as_an_image_and_sent_as_a_jpeg(node):
    topic = "/oak/depth_small"
    node.camera.take_pictures([topic])
    node.server.on_camera_change(frozenset({topic}))
    node.camera.reconcile()
    assert node.camera.subscriptions[topic].msg_type is Image
    image = Image(height=1, width=2, encoding="16UC1", step=4, data=bytes(4))
    node.camera.take_depth(topic, image)
    ((sent_topic, jpeg),) = node.server.frames
    assert sent_topic == topic
    assert jpeg.startswith(b"\xff\xd8")


def test_depth_in_another_encoding_sends_nothing(node):
    image = Image(height=1, width=1, encoding="32FC1", step=4, data=bytes(4))
    node.camera.take_depth("/oak/depth_small", image)
    assert node.server.frames == []


def test_camera_frames_pass_through_untouched_with_their_topic(node):
    image = CompressedImage()
    image.data = [0xFF, 0xD8, 0x42]
    node.camera.take_picture("/front", image)
    assert node.server.frames == [("/front", b"\xff\xd8\x42")]


def test_a_new_page_gets_a_snapshot(node):
    node.take_map(a_map())
    snapshot = node.server.on_connect()
    assert "floor_plan" in [message["type"] for message in snapshot]
    assert snapshot[-1]["type"] == "status"


def test_tick_reports_status(node):
    node.push_tick()
    status = only(node.server, "status")
    assert status["state"] == "not_connected"
    assert status["ages_s"]["map"] is None


def test_yaw_of_a_quarter_turn(node):
    place_robot(node)
    turned = a_transform(
        "odom", "base_footprint", 0.0, 0.0, node.get_clock().now().to_msg()
    )
    turned.transform.rotation.z = math.sin(math.pi / 4)
    turned.transform.rotation.w = math.cos(math.pi / 4)
    node.tf_poses.buffer.set_transform(turned, "test")
    node.push_pose()
    assert only(node.server, "robot")["yaw"] == pytest.approx(math.pi / 2, abs=1e-3)


def test_profiles_are_keyed_by_the_label_the_robot_publishes(node, tmp_path):
    """The yaml keys by canonical_class; /semantic/targets sends the detector
    label, so `profiles` must join them through `detector_labels`."""
    path = tmp_path / "class_profiles.yaml"
    path.write_text(
        "class_profiles:\n"
        "  - canonical_class: soda can\n"
        "    abbrev: CN\n"
        '    detector_labels: ["can", "tin"]\n'
        "    height_range_m: [0.115, 0.130]\n"
        "    diameter_range_m: [0.060, 0.068]\n"
        "    aspect_ratio_range: [1.7, 2.1]\n"
        "    max_stationary_speed_mps: 0.02\n"
    )
    profiles = node.profiles(str(path))
    assert sorted(profiles) == ["can", "tin"]
    assert profiles["can"].canonical_class == "soda can"
    assert profiles["can"].abbrev == "CN"


def test_no_profile_path_gives_empty_profiles(node):
    assert node.profiles("") == {}


def test_the_robots_installed_profiles_are_found_by_default():
    """Not a mock: the real file, so a move or rename in dome_semantic fails
    here instead of silently dropping every label."""
    path = default_profile_path()
    assert path.endswith("dome_semantic/config/class_profiles.yaml")
    assert Path(path).is_file()


def test_a_stale_transform_is_treated_as_absent(node):
    """I01: a dead publisher's last transform is not the pose now.

    A `tf2` buffer keeps returning it, so the bridge used to draw a gone robot
    motionless but reported as live.
    """
    place_robot(node, age_s=TF_STALE_S + 3.0)
    node.push_pose()
    assert node.server.messages == []


def test_a_stale_pose_leaves_the_state_disconnected(node):
    """The whole point of rejecting stale TF: the page must say so."""
    place_robot(node, age_s=TF_STALE_S + 3.0)
    for _ in range(5):
        node.push_pose()
    node.push_tick()
    status = only(node.server, "status")
    assert status["ages_s"]["pose"] is None
    assert status["state"] == "not_connected"


class FakeLogger:
    """Records warnings; the rest of the node's logging is dropped."""

    def __init__(self):
        self.warnings: list = []

    def warning(self, text: str, **options) -> None:
        self.warnings.append(text)

    def debug(self, text: str) -> None:
        pass


def test_a_wrong_clock_is_warned_about_once(node, monkeypatch):
    """I02: a wall-time viewer on a bag's transforms draws no robot; say why."""
    logger = FakeLogger()
    monkeypatch.setattr(node, "get_logger", lambda: logger)
    place_robot(node, age_s=WRONG_CLOCK_S + 60.0)
    node.push_pose()
    node.push_pose()
    assert len(logger.warnings) == 1


def test_a_robot_that_just_stopped_is_not_a_wrong_clock(node, monkeypatch):
    logger = FakeLogger()
    monkeypatch.setattr(node, "get_logger", lambda: logger)
    place_robot(node, age_s=TF_STALE_S + 3.0)
    node.push_pose()
    assert logger.warnings == []


def test_transforms_are_dropped_when_a_replay_restarts(monkeypatch):
    """I02: else the last run's final pose, now in the future, looks fresh."""
    bridge = bridge_with(monkeypatch, use_sim_time=True)
    try:
        clock = bridge.get_clock()
        clock.set_ros_time_override(Time(seconds=500, clock_type=ClockType.ROS_TIME))
        place_robot(bridge)
        clock.set_ros_time_override(Time(seconds=100, clock_type=ClockType.ROS_TIME))
        bridge.push_pose()
        assert "robot" not in types_in(bridge.server)
    finally:
        bridge.destroy_node()


PAGE = object()
FORWARD = Direction(1.0, 0.0)


def test_by_default_nothing_can_drive_the_robot(node):
    assert CMD_VEL_TOPIC not in published_topics(node)
    assert node.server.on_drive is None
    assert node.server.on_connect()[0] == {"type": "teleop", "is_on": False}


def test_teleop_on_publishes_cmd_vel_and_tells_the_page(driving_node):
    assert CMD_VEL_TOPIC in published_topics(driving_node)
    assert driving_node.server.on_drive is not None
    assert driving_node.server.on_connect()[0] == {
        "type": "teleop",
        "is_on": True,
        "speeds": {
            "normal": {"linear_mps": 0.2, "angular_radps": 0.35},
            "fast": {"linear_mps": 0.25, "angular_radps": 0.45},
        },
    }


def test_teleop_stays_off_on_a_replay(monkeypatch):
    bridge = bridge_with(monkeypatch, teleop=True, use_sim_time=True, replay=True)
    try:
        assert CMD_VEL_TOPIC not in published_topics(bridge)
        assert bridge.server.on_drive is None
        assert bridge.server.on_connect()[0] == {"type": "teleop", "is_on": False}
    finally:
        bridge.destroy_node()


def test_sim_time_alone_still_drives(monkeypatch):
    """dome2's Gazebo sim runs on sim time and has a robot (F06)."""
    bridge = bridge_with(monkeypatch, teleop=True, use_sim_time=True)
    try:
        assert CMD_VEL_TOPIC in published_topics(bridge)
        assert bridge.server.on_drive is not None
        assert bridge.server.on_stop is not None
    finally:
        bridge.destroy_node()


def test_a_held_arrow_is_published_at_the_configured_speed(driving_node):
    driving_node.server.on_drive(PAGE, FORWARD)
    driving_node.controls.push_drive()
    assert driving_node.controls.cmd_vel.twists == [(0.2, 0.0)]


def test_turning_uses_the_default_angular_speed(driving_node):
    driving_node.server.on_drive(PAGE, Direction(0.0, -1.0))
    driving_node.controls.push_drive()
    assert driving_node.controls.cmd_vel.twists == [(0.0, -0.35)]


def test_a_double_arrow_uses_the_default_fast_speeds(driving_node):
    driving_node.server.on_drive(PAGE, Direction(1.0, 0.0, is_fast=True))
    driving_node.controls.push_drive()
    driving_node.server.on_drive(PAGE, Direction(0.0, -1.0, is_fast=True))
    driving_node.controls.push_drive()
    assert driving_node.controls.cmd_vel.twists == [(0.25, 0.0), (0.0, -0.45)]


def test_nothing_is_published_while_no_arrow_is_held(driving_node):
    driving_node.controls.push_drive()
    assert driving_node.controls.cmd_vel.twists == []


def test_a_closed_page_stops_the_robot_once(driving_node):
    driving_node.server.on_drive(PAGE, FORWARD)
    driving_node.controls.push_drive()
    driving_node.server.on_drive(PAGE, None)
    driving_node.controls.push_drive()
    driving_node.controls.push_drive()
    assert driving_node.controls.cmd_vel.twists == [(0.2, 0.0), (0.0, 0.0)]


def test_shutting_down_mid_hold_stops_the_robot(monkeypatch):
    bridge = bridge_with(monkeypatch, teleop=True)
    bridge.controls.cmd_vel = FakePublisher()
    bridge.server.on_drive(PAGE, FORWARD)
    bridge.destroy_node()
    assert bridge.controls.cmd_vel.twists == [(0.0, 0.0)]


def test_shutting_down_just_after_a_release_stops_the_robot(monkeypatch):
    """The release's zero waits for the next `push_drive`, which a shutdown
    within that period never reaches."""
    bridge = bridge_with(monkeypatch, teleop=True)
    bridge.controls.cmd_vel = FakePublisher()
    bridge.server.on_drive(PAGE, FORWARD)
    bridge.server.on_drive(PAGE, Direction(0.0, 0.0))
    bridge.destroy_node()
    assert bridge.controls.cmd_vel.twists == [(0.0, 0.0)]


def test_a_page_closed_by_the_shutdown_itself_stops_the_robot(monkeypatch):
    """Stopping the real server closes every page, which lets go for it."""
    bridge = bridge_with(monkeypatch, teleop=True)
    bridge.controls.cmd_vel = FakePublisher()
    bridge.server.on_drive(PAGE, FORWARD)
    monkeypatch.setattr(
        bridge.server, "stop", lambda: bridge.server.on_drive(PAGE, None)
    )
    bridge.destroy_node()
    assert bridge.controls.cmd_vel.twists == [(0.0, 0.0)]


def test_shutting_down_at_rest_publishes_nothing(monkeypatch):
    bridge = bridge_with(monkeypatch, teleop=True)
    bridge.controls.cmd_vel = FakePublisher()
    bridge.destroy_node()
    assert bridge.controls.cmd_vel.twists == []


def test_nav_topics_feed_the_nav_message(node):
    status = GoalStatus(status=GoalStatus.STATUS_EXECUTING)
    status.goal_info.goal_id.uuid = [1] * 16
    node.take_nav_status(GoalStatusArray(status_list=[status]))
    plan = PlanPath()
    plan.header.frame_id = "map"
    for x_m in (0.0, 1.0):
        pose = PoseStamped()
        pose.pose.position.x = x_m
        plan.poses.append(pose)
    node.take_plan(plan)
    node.take_explore(String(data='{"state": "EXPL"}'))
    navs = [message for message in node.server.messages if message["type"] == "nav"]
    assert navs[-1]["goal"] == [1.0, 0.0]
    assert navs[-1]["is_exploring"]
    assert node.view.heard_s == {}


def test_nav_inputs_that_cannot_be_used_send_nothing(node):
    status = GoalStatus(status=GoalStatus.STATUS_EXECUTING)
    node.take_nav_status(GoalStatusArray(status_list=[status]))
    sent = len(node.server.messages)
    plan = PlanPath()
    plan.header.frame_id = "odom"
    plan.poses.append(PoseStamped())
    node.take_plan(plan)
    node.take_explore(String(data="not json"))
    assert len(node.server.messages) == sent


def test_a_fresh_map_to_odom_is_localized_evidence(node):
    place_robot(node)
    node.push_pose()
    assert "localized" in node.view.saw_s


def test_odom_standing_in_for_map_is_not_localized_evidence(node):
    place_on_odom_only(node, x_m=0.5, y_m=0.25)
    node.push_pose()
    assert "localized" not in node.view.saw_s


def test_a_scan_is_lidar_evidence_before_tf_can_place_it(node):
    node.take_scan(a_scan())
    assert "laser" not in types_in(node.server)
    assert "scan" in node.view.saw_s


def test_any_explorer_status_is_explore_evidence(node):
    node.take_explore(String(data="not json"))
    assert "explore" in node.view.saw_s


def test_tick_takes_the_esp32s_node_as_evidence(node, monkeypatch):
    nodes = [("ekf_filter_node", "/")]
    monkeypatch.setattr(node, "get_node_names_and_namespaces", lambda: nodes)
    node.push_tick()
    assert "esp32" not in node.view.saw_s
    nodes.append(("gendrv", "/"))
    node.push_tick()
    assert "esp32" in node.view.saw_s


def test_tick_takes_graph_publishers_as_evidence(node, monkeypatch):
    monkeypatch.setattr(
        node, "count_publishers", lambda topic: int(topic == NAV_STATUS_TOPIC)
    )
    node.push_tick()
    assert "nav2" in node.view.saw_s
    assert "vision" not in node.view.saw_s


def light_after_tick(node, monkeypatch, *published: str) -> dict:
    """One 1 s tick with publishers on `published` only; each light's state."""
    monkeypatch.setattr(node, "count_publishers", lambda topic: int(topic in published))
    # Evidence is dated by the clock; drop the earlier tick's, as QUIET_S would.
    node.view.saw_s.clear()
    node.push_tick()
    return dict(node.view.lights.states)


def test_vision_follows_the_cameras_image_publisher(node, monkeypatch):
    states = light_after_tick(node, monkeypatch, "/oak/image/compressed")
    assert states["vision"] == WORKING
    assert light_after_tick(node, monkeypatch)["vision"] == STOPPED


def test_the_detectors_topic_alone_is_detection_not_vision(node, monkeypatch):
    states = light_after_tick(node, monkeypatch, "/oak/detections")
    assert (states["vision"], states["detection"]) == (NOT_SEEN, WORKING)
    assert light_after_tick(node, monkeypatch)["detection"] == STOPPED


def test_discovery_follows_its_objects_publisher(node, monkeypatch):
    states = light_after_tick(node, monkeypatch, "/semantic/discovered")
    assert states["discovery"] == WORKING
    assert light_after_tick(node, monkeypatch)["discovery"] == STOPPED


def test_the_three_camera_lights_change_independently(node, monkeypatch):
    def three(*published: str) -> tuple:
        states = light_after_tick(node, monkeypatch, *published)
        return states["vision"], states["detection"], states["discovery"]

    camera, boxes = "/oak/image/compressed", "/oak/detections"
    objects = "/semantic/discovered"
    assert three(camera) == (WORKING, NOT_SEEN, NOT_SEEN)
    assert three(camera, boxes) == (WORKING, WORKING, NOT_SEEN)
    assert three(camera, objects) == (WORKING, STOPPED, WORKING)
    assert three(boxes) == (STOPPED, WORKING, STOPPED)


class FakeBoolPublisher:
    """Stands in for the `/stop` publisher: records the values."""

    def __init__(self):
        self.values: list = []

    def publish(self, message) -> None:
        self.values.append(message.data)


@pytest.fixture
def stopping_node(node):
    """The default bridge, its stop publishers swapped for recorders."""
    node.controls.stop_publisher = FakeBoolPublisher()
    node.controls.stop_zeros = FakePublisher()
    return node


def subscribed_topics(node: BridgeNode) -> list:
    return [subscription.topic_name for subscription in node.subscriptions]


def test_the_arrows_publish_on_their_own_mux_input():
    assert CMD_VEL_TOPIC == "/cmd_vel_page"
    assert (STOP_TOPIC, STOP_ZEROS_TOPIC) == ("/stop", "/cmd_vel_stop")


def test_the_stop_is_there_even_with_teleop_off(node):
    assert node.server.on_drive is None
    assert node.server.on_stop is not None
    assert STOP_TOPIC in published_topics(node)
    assert STOP_ZEROS_TOPIC in published_topics(node)
    assert STOP_TOPIC in subscribed_topics(node)
    assert node.server.on_connect()[1] == {
        "type": "master_stop",
        "is_on": True,
        "state": "unknown",
    }


def test_no_stop_on_a_replay(monkeypatch):
    bridge = bridge_with(monkeypatch, use_sim_time=True, replay=True)
    try:
        assert bridge.server.on_stop is None
        assert bridge.server.on_goto is None
        assert STOP_TOPIC not in published_topics(bridge)
        assert STOP_ZEROS_TOPIC not in published_topics(bridge)
        assert bridge.server.on_connect()[1]["is_on"] is False
    finally:
        bridge.destroy_node()


def test_pressing_stop_publishes_the_lock_and_a_zero(stopping_node):
    stopping_node.server.on_stop(True)
    stopping_node.controls.push_stop()
    assert stopping_node.controls.stop_publisher.values == [True]
    assert stopping_node.controls.stop_zeros.twists == [(0.0, 0.0)]


def test_the_drive_panels_stop_ends_the_drive_and_locks(driving_node):
    """What the panel sends with an arrow held: let go, then the stop (F15)."""
    controls = driving_node.controls
    controls.stop_publisher = FakeBoolPublisher()
    controls.stop_zeros = FakePublisher()
    driving_node.server.on_drive(PAGE, FORWARD)
    controls.push_drive()
    driving_node.server.on_drive(PAGE, Direction(0.0, 0.0))
    driving_node.server.on_stop(True)
    controls.push_drive()
    controls.push_drive()
    controls.push_stop()
    assert controls.cmd_vel.twists == [(0.2, 0.0), (0.0, 0.0)]
    assert controls.stop_publisher.values == [True]
    assert controls.stop_zeros.twists == [(0.0, 0.0)]


def test_pressing_release_publishes_false_and_no_zero(stopping_node):
    stopping_node.server.on_stop(False)
    stopping_node.controls.push_stop()
    assert stopping_node.controls.stop_publisher.values == [False]
    assert stopping_node.controls.stop_zeros.twists == []


def test_a_heard_change_is_told_to_every_page(stopping_node):
    stopping_node.controls.take_stop(Bool(data=True))
    stopping_node.controls.take_stop(Bool(data=True))
    told = [m for m in stopping_node.server.messages if m["type"] == "master_stop"]
    assert told == [{"type": "master_stop", "is_on": True, "state": "on"}]
    assert stopping_node.server.on_connect()[1]["state"] == "on"


def frontier_markers(points: list, frame_id: str = "map") -> MarkerArray:
    marker = Marker(ns="frontiers", action=Marker.ADD, type=Marker.POINTS)
    marker.header.frame_id = frame_id
    marker.points = [Point(x=x_m, y=y_m) for x_m, y_m in points]
    return MarkerArray(markers=[marker])


def test_explore_markers_reach_the_page_as_frontiers(node):
    node.take_explore_markers(frontier_markers([(1.0, 2.0), (3.0, 4.0)]))
    assert only(node.server, "frontiers")["points"] == [[1.0, 2.0], [3.0, 4.0]]
    snapshot = node.server.on_connect()
    (current,) = [m for m in snapshot if m["type"] == "frontiers"]
    assert current["points"] == [[1.0, 2.0], [3.0, 4.0]]


def test_with_no_explorer_no_frontier_dots_are_sent(node):
    node.push_tick()
    assert "frontiers" not in types_in(node.server)
    (current,) = [m for m in node.server.on_connect() if m["type"] == "frontiers"]
    assert current["points"] == []


def test_frontiers_in_another_frame_send_nothing(node):
    node.take_explore_markers(frontier_markers([(1.0, 2.0)], frame_id="odom"))
    assert "frontiers" not in types_in(node.server)


def test_the_bridge_listens_for_explore_markers(node):
    topics = [subscription.topic_name for subscription in node.subscriptions]
    assert "/explore/markers" in topics


def a_costmap(stamp, frame_id: str = "odom") -> OccupancyGrid:
    grid = a_map(width=2, height=2)
    grid.header.frame_id = frame_id
    grid.header.stamp = stamp
    grid.info.origin.position.x = 0.0
    grid.info.origin.position.y = 0.0
    grid.data = [100, 0, 0, 0]
    return grid


def test_a_costmap_is_placed_by_the_map_to_odom_of_its_own_stamp(node):
    now = node.get_clock().now()
    earlier = (now - Duration(seconds=0.2)).to_msg()
    node.tf_poses.buffer.set_transform(
        a_transform("map", "odom", 1.0, 0.0, earlier), "test"
    )
    node.tf_poses.buffer.set_transform(
        a_transform("map", "odom", 6.0, 0.0, now.to_msg()), "test"
    )
    node.take_costmap(a_costmap(earlier))
    (cell,) = only(node.server, "local_costmap")["cells"]
    assert cell == pytest.approx([1.025, 0.025], abs=0.011)


def test_a_costmap_ahead_of_tf_is_sent_once_tf_catches_up(node):
    node.take_map(a_map())  # before a map, odom stands in for map
    node.server.messages.clear()
    now = node.get_clock().now()
    earlier = (now - Duration(seconds=0.05)).to_msg()
    node.tf_poses.buffer.set_transform(
        a_transform("map", "odom", 1.0, 0.0, earlier), "test"
    )
    node.take_costmap(a_costmap(now.to_msg()))
    assert "local_costmap" not in types_in(node.server)
    node.tf_poses.buffer.set_transform(
        a_transform("map", "odom", 1.0, 0.0, now.to_msg()), "test"
    )
    node.push_pose()
    assert only(node.server, "local_costmap")["cells"]
    assert node.pending_costmap is None


def test_a_costmap_with_no_transform_sends_nothing(node):
    node.take_map(a_map())  # before a map, odom stands in for map
    node.server.messages.clear()
    node.take_costmap(a_costmap(node.get_clock().now().to_msg()))
    assert "local_costmap" not in types_in(node.server)


def test_a_costmap_before_any_map_is_placed_with_odom_standing_in(node):
    node.take_costmap(a_costmap(node.get_clock().now().to_msg()))
    (cell,) = only(node.server, "local_costmap")["cells"]
    assert cell == pytest.approx([0.025, 0.025], abs=0.011)


@pytest.mark.parametrize(
    ("name", "owner"), [("save_map", "map_save"), ("stop_survey", "survey")]
)
def test_each_command_goes_to_the_module_it_belongs_to(
    driving_node, monkeypatch, name, owner
):
    taken = []
    for module in ("map_save", "survey"):
        monkeypatch.setattr(
            getattr(driving_node, module),
            "on_command",
            lambda page, command, module=module: taken.append((module, command)),
        )
    driving_node.on_command(object(), name)
    assert taken == [(owner, name)]


def test_save_map_is_offered_only_with_teleop_on(node, driving_node):
    def offered(bridge) -> list:
        told = bridge.server.on_connect()
        return [each["is_on"] for each in told if each["type"] == "map_save"]

    assert offered(node) == [False]
    assert offered(driving_node) == [True]


def a_discovered(status: int, schema_version: int = 1) -> DiscoveredObjectArray:
    found = DiscoveredObject()
    found.schema_version = schema_version
    found.status = status
    found.object_id = 12
    found.center.x = 1.5
    found.center.y = -0.5
    found.size_m = 0.25
    found.height_m = 0.5
    found.sighting_count = 6
    found.viewpoint_count = 3
    found.hit_frames = 20
    found.miss_frames = 4
    found.name = "stool"
    array = DiscoveredObjectArray()
    array.objects = [found]
    return array


@pytest.mark.parametrize(
    ("status", "word"),
    [
        (DiscoveredObject.STATUS_CANDIDATE, "candidate"),
        (DiscoveredObject.STATUS_PROMOTED, "promoted"),
        (DiscoveredObject.STATUS_DROPPED, "dropped"),
        (DiscoveredObject.STATUS_WALL, "wall"),
        (DiscoveredObject.STATUS_UNKNOWN, "unknown"),
    ],
)
def test_discovered_objects_become_a_discovered_message(node, status, word):
    node.take_discovered(a_discovered(status))
    (entry,) = only(node.server, "discovered")["objects"]
    assert (entry["id"], entry["status"], entry["name"]) == (12, word, "stool")
    assert (entry["x"], entry["y"]) == (1.5, -0.5)
    assert (entry["size_m"], entry["height_m"]) == (0.25, 0.5)
    assert (entry["sightings"], entry["viewpoints"]) == (6, 3)
    assert (entry["hits"], entry["misses"]) == (20, 4)


@pytest.mark.parametrize(
    "unreadable",
    [
        a_discovered(DiscoveredObject.STATUS_PROMOTED, schema_version=2),
        a_discovered(status=99),
    ],
    ids=["another schema", "a status with no name"],
)
def test_a_discovered_list_the_bridge_cannot_read_is_skipped(
    node, monkeypatch, unreadable
):
    """The objects already shown stay; the skip is said in the log."""
    logger = FakeLogger()
    monkeypatch.setattr(node, "get_logger", lambda: logger)
    node.take_discovered(a_discovered(DiscoveredObject.STATUS_PROMOTED))
    node.server.messages.clear()
    node.take_discovered(unreadable)
    assert [m for m in node.server.messages if m["type"] == "discovered"] == []
    assert len(logger.warnings) == 1
    assert [found.object_id for found in node.view.discovered.objects] == [12]
