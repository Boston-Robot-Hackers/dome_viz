#!/usr/bin/env python3
# teleop — the rules for driving the robot from the page, free of ROS
# Author: Pito Salas and Claude Code
# Version: 3
# Created: 2026-11-30
# Updated: 2026-12-06
# Open Source Under MIT license
"""Decides what velocity to publish, and when to stop, for the page's arrows.

A page sends a *direction* (`linear` and `angular`, each -1 to 1) over and
over while an arrow is held, and a zero direction on release. `Teleop` turns
that into what the bridge should publish each time its timer calls `due`:

- **The speed is set here, not by the page.** A direction is clamped to -1..1
  and scaled by `DriveLimits`, so nothing a browser sends can exceed them.
  A direction marked fast (the page's double arrows) is scaled by the fast
  limits instead.
- **While an arrow is held**, `due` returns the same velocity every call.
- **The robot is stopped exactly once**, with a zero velocity, when the arrow
  is released, when the driving page closes, or when nothing has been heard
  from it for `SILENCE_S`. After that `due` returns None.
- **Nothing is published at rest**, so an idle page never competes with the
  pad or with navigation.
- **One driver at a time.** While one page holds an arrow, the others are
  ignored.

A page is whatever object the caller uses to tell pages apart; it is only
ever compared by identity. Time is the caller's monotonic clock, in seconds:
never ROS time, which can stop or jump and would then defeat `SILENCE_S`.
"""

import math
from dataclasses import dataclass

# Five missed commands at the page's 10 Hz: long enough to ride out Wi-Fi
# jitter, short enough that a frozen browser stops the robot within a pace.
SILENCE_S = 0.5


@dataclass(frozen=True)
class DriveLimits:
    """The speed a full-scale direction means."""

    linear_mps: float
    angular_radps: float


@dataclass(frozen=True)
class Direction:
    """What a page asks for: each part from -1 to 1, both zero to stop."""

    linear: float
    angular: float
    is_fast: bool = False

    def is_zero(self) -> bool:
        return self.linear == 0.0 and self.angular == 0.0


@dataclass(frozen=True)
class Velocity:
    linear_mps: float
    angular_radps: float


STOPPED = Velocity(0.0, 0.0)


def direction_of(message: dict) -> Direction:
    """The direction in a page's drive message; raises on anything malformed.

    `json.loads` accepts NaN and Infinity, and a bool is an int in Python, so
    both are refused here rather than scaled into a velocity. `fast` is
    optional, and must be a bool when present.
    """
    parts = (message["linear"], message["angular"])
    for part in parts:
        is_number = isinstance(part, (int, float)) and not isinstance(part, bool)
        if not is_number or not math.isfinite(part):
            raise ValueError(f"not a drive direction: {part!r}")
    is_fast = message.get("fast", False)
    if not isinstance(is_fast, bool):
        raise ValueError(f"not a drive speed flag: {is_fast!r}")
    linear, angular = (max(-1.0, min(1.0, float(part))) for part in parts)
    return Direction(linear, angular, is_fast)


class Teleop:
    """One robot's drive state; see the module docstring."""

    def __init__(self, limits: DriveLimits, fast_limits: DriveLimits):
        self.limits = limits
        self.fast_limits = fast_limits
        self.driver: object | None = None
        self.velocity = STOPPED
        self.last_heard_s = 0.0
        self.is_stop_owed = False

    def on_drive(self, page: object, direction: Direction, now_s: float) -> None:
        if self.driver is not None and self.driver is not page:
            return
        if direction.is_zero():
            self.on_page_closed(page)
            return
        self.driver = page
        self.last_heard_s = now_s
        limits = self.fast_limits if direction.is_fast else self.limits
        self.velocity = Velocity(
            direction.linear * limits.linear_mps,
            direction.angular * limits.angular_radps,
        )

    def on_page_closed(self, page: object) -> None:
        """`page` let go, or went away: stop if it was the one driving."""
        if self.driver is page:
            self.release()

    def release(self) -> None:
        self.driver = None
        self.is_stop_owed = True

    def needs_stop(self) -> bool:
        """Whether the robot may still be moving for us: held, or just let go."""
        return self.driver is not None or self.is_stop_owed

    def due(self, now_s: float) -> Velocity | None:
        """What to publish now: a velocity, one zero to stop, or nothing."""
        if self.driver is not None and now_s - self.last_heard_s > SILENCE_S:
            self.release()
        if self.driver is not None:
            return self.velocity
        if self.is_stop_owed:
            self.is_stop_owed = False
            return STOPPED
        return None
