#!/usr/bin/env python3
# nav_state — Nav2's goal, path and progress, as the page's `nav` message
# Author: Pito Salas and Claude Code
# Version: 1
# Created: 2026-12-02
# Updated: 2026-12-02
# Open Source Under MIT license
"""Where the robot is going, while Nav2 drives it (F04).

The bridge converts four inputs to plain values and calls one method each:

- `on_status`: the `navigate_to_pose` goals with their state, `active` or an
  ending (`succeeded`, `aborted`, `cancelled`);
- `on_plan`: Nav2's global plan, in `map` metres;
- `on_explore`: the explorer's state.

Like `ViewState`'s methods, each takes the time last and returns the messages
to broadcast: the whole `nav` message, or nothing if nothing the page shows
has changed. So the bridge can `feed` them directly.

Rules, from what the robot was seen to do (TF04.0):

- **Only the newest goal counts.** The explorer preempts its own goals: a new
  one starts while the old is still running, and the old then ends aborted or
  cancelled. Because the newest goal is the new one, that ending is never
  shown; only an ending *of the newest goal* is.
- **A cancel is never shown**: it is always someone's choice, the
  explorer's or a person's. The explorer cancels its goal about 1 s *before*
  sending the next (TF04.0), so the newest-goal rule alone would flash
  "Cancelled" at every switch. A cancel still clears the route.
- **An ending is only shown if this goal was seen running**, so a page whose
  bridge starts after a goal ended does not announce a stale "Arrived".
  It is shown for OUTCOME_SHOW_S, then `tick` clears it.
- **A plan with no running goal is ignored**: `/plan` also carries paths the
  robot is not following.
- **The goal is the plan's last point.** The goal itself travels in the
  action's send-goal request, which cannot be subscribed to.
- **The distance left is the plan's length.** Nav2 replans about once a
  second, from the robot's current position, so the plan always runs from
  the robot to the goal. Nav2's action feedback has the same figure, but it
  comes at 100 Hz, and subscribing to it would make the Pi send it over
  Wi-Fi; the viewer adds no load on the Pi (user's call, 2026-12-02).
"""

import itertools
import math
from dataclasses import dataclass

PATH_STEP_M = 0.10
OUTCOME_SHOW_S = 5.0
EXPLORING_STATE = "EXPL"  # dome_nav explorer_manager_node's state while exploring
ACTIVE = "active"
OUTCOME_OF_ENDING = {
    "succeeded": "arrived",
    "aborted": "gave_up",
    "cancelled": None,
}


@dataclass(frozen=True)
class GoalData:
    """One entry of the action's status list; `state` is ACTIVE or an ending."""

    goal_id: str
    stamp_s: float
    state: str


def path_length_m(points: list) -> float:
    return sum(math.dist(start, end) for start, end in itertools.pairwise(points))


def thin_path(points: list, min_step_m: float) -> list:
    """Points at least `min_step_m` apart, always keeping the last: the goal."""
    if not points:
        return []
    kept = [points[0]]
    for point in points[1:-1]:
        if math.dist(kept[-1], point) >= min_step_m:
            kept.append(point)
    if len(points) > 1:
        kept.append(points[-1])
    return kept


class NavState:
    """The page's view of Nav2; see the module docstring."""

    def __init__(self):
        self.goal_id: str | None = None
        self.is_active = False
        self.path: list = []
        self.distance_m: float | None = None
        self.outcome: str | None = None
        self.outcome_s: float | None = None
        self.is_exploring = False

    def on_status(self, goals: list, now_s: float) -> list:
        if not goals:
            return []
        newest = max(goals, key=lambda goal: goal.stamp_s)
        is_active = newest.state == ACTIVE
        if newest.goal_id != self.goal_id:
            self.start_goal(newest.goal_id, is_active)
            return [self.message()]
        if not self.is_active or is_active:
            return []
        self.is_active = False
        self.path, self.distance_m = [], None
        self.outcome, self.outcome_s = OUTCOME_OF_ENDING[newest.state], now_s
        return [self.message()]

    def start_goal(self, goal_id: str, is_active: bool) -> None:
        self.goal_id, self.is_active = goal_id, is_active
        self.path, self.distance_m = [], None
        self.outcome, self.outcome_s = None, None

    def on_plan(self, points_in_map: list, now_s: float) -> list:
        if not self.is_active:
            return []
        self.path = thin_path(points_in_map, PATH_STEP_M)
        self.distance_m = round(path_length_m(points_in_map), 1) if self.path else None
        return [self.message()]

    def on_explore(self, state: str, now_s: float) -> list:
        is_exploring = state == EXPLORING_STATE
        if is_exploring == self.is_exploring:
            return []
        self.is_exploring = is_exploring
        return [self.message()]

    def tick(self, now_s: float) -> list:
        """Clear a shown ending once it has been up for OUTCOME_SHOW_S."""
        if self.outcome is None or now_s - self.outcome_s < OUTCOME_SHOW_S:
            return []
        self.outcome, self.outcome_s = None, None
        return [self.message()]

    def message(self) -> dict:
        path = [[round(x_m, 3), round(y_m, 3)] for x_m, y_m in self.path]
        return {
            "type": "nav",
            "is_active": self.is_active,
            "goal": path[-1] if path else None,
            "path": path,
            "distance_m": self.distance_m,
            "outcome": self.outcome,
            "is_exploring": self.is_exploring,
        }
