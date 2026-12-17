#!/usr/bin/env python3
# map_save_state — what the command bank knows about saving the map (F21)
# Author: Pito Salas and Claude Code
# Version: 1
# Created: 2026-12-17
# Updated: 2026-12-17
# Open Source Under MIT license
"""The map save's state, kept apart from ROS so it can be tested alone.

`map_save.py` feeds this from slam_manager's service and events, and acts.

- **How a save ended comes from an event**, not from the service's reply, which
  says only whether the save was started. So a save someone else asked for
  shows its ending here too.
- **No ending within `TIMEOUT_S`** is an ending of its own, "no_result": the map
  may or may not have been saved.
- **Times are epoch seconds**, passed in; the page shows the ending's as a clock
  time.
"""

import json
from dataclasses import asdict, dataclass

TIMEOUT_S = 60.0  # as long as `dm save-map` waits
OUTCOME_OF_EVENT = {"map_saved": "saved", "map_save_failed": "failed"}


@dataclass
class SaveEnding:
    outcome: str  # "saved", "failed" or "no_result"
    ended_at_s: float
    map_name: str | None = None
    reason: str | None = None


def ending_of(payload: str, now_s: float) -> SaveEnding | None:
    """The ending a `/dome_nav/events` row reports, or None for any other event.
    Raises ValueError on a payload that isn't a JSON object."""
    row = json.loads(payload)
    if not isinstance(row, dict):
        raise ValueError(f"not an event row: {payload[:80]!r}")
    outcome = OUTCOME_OF_EVENT.get(row.get("event"))
    if outcome is None:
        return None
    return SaveEnding(outcome, now_s, row.get("map_name"), row.get("reason"))


class MapSaveState:
    """See the module docstring."""

    def __init__(self):
        self.is_server_up = False
        self.asked_at_s: float | None = None  # None: no save of ours is running
        self.ending: SaveEnding | None = None

    def refusal(self) -> str | None:
        """Why Save map can't be pressed now, or None if it can."""
        if self.asked_at_s is not None:
            return "saving"
        if not self.is_server_up:
            return "no_server"
        return None

    def begin(self, now_s: float) -> None:
        self.asked_at_s = now_s

    def finish(self, ending: SaveEnding) -> None:
        self.asked_at_s = None
        self.ending = ending

    def check_timeout(self, now_s: float) -> None:
        if self.asked_at_s is not None and now_s - self.asked_at_s > TIMEOUT_S:
            self.finish(SaveEnding("no_result", now_s))

    def message(self) -> dict:
        """The save for the pages; they word it."""
        return {
            "type": "map_save",
            "is_on": True,
            "refusal": self.refusal(),
            "ending": None if self.ending is None else asdict(self.ending),
        }
