#!/usr/bin/env python3
# test_master_stop — the stop's rules: state, zeros, release, republish
# Author: Pito Salas and Claude Code
# Version: 3
# Created: 2026-12-05
# Updated: 2026-12-22
# Open Source Under MIT license
"""`MasterStop`, with time passed in by hand."""

import pytest

from dome_viz.master_stop import (
    OFF,
    ON,
    REPUBLISH_S,
    UNKNOWN,
    ZERO_COUNT,
    ZERO_PERIOD_S,
    MasterStop,
    StopDue,
)

STEP_S = 0.05  # the bridge's timer


@pytest.fixture
def stop() -> MasterStop:
    return MasterStop()


def run(stop: MasterStop, start_s: float, end_s: float) -> list:
    """Call `due` on the bridge's timer; return (time, what was due)."""
    calls = round((end_s - start_s) / STEP_S)
    times = [start_s + index * STEP_S for index in range(calls + 1)]
    return [(now, due) for now in times if (due := stop.due(now)) is not None]


def zero_times(events: list) -> list:
    return [round(now, 2) for now, due in events if due.is_zero]


def stop_values(events: list) -> list:
    return [due.stop for _, due in events if due.stop is not None]


def test_the_state_is_unknown_until_stop_is_heard(stop):
    assert stop.state == UNKNOWN
    assert stop.due(0.0) is None
    assert stop.due(100.0) is None


def test_the_state_is_what_was_heard(stop):
    assert stop.on_heard(True, 0.0) is True
    assert stop.state == ON
    assert stop.on_heard(True, 0.5) is False
    assert stop.on_heard(False, 1.0) is True
    assert stop.state == OFF


def test_pressing_does_not_change_the_state(stop):
    stop.press_stop(0.0)
    assert stop.state == UNKNOWN
    stop.on_heard(True, 0.1)
    stop.press_release(0.2)
    assert stop.state == ON


def test_stop_works_from_unknown_and_sends_the_zeros(stop):
    stop.press_stop(10.0)
    events = run(stop, 10.0, 11.0)
    assert stop_values(events) == [True]
    assert len(zero_times(events)) == ZERO_COUNT


def test_the_zeros_are_spaced_at_ten_hertz(stop):
    stop.press_stop(0.0)
    times = zero_times(run(stop, 0.0, 1.0))
    pairs = zip(times, times[1:], strict=False)
    gaps = {round(later - earlier, 2) for earlier, later in pairs}
    assert gaps == {ZERO_PERIOD_S}


def test_the_first_zero_goes_with_the_stop(stop):
    stop.press_stop(0.0)
    assert stop.due(0.0) == StopDue(stop=True, is_zero=True)


def test_release_sends_false_and_no_zeros(stop):
    stop.on_heard(True, 0.0)
    stop.press_release(0.5)
    assert stop.due(0.5) == StopDue(stop=False, is_zero=False)


def test_release_cancels_the_zeros_still_owed(stop):
    stop.press_stop(0.0)
    run(stop, 0.0, 0.1)
    stop.press_release(0.12)
    events = run(stop, 0.15, 1.0)
    assert zero_times(events) == []
    assert stop_values(events) == [False]


def test_while_on_stop_is_republished_once_a_second(stop):
    stop.press_stop(0.0)
    stop.due(0.0)
    stop.on_heard(True, 0.01)
    events = run(stop, 0.05, 5.0)
    assert stop_values(events) == [True] * 4


def test_each_hearing_of_stop_holds_off_the_republish(stop):
    """Another publisher already keeping it alive needs no echo from us."""
    stop.on_heard(True, 0.0)
    for now in (0.6, 1.2, 1.8, 2.4):
        assert stop.due(now) is None
        stop.on_heard(True, now)


def test_a_stop_heard_from_elsewhere_is_kept_alive(stop):
    stop.on_heard(True, 0.0)
    assert stop.due(REPUBLISH_S - 0.01) is None
    assert stop.due(REPUBLISH_S) == StopDue(stop=True, is_zero=False)


def test_nothing_is_republished_while_off(stop):
    stop.on_heard(False, 0.0)
    assert run(stop, 0.0, 5.0) == []


def test_release_is_not_undone_before_it_is_heard(stop):
    """A republish due just after Release would stop the robot again."""
    stop.on_heard(True, 0.0)
    stop.press_release(REPUBLISH_S - 0.05)
    events = run(stop, REPUBLISH_S - 0.05, REPUBLISH_S + 0.5)
    assert stop_values(events) == [False]


def test_the_bridge_releases_once_at_startup():
    """I03: nothing else publishes /stop, so the bridge says false once."""
    stop = MasterStop.released_at_start(0.0)
    events = run(stop, 0.0, 5.0)
    assert stop_values(events) == [False]
    assert zero_times(events) == []
    assert stop.state == UNKNOWN  # until its own false is heard
    stop.on_heard(False, 0.1)
    assert stop.state == OFF
