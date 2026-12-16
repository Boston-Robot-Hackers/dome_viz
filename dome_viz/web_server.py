#!/usr/bin/env python3
# web_server — serves the page and one websocket on the local network
# Author: Pito Salas and Claude Code
# Version: 8
# Created: 2026-11-14
# Updated: 2026-12-16
# Open Source Under MIT license
"""aiohttp server for the page, in its own thread with its own asyncio loop.

- `GET /` is `index.html`; `/static/...` is the rest of `static_dir`.
  Every response says `Cache-Control: no-cache`, so a browser checks for a
  newer file on each load: after a rebuild, a page never runs old JS.
- `GET /ws` is the websocket. A new page first gets `on_connect()`'s
  messages (the view's snapshot), then every broadcast.
- The page sends `{"type": "camera", "is_on": bool, "topic": name}`; without
  a topic it means the default picture (F10). `on_camera_change(topics)` gets
  the set of topics that pages are watching, and is called only when that set
  changes, including when a page closes. Camera JPEGs go only to the pages
  that picked their topic, as binary frames.
- **A pick is answered** with `{"type": "camera", "topic": name}`, in the same
  queue as the frames. A binary frame does not say its topic, so this is how
  the page tells the new picture's frames from late ones of the old.
- **Only when given `on_drive`** does it also accept
  `{"type": "drive", "linear": n, "angular": n}` (with an optional
  `"fast": true` for the double arrows), and calls
  `on_drive(page, direction)`. When a page closes it calls
  `on_drive(page, None)`, so a held arrow cannot outlive its page. Without
  `on_drive`, a drive message is unexpected like any other and is dropped.
- **Only when given `on_stop`** (F06) does it accept `{"type": "stop"}` and
  `{"type": "release"}`, calling `on_stop(True)` or `on_stop(False)`. Unlike
  drive, a page closing says nothing: a stop holds until released.
- **Only when given `on_goto`** (F17) does it accept
  `{"type": "goto", "x": n, "y": n}`, calling `on_goto(page, (x, y))`. A page
  closing says nothing here either: the robot drives on.
- **Only when given `on_command`** (F19) does it accept
  `{"type": "command", "name": name}`, for a name in `survey_state.COMMANDS`,
  calling `on_command(page, name)`.

**Each page has its own outgoing queue**, filled synchronously on the loop
and drained by that page's writer task. So the snapshot always arrives before
later deltas, and a slow page never holds up the others.

`broadcast` and `send_camera` may be called from any thread. The callbacks
run on the server's thread.
"""

import asyncio
import json
import logging
import threading
from collections.abc import Callable
from dataclasses import dataclass, field
from pathlib import Path

from aiohttp import WSMsgType, web

from dome_viz.goal_point import goal_point_of
from dome_viz.pictures import picture_wish_of
from dome_viz.survey_state import command_of
from dome_viz.teleop import Direction, direction_of

START_TIMEOUT_S = 5.0
HEARTBEAT_S = 10.0

logger = logging.getLogger(__name__)


async def no_cache(request: web.Request, response: web.StreamResponse) -> None:
    """Make the browser revalidate: it still gets a 304 when nothing changed."""
    response.headers["Cache-Control"] = "no-cache"


@dataclass(frozen=True)
class ServerConfig:
    static_dir: Path
    host: str
    port: int


@dataclass
class Page:
    """One open websocket: its outgoing queue and the picture it watches."""

    socket: web.WebSocketResponse
    outbox: asyncio.Queue = field(default_factory=asyncio.Queue)
    picture: str | None = None  # a topic, or None with the camera off


@dataclass(frozen=True)
class RobotCallbacks:
    """What the pages may do to the robot; a None one is not accepted."""

    on_drive: Callable[[Page, Direction | None], None] | None = None
    on_stop: Callable[[bool], None] | None = None
    on_goto: Callable[[Page, tuple], None] | None = None
    on_command: Callable[[Page, str], None] | None = None


NO_CONTROLS = RobotCallbacks()


class WebServer:
    """Start with `start()`, stop with `stop()`; see the module docstring."""

    def __init__(
        self,
        config: ServerConfig,
        on_connect: Callable[[], list],
        on_camera_change: Callable[[frozenset], None],
        robot: RobotCallbacks = NO_CONTROLS,
    ):
        self.config = config
        self.on_connect = on_connect
        self.on_camera_change = on_camera_change
        self.on_drive = robot.on_drive
        self.on_stop = robot.on_stop
        # Message type -> (reads its value or raises, acts on page and value).
        self.message_kinds = {"camera": (picture_wish_of, self.set_picture)}
        if robot.on_drive is not None:
            self.message_kinds["drive"] = (direction_of, robot.on_drive)
        if robot.on_stop is not None:
            self.message_kinds["stop"] = (lambda message: True, self.press_stop)
            self.message_kinds["release"] = (lambda message: False, self.press_stop)
        if robot.on_goto is not None:
            self.message_kinds["goto"] = (goal_point_of, robot.on_goto)
        if robot.on_command is not None:
            self.message_kinds["command"] = (command_of, robot.on_command)
        self.pages: list = []
        self.loop = asyncio.new_event_loop()
        self.runner: web.AppRunner | None = None
        self.thread: threading.Thread | None = None
        self.started = threading.Event()
        self.start_error: BaseException | None = None

    def start(self) -> None:
        """Serve in a background thread; raise if the server could not bind."""
        self.thread = threading.Thread(target=self.run, name="web_server")
        self.thread.start()
        if not self.started.wait(START_TIMEOUT_S):
            raise TimeoutError(f"web server did not start in {START_TIMEOUT_S} s")
        if self.start_error is not None:
            self.thread.join()
            raise RuntimeError(
                f"web server failed on {self.config.host}:{self.config.port}"
            ) from self.start_error

    def stop(self) -> None:
        self.loop.call_soon_threadsafe(self.loop.stop)
        self.thread.join()

    def broadcast(self, messages: list) -> None:
        """Queue JSON messages for every open page."""
        texts = [json.dumps(message) for message in messages]
        self.loop.call_soon_threadsafe(self.enqueue, texts, self.pages)

    def send_camera(self, topic: str, jpeg: bytes) -> None:
        """Queue one camera frame for the pages that picked its topic."""
        self.loop.call_soon_threadsafe(self.enqueue_frame, topic, jpeg)

    def enqueue_frame(self, topic: str, jpeg: bytes) -> None:
        self.enqueue([jpeg], [page for page in self.pages if page.picture == topic])

    def enqueue(self, items: list, pages: list) -> None:
        for page in pages:
            for item in items:
                page.outbox.put_nowait(item)

    def run(self) -> None:
        asyncio.set_event_loop(self.loop)
        try:
            self.loop.run_until_complete(self.open())
        except OSError as error:
            self.start_error = error
            self.started.set()
            self.loop.close()
            return
        self.started.set()
        self.loop.run_forever()
        self.loop.run_until_complete(self.close())
        self.loop.close()

    async def open(self) -> None:
        app = web.Application()
        app.on_response_prepare.append(no_cache)
        app.router.add_get("/", self.handle_index)
        app.router.add_get("/ws", self.handle_socket)
        app.router.add_static("/static", self.config.static_dir)
        self.runner = web.AppRunner(app)
        await self.runner.setup()
        config = self.config
        await web.TCPSite(self.runner, config.host, config.port).start()
        logger.info(f"serving {config.static_dir} on {config.host}:{config.port}")

    async def close(self) -> None:
        for page in list(self.pages):
            await page.socket.close()
        await self.runner.cleanup()

    async def handle_index(self, request: web.Request) -> web.FileResponse:
        return web.FileResponse(self.config.static_dir / "index.html")

    async def handle_socket(self, request: web.Request) -> web.WebSocketResponse:
        socket = web.WebSocketResponse(heartbeat=HEARTBEAT_S)
        await socket.prepare(request)
        page = Page(socket)
        for message in self.on_connect():
            page.outbox.put_nowait(json.dumps(message))
        self.pages.append(page)
        writer = asyncio.create_task(self.write(page))
        try:
            async for frame in socket:
                if frame.type == WSMsgType.TEXT:
                    self.handle_page_message(page, frame.data)
        finally:
            writer.cancel()
            self.set_picture(page, None)
            if self.on_drive is not None:
                self.on_drive(page, None)
            self.pages.remove(page)
        return socket

    async def write(self, page: Page) -> None:
        while True:
            item = await page.outbox.get()
            try:
                if isinstance(item, bytes):
                    await page.socket.send_bytes(item)
                else:
                    await page.socket.send_str(item)
            except ConnectionResetError:
                logger.info("page closed while a message was being sent to it")
                return

    def handle_page_message(self, page: Page, text: str) -> None:
        try:
            message = json.loads(text)
            read, act = self.message_kinds[message["type"]]
            value = read(message)
        except (ValueError, KeyError, TypeError):
            logger.warning(f"ignoring unexpected page message: {text[:200]!r}")
            return
        act(page, value)

    def press_stop(self, page: Page, is_stop: bool) -> None:
        """Stop (True) or Release (False), from whichever page pressed it."""
        self.on_stop(is_stop)

    def set_picture(self, page: Page, topic: str | None) -> None:
        were_watched = self.watched_pictures()
        page.picture = topic
        if topic is not None:
            self.enqueue([json.dumps({"type": "camera", "topic": topic})], [page])
        watched = self.watched_pictures()
        if watched != were_watched:
            self.on_camera_change(watched)

    def watched_pictures(self) -> frozenset:
        return frozenset(page.picture for page in self.pages if page.picture)
