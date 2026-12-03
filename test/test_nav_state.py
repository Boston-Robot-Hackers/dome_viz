#!/usr/bin/env python3
# test_nav_state — Nav2 goal, path, progress and endings for the page
# Author: Pito Salas and Claude Code
# Version: 1
# Created: 2026-12-02
# Updated: 2026-12-02
# Open Source Under MIT license

from dome_viz.nav_state import (
    OUTCOME_SHOW_S,
    PATH_STEP_M,
    GoalData,
    NavState,
    thin_path,
)


def running(goal_id: str = "a", stamp_s: float = 0.0) -> GoalData:
    return GoalData(goal_id, stamp_s, "active")


def nav_with_goal() -> NavState:
    nav = NavState()
    nav.on_status([running()], 0.0)
    return nav


def only(messages: list) -> dict:
    (message,) = messages
    return message


def test_thin_path_keeps_spaced_points_and_always_the_last():
    points = [(0.0, 0.0), (0.02, 0.0), (0.12, 0.0), (0.15, 0.0), (0.16, 0.0)]
    assert thin_path(points, PATH_STEP_M) == [(0.0, 0.0), (0.12, 0.0), (0.16, 0.0)]


def test_thin_path_of_empty_and_single_point():
    assert thin_path([], PATH_STEP_M) == []
    assert thin_path([(1.0, 2.0)], PATH_STEP_M) == [(1.0, 2.0)]


def test_new_goal_is_active_with_no_path_yet():
    message = only(NavState().on_status([running()], 0.0))
    assert message["is_active"]
    assert message["path"] == []
    assert message["goal"] is None


def test_goal_is_the_plans_last_point():
    message = only(nav_with_goal().on_plan([(0.0, 0.0), (0.5, 0.0), (1.0, 0.25)], 1.0))
    assert message["goal"] == [1.0, 0.25]
    assert message["path"][0] == [0.0, 0.0]


def test_plan_with_no_running_goal_is_ignored():
    assert NavState().on_plan([(0.0, 0.0), (1.0, 0.0)], 0.0) == []


def test_distance_left_is_the_plans_length():
    message = only(nav_with_goal().on_plan([(0.0, 0.0), (3.0, 0.0), (3.0, 4.0)], 1.0))
    assert message["distance_m"] == 7.0


def test_no_distance_before_the_first_plan():
    assert nav_with_goal().message()["distance_m"] is None


def test_each_ending_clears_the_route_and_a_cancel_shows_no_outcome():
    for ending, outcome in [
        ("succeeded", "arrived"),
        ("aborted", "gave_up"),
        ("cancelled", None),
    ]:
        nav = nav_with_goal()
        nav.on_plan([(0.0, 0.0), (1.0, 0.0)], 0.5)
        message = only(nav.on_status([GoalData("a", 0.0, ending)], 2.0))
        assert not message["is_active"]
        assert message["path"] == []
        assert message["goal"] is None
        assert message["distance_m"] is None
        assert message["outcome"] == outcome


def test_preempted_goal_ending_shows_no_outcome():
    nav = nav_with_goal()
    nav.on_status([running("a", 0.0), running("b", 5.0)], 5.0)
    messages = nav.on_status([GoalData("a", 0.0, "aborted"), running("b", 5.0)], 5.1)
    assert messages == []
    assert nav.message()["outcome"] is None
    assert nav.message()["is_active"]


def test_new_goal_clears_the_old_route_and_outcome():
    nav = nav_with_goal()
    nav.on_plan([(0.0, 0.0), (1.0, 0.0)], 0.5)
    nav.on_status([GoalData("a", 0.0, "succeeded")], 1.0)
    message = only(nav.on_status([running("b", 2.0)], 2.0))
    assert message["outcome"] is None
    assert message["path"] == []


def test_goal_already_ended_when_first_seen_shows_no_outcome():
    message = only(NavState().on_status([GoalData("a", 0.0, "succeeded")], 9.0))
    assert not message["is_active"]
    assert message["outcome"] is None


def test_repeated_status_sends_nothing():
    nav = nav_with_goal()
    assert nav.on_status([running()], 1.0) == []


def test_tick_clears_the_outcome_after_its_time():
    nav = nav_with_goal()
    nav.on_status([GoalData("a", 0.0, "succeeded")], 10.0)
    assert nav.tick(10.0 + OUTCOME_SHOW_S / 2) == []
    assert only(nav.tick(10.0 + OUTCOME_SHOW_S))["outcome"] is None


def test_snapshot_mid_goal_has_the_route():
    nav = nav_with_goal()
    nav.on_plan([(0.0, 0.0), (1.0, 0.0)], 0.5)
    snapshot = nav.message()
    assert snapshot["is_active"]
    assert snapshot["goal"] == [1.0, 0.0]
    assert snapshot["distance_m"] == 1.0


def test_exploring_on_and_off():
    nav = NavState()
    assert nav.on_explore("IDLE", 0.0) == []
    assert only(nav.on_explore("EXPL", 1.0))["is_exploring"]
    assert nav.on_explore("EXPL", 2.0) == []
    assert not only(nav.on_explore("DONE", 3.0))["is_exploring"]
