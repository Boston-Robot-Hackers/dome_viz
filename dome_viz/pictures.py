#!/usr/bin/env python3
# pictures — which camera pictures exist, and what a page may ask for (F10)
# Author: Pito Salas and Claude Code
# Version: 2
# Created: 2026-12-13
# Updated: 2026-12-16
# Open Source Under MIT license
"""The pictures on the network, and a page's pick of one.

- `pictures_of` finds them by message type, not from a fixed list: every
  `CompressedImage` topic that has a publisher now. The two depth topics (F16)
  are the exception: they are plain `Image`, as are topics that are not
  pictures for people, so they are listed by name.
- `picture_wish_of` reads a page's camera message. It checks only that the
  pick is a topic name. **A pick nobody is publishing is accepted**: a page
  remembers its pick across reloads, and the picture may return.

Message: `{"type": "pictures", "topics": [...], "depth_topics": [...],
"depth_key": {...}}`: the topics sorted, which topics are depth, and the key
to draw under those (`depth_picture.depth_key`).
"""

import re
from collections.abc import Callable

from dome_viz.depth_picture import depth_key

DEFAULT_PICTURE = "/oak/image_annotated/compressed"
PICTURE_TYPE = "sensor_msgs/msg/CompressedImage"
DEPTH_PICTURES = ("/oak/depth_small", "/oak/depth")
DEPTH_TYPE = "sensor_msgs/msg/Image"
TOPIC_NAME = re.compile(r"(/[A-Za-z_][A-Za-z0-9_]*)+")


def wanted_type(topic: str) -> str:
    return DEPTH_TYPE if topic in DEPTH_PICTURES else PICTURE_TYPE


def pictures_of(
    topic_names_and_types: list, count_publishers: Callable[[str], int]
) -> list:
    return sorted(
        topic
        for topic, type_names in topic_names_and_types
        if wanted_type(topic) in type_names and count_publishers(topic)
    )


def pictures_message(topics: list) -> dict:
    return {
        "type": "pictures",
        "topics": topics,
        "depth_topics": list(DEPTH_PICTURES),
        "depth_key": depth_key(),
    }


def picture_wish_of(message: dict) -> str | None:
    """The topic a page wants to see, or None for the camera off."""
    is_on = message["is_on"]
    if not isinstance(is_on, bool):
        raise ValueError(f"not a camera wish: {is_on!r}")
    if not is_on:
        return None
    topic = message.get("topic", DEFAULT_PICTURE)
    if not isinstance(topic, str) or not TOPIC_NAME.fullmatch(topic):
        raise ValueError(f"not a topic name: {topic!r}")
    return topic
