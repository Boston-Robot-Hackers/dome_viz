#!/usr/bin/env python3
# test_end_to_end — fake messages in at the ROS side, JSON out at a websocket
# Author: Pito Salas and Claude Code
# Version: 6
# Created: 2026-11-15
# Updated: 2026-12-30
# Open Source Under MIT license
"""The one test that exercises the whole chain with nothing faked in between.

`BridgeNode` is built with its **real** `WebServer`, on a free port, and the
assertions are made by a websocket client that knows only the wire format. So
this covers the bridge's conversions, `ViewState`, the message shapes and the
server's per-page queueing together — the seams the per-module tests cannot
see.

Most messages are handed to the callbacks directly rather than published, so no
ROS graph, discovery or timing is involved; TF is injected into the node's
buffer. The drive and camera picture tests do use the graph, on the test domain.
"""

import asyncio
import json
import socket
import time

import aiohttp
import pytest
import rclpy
from dome_semantic.tracker.class_profiles import TargetClassProfile
from dome_semantic_msgs.msg import SemanticTarget, SemanticTargetArray
from geometry_msgs.msg import TransformStamped, Twist
from nav_msgs.msg import OccupancyGrid
from rclpy.executors import SingleThreadedExecutor
from rclpy.parameter import Parameter
from rclpy.qos import qos_profile_sensor_data
from sensor_msgs.msg import CompressedImage

from dome_viz import bridge_node
from dome_viz.bridge_node import BridgeNode
from dome_viz.robot_controls import CMD_VEL_TOPIC
from dome_viz.teleop import SILENCE_S

HOST = "127.0.0.1"
RECEIVE_TIMEOUT_S = 3.0

PROFILES = {
    "can": TargetClassProfile(
        canonical_class="can",
        display_name="soda can",
        abbrev="CN",
        detector_labels=["can"],
        height_range_m=(0.1, 0.2),
        diameter_range_m=(0.05, 0.08),
        aspect_ratio_range=(1.5, 3.0),
        max_stationary_speed_mps=0.05,
    )
}


def free_port() -> int:
    with socket.socket() as probe:
        probe.bind((HOST, 0))
        return probe.getsockname()[1]


@pytest.fixture(scope="module", autouse=True)
def ros():
    rclpy.init()
    yield
    rclpy.shutdown()


def bridge_on_a_free_port(monkeypatch, is_teleop_on: bool) -> BridgeNode:
    """The bridge with its real web server, forced onto a free port.

    The config `BridgeNode` builds is rewritten on the way through, so the
    server binds to localhost on a port nothing else holds.
    """
    port = free_port()
    config = bridge_node.ServerConfig
    monkeypatch.setattr(
        bridge_node,
        "ServerConfig",
        lambda static_dir, host, given_port: config(static_dir, HOST, port),
    )
    bridge = BridgeNode([Parameter("teleop", value=is_teleop_on)])
    bridge.view.profiles = PROFILES
    bridge.port = port
    return bridge


@pytest.fixture
def node(monkeypatch):
    bridge = bridge_on_a_free_port(monkeypatch, is_teleop_on=False)
    yield bridge
    bridge.destroy_node()


class Robot:
    """Stands in for the base: spins the bridge and hears its `/cmd_vel`.

    Safe to run beside the real robot only because `conftest.py` puts the
    whole test run on a ROS domain of its own.
    """

    def __init__(self, bridge: BridgeNode):
        self.heard: list = []
        self.listener = rclpy.create_node("stand_in_base")
        self.listener.create_subscription(Twist, CMD_VEL_TOPIC, self.take, 10)
        self.executor = SingleThreadedExecutor()
        self.executor.add_node(bridge)
        self.executor.add_node(self.listener)

    def take(self, twist: Twist) -> None:
        self.heard.append((twist.linear.x, twist.angular.z))

    async def spin_until(self, condition, timeout_s: float = 5.0, each=None) -> None:
        """Spin both nodes until `condition()`, awaiting `each()` every turn."""
        end_s = time.monotonic() + timeout_s
        while not condition():
            assert time.monotonic() < end_s, f"timed out; heard {self.heard[-5:]}"
            if each is not None:
                await each()
            self.executor.spin_once(timeout_sec=0.02)
            await asyncio.sleep(0.01)

    async def spin_for(self, duration_s: float) -> None:
        end_s = time.monotonic() + duration_s
        while time.monotonic() < end_s:
            self.executor.spin_once(timeout_sec=0.02)
            await asyncio.sleep(0.01)

    def close(self) -> None:
        self.executor.shutdown()
        self.listener.destroy_node()


@pytest.fixture
def driving(monkeypatch):
    """A bridge with teleop on, and a stand-in base listening to it."""
    bridge = bridge_on_a_free_port(monkeypatch, is_teleop_on=True)
    robot = Robot(bridge)
    robot.port = bridge.port
    yield robot
    robot.close()
    bridge.destroy_node()


def a_map() -> OccupancyGrid:
    """A 4x3 grid: the bottom row free, the rest unknown."""
    grid = OccupancyGrid()
    grid.info.width, grid.info.height = 4, 3
    grid.info.resolution = 0.05
    grid.info.origin.position.x = -0.5
    grid.info.origin.position.y = -1.0
    grid.data = [0, 0, 0, 0] + [-1] * 8
    return grid


def a_target() -> SemanticTargetArray:
    target = SemanticTarget()
    target.target_id = "3"
    target.label = "can"
    target.pose.position.x = 1.25
    target.pose.position.y = -0.75
    target.observation_count = 9
    array = SemanticTargetArray()
    array.targets = [target]
    return array


def place_robot(node: BridgeNode) -> None:
    stamp = node.get_clock().now().to_msg()
    for parent, child, x_m, y_m in (
        ("map", "odom", 0.0, 0.0),
        ("odom", "base_footprint", 2.0, 0.5),
    ):
        transform = TransformStamped()
        transform.header.stamp = stamp
        transform.header.frame_id = parent
        transform.child_frame_id = child
        transform.transform.translation.x = x_m
        transform.transform.translation.y = y_m
        transform.transform.rotation.w = 1.0
        node.tf_poses.buffer.set_transform(transform, "test")


async def collect(port: int, wanted: set) -> dict:
    """Open a page and read until every wanted message type has arrived."""
    found = {}
    async with aiohttp.ClientSession() as session:
        page = await session.ws_connect(f"http://{HOST}:{port}/ws")
        while not wanted <= set(found):
            text = await page.receive_str(timeout=RECEIVE_TIMEOUT_S)
            message = json.loads(text)
            found.setdefault(message["type"], message)
    return found


def test_a_page_sees_the_floor_plan_a_labelled_target_and_the_robot(node):
    """The whole chain: three ROS inputs, three messages on the wire."""
    node.take_map(a_map())
    node.take_targets(a_target())
    place_robot(node)
    node.push_pose()

    found = asyncio.run(collect(node.port, {"floor_plan", "targets", "robot"}))

    plan = found["floor_plan"]
    assert (plan["width"], plan["height"]) == (4, 3)
    assert plan["origin"] == [-0.5, -1.0]

    (entry,) = found["targets"]["targets"]
    assert entry["name"] == "soda can"  # from the class profile
    assert entry["id"] == "CN3"  # abbrev + target id
    assert entry["label"] == "can"  # raw class, for the page's icon
    assert (entry["x"], entry["y"]) == (1.25, -0.75)
    assert entry["observations"] == 9

    robot = found["robot"]
    assert (robot["x"], robot["y"]) == (2.0, 0.5)  # map -> odom -> footprint


def test_a_page_opened_late_still_gets_the_snapshot(node):
    """`on_connect` runs on the server's thread, so this also exercises the lock."""
    node.take_map(a_map())
    first = asyncio.run(collect(node.port, {"floor_plan"}))
    second = asyncio.run(collect(node.port, {"floor_plan", "status"}))
    assert first["floor_plan"]["floor"] == second["floor_plan"]["floor"]
    assert second["status"]["ages_s"]["map"] is not None


def test_a_picked_picture_travels_from_its_topic_to_the_page(node):
    """Picked before anything publishes it; a real publisher then appears."""
    topic = "/test_camera/image/compressed"
    robot = Robot(node)

    async def talk():
        async with aiohttp.ClientSession() as session:
            page = await session.ws_connect(f"http://{HOST}:{node.port}/ws")
            await page.send_json({"type": "camera", "is_on": True, "topic": topic})
            await robot.spin_until(lambda: node.camera.wanted == {topic})
            publisher = robot.listener.create_publisher(
                CompressedImage, topic, qos_profile_sensor_data
            )

            async def publish():
                publisher.publish(CompressedImage(data=b"jpeg"))

            listening = asyncio.create_task(first_frame(page))
            await robot.spin_until(listening.done, each=publish)
            return listening.result()

    try:
        assert asyncio.run(talk()) == b"jpeg"
    finally:
        robot.close()


async def first_frame(page) -> bytes:
    async for message in page:
        if message.type == aiohttp.WSMsgType.BINARY:
            return message.data
    raise AssertionError("the page closed before any frame came")


FORWARD = {"type": "drive", "linear": 1, "angular": 0}
FORWARD_TWIST = (0.15, 0.0)
STOP_TWIST = (0.0, 0.0)


async def drive_forward(robot: Robot, session):
    """Open a page and hold forward until the stand-in base hears it.

    The command is repeated as a real page repeats it, which also covers the
    moment before the test's publisher and subscriber have found each other.
    """
    page = await session.ws_connect(f"http://{HOST}:{robot.port}/ws")
    await robot.spin_until(
        lambda: FORWARD_TWIST in robot.heard, each=lambda: page.send_json(FORWARD)
    )
    return page


def test_holding_an_arrow_drives_at_the_configured_speed(driving):
    async def talk():
        async with aiohttp.ClientSession() as session:
            await drive_forward(driving, session)

    asyncio.run(talk())
    assert set(driving.heard) == {FORWARD_TWIST}


def test_letting_go_stops_the_robot(driving):
    async def talk():
        async with aiohttp.ClientSession() as session:
            page = await drive_forward(driving, session)
            await page.send_json({"type": "drive", "linear": 0, "angular": 0})
            await driving.spin_until(lambda: STOP_TWIST in driving.heard)
            await driving.spin_for(0.3)

    asyncio.run(talk())
    assert driving.heard[-1] == STOP_TWIST
    assert driving.heard.count(STOP_TWIST) == 1


def test_a_page_closed_mid_hold_stops_the_robot(driving):
    async def talk():
        async with aiohttp.ClientSession() as session:
            page = await drive_forward(driving, session)
            await page.close()
            await driving.spin_until(lambda: STOP_TWIST in driving.heard)

    asyncio.run(talk())
    assert driving.heard[-1] == STOP_TWIST


def test_a_page_gone_silent_mid_hold_stops_the_robot(driving):
    """The page stays connected but stops repeating its command, as a frozen
    browser would; the bridge must stop the robot without being told."""

    async def talk():
        async with aiohttp.ClientSession() as session:
            page = await drive_forward(driving, session)
            await driving.spin_until(
                lambda: STOP_TWIST in driving.heard, timeout_s=SILENCE_S + 1.0
            )
            assert not page.closed

    asyncio.run(talk())
    assert driving.heard[-1] == STOP_TWIST


def test_without_teleop_a_drive_message_moves_nothing(node):
    robot = Robot(node)

    async def talk():
        async with aiohttp.ClientSession() as session:
            page = await session.ws_connect(f"http://{HOST}:{node.port}/ws")
            for _ in range(5):
                await page.send_json(FORWARD)
                await robot.spin_for(0.1)

    try:
        asyncio.run(talk())
    finally:
        robot.close()
    assert robot.heard == []
