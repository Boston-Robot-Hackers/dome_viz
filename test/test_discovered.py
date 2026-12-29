#!/usr/bin/env python3
# test_discovered — the discovered objects' page message and its ages (F22)
# Author: Pito Salas and Claude Code
# Version: 1
# Created: 2026-12-29
# Updated: 2026-12-29
# Open Source Under MIT license
"""The list is the newest message whole, and goes out again each second with
its ages moved on; nothing goes out before a first list has come."""

import dataclasses

from dome_viz.discovered import Discovered, DiscoveredData


def found(object_id: int = 3, **changes) -> DiscoveredData:
    base = DiscoveredData(
        object_id=object_id,
        status="promoted",
        name="",
        description="",
        x_m=1.234,
        y_m=-0.506,
        size_m=0.318,
        height_m=0.127,
        sighting_count=9,
        viewpoint_count=4,
        hit_frames=30,
        miss_frames=2,
        first_seen_s=10.0,
        last_seen_s=40.0,
    )
    return dataclasses.replace(base, **changes)


def test_an_object_goes_to_the_page_with_its_counts_and_ages():
    (message,) = Discovered().on_objects([found()], 100.0)
    (entry,) = message["objects"]
    assert message["type"] == "discovered"
    assert (entry["id"], entry["status"]) == (3, "promoted")
    assert (entry["x"], entry["y"]) == (1.23, -0.51)
    assert (entry["size_m"], entry["height_m"]) == (0.32, 0.13)
    assert (entry["sightings"], entry["viewpoints"]) == (9, 4)
    assert (entry["hits"], entry["misses"]) == (30, 2)
    assert (entry["first_ago_s"], entry["seen_ago_s"]) == (90, 60)


def test_a_name_and_description_go_with_the_object():
    named = found(name="backpack", description="A grey backpack on the floor.")
    (entry,) = Discovered().on_objects([named], 100.0)[0]["objects"]
    assert entry["name"] == named.name
    assert entry["description"] == named.description


def test_the_newest_list_replaces_the_last():
    discovered = Discovered()
    discovered.on_objects([found(1), found(2)], 50.0)
    (message,) = discovered.on_objects([found(2, status="dropped")], 60.0)
    assert [(e["id"], e["status"]) for e in message["objects"]] == [(2, "dropped")]


def test_the_tick_sends_the_list_again_with_its_ages_moved_on():
    discovered = Discovered()
    discovered.on_objects([found()], 100.0)
    (message,) = discovered.tick(101.0)
    assert message["objects"][0]["seen_ago_s"] == 61


def test_nothing_goes_out_on_the_tick_before_a_list_has_come():
    assert Discovered().tick(5.0) == []


def test_an_emptied_list_is_sent_once_and_then_no_more():
    discovered = Discovered()
    discovered.on_objects([found()], 100.0)
    (message,) = discovered.on_objects([], 101.0)
    assert message["objects"] == []
    assert discovered.tick(102.0) == []
