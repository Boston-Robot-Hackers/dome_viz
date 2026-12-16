#!/usr/bin/env python3
# survey_state — what the command bank knows about the explorer's survey (F19)
# Author: Pito Salas and Claude Code
# Version: 2
# Created: 2026-12-16
# Updated: 2026-12-16
# Open Source Under MIT license
"""The survey's state, kept apart from ROS so it can be tested alone.

A *survey* is a goal on the explorer's `/explore_area` action (F19). This
module only decides; `survey.py` feeds it from the action's topics and acts.

- **A run is whatever goal the action lists as active**, whoever sent it. So a
  survey started by `dm explore-start` or dome_mission shows too (`is_ours`
  says which). The explorer runs one goal at a time (TF19.1), so there is at
  most one.
- **Start is refused** while the explorer isn't answering, while a run is going,
  or while the master stop is on. `start_refusal` names the reason; the page
  words it.
- **A run ends only when a status message shows its own goal finished.** A
  message that doesn't list the goal says nothing about it: an action server
  keeps its last status message for late subscribers, so an old one, from an
  explorer since restarted, can arrive after a newer one (seen in the tests).
- **How a run ended** comes from its result, fetched for any goal: the action's
  status says only "succeeded", which covers both done and blocked. If the
  explorer goes away mid-run, no result will come, and the run is "lost".
- **Times are monotonic seconds**, passed in, so tests set them.
"""

from dataclasses import dataclass

ACCEPTED, EXECUTING, CANCELING = 1, 2, 3
SUCCEEDED, CANCELED, ABORTED = 4, 5, 6
ACTIVE_STATUSES = (ACCEPTED, EXECUTING, CANCELING)
EXPLORED_DONE, STOPPED, NO_TARGETS_BLOCKED = 0, 1, 2

OUTCOME_NAMES = {
    EXPLORED_DONE: "done",
    STOPPED: "stopped",
    NO_TARGETS_BLOCKED: "blocked",
}
COMMANDS = ("start_survey", "stop_survey")


def command_of(message: dict) -> str:
    """The command a page's `{"type": "command", "name": ...}` names; raises if
    it names none of `COMMANDS`."""
    name = message["name"]
    if name not in COMMANDS:
        raise ValueError(f"not a command: {name!r}")
    return name


@dataclass
class Run:
    goal_id: str
    started_s: float
    frontiers: int | None = None
    area_m2: float | None = None


@dataclass
class Ending:
    outcome: str  # "done", "stopped", "blocked", "failed" or "lost"
    after_s: float
    area_m2: float | None
    frontiers: int | None


class SurveyState:
    """See the module docstring. Goal IDs are hex strings."""

    def __init__(self):
        self.is_server_up = False
        self.is_stopped = False
        self.run: Run | None = None
        self.ended: dict = {}  # goal ID -> the Run, until its result arrives
        self.ending: Ending | None = None
        self.our_goals: set = set()

    def take_statuses(self, statuses: list, now_s: float) -> list:
        """`statuses` are (goal ID, status) pairs from the action's status topic.

        Returns the IDs of goals that stopped being active, whose results the
        caller fetches.
        """
        by_goal = dict(statuses)
        active = [goal for goal, status in statuses if status in ACTIVE_STATUSES]
        finished = []
        run = self.run
        if (
            run is not None
            and by_goal.get(run.goal_id, ACCEPTED) not in ACTIVE_STATUSES
        ):
            finished.append(run.goal_id)
            self.ended[run.goal_id] = run
            self.run = None
        if self.run is None and active:
            self.run = Run(active[0], now_s)
            self.ending = None
        return finished

    def take_server(self, is_up: bool, now_s: float) -> None:
        """Whether the explorer answers. Gone mid-run, the run is lost."""
        self.is_server_up = is_up
        if not is_up and self.run is not None:
            run, self.run = self.run, None
            self.ending = Ending(
                "lost", now_s - run.started_s, run.area_m2, run.frontiers
            )

    def take_feedback(self, goal_id: str, frontiers: int, area_m2: float) -> None:
        if self.run is not None and self.run.goal_id == goal_id:
            self.run.frontiers, self.run.area_m2 = frontiers, area_m2

    def take_result(
        self, goal_id: str, status: int, outcome: int, now_s: float
    ) -> None:
        """A finished goal's result: the action's status and the explorer's outcome,
        one of `OUTCOME_NAMES`; `survey.py` checks that before calling."""
        run = self.ended.pop(goal_id, None)
        if run is None:
            return
        if status == ABORTED:
            name = "failed"
        elif status == CANCELED:
            name = "stopped"
        else:
            name = OUTCOME_NAMES[outcome]
        self.ending = Ending(name, now_s - run.started_s, run.area_m2, run.frontiers)

    def is_ours(self) -> bool:
        return self.run is not None and self.run.goal_id in self.our_goals

    def start_refusal(self) -> str | None:
        """Why Start can't be pressed now, or None if it can."""
        if self.is_stopped:
            return "stopped"
        if not self.is_server_up:
            return "no_server"
        if self.run is not None:
            return "running"
        return None

    def message(self, now_s: float) -> dict:
        """The survey for the pages; they word it."""
        run, ending = self.run, self.ending
        return {
            "type": "survey",
            "is_on": True,
            "start_refusal": self.start_refusal(),
            "can_stop": run is not None,
            "run": None
            if run is None
            else {
                "is_ours": self.is_ours(),
                "elapsed_s": round(now_s - run.started_s, 1),
                "frontiers": run.frontiers,
                "area_m2": None if run.area_m2 is None else round(run.area_m2, 1),
            },
            "ending": None
            if ending is None
            else {
                "outcome": ending.outcome,
                "after_s": round(ending.after_s, 1),
                "area_m2": None if ending.area_m2 is None else round(ending.area_m2, 1),
                "frontiers": ending.frontiers,
            },
        }
