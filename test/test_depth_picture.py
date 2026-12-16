#!/usr/bin/env python3
# test_depth_picture — distances to colours, and the depth image's layout
# Author: Pito Salas and Claude Code
# Version: 1
# Created: 2026-12-16
# Updated: 2026-12-16
# Open Source Under MIT license

import cv2
import numpy as np
import pytest
from sensor_msgs.msg import Image

from dome_viz.depth_picture import FAR_M, NEAR_M, coloured, depth_jpeg, depth_key

NEAR_MM = int(NEAR_M * 1000)
FAR_MM = int(FAR_M * 1000)


def an_image(depth_mm: np.ndarray, padding: int = 0, order: str = "<") -> Image:
    height, width = depth_mm.shape
    pixels = depth_mm.astype(f"{order}u2").view(np.uint8).reshape(height, width * 2)
    rows = np.pad(pixels, ((0, 0), (0, padding)), constant_values=255)
    return Image(
        height=height,
        width=width,
        encoding="16UC1",
        is_bigendian=order == ">",
        step=width * 2 + padding,
        data=rows.tobytes(),
    )


def decoded(jpeg: bytes) -> np.ndarray:
    return cv2.imdecode(np.frombuffer(jpeg, np.uint8), cv2.IMREAD_COLOR)


def test_near_is_red_far_is_blue_and_no_reading_is_black():
    near, far, nothing = coloured(np.array([[NEAR_MM, FAR_MM, 0]], np.uint16))[0]
    assert near.argmax() == 2
    assert far.argmax() == 0
    assert nothing.tolist() == [0, 0, 0]


def test_beyond_the_range_takes_the_end_colours():
    picture = coloured(np.array([[1, NEAR_MM, FAR_MM, 65535]], np.uint16))[0]
    assert picture[0].tolist() == picture[1].tolist()
    assert picture[3].tolist() == picture[2].tolist()


@pytest.mark.parametrize(("padding", "order"), [(0, "<"), (6, "<"), (0, ">")])
def test_the_jpeg_shows_the_same_picture_whatever_the_layout(padding, order):
    depth_mm = np.full((16, 32), NEAR_MM, np.uint16)
    depth_mm[:, 16:] = FAR_MM
    picture = decoded(depth_jpeg(an_image(depth_mm, padding, order)))
    assert picture.shape == (16, 32, 3)
    assert np.abs(picture.astype(int) - coloured(depth_mm)).max() < 12


def test_another_encoding_is_refused():
    image = an_image(np.zeros((2, 2), np.uint16))
    image.encoding = "32FC1"
    with pytest.raises(ValueError, match="32FC1"):
        depth_jpeg(image)


def test_the_key_runs_from_the_near_colour_to_the_far_one():
    near, far = coloured(np.array([[NEAR_MM, FAR_MM]], np.uint16))[0]
    colours = depth_key()["colours"]
    assert colours[0] == "#" + bytes(near[::-1].tolist()).hex()
    assert colours[-1] == "#" + bytes(far[::-1].tolist()).hex()
