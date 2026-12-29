#!/usr/bin/env python3
# test_pictures — the list of camera pictures, and reading a page's pick
# Author: Pito Salas and Claude Code
# Version: 3
# Created: 2026-12-13
# Updated: 2026-12-29
# Open Source Under MIT license

from pathlib import Path

import pytest

from dome_viz.pictures import DEFAULT_PICTURE, picture_wish_of, pictures_of

COMPRESSED = ["sensor_msgs/msg/CompressedImage"]


def test_only_published_compressed_pictures_are_listed_in_order():
    publisher_counts = {"/rear": 1, "/front": 2, "/silent": 0, "/depth": 1}
    names_and_types = [
        ("/rear", COMPRESSED),
        ("/silent", COMPRESSED),
        ("/depth", ["sensor_msgs/msg/Image"]),
        ("/front", COMPRESSED),
    ]
    assert pictures_of(names_and_types, publisher_counts.get) == ["/front", "/rear"]


def test_depth_is_listed_only_as_the_plain_image_it_should_be():
    names_and_types = [
        ("/oak/depth_small", ["sensor_msgs/msg/Image"]),
        ("/oak/depth", COMPRESSED),
        ("/other", ["sensor_msgs/msg/Image"]),
    ]
    assert pictures_of(names_and_types, lambda topic: 1) == ["/oak/depth_small"]


def test_a_wish_names_its_topic():
    wish = {"type": "camera", "is_on": True, "topic": "/oak/image/compressed"}
    assert picture_wish_of(wish) == "/oak/image/compressed"


def test_a_wish_without_a_topic_means_the_default():
    wish = {"type": "camera", "is_on": True}
    assert picture_wish_of(wish) == "/oak/image/compressed"


def test_the_page_opens_on_the_same_default_as_the_bridge():
    page = (Path(__file__).parent.parent / "static" / "panels.js").read_text()
    assert f'const DEFAULT_PICTURE = "{DEFAULT_PICTURE}";' in page


def test_the_camera_off_is_no_picture_whatever_the_topic():
    wish = {"type": "camera", "is_on": False, "topic": "/oak/image/compressed"}
    assert picture_wish_of(wish) is None


@pytest.mark.parametrize("topic", [None, 7, "", "/", "oak/image", "/oak/", "/a b"])
def test_a_malformed_topic_is_rejected(topic):
    with pytest.raises(ValueError):
        picture_wish_of({"type": "camera", "is_on": True, "topic": topic})


def test_a_malformed_switch_is_rejected():
    with pytest.raises(ValueError):
        picture_wish_of({"type": "camera", "is_on": "yes"})
