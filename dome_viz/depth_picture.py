#!/usr/bin/env python3
# depth_picture — colours a depth image so the camera panel can show it (F16)
# Author: Pito Salas and Claude Code
# Version: 3
# Created: 2026-12-16
# Updated: 2026-12-23
# Open Source Under MIT license
"""Distances in, a JPEG out, and the key the page draws under it.

The input is a depth image in millimetres (`16UC1`); any other encoding
raises. The colours are a rainbow from red at `NEAR_M` to blue at `FAR_M`:
OpenCV's turbo, reversed, without its near-black ends. Anything nearer or
farther takes the end colour, and a pixel with no reading (0) is black.

This runs on the viewer VM, so the Pi only sends the distances.
"""

import cv2
import numpy as np

DEPTH_ENCODING = "16UC1"  # millimetres, 0 for no reading
NEAR_M = 0.3
FAR_M = 3.0
KEY_COLOURS = 12
# Little loss and full colour resolution: the small picture is 160x90, where
# JPEG's usual halved colour would smear one object's distance into the next.
JPEG_OPTIONS = [
    cv2.IMWRITE_JPEG_QUALITY,
    95,
    cv2.IMWRITE_JPEG_SAMPLING_FACTOR,
    cv2.IMWRITE_JPEG_SAMPLING_FACTOR_444,
]


def near_to_far_bgr() -> np.ndarray:
    """OpenCV's turbo, reversed so near is red, without its near-black ends."""
    steps = np.arange(256, dtype=np.uint8).reshape(1, 256)
    turbo = cv2.applyColorMap(steps, cv2.COLORMAP_TURBO)[0]
    return turbo[::-1][10:246]


COLOURS_BGR = near_to_far_bgr()


def coloured(depth_mm: np.ndarray) -> np.ndarray:
    """A BGR picture of distances in millimetres."""
    part = (depth_mm / 1000.0 - NEAR_M) / (FAR_M - NEAR_M)
    last = len(COLOURS_BGR) - 1
    picture = COLOURS_BGR[(np.clip(part, 0.0, 1.0) * last).round().astype(int)]
    picture[depth_mm == 0] = 0
    return picture


def depth_jpeg(image) -> bytes:
    """The JPEG of a `sensor_msgs/Image` of depth; raises on another encoding."""
    if image.encoding != DEPTH_ENCODING:
        raise ValueError(f"depth is {image.encoding!r}, not {DEPTH_ENCODING}")
    pixel = np.dtype(">u2" if image.is_bigendian else "<u2")
    rows = np.frombuffer(image.data, np.uint8).reshape(image.height, image.step)
    used = rows[:, : image.width * pixel.itemsize]  # a row may end in padding
    depth_mm = np.frombuffer(used.tobytes(), pixel).reshape(image.height, image.width)
    is_done, jpeg = cv2.imencode(".jpg", coloured(depth_mm), JPEG_OPTIONS)
    if not is_done:
        raise ValueError("OpenCV could not encode the depth picture")
    return jpeg.tobytes()


def depth_key() -> dict:
    """The scale for the page: its ends, and colours evenly spaced along it."""
    at = np.linspace(0, len(COLOURS_BGR) - 1, KEY_COLOURS).round().astype(int)
    return {
        "near_m": NEAR_M,
        "far_m": FAR_M,
        "colours": [f"#{r:02x}{g:02x}{b:02x}" for b, g, r in COLOURS_BGR[at]],
    }
