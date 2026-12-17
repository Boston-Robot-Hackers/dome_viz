#!/usr/bin/env python3
# test_map_save_state — when Save map is refused, and how a save ends (F21)
# Author: Pito Salas and Claude Code
# Version: 1
# Created: 2026-12-17
# Updated: 2026-12-17
# Open Source Under MIT license

import json

import pytest

from dome_viz.map_save_state import TIMEOUT_S, MapSaveState, SaveEnding, ending_of


@pytest.fixture
def state():
    subject = MapSaveState()
    subject.is_server_up = True
    return subject


def test_save_is_refused_until_slam_manager_answers():
    assert MapSaveState().refusal() == "no_server"


def test_save_is_refused_while_one_runs_and_offered_again_after(state):
    assert state.refusal() is None
    state.begin(10.0)
    assert state.refusal() == "saving"
    state.finish(SaveEnding("saved", 12.0, "kitchen"))
    assert state.refusal() is None


def test_a_save_with_no_ending_times_out(state):
    state.begin(10.0)
    state.check_timeout(10.0 + TIMEOUT_S)
    assert state.refusal() == "saving"
    state.check_timeout(10.1 + TIMEOUT_S)
    assert state.refusal() is None
    assert state.message()["ending"]["outcome"] == "no_result"


def test_with_no_save_running_nothing_times_out(state):
    state.check_timeout(1e9)
    assert state.message()["ending"] is None


@pytest.mark.parametrize(
    ("row", "ending"),
    [
        (
            {"event": "map_saved", "map_name": "kitchen"},
            SaveEnding("saved", 5.0, "kitchen"),
        ),
        (
            {"event": "map_save_failed", "map_name": "kitchen", "reason": "disk full"},
            SaveEnding("failed", 5.0, "kitchen", "disk full"),
        ),
        ({"event": "map_fresh", "map_name": "kitchen"}, None),
        ({}, None),
    ],
)
def test_only_a_saves_ending_is_read_from_the_events(row, ending):
    assert ending_of(json.dumps(row), 5.0) == ending


@pytest.mark.parametrize("payload", ["not json", "[1, 2]"])
def test_a_malformed_event_is_refused(payload):
    with pytest.raises(ValueError):
        ending_of(payload, 5.0)
