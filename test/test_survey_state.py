#!/usr/bin/env python3
# test_survey_state — the command bank's survey decisions, without ROS (F19)
# Author: Pito Salas and Claude Code
# Version: 3
# Created: 2026-12-16
# Updated: 2026-12-17
# Open Source Under MIT license

import pytest

from dome_viz.commands import COMMANDS, command_of
from dome_viz.survey_state import (
    ABORTED,
    CANCELED,
    EXECUTING,
    EXPLORED_DONE,
    NO_TARGETS_BLOCKED,
    STOPPED,
    SUCCEEDED,
    SurveyState,
)


@pytest.fixture
def state():
    subject = SurveyState()
    subject.is_server_up = True
    return subject


def running(state, goal="aa", now_s=10.0):
    state.take_statuses([(goal, EXECUTING)], now_s)


def test_start_is_allowed_with_the_explorer_up_and_nothing_running(state):
    assert state.start_refusal() is None


def test_start_is_refused_while_the_explorer_is_not_answering(state):
    state.is_server_up = False
    assert state.start_refusal() == "no_server"


def test_start_is_refused_while_a_survey_runs(state):
    running(state)
    assert state.start_refusal() == "running"


def test_the_stop_outranks_every_other_reason(state):
    state.is_server_up = False
    running(state)
    state.is_stopped = True
    assert state.start_refusal() == "stopped"


def test_an_active_goal_from_anyone_is_the_run(state):
    running(state, "bb", now_s=3.0)
    assert state.run.goal_id == "bb"
    assert not state.is_ours()
    state.our_goals.add("bb")
    assert state.is_ours()


def test_a_goal_that_is_no_longer_active_is_returned_for_its_result(state):
    running(state, "aa")
    assert state.take_statuses([("aa", CANCELED)], 12.0) == ["aa"]
    assert state.run is None


@pytest.mark.parametrize(
    ("status", "outcome", "named"),
    [
        (SUCCEEDED, EXPLORED_DONE, "done"),
        (SUCCEEDED, NO_TARGETS_BLOCKED, "blocked"),
        (CANCELED, STOPPED, "stopped"),
        (ABORTED, EXPLORED_DONE, "failed"),
    ],
)
def test_the_result_names_how_the_run_ended(state, status, outcome, named):
    running(state, "aa", now_s=10.0)
    state.take_statuses([("aa", status)], 15.0)
    state.take_result("aa", status, outcome, now_s=40.0)
    assert state.ending.outcome == named
    assert state.ending.after_s == 30.0


def test_the_ending_keeps_the_last_progress(state):
    running(state, "aa")
    state.take_feedback("aa", 4, 22.5)
    state.take_feedback("other", 9, 99.0)
    state.take_statuses([("aa", SUCCEEDED)], 20.0)
    state.take_result("aa", SUCCEEDED, NO_TARGETS_BLOCKED, 20.0)
    assert (state.ending.frontiers, state.ending.area_m2) == (4, 22.5)


def test_a_status_message_without_the_run_says_nothing_about_it(state):
    running(state, "aa")
    assert state.take_statuses([("old", ABORTED)], 12.0) == []
    assert state.run.goal_id == "aa"


def test_an_explorer_gone_mid_run_ends_the_run_as_lost(state):
    running(state, "aa", now_s=10.0)
    state.take_server(False, now_s=25.0)
    assert state.run is None
    assert (state.ending.outcome, state.ending.after_s) == ("lost", 15.0)


def test_a_result_for_a_goal_never_seen_running_changes_nothing(state):
    state.take_result("zz", SUCCEEDED, EXPLORED_DONE, 5.0)
    assert state.ending is None


def test_a_new_run_clears_the_last_ending(state):
    running(state, "aa")
    state.take_statuses([("aa", CANCELED)], 11.0)
    state.take_result("aa", CANCELED, STOPPED, 11.0)
    running(state, "bb", now_s=12.0)
    assert state.ending is None


def test_the_message_carries_progress_and_lets_stop_end_any_run(state):
    running(state, "aa", now_s=10.0)
    state.take_feedback("aa", 13, 24.76)
    state.is_stopped = True
    message = state.message(now_s=32.0)
    assert message["can_stop"]
    assert message["start_refusal"] == "stopped"
    assert message["run"] == {
        "is_ours": False,
        "elapsed_s": 22.0,
        "frontiers": 13,
        "area_m2": 24.8,
    }


def test_with_nothing_running_stop_is_not_offered(state):
    assert not state.message(now_s=1.0)["can_stop"]


@pytest.mark.parametrize("name", COMMANDS)
def test_a_known_command_is_read(name):
    assert command_of({"type": "command", "name": name}) == name


@pytest.mark.parametrize("message", [{"name": "self_destruct"}, {}, {"name": None}])
def test_an_unknown_or_missing_command_is_refused(message):
    with pytest.raises((ValueError, KeyError)):
        command_of(message)
