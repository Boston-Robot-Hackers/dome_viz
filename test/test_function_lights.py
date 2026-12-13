#!/usr/bin/env python3
# test_function_lights — the three-state rule for the page's function lights
# Author: Pito Salas and Claude Code
# Version: 2
# Created: 2026-12-03
# Updated: 2026-12-13
# Open Source Under MIT license

import pytest

from dome_viz.function_lights import (
    LIGHTS,
    NOT_SEEN,
    STOPPED,
    WORKING,
    FunctionLights,
    is_esp32_listed,
)


def evidence(*working: str) -> dict:
    return {light: light in working for light in LIGHTS}


def only(messages: list) -> dict:
    (message,) = messages
    return message


def test_every_light_starts_not_seen():
    assert set(FunctionLights().message()["states"].values()) == {NOT_SEEN}


def test_a_light_goes_from_not_seen_to_working():
    lights = FunctionLights()
    states = only(lights.update(evidence("lidar")))["states"]
    assert states["lidar"] == WORKING
    assert states["base"] == NOT_SEEN


def test_a_working_light_that_stops_turns_stopped():
    lights = FunctionLights()
    lights.update(evidence("lidar"))
    assert only(lights.update(evidence()))["states"]["lidar"] == STOPPED


def test_a_stopped_light_can_work_again():
    lights = FunctionLights()
    lights.update(evidence("lidar"))
    lights.update(evidence())
    assert only(lights.update(evidence("lidar")))["states"]["lidar"] == WORKING


def test_a_light_never_working_stays_not_seen():
    lights = FunctionLights()
    for _ in range(3):
        lights.update(evidence("lidar"))
        lights.update(evidence())
    assert lights.message()["states"]["battery"] == NOT_SEEN


def test_no_message_without_a_change():
    lights = FunctionLights()
    assert lights.update(evidence()) == []
    lights.update(evidence("lidar"))
    assert lights.update(evidence("lidar")) == []
    lights.update(evidence())
    assert lights.update(evidence()) == []


def test_the_message_names_every_light_in_order():
    message = FunctionLights().message()
    assert message["type"] == "lights"
    assert tuple(message["states"]) == LIGHTS


@pytest.mark.parametrize(
    "bad_evidence",
    [
        {light: True for light in LIGHTS if light != "lidar"},
        {**evidence(), "camera": True},
    ],
)
def test_evidence_must_cover_exactly_the_lights(bad_evidence):
    with pytest.raises(ValueError):
        FunctionLights().update(bad_evidence)


@pytest.mark.parametrize(
    ("nodes", "is_listed"),
    [
        ([("ekf_filter_node", "/"), ("gendrv", "/")], True),
        ([], False),
        ([("ekf_filter_node", "/")], False),
        ([("gendrv", "/other_robot")], False),
        ([("gendrv_watch", "/")], False),
        ([("_CREATED_BY_BARE_DDS_APP_", "_CREATED_BY_BARE_DDS_APP_")], False),
    ],
)
def test_only_the_esp32s_exact_node_counts_as_listed(nodes, is_listed):
    assert is_esp32_listed(nodes) is is_listed
