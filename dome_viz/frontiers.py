#!/usr/bin/env python3
# frontiers — the explorer's frontier points, kept for the page (F08)
# Author: Pito Salas and Claude Code
# Version: 1
# Created: 2026-12-06
# Updated: 2026-12-06
# Open Source Under MIT license
"""The frontier cells the explorer is choosing between, as one page message.

The explorer sends its whole frontier list once a second, the same list for
several seconds at a time, so a message goes to the page only when the list
changes. An empty list clears the dots: the explorer sends one when it stops
exploring.

**Stale clears too.** If no marker has come for over STALE_S (the explorer
died, or the link dropped), `tick` clears the dots rather than leave old
frontiers on the map.

Message: `{"type": "frontiers", "points": [[x, y], ...]}`, in `map` metres,
rounded to the centimetre: the cells are 5 cm.
"""

STALE_S = 5.0


class Frontiers:
    """The latest frontier list and when it came; see the module docstring."""

    def __init__(self):
        self.points: list = []
        self.received_s: float | None = None

    def on_points(self, points_in_map: list, now_s: float) -> list:
        self.received_s = now_s
        points = [[round(x_m, 2), round(y_m, 2)] for x_m, y_m in points_in_map]
        if points == self.points:
            return []
        self.points = points
        return [self.message()]

    def tick(self, now_s: float) -> list:
        if not self.points or now_s - self.received_s <= STALE_S:
            return []
        self.points = []
        return [self.message()]

    def message(self) -> dict:
        return {"type": "frontiers", "points": self.points}
