#!/usr/bin/env python3
# map_save — the command bank's Save map, through slam_manager (F21)
# Author: Pito Salas and Claude Code
# Version: 1
# Created: 2026-12-17
# Updated: 2026-12-17
# Open Source Under MIT license
"""Asks slam_manager to save the running map, on the bridge's node (F21).

- **Built only with teleop on**, like the rest of the command bank.
- **It does what `dm save-map` does**: calls `/dome_nav/save_map`, and learns how
  the save ended from `/dome_nav/events`. It overwrites the saved map of the same
  name.
- **Nothing moves**, so a stop neither blocks it nor cancels it.
- **The pages are told** on any change. `map_save_state` decides; this module
  only feeds it and acts.

The server's callback only leaves the wish under the lock; `tick`, on the node's
timer, acts on it.
"""

import threading
import time
from collections.abc import Callable

from rclpy.node import Node
from std_msgs.msg import String
from std_srvs.srv import Trigger

from dome_viz.map_save_state import MapSaveState, SaveEnding, ending_of

SERVICE = "/dome_nav/save_map"
EVENTS_TOPIC = "/dome_nav/events"
TICK_PERIOD_S = 0.5


class MapSave:
    """Saving for the pages; see the module docstring.

    `lock` is the bridge's; `broadcast` sends a list of page messages.
    """

    def __init__(self, node: Node, lock: threading.Lock, broadcast: Callable):
        self.node = node
        self.lock = lock
        self.broadcast = broadcast
        self.state = MapSaveState()
        self.is_wanted = False
        self.last_message: dict | None = None
        self.client = node.create_client(Trigger, SERVICE)
        node.create_subscription(String, EVENTS_TOPIC, self.take_event, 10)
        node.create_timer(TICK_PERIOD_S, self.tick)

    def on_command(self, page: object, name: str) -> None:
        """The server's thread: only leave the wish, never act."""
        with self.lock:
            self.is_wanted = True

    def message(self) -> dict:
        """The save for a page that just opened; call under the lock."""
        return self.state.message()

    def tick(self) -> None:
        is_up = self.client.service_is_ready()
        now_s = time.time()
        with self.lock:
            self.state.is_server_up = is_up
            self.state.check_timeout(now_s)
            is_wanted, self.is_wanted = self.is_wanted, False
            refusal = self.state.refusal()
            if is_wanted and refusal is None:
                self.state.begin(now_s)
        if is_wanted:
            self.act(refusal)
        self.tell_pages()

    def act(self, refusal: str | None) -> None:
        if refusal is not None:
            self.node.get_logger().warning(f"ignoring Save map: {refusal}")
            return
        self.client.call_async(Trigger.Request()).add_done_callback(self.take_reply)
        self.node.get_logger().info("a page asked for the map to be saved")

    def take_reply(self, done) -> None:
        reply = done.result()
        if reply.success:
            return  # only started; the ending comes as an event
        with self.lock:
            self.state.finish(
                SaveEnding("failed", time.time(), reason=reply.message or None)
            )
        self.tell_pages()

    def take_event(self, message: String) -> None:
        try:
            ending = ending_of(message.data, time.time())
        except ValueError as error:
            self.node.get_logger().warning(f"event skipped: {error}", once=True)
            return
        if ending is None:
            return
        with self.lock:
            self.state.finish(ending)
        self.tell_pages()

    def tell_pages(self) -> None:
        with self.lock:
            message = self.state.message()
        if message != self.last_message:
            self.last_message = message
            self.broadcast([message])
