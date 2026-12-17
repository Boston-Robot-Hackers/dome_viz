#!/usr/bin/env python3
# test_map_save — Save map against a stand-in slam_manager (F21)
# Author: Pito Salas and Claude Code
# Version: 1
# Created: 2026-12-17
# Updated: 2026-12-17
# Open Source Under MIT license
"""`MapSave` with a stand-in slam_manager on the tests' own ROS domain
(`conftest.py`), so no real map can be saved over."""

import json
import threading
import time
from types import SimpleNamespace

import pytest
import rclpy
from rclpy.executors import SingleThreadedExecutor
from std_msgs.msg import String
from std_srvs.srv import Trigger

from dome_viz import map_save
from dome_viz.commands import SAVE_MAP
from dome_viz.map_save import EVENTS_TOPIC, SERVICE, MapSave

PAGE = object()
WAIT_S = 5.0


def wait_until(condition, timeout_s: float = WAIT_S) -> bool:
    end = time.monotonic() + timeout_s
    while time.monotonic() < end:
        if condition():
            return True
        time.sleep(0.02)
    return False


@pytest.fixture(scope="module", autouse=True)
def ros():
    rclpy.init()
    yield
    rclpy.shutdown()


@pytest.fixture
def world(monkeypatch):
    monkeypatch.setattr(map_save, "TICK_PERIOD_S", 0.05)
    node = rclpy.create_node("map_save_under_test")
    manager = rclpy.create_node("slam_manager_stand_in")
    parts = SimpleNamespace(calls=0, reply=(True, "save started"), told=[])

    def answer(request, response):
        parts.calls += 1
        response.success, response.message = parts.reply
        return response

    manager.create_service(Trigger, SERVICE, answer)
    parts.events = manager.create_publisher(String, EVENTS_TOPIC, 10)
    parts.save = MapSave(node, threading.Lock(), parts.told.extend)
    executor = SingleThreadedExecutor()
    executor.add_node(node)
    executor.add_node(manager)
    thread = threading.Thread(target=executor.spin, daemon=True)
    thread.start()
    assert wait_until(lambda: parts.save.state.is_server_up)
    assert wait_until(lambda: parts.events.get_subscription_count() == 1)
    yield parts
    executor.shutdown()
    thread.join()
    node.destroy_node()
    manager.destroy_node()


def press(world) -> None:
    world.save.on_command(PAGE, SAVE_MAP)


def report(world, **row) -> None:
    world.events.publish(String(data=json.dumps(row)))


def told_ending(world) -> dict:
    return (world.told[-1]["ending"] if world.told else None) or {}


def test_a_press_saves_once_and_the_page_hears_how_it_ended(world):
    press(world)
    assert wait_until(lambda: world.calls == 1)
    assert wait_until(lambda: world.told[-1]["refusal"] == "saving")
    press(world)
    time.sleep(0.3)
    assert world.calls == 1
    report(world, event="map_saved", map_name="kitchen")
    assert wait_until(lambda: told_ending(world).get("outcome") == "saved")
    assert told_ending(world)["map_name"] == "kitchen"
    assert world.told[-1]["refusal"] is None


def test_a_save_that_did_not_start_has_failed_with_the_reason(world):
    world.reply = (False, "no map yet")
    press(world)
    assert wait_until(lambda: told_ending(world).get("outcome") == "failed")
    assert told_ending(world)["reason"] == "no map yet"


def test_a_save_asked_for_elsewhere_is_shown(world):
    report(world, event="map_save_failed", map_name="kitchen", reason="disk full")
    assert wait_until(lambda: told_ending(world).get("reason") == "disk full")
    assert world.calls == 0


def test_a_malformed_event_does_not_end_the_listening(world):
    world.events.publish(String(data="not json"))
    report(world, event="map_saved", map_name="kitchen")
    assert wait_until(lambda: told_ending(world).get("outcome") == "saved")
