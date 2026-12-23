#!/usr/bin/env python3
# master_stop — the rules for the page's Stop and Release, free of ROS
# Author: Pito Salas and Claude Code
# Version: 3
# Created: 2026-12-05
# Updated: 2026-12-22
# Open Source Under MIT license
"""Decides what to publish on `/stop` and `/cmd_vel_stop`, and when (F06).

The stop itself is dome2's `twist_mux`: while `/stop` is true it passes
nothing to `/cmd_vel` except the zeros on `/cmd_vel_stop`. This class only
decides what the bridge publishes each time its timer calls `due`:

- **The state is what was last heard on `/stop`**, from anyone: `unknown`
  until something is heard, then `on` or `off`. Pressing a button never
  changes it; hearing the result does. So every page shows the truth.
- **Stop** owes `/stop` true and `ZERO_COUNT` zeros, `ZERO_PERIOD_S` apart.
  twist_mux sends no zero of its own when the lock turns on, so these are
  what halt a moving robot. It works from any state, unknown included.
- **Release** owes `/stop` false, cancels any zeros still owed, owes none.
- **At startup the bridge releases** (`released_at_start`, I03): `/stop`
  false is owed once. Nothing else publishes `/stop`, so without it the state
  stays unknown, and a lock left by a viewer that died while stopped (the
  lock never times out) would hold the robot unseen.
- **While on**, `/stop` true is due whenever nothing has been heard or sent
  on it for `REPUBLISH_S`. A restarted twist_mux starts unlocked; this puts
  the lock back. It also keeps alive a stop that someone else published.

Time is the caller's monotonic clock, in seconds, as in `Teleop`.
"""

import math
from dataclasses import dataclass

ZERO_COUNT = 5
ZERO_PERIOD_S = 0.1
REPUBLISH_S = 1.0

UNKNOWN = "unknown"
ON = "on"
OFF = "off"


@dataclass(frozen=True)
class StopDue:
    """What to publish now: a value for `/stop` (or None), and maybe a zero."""

    stop: bool | None
    is_zero: bool


class MasterStop:
    """The stop's state and what is owed; see the module docstring."""

    def __init__(self):
        self.state = UNKNOWN
        self.owed_stop: bool | None = None
        self.zeros_owed = 0
        self.next_zero_s = 0.0
        self.last_seen_s = -math.inf

    @classmethod
    def released_at_start(cls, now_s: float) -> "MasterStop":
        """A stop that owes one `/stop` false: the bridge's startup (I03)."""
        stop = cls()
        stop.press_release(now_s)
        return stop

    def on_heard(self, is_stopped: bool, now_s: float) -> bool:
        """A value arrived on `/stop`; returns whether the state changed."""
        self.last_seen_s = now_s
        previous = self.state
        self.state = ON if is_stopped else OFF
        return self.state != previous

    def press_stop(self, now_s: float) -> None:
        self.owed_stop = True
        self.zeros_owed = ZERO_COUNT
        self.next_zero_s = now_s

    def press_release(self, now_s: float) -> None:
        """Release, and hold off the republish until the release is heard."""
        self.owed_stop = False
        self.zeros_owed = 0
        self.last_seen_s = now_s

    def due(self, now_s: float) -> StopDue | None:
        stop = self.stop_due(now_s)
        is_zero = self.zeros_owed > 0 and now_s >= self.next_zero_s
        if is_zero:
            self.zeros_owed -= 1
            self.next_zero_s += ZERO_PERIOD_S
        if stop is None and not is_zero:
            return None
        return StopDue(stop, is_zero)

    def stop_due(self, now_s: float) -> bool | None:
        if self.owed_stop is not None:
            stop, self.owed_stop = self.owed_stop, None
        elif self.state == ON and now_s - self.last_seen_s >= REPUBLISH_S:
            stop = True
        else:
            return None
        self.last_seen_s = now_s
        return stop
