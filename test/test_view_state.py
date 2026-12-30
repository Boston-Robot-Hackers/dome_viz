#!/usr/bin/env python3
# test_view_state — labels, lost targets, status, run start, laser, floor plan
# Author: Pito Salas and Claude Code
# Version: 17
# Created: 2026-11-14
# Updated: 2026-12-30
# Open Source Under MIT license

import base64
import math

import pytest
from dome_semantic.tracker.class_profiles import (
    TargetClassProfile,
    parse_class_profiles,
)

from dome_viz.discovered import DiscoveredData
from dome_viz.floor_plan import OccupancyData
from dome_viz.frontiers import STALE_S
from dome_viz.function_lights import NOT_SEEN, STOPPED, WORKING
from dome_viz.nav_state import OUTCOME_SHOW_S, GoalData
from dome_viz.page_messages import (
    LASER_RAY_STRIDE,
    LOST_TIMEOUT_S,
    ScanData,
    TargetData,
    name_and_id,
    target_entry,
)
from dome_viz.run_history import Pose2D
from dome_viz.view_state import (
    CLOCK_BACK_S,
    LASER_PERIOD_S,
    ODOM_JUMP_M,
    QUIET_S,
    RUN_GAP_S,
    ViewState,
)

CAN_PROFILE = {
    "canonical_class": "can",
    "display_name": "soda can",
    "abbrev": "CN",
    "height_range_m": (0.1, 0.14),
    "diameter_range_m": (0.05, 0.08),
    "aspect_ratio_range": (1.2, 2.5),
    "max_stationary_speed_mps": 0.05,
}
PROFILES = parse_class_profiles([CAN_PROFILE])
ORIGIN = Pose2D(0.0, 0.0, 0.0)


def can(last_seen_s: float) -> TargetData:
    return TargetData("1", "can", 1.0, 2.0, 3, last_seen_s)


def by_type(messages: list, message_type: str) -> list:
    return [message for message in messages if message["type"] == message_type]


def test_label_with_profile_uses_display_name_and_abbrev():
    assert name_and_id("can", "1", PROFILES) == ("soda can", "CN1")


def test_label_with_no_profile_falls_back_to_raw_label():
    assert name_and_id("bottle", "4", PROFILES) == ("bottle", "BO4")


def test_a_profile_with_no_display_name_uses_its_canonical_class():
    """The robot's real `class_profiles.yaml` sets no `display_name`.

    It carries `canonical_class: soda can` with `detector_labels: ["can"]`,
    and `/semantic/targets` publishes the detector label, so the readable name
    has to come from the canonical class.
    """
    profile = TargetClassProfile(
        canonical_class="soda can",
        abbrev="CN",
        detector_labels=["can"],
        height_range_m=(0.115, 0.130),
        diameter_range_m=(0.060, 0.068),
        aspect_ratio_range=(1.7, 2.1),
        max_stationary_speed_mps=0.02,
    )
    assert name_and_id("can", "1", {"can": profile}) == ("soda can", "CN1")


@pytest.mark.parametrize(
    ("ago_s", "is_lost"),
    [(LOST_TIMEOUT_S - 0.001, False), (LOST_TIMEOUT_S + 0.001, True)],
)
def test_lost_threshold(ago_s, is_lost):
    entry = target_entry(can(100.0), PROFILES, 100.0 + ago_s)
    assert entry["is_lost"] is is_lost


def test_target_entry_carries_age_and_position():
    entry = target_entry(can(100.0), PROFILES, 130.0)
    assert entry["seen_ago_s"] == 30.0
    assert (entry["x"], entry["y"], entry["observations"]) == (1.0, 2.0, 3)


def test_target_entry_carries_the_raw_label():
    """The page picks each object's icon and colour from the class, not the
    display name, so the raw label has to survive into the message."""
    entry = target_entry(can(100.0), PROFILES, 100.0)
    assert entry["label"] == "can"
    assert (entry["name"], entry["id"]) == ("soda can", "CN1")


def test_status_reports_source_never_heard_from():
    state = ViewState(PROFILES)
    status = state.status_message(10.0)
    assert status["state"] == "not_connected"
    assert status["ages_s"]["map"] is None
    assert status["run_s"] is None


def test_status_waits_for_map_then_goes_live():
    state = ViewState(PROFILES)
    state.on_speed(0.0, 10.0)
    assert state.status_message(11.0)["state"] == "waiting_for_map"
    state.on_map(OccupancyData(2, 2, 0.05, (0.0, 0.0), [0, 0, 0, 0]), 11.0)
    status = state.status_message(12.0)
    assert status["state"] == "live"
    assert status["ages_s"]["odom"] == 2.0
    assert status["run_s"] == 2.0


def test_a_new_run_waits_for_its_own_map():
    """The bridge's odom-for-map stand-in applies again after a quiet gap."""
    state = ViewState(PROFILES)
    assert not state.has_run_map
    state.on_map(OccupancyData(2, 2, 0.05, (0.0, 0.0), [0, 0, 0, 0]), 0.0)
    assert state.has_run_map
    state.on_speed(0.0, RUN_GAP_S + 1.0)
    assert not state.has_run_map


def test_status_not_connected_when_all_quiet():
    state = ViewState(PROFILES)
    state.on_speed(0.0, 10.0)
    assert state.status_message(10.0 + QUIET_S + 0.1)["state"] == "not_connected"


@pytest.mark.parametrize(
    ("gap_s", "is_new_run"), [(RUN_GAP_S - 1.0, False), (RUN_GAP_S + 1.0, True)]
)
def test_quiet_gap_starts_new_run(gap_s, is_new_run):
    state = ViewState(PROFILES)
    state.on_pose(Pose2D(0.0, 0.0, 0.0), ORIGIN, 0.0)
    state.on_pose(Pose2D(1.0, 0.0, 0.0), ORIGIN, 1.0)
    messages = state.on_speed(0.0, 1.0 + gap_s)
    assert bool(by_type(messages, "trail")) is is_new_run
    assert (state.run.start_s == 1.0 + gap_s) is is_new_run


def test_run_start_empties_trail():
    state = ViewState(PROFILES)
    state.on_pose(Pose2D(0.0, 0.0, 0.0), ORIGIN, 0.0)
    state.on_pose(Pose2D(1.0, 0.0, 0.0), ORIGIN, 1.0)
    messages = state.on_speed(0.0, 1.0 + RUN_GAP_S + 1.0)
    (trail,) = by_type(messages, "trail")
    assert trail["is_full"]
    assert trail["points"] == []


def drive_trail(state: ViewState, poses_in_odom: list, map_from_odom=ORIGIN) -> list:
    """Feed poses 0.1 s apart; return the trail messages they produced."""
    trails = []
    for i, pose in enumerate(poses_in_odom):
        trails += by_type(state.on_pose(pose, map_from_odom, 1.0 + 0.1 * i), "trail")
    return trails


def test_a_base_restart_clears_the_trail():
    state = ViewState(PROFILES)
    drive_trail(state, [Pose2D(3.0, 0.0, 0.0), Pose2D(3.05, 0.0, 0.0)])
    trails = drive_trail(state, [Pose2D(0.0, 0.0, 0.0), Pose2D(0.05, 0.0, 0.0)])
    assert trails[0]["is_full"]
    assert trails[0]["points"] == []
    assert list(state.trail.history.points) == [(0.0, 0.0), (0.05, 0.0)]


def test_a_stall_that_ends_far_from_the_origin_keeps_the_trail():
    state = ViewState(PROFILES)
    drive_trail(state, [Pose2D(3.0, 0.0, 0.0), Pose2D(3.1, 0.0, 0.0)])
    trails = by_type(state.on_pose(Pose2D(5.0, 0.0, 0.0), ORIGIN, 9.0), "trail")
    assert not any(trail["is_full"] for trail in trails)
    assert len(state.trail.history.points) == 3


@pytest.mark.parametrize("step_m", [0.1, ODOM_JUMP_M * 0.6])
def test_driving_and_small_steps_keep_the_trail(step_m):
    state = ViewState(PROFILES)
    state.on_pose(Pose2D(0.0, 0.0, 0.0), ORIGIN, 0.0)  # starts the run
    trails = drive_trail(state, [Pose2D(i * step_m, 0.0, 0.0) for i in range(1, 5)])
    assert not any(trail["is_full"] for trail in trails)
    assert len(state.trail.history.points) == 5


def test_a_slam_correction_jump_keeps_the_trail():
    state = ViewState(PROFILES)
    state.on_pose(Pose2D(1.0, 0.0, 0.0), ORIGIN, 1.0)
    jumped = Pose2D(5.0, 3.0, 0.4)  # map -> odom moved by metres; odom pose did not
    trails = by_type(state.on_pose(Pose2D(1.05, 0.0, 0.0), jumped, 1.1), "trail")
    assert not any(trail["is_full"] for trail in trails)
    assert len(state.trail.history.points) == 2


def test_a_restart_beside_the_odom_origin_is_not_noticed():
    state = ViewState(PROFILES)
    drive_trail(state, [Pose2D(0.3, 0.0, 0.0), Pose2D(0.35, 0.0, 0.0)])
    trails = drive_trail(state, [Pose2D(0.0, 0.0, 0.0)])
    assert not any(trail["is_full"] for trail in trails)


def test_pose_gives_robot_in_map():
    state = ViewState(PROFILES)
    messages = state.on_pose(Pose2D(1.0, 0.0, 0.0), Pose2D(0.0, 0.0, math.pi / 2), 0.0)
    (robot,) = by_type(messages, "robot")
    assert (robot["x"], robot["y"], robot["yaw"]) == (0.0, 1.0, 1.571)


def test_laser_drops_invalid_ranges_and_strides():
    state = ViewState(PROFILES)
    ranges = [1.0] * (LASER_RAY_STRIDE * 2)
    ranges[LASER_RAY_STRIDE] = float("inf")
    scan = ScanData(0.0, 0.01, 0.1, 10.0, ranges)
    (laser,) = by_type(state.on_scan(Pose2D(2.0, 0.0, 0.0), scan, 0.0), "laser")
    assert laser["origin"] == [2.0, 0.0]
    assert laser["hits"] == [[3.0, 0.0]]


def test_laser_rate_limited():
    state = ViewState(PROFILES)
    scan = ScanData(0.0, 0.01, 0.1, 10.0, [1.0])
    state.on_scan(ORIGIN, scan, 0.0)
    assert not by_type(state.on_scan(ORIGIN, scan, LASER_PERIOD_S / 2), "laser")
    assert by_type(state.on_scan(ORIGIN, scan, LASER_PERIOD_S), "laser")


def test_floor_plan_message_encodes_floor():
    state = ViewState(PROFILES)
    occupancy = OccupancyData(3, 1, 0.05, (1.0, 2.0), [-1, 0, 0])
    (plan,) = by_type(state.on_map(occupancy, 0.0), "floor_plan")
    assert (plan["width"], plan["height"], plan["origin"]) == (3, 1, [1.0, 2.0])
    assert list(base64.b64decode(plan["floor"])) == [0, 1, 1]


def test_the_floor_plan_message_sends_every_occupied_cell_and_nothing_fitted():
    """F27: no wall lines, no wall and clutter split, no angle to turn by."""
    state = ViewState(PROFILES)
    occupancy = OccupancyData(3, 1, 0.05, (1.0, 2.0), [-1, 100, 0])
    (plan,) = by_type(state.on_map(occupancy, 0.0), "floor_plan")
    assert plan["occupied"] == [[1.075, 2.025]]
    assert not {"walls", "wall_cells", "clutter", "angle_rad"} & set(plan)


def test_targets_feed_objects_series():
    state = ViewState(PROFILES)
    messages = state.on_targets([can(0.0), can(0.0)], 0.0)
    (delta,) = [run for run in by_type(messages, "run") if not run["is_full"]]
    assert delta["series"] == {"objects": [[0.0, 2.0]]}


def test_snapshot_has_what_a_new_page_needs():
    state = ViewState(PROFILES)
    state.on_targets([can(0.0)], 0.0)
    state.on_pose(Pose2D(0.0, 0.0, 0.0), ORIGIN, 0.0)
    types = [message["type"] for message in state.snapshot(1.0)]
    assert types == [
        "robot",
        "targets",
        "trail",
        "nav",
        "frontiers",
        "local_costmap",
        "discovered",
        "lights",
        "run",
        "status",
    ]


def test_snapshot_carries_a_goal_in_progress():
    state = ViewState(PROFILES)
    state.nav.on_status([GoalData("a", 0.0, "active")], 0.0)
    state.nav.on_plan([(0.0, 0.0), (1.0, 0.0)], 0.5)
    (nav,) = by_type(state.snapshot(1.0), "nav")
    assert nav["goal"] == [1.0, 0.0]


def test_new_run_clears_the_goal():
    state = ViewState(PROFILES)
    state.on_speed(0.0, 0.0)
    state.nav.on_status([GoalData("a", 0.0, "active")], 0.0)
    messages = state.on_speed(0.0, RUN_GAP_S + 1.0)
    (nav,) = by_type(messages, "nav")
    assert not nav["is_active"]


def test_nav_alone_starts_no_run():
    state = ViewState(PROFILES)
    state.nav.on_status([GoalData("a", 0.0, "active")], 0.0)
    state.nav.on_explore("EXPL", 0.0)
    state.tick(1.0)
    assert state.run is None


def test_tick_clears_a_finished_goals_outcome():
    state = ViewState(PROFILES)
    state.nav.on_status([GoalData("a", 0.0, "active")], 0.0)
    state.nav.on_status([GoalData("a", 0.0, "succeeded")], 1.0)
    (nav,) = by_type(state.tick(1.0 + OUTCOME_SHOW_S), "nav")
    assert nav["outcome"] is None


def lights_in(messages: list) -> dict:
    (lights,) = by_type(messages, "lights")
    return lights["states"]


def test_tick_turns_a_heard_source_working():
    state = ViewState(PROFILES)
    state.on_speed(0.0, 0.0)
    states = lights_in(state.tick(1.0))
    assert states["base"] == WORKING
    assert states["lidar"] == NOT_SEEN


def test_a_source_quiet_past_quiet_s_turns_stopped():
    state = ViewState(PROFILES)
    state.on_speed(0.0, 0.0)
    state.tick(1.0)
    states = lights_in(state.tick(QUIET_S + 1.0))
    assert states["base"] == STOPPED


def test_saw_evidence_lights_its_function():
    state = ViewState(PROFILES)
    evidence_names = ("scan", "localized", "explore", "nav2")
    evidence_names += ("vision", "detection", "discovery")
    for evidence in evidence_names:
        state.saw(evidence, 0.0)
    states = lights_in(state.tick(1.0))
    lit = {light for light, light_state in states.items() if light_state == WORKING}
    assert lit == {"lidar", *evidence_names[1:]}


def test_the_esp32_light_goes_grey_green_red_while_base_stays_green():
    state = ViewState(PROFILES)
    assert lights_in(state.snapshot(0.0))["esp32"] == NOT_SEEN
    state.on_speed(0.0, 0.0)
    state.saw("esp32", 0.0)
    assert lights_in(state.tick(1.0))["esp32"] == WORKING
    state.on_speed(0.0, QUIET_S + 1.0)
    states = lights_in(state.tick(QUIET_S + 1.0))
    assert states["esp32"] == STOPPED
    assert states["base"] == WORKING


def test_a_working_light_alone_connects_but_starts_no_run():
    """The status line must not say "not connected" beside a green light."""
    state = ViewState(PROFILES)
    assert state.saw("nav2", 0.0) == []
    assert state.run is None
    assert state.status_message(1.0)["state"] == "waiting_for_map"
    assert state.status_message(QUIET_S + 1.0)["state"] == "not_connected"


def test_last_heard_is_the_newest_sign_of_life():
    state = ViewState(PROFILES)
    assert state.status_message(0.0)["last_heard_ago_s"] is None
    state.on_speed(0.0, 0.0)
    state.saw("scan", 50.0)
    assert state.status_message(60.0)["last_heard_ago_s"] == 10.0


def test_unchanged_lights_send_no_message():
    state = ViewState(PROFILES)
    state.on_speed(0.0, 0.0)
    state.tick(1.0)
    assert by_type(state.tick(2.0), "lights") == []


def test_a_new_run_starts_every_light_not_seen():
    state = ViewState(PROFILES)
    state.on_speed(0.0, 0.0)
    state.tick(1.0)
    messages = state.on_speed(0.0, RUN_GAP_S + 10.0)
    assert set(lights_in(messages).values()) == {NOT_SEEN}


def test_a_clock_gone_back_forgets_what_was_heard():
    """I02: a restarted replay must not report ages from the future, nor
    claim to be connected on the strength of one."""
    state = ViewState(PROFILES)
    state.on_speed(0.0, 500.0)
    state.saw("scan", 500.0)
    (status,) = by_type(state.tick(100.0), "status")
    assert status["state"] == "not_connected"
    assert set(status["ages_s"].values()) == {None}
    assert status["run_s"] is None
    assert state.saw_s == {}


def test_a_clock_gone_back_starts_a_new_run():
    state = ViewState(PROFILES)
    state.on_pose(Pose2D(0.0, 0.0, 0.0), ORIGIN, 500.0)
    messages = state.on_speed(0.0, 100.0)
    (trail,) = by_type(messages, "trail")
    assert trail["is_full"] and trail["points"] == []
    assert state.run.start_s == 100.0


def test_the_laser_is_sent_again_after_the_clock_goes_back():
    state = ViewState(PROFILES)
    scan = ScanData(0.0, 0.1, 0.1, 10.0, [1.0])
    state.on_scan(ORIGIN, scan, 500.0)
    assert by_type(state.on_scan(ORIGIN, scan, 100.0), "laser")


def test_a_small_step_back_keeps_the_run():
    """A live robot's viewer runs on wall time, which NTP may nudge."""
    state = ViewState(PROFILES)
    state.on_speed(0.0, 500.0)
    run = state.run
    state.on_speed(0.0, 500.0 - CLOCK_BACK_S / 2)
    assert state.run is run


def test_run_start_empties_the_frontiers():
    state = ViewState(PROFILES)
    state.on_speed(0.0, 0.0)
    state.frontiers.on_points([(1.0, 2.0)], 1.0)
    messages = state.on_speed(0.0, 1.0 + RUN_GAP_S + 1.0)
    (frontiers,) = by_type(messages, "frontiers")
    assert frontiers["points"] == []
    assert state.frontiers.points == []


def test_a_new_page_gets_the_current_frontiers():
    state = ViewState(PROFILES)
    state.frontiers.on_points([(1.0, 2.0)], 0.0)
    (frontiers,) = by_type(state.snapshot(1.0), "frontiers")
    assert frontiers["points"] == [[1.0, 2.0]]


def test_tick_clears_frontiers_gone_stale():
    state = ViewState(PROFILES)
    state.frontiers.on_points([(1.0, 2.0)], 0.0)
    assert by_type(state.tick(STALE_S), "frontiers") == []
    (frontiers,) = by_type(state.tick(STALE_S + 1.0), "frontiers")
    assert frontiers["points"] == []


def blocked_costmap() -> OccupancyData:
    return OccupancyData(2, 2, 0.05, (0.0, 0.0), [100, 0, 0, 0])


def test_the_snapshot_carries_the_local_costmap():
    state = ViewState(PROFILES)
    state.on_pose(Pose2D(0.0, 0.0, 0.0), ORIGIN, 0.0)
    state.local_costmap.on_costmap(blocked_costmap(), ORIGIN, 0.0)
    (costmap,) = by_type(state.snapshot(0.5), "local_costmap")
    assert costmap["cells"][0] == pytest.approx([0.025, 0.025], abs=0.011)


def test_a_new_run_clears_the_local_costmap():
    state = ViewState(PROFILES)
    state.on_pose(Pose2D(0.0, 0.0, 0.0), ORIGIN, 0.0)
    state.local_costmap.on_costmap(blocked_costmap(), ORIGIN, 0.0)
    messages = state.on_speed(0.0, RUN_GAP_S + 1.0)
    (costmap,) = by_type(messages, "local_costmap")
    assert costmap["cells"] == []


def a_found_object() -> DiscoveredData:
    return DiscoveredData(
        4, "promoted", "", "", 1.0, 2.0, 0.3, 0.1, 5, 3, 9, 1, 0.0, 0.0
    )


def test_the_snapshot_carries_the_discovered_objects():
    state = ViewState(PROFILES)
    state.discovered.on_objects([a_found_object()], 0.0)
    (discovered,) = by_type(state.snapshot(0.5), "discovered")
    assert [entry["id"] for entry in discovered["objects"]] == [4]


def test_the_discovered_objects_stay_when_discovery_goes_quiet():
    """They are the run's findings; other sources keep the run going."""
    state = ViewState(PROFILES)
    state.on_speed(0.0, 0.0)
    state.discovered.on_objects([a_found_object()], 0.0)
    state.on_speed(0.0, RUN_GAP_S - 1.0)
    state.on_speed(0.0, 2 * RUN_GAP_S - 2.0)
    (discovered,) = by_type(state.tick(2 * RUN_GAP_S), "discovered")
    assert [entry["id"] for entry in discovered["objects"]] == [4]


def test_a_new_run_empties_the_discovered_objects():
    state = ViewState(PROFILES)
    state.on_speed(0.0, 0.0)
    state.discovered.on_objects([a_found_object()], 0.0)
    state.on_speed(0.0, RUN_GAP_S + 1.0)
    (discovered,) = by_type(state.snapshot(RUN_GAP_S + 2.0), "discovered")
    assert discovered["objects"] == []


def test_a_costmap_that_stops_coming_is_cleared_on_the_tick():
    state = ViewState(PROFILES)
    state.on_pose(Pose2D(0.0, 0.0, 0.0), ORIGIN, 0.0)
    state.local_costmap.on_costmap(blocked_costmap(), ORIGIN, 0.0)
    state.on_speed(0.0, 9.0)
    (costmap,) = by_type(state.tick(9.5), "local_costmap")
    assert costmap["cells"] == []
