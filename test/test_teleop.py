#!/usr/bin/env python3
# test_teleop — the drive rules: scaling, the three stops, one driver
# Author: Pito Salas and Claude Code
# Version: 3
# Created: 2026-11-30
# Updated: 2026-12-06
# Open Source Under MIT license
"""`Teleop` and `direction_of`, with time passed in by hand."""

import pytest

from dome_viz.teleop import (
    SILENCE_S,
    STOPPED,
    Direction,
    DriveLimits,
    Teleop,
    Velocity,
    direction_of,
)

LIMITS = DriveLimits(linear_mps=0.15, angular_radps=0.5)
FAST_LIMITS = DriveLimits(linear_mps=0.25, angular_radps=0.75)
FORWARD = Direction(1.0, 0.0)
LEFT = Direction(0.0, 1.0)
RELEASE = Direction(0.0, 0.0)
PAGE = object()
OTHER_PAGE = object()


@pytest.fixture
def teleop() -> Teleop:
    return Teleop(LIMITS, FAST_LIMITS)


def test_nothing_is_due_at_rest(teleop):
    assert teleop.due(0.0) is None
    assert teleop.due(100.0) is None


def test_a_direction_is_scaled_to_the_limits(teleop):
    teleop.on_drive(PAGE, Direction(-1.0, 0.5), 0.0)
    assert teleop.due(0.0) == Velocity(-0.15, 0.25)


def test_a_fast_direction_is_scaled_to_the_fast_limits(teleop):
    teleop.on_drive(PAGE, Direction(-1.0, 0.5, is_fast=True), 0.0)
    assert teleop.due(0.0) == Velocity(-0.25, 0.375)


def test_a_fast_release_still_stops(teleop):
    teleop.on_drive(PAGE, Direction(1.0, 0.0, is_fast=True), 0.0)
    teleop.on_drive(PAGE, Direction(0.0, 0.0, is_fast=True), 0.1)
    assert teleop.due(0.1) == STOPPED


def test_a_held_arrow_keeps_being_due(teleop):
    teleop.on_drive(PAGE, FORWARD, 0.0)
    assert teleop.due(0.1) == Velocity(0.15, 0.0)
    assert teleop.due(0.2) == Velocity(0.15, 0.0)


def test_release_stops_once_then_nothing(teleop):
    teleop.on_drive(PAGE, FORWARD, 0.0)
    teleop.on_drive(PAGE, RELEASE, 0.1)
    assert teleop.due(0.1) == STOPPED
    assert teleop.due(0.2) is None


def test_a_release_at_rest_sends_nothing(teleop):
    teleop.on_drive(PAGE, RELEASE, 0.0)
    assert teleop.due(0.0) is None


def test_a_stop_is_needed_from_the_first_command_until_the_zero_is_sent(teleop):
    assert not teleop.needs_stop()
    teleop.on_drive(PAGE, FORWARD, 0.0)
    assert teleop.needs_stop()
    teleop.on_drive(PAGE, RELEASE, 0.1)
    assert teleop.needs_stop()
    teleop.due(0.1)
    assert not teleop.needs_stop()


def test_silence_stops_once_then_nothing(teleop):
    teleop.on_drive(PAGE, FORWARD, 0.0)
    assert teleop.due(SILENCE_S) == Velocity(0.15, 0.0)
    assert teleop.due(SILENCE_S + 0.01) == STOPPED
    assert teleop.due(SILENCE_S + 0.02) is None


def test_repeated_commands_hold_off_the_silence_stop(teleop):
    teleop.on_drive(PAGE, FORWARD, 0.0)
    teleop.on_drive(PAGE, FORWARD, SILENCE_S)
    assert teleop.due(SILENCE_S + 0.1) == Velocity(0.15, 0.0)


def test_the_driving_page_closing_stops_the_robot(teleop):
    teleop.on_drive(PAGE, FORWARD, 0.0)
    teleop.on_page_closed(PAGE)
    assert teleop.due(0.1) == STOPPED
    assert teleop.due(0.2) is None


def test_another_page_closing_changes_nothing(teleop):
    teleop.on_drive(PAGE, FORWARD, 0.0)
    teleop.on_page_closed(OTHER_PAGE)
    assert teleop.due(0.1) == Velocity(0.15, 0.0)


def test_a_page_closing_at_rest_sends_nothing(teleop):
    teleop.on_page_closed(PAGE)
    assert teleop.due(0.0) is None


def test_a_second_page_is_ignored_while_one_drives(teleop):
    teleop.on_drive(PAGE, FORWARD, 0.0)
    teleop.on_drive(OTHER_PAGE, LEFT, 0.1)
    teleop.on_drive(OTHER_PAGE, RELEASE, 0.1)
    assert teleop.due(0.2) == Velocity(0.15, 0.0)


def test_a_second_page_can_drive_once_the_first_lets_go(teleop):
    teleop.on_drive(PAGE, FORWARD, 0.0)
    teleop.on_drive(PAGE, RELEASE, 0.1)
    teleop.on_drive(OTHER_PAGE, LEFT, 0.2)
    assert teleop.due(0.2) == Velocity(0.0, 0.5)


def test_direction_of_reads_a_drive_message():
    message = {"type": "drive", "linear": 1, "angular": -0.5}
    assert direction_of(message) == Direction(1.0, -0.5)


def test_direction_of_clamps_to_full_scale():
    assert direction_of({"linear": 40.0, "angular": -3}) == Direction(1.0, -1.0)


def test_direction_of_reads_the_fast_flag():
    message = {"linear": 1, "angular": 0, "fast": True}
    assert direction_of(message) == Direction(1.0, 0.0, is_fast=True)


def test_direction_of_without_fast_is_normal_speed():
    assert direction_of({"linear": 1, "angular": 0}).is_fast is False


def test_direction_of_clamps_a_fast_direction_too():
    message = {"linear": 40.0, "angular": 0, "fast": True}
    assert direction_of(message) == Direction(1.0, 0.0, is_fast=True)


@pytest.mark.parametrize(
    "message",
    [
        {"linear": 1.0},
        {"linear": "1", "angular": 0.0},
        {"linear": True, "angular": 0.0},
        {"linear": None, "angular": 0.0},
        {"linear": float("nan"), "angular": 0.0},
        {"linear": 0.0, "angular": float("inf")},
        {"linear": 1.0, "angular": 0.0, "fast": 1},
        {"linear": 1.0, "angular": 0.0, "fast": "true"},
        {"linear": 1.0, "angular": 0.0, "fast": None},
    ],
)
def test_direction_of_refuses_a_malformed_message(message):
    with pytest.raises((ValueError, KeyError)):
        direction_of(message)
