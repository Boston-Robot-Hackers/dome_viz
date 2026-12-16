#!/usr/bin/env python3
# test_web_server — page, websocket snapshot and broadcast, camera pictures
# Author: Pito Salas and Claude Code
# Version: 9
# Created: 2026-11-14
# Updated: 2026-12-16
# Open Source Under MIT license

import asyncio
import json
import logging
import socket

import aiohttp
import pytest

from dome_viz.teleop import Direction
from dome_viz.web_server import Page, RobotCallbacks, ServerConfig, WebServer
from dome_viz.web_server import logger as server_logger

HOST = "127.0.0.1"
RECEIVE_TIMEOUT_S = 2.0
SNAPSHOT = [{"type": "status", "state": "live"}]


def free_port() -> int:
    with socket.socket() as probe:
        probe.bind((HOST, 0))
        return probe.getsockname()[1]


class WarningCollector(logging.Handler):
    """Keeps the messages logged while it is attached to a logger."""

    def __init__(self):
        super().__init__()
        self.messages: list[str] = []

    def emit(self, record: logging.LogRecord) -> None:
        self.messages.append(record.getMessage())


@pytest.fixture
def logged_warnings():
    """The messages `web_server` logs, as a growing list.

    Attached straight to the module's logger because `caplog` cannot see
    them: ROS's `launch.logging` calls `logging.setLoggerClass` with a class
    whose instances have `propagate = False`, so no record of any logger
    created after that import reaches pytest's root handler.
    """
    collector = WarningCollector()
    old_level = server_logger.level
    server_logger.setLevel(logging.WARNING)
    server_logger.addHandler(collector)
    yield collector.messages
    server_logger.removeHandler(collector)
    server_logger.setLevel(old_level)


@pytest.fixture
def server(tmp_path):
    (tmp_path / "index.html").write_text("<title>dome_viz</title>")
    (tmp_path / "app.js").write_text("// page script")
    camera_changes = []
    web_server = WebServer(
        ServerConfig(tmp_path, HOST, free_port()),
        on_connect=lambda: SNAPSHOT,
        on_camera_change=camera_changes.append,
    )
    web_server.camera_changes = camera_changes
    web_server.start()
    yield web_server
    web_server.stop()


@pytest.fixture
def drive_server(tmp_path):
    """A server that was given `on_drive`, as the bridge does with teleop on."""
    (tmp_path / "index.html").write_text("<title>dome_viz</title>")
    drives = []
    web_server = WebServer(
        ServerConfig(tmp_path, HOST, free_port()),
        on_connect=lambda: SNAPSHOT,
        on_camera_change=lambda topics: None,
        robot=RobotCallbacks(
            on_drive=lambda page, direction: drives.append((page, direction))
        ),
    )
    web_server.drives = drives
    web_server.start()
    yield web_server
    web_server.stop()


def url(server: WebServer, path: str) -> str:
    return f"http://{HOST}:{server.config.port}{path}"


async def receive_json(page) -> dict:
    return json.loads(await page.receive_str(timeout=RECEIVE_TIMEOUT_S))


async def wait_for(condition) -> None:
    for _ in range(100):
        if condition():
            return
        await asyncio.sleep(0.02)
    raise AssertionError("condition never became true")


def test_serves_index_and_static(server):
    async def fetch():
        async with aiohttp.ClientSession() as session:
            async with session.get(url(server, "/")) as index:
                assert "dome_viz" in await index.text()
            async with session.get(url(server, "/static/app.js")) as script:
                assert script.status == 200

    asyncio.run(fetch())


def test_pages_and_scripts_are_never_served_from_a_stale_cache(server):
    """Regression: after F07's rebuild a browser kept the old teleop.js, so the
    legend stayed empty and the double arrows drove at the normal speed."""

    async def fetch():
        async with aiohttp.ClientSession() as session:
            for path in ("/", "/static/teleop.js"):
                async with session.get(url(server, path)) as response:
                    assert response.headers["Cache-Control"] == "no-cache", path

    asyncio.run(fetch())


def test_binds_to_given_host(server):
    (address,) = server.runner.addresses
    assert address[:2] == (HOST, server.config.port)


def test_port_in_use_raises(server, tmp_path):
    clash = WebServer(
        ServerConfig(tmp_path, HOST, server.config.port), lambda: [], print
    )
    with pytest.raises(RuntimeError, match="failed on"):
        clash.start()


def test_two_pages_get_snapshot_then_broadcast(server):
    async def talk():
        async with aiohttp.ClientSession() as session:
            first = await session.ws_connect(url(server, "/ws"))
            second = await session.ws_connect(url(server, "/ws"))
            for page in (first, second):
                assert await receive_json(page) == SNAPSHOT[0]
            await wait_for(lambda: len(server.pages) == 2)
            server.broadcast([{"type": "robot", "x": 1.0}])
            for page in (first, second):
                assert (await receive_json(page))["type"] == "robot"

    asyncio.run(talk())


async def pick_picture(page, topic: str) -> None:
    """Turn the camera on at `topic`, and wait for the server's answer."""
    await page.send_json({"type": "camera", "is_on": True, "topic": topic})
    assert await receive_json(page) == {"type": "camera", "topic": topic}


def test_each_page_gets_only_the_frames_of_the_picture_it_picked(server):
    async def talk():
        async with aiohttp.ClientSession() as session:
            front, rear, off = [await open_page(session, server) for _ in range(3)]
            await pick_picture(front, "/front")
            await pick_picture(rear, "/rear")
            server.send_camera("/front", b"front")
            server.send_camera("/rear", b"rear")
            server.broadcast([{"type": "robot"}])
            # A frame sent to the wrong page would arrive ahead of `robot`.
            for page, jpeg in ((front, b"front"), (rear, b"rear")):
                assert await page.receive_bytes(timeout=RECEIVE_TIMEOUT_S) == jpeg
            for page in (front, rear, off):
                assert (await receive_json(page))["type"] == "robot"

    asyncio.run(talk())


def test_the_bridge_hears_only_changes_in_the_set_of_watched_pictures(server):
    async def talk():
        async with aiohttp.ClientSession() as session:
            first = await open_page(session, server)
            second = await open_page(session, server)
            await pick_picture(first, "/front")
            await pick_picture(second, "/front")
            await pick_picture(second, "/rear")
            await first.close()
            await wait_for(lambda: len(server.pages) == 1)
            await second.send_json({"type": "camera", "is_on": False})
            await wait_for(lambda: len(server.camera_changes) == 4)

    asyncio.run(talk())
    assert server.camera_changes == [{"/front"}, {"/front", "/rear"}, {"/rear"}, set()]


def test_after_a_new_pick_is_answered_no_old_frame_follows(server):
    """What lets the page drop late frames: the answer divides old from new."""

    async def talk():
        async with aiohttp.ClientSession() as session:
            page = await open_page(session, server)
            await pick_picture(page, "/front")
            server.send_camera("/front", b"old")
            assert await page.receive_bytes(timeout=RECEIVE_TIMEOUT_S) == b"old"
            await pick_picture(page, "/rear")
            server.send_camera("/front", b"late")
            server.send_camera("/rear", b"new")
            assert await page.receive_bytes(timeout=RECEIVE_TIMEOUT_S) == b"new"

    asyncio.run(talk())


def test_a_malformed_pick_keeps_the_picture_as_it_was(server, logged_warnings):
    async def talk():
        async with aiohttp.ClientSession() as session:
            page = await open_page(session, server)
            await pick_picture(page, "/front")
            await page.send_json({"type": "camera", "is_on": True, "topic": "no slash"})
            await wait_for(lambda: was_warned(logged_warnings))

            assert server.watched_pictures() == {"/front"}

    asyncio.run(talk())


def test_unexpected_page_message_is_ignored(server, logged_warnings):
    async def talk():
        async with aiohttp.ClientSession() as session:
            page = await session.ws_connect(url(server, "/ws"))
            await receive_json(page)
            await page.send_str("not json")
            await wait_for(
                lambda: any(
                    "unexpected page message" in message for message in logged_warnings
                )
            )

    asyncio.run(talk())
    assert server.camera_changes == []


async def open_page(session, server: WebServer):
    """A connected page, with the snapshot already read off it."""
    page = await session.ws_connect(url(server, "/ws"))
    for _ in SNAPSHOT:
        await receive_json(page)
    return page


def was_warned(logged_warnings) -> bool:
    return any("unexpected page message" in message for message in logged_warnings)


def test_a_drive_message_reaches_the_callback(drive_server):
    async def talk():
        async with aiohttp.ClientSession() as session:
            page = await open_page(session, drive_server)
            await page.send_json({"type": "drive", "linear": 1, "angular": -0.5})
            await wait_for(lambda: drive_server.drives)

    asyncio.run(talk())
    sender, direction = drive_server.drives[0]
    assert direction == Direction(1.0, -0.5)
    assert isinstance(sender, Page)


def test_a_fast_drive_message_reaches_the_callback(drive_server):
    async def talk():
        async with aiohttp.ClientSession() as session:
            page = await open_page(session, drive_server)
            message = {"type": "drive", "linear": 1, "angular": 0, "fast": True}
            await page.send_json(message)
            await wait_for(lambda: drive_server.drives)

    asyncio.run(talk())
    assert drive_server.drives[0][1] == Direction(1.0, 0.0, is_fast=True)


def test_a_closing_page_is_reported_to_the_drive_callback(drive_server):
    async def talk():
        async with aiohttp.ClientSession() as session:
            page = await open_page(session, drive_server)
            await page.send_json({"type": "drive", "linear": 1, "angular": 0})
            await wait_for(lambda: drive_server.drives)
            await page.close()
            await wait_for(lambda: len(drive_server.drives) == 2)

    asyncio.run(talk())
    (sender, _), (closed, direction) = drive_server.drives
    assert direction is None
    assert closed is sender


@pytest.mark.parametrize(
    "text",
    [
        '{"type": "drive", "linear": 1}',
        '{"type": "drive", "linear": "fast", "angular": 0}',
        '{"type": "drive", "linear": NaN, "angular": 0}',
        '{"type": "drive", "linear": true, "angular": 0}',
        '{"type": "drive", "linear": 1, "angular": 0, "fast": "yes"}',
    ],
)
def test_a_malformed_drive_message_is_not_passed_on(
    drive_server, logged_warnings, text
):
    async def talk():
        async with aiohttp.ClientSession() as session:
            page = await open_page(session, drive_server)
            await page.send_str(text)
            await wait_for(lambda: was_warned(logged_warnings))

    asyncio.run(talk())
    assert all(direction is None for _, direction in drive_server.drives)


def test_without_teleop_a_drive_message_is_unexpected(server, logged_warnings):
    """The fixture's server was given no `on_drive`: there is nothing to call,
    so the message is dropped like any other the server does not know."""

    async def talk():
        async with aiohttp.ClientSession() as session:
            page = await open_page(session, server)
            await page.send_json({"type": "drive", "linear": 1, "angular": 0})
            await wait_for(lambda: was_warned(logged_warnings))

    asyncio.run(talk())
    assert server.on_drive is None


@pytest.fixture
def stop_server(tmp_path):
    """A server that was given `on_stop`, as the bridge does off replay."""
    (tmp_path / "index.html").write_text("<title>dome_viz</title>")
    presses = []
    web_server = WebServer(
        ServerConfig(tmp_path, HOST, free_port()),
        on_connect=lambda: SNAPSHOT,
        on_camera_change=lambda topics: None,
        robot=RobotCallbacks(on_stop=presses.append),
    )
    web_server.presses = presses
    web_server.start()
    yield web_server
    web_server.stop()


def test_stop_and_release_reach_the_bridge(stop_server):
    async def talk():
        async with aiohttp.ClientSession() as session:
            page = await open_page(session, stop_server)
            await page.send_json({"type": "stop"})
            await page.send_json({"type": "release"})
            await wait_for(lambda: len(stop_server.presses) == 2)

    asyncio.run(talk())
    assert stop_server.presses == [True, False]


def test_a_closing_page_does_not_release(stop_server):
    async def talk():
        async with aiohttp.ClientSession() as session:
            page = await open_page(session, stop_server)
            await page.send_json({"type": "stop"})
            await wait_for(lambda: stop_server.presses == [True])
            await page.close()
            await wait_for(lambda: not stop_server.pages)

    asyncio.run(talk())
    assert stop_server.presses == [True]


def test_without_on_stop_a_stop_message_is_unexpected(server, logged_warnings):
    async def talk():
        async with aiohttp.ClientSession() as session:
            page = await open_page(session, server)
            await page.send_json({"type": "stop"})
            await wait_for(lambda: was_warned(logged_warnings))

    asyncio.run(talk())
    assert server.on_stop is None


@pytest.fixture
def goto_server(tmp_path):
    """A server that was given `on_goto`, as the bridge does with teleop on."""
    (tmp_path / "index.html").write_text("<title>dome_viz</title>")
    goals = []
    web_server = WebServer(
        ServerConfig(tmp_path, HOST, free_port()),
        on_connect=lambda: SNAPSHOT,
        on_camera_change=lambda topics: None,
        robot=RobotCallbacks(on_goto=lambda page, goal_xy: goals.append(goal_xy)),
    )
    web_server.goals = goals
    web_server.start()
    yield web_server
    web_server.stop()


def test_a_goto_reaches_the_bridge_and_a_malformed_one_does_not(
    goto_server, logged_warnings
):
    async def talk():
        async with aiohttp.ClientSession() as session:
            page = await open_page(session, goto_server)
            await page.send_str('{"type": "goto", "x": NaN, "y": 0}')
            await page.send_json({"type": "goto", "x": 1.5, "y": -2})
            await wait_for(lambda: goto_server.goals)

    asyncio.run(talk())
    assert goto_server.goals == [(1.5, -2)]
    assert was_warned(logged_warnings)


def test_without_on_goto_a_goto_is_unexpected(server, logged_warnings):
    async def talk():
        async with aiohttp.ClientSession() as session:
            page = await open_page(session, server)
            await page.send_json({"type": "goto", "x": 1, "y": 1})
            await wait_for(lambda: was_warned(logged_warnings))

    asyncio.run(talk())


@pytest.fixture
def command_server(tmp_path):
    """A server that was given `on_command`, as the bridge does with teleop on."""
    (tmp_path / "index.html").write_text("<title>dome_viz</title>")
    commands = []
    web_server = WebServer(
        ServerConfig(tmp_path, HOST, free_port()),
        on_connect=lambda: SNAPSHOT,
        on_camera_change=lambda topics: None,
        robot=RobotCallbacks(on_command=lambda page, name: commands.append(name)),
    )
    web_server.commands = commands
    web_server.start()
    yield web_server
    web_server.stop()


def test_a_command_reaches_the_bridge_and_an_unknown_one_does_not(
    command_server, logged_warnings
):
    async def talk():
        async with aiohttp.ClientSession() as session:
            page = await open_page(session, command_server)
            await page.send_json({"type": "command", "name": "self_destruct"})
            await page.send_json({"type": "command", "name": "start_survey"})
            await wait_for(lambda: command_server.commands)

    asyncio.run(talk())
    assert command_server.commands == ["start_survey"]
    assert was_warned(logged_warnings)


def test_without_on_command_a_command_is_unexpected(server, logged_warnings):
    async def talk():
        async with aiohttp.ClientSession() as session:
            page = await open_page(session, server)
            await page.send_json({"type": "command", "name": "start_survey"})
            await wait_for(lambda: was_warned(logged_warnings))

    asyncio.run(talk())
