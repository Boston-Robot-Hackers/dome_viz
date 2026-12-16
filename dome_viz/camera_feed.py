#!/usr/bin/env python3
# camera_feed — subscribes to the camera pictures the open pages have picked
# Author: Pito Salas and Claude Code
# Version: 1
# Created: 2026-12-16
# Updated: 2026-12-16
# Open Source Under MIT license
"""The camera pictures (F10), on the bridge's node.

**The camera costs the Pi nothing while nobody watches it.** Each page picks
its own picture, and a topic is subscribed only while some page with the panel
on has picked it.

- `on_pages_change` runs on the web server's thread and merely records the
  topics wanted. `reconcile`, on the bridge's pose timer, creates and destroys
  the subscriptions, so that work happens on the executor's thread.
- `look`, on the bridge's 1 s tick, reads the list of pictures off the graph
  and tells the pages when it changes.
- **A picked topic that nobody publishes waits**: it is subscribed once it is
  in that list, and then kept through its publisher's restarts until no page
  wants it.
- **The depth topics (F16) are coloured here**, by `depth_picture`, so from
  `on_frame` on they are JPEGs like the rest.
"""

import threading
from collections.abc import Callable
from functools import partial

from rclpy.node import Node
from rclpy.qos import qos_profile_sensor_data
from sensor_msgs.msg import CompressedImage, Image

from dome_viz.depth_picture import depth_jpeg
from dome_viz.pictures import DEPTH_PICTURES, pictures_message, pictures_of


class CameraFeed:
    """Pictures published, wanted and subscribed; see the module docstring.

    `lock` is the bridge's; `broadcast` sends messages to every page, and
    `on_frame(topic, jpeg)` takes each picture that arrives.
    """

    def __init__(
        self,
        node: Node,
        lock: threading.Lock,
        broadcast: Callable[[list], None],
        on_frame: Callable[[str, bytes], None],
    ):
        self.node = node
        self.lock = lock
        self.broadcast = broadcast
        self.on_frame = on_frame
        self.pictures: list = []
        self.wanted: frozenset = frozenset()
        self.subscriptions: dict = {}

    def look(self) -> None:
        node = self.node
        self.take_pictures(
            pictures_of(node.get_topic_names_and_types(), node.count_publishers)
        )

    def take_pictures(self, pictures: list) -> None:
        """The pictures published now; the pages hear of it only on a change."""
        if pictures == self.pictures:
            return
        with self.lock:
            self.pictures = pictures
        self.broadcast([pictures_message(pictures)])

    def message(self) -> dict:
        """The list of pictures for a new page; call under the lock."""
        return pictures_message(self.pictures)

    def take_picture(self, topic: str, image: CompressedImage) -> None:
        self.on_frame(topic, bytes(image.data))

    def take_depth(self, topic: str, image: Image) -> None:
        try:
            jpeg = depth_jpeg(image)
        except ValueError as error:
            self.node.get_logger().warning(f"{topic} skipped: {error}", once=True)
            return
        self.on_frame(topic, jpeg)

    def on_pages_change(self, topics: frozenset) -> None:
        """The server's thread: only record the wish, never subscribe."""
        with self.lock:
            self.wanted = topics

    def reconcile(self) -> None:
        """Match the subscriptions to what the pages want, on our thread."""
        with self.lock:
            wanted = self.wanted
        logger = self.node.get_logger()
        for topic in self.subscriptions.keys() - wanted:
            self.node.destroy_subscription(self.subscriptions.pop(topic))
            logger.info(f"no page wants {topic}: subscription dropped")
        for topic in (wanted & set(self.pictures)) - self.subscriptions.keys():
            is_depth = topic in DEPTH_PICTURES
            take = self.take_depth if is_depth else self.take_picture
            self.subscriptions[topic] = self.node.create_subscription(
                Image if is_depth else CompressedImage,
                topic,
                partial(take, topic),
                qos_profile_sensor_data,
            )
            logger.info(f"a page wants {topic}: subscribed")
