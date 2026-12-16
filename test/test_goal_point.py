#!/usr/bin/env python3
# test_goal_point — reading a Go to click and its heading
# Author: Pito Salas and Claude Code
# Version: 1
# Created: 2026-12-16
# Updated: 2026-12-16
# Open Source Under MIT license

import math

import pytest

from dome_viz.goal_point import goal_point_of, heading_towards


def test_a_click_is_read_as_map_metres():
    assert goal_point_of({"type": "goto", "x": 1.5, "y": -2}) == (1.5, -2)


@pytest.mark.parametrize(
    "message",
    [
        {"x": math.nan, "y": 0},
        {"x": 0, "y": math.inf},
        {"x": True, "y": 0},
        {"x": "1", "y": 0},
        {"x": None, "y": 0},
    ],
)
def test_a_point_that_is_not_two_finite_numbers_is_refused(message):
    with pytest.raises(ValueError):
        goal_point_of(message)


def test_a_missing_coordinate_is_refused():
    with pytest.raises(KeyError):
        goal_point_of({"x": 1})


def test_the_heading_points_from_the_robot_to_the_goal():
    assert heading_towards((1.0, 3.0), (1.0, 1.0)) == pytest.approx(math.pi / 2)
    assert abs(heading_towards((-1.0, 1.0), (1.0, 1.0))) == pytest.approx(math.pi)
