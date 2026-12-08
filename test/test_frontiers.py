#!/usr/bin/env python3
# test_frontiers — the frontier list kept for the page: sent, cleared, stale
# Author: Pito Salas and Claude Code
# Version: 1
# Created: 2026-12-08
# Updated: 2026-12-08
# Open Source Under MIT license

from dome_viz.frontiers import STALE_S, Frontiers


def test_a_new_list_is_sent_rounded_to_the_centimetre():
    frontiers = Frontiers()
    (message,) = frontiers.on_points([(1.234, -0.006), (2.0, 3.0)], 0.0)
    assert message["type"] == "frontiers"
    assert message["points"] == [[1.23, -0.01], [2.0, 3.0]]


def test_the_same_list_again_sends_nothing():
    frontiers = Frontiers()
    frontiers.on_points([(1.0, 2.0)], 0.0)
    assert frontiers.on_points([(1.0, 2.0)], 1.0) == []
    assert frontiers.on_points([(1.001, 2.001)], 2.0) == []


def test_a_changed_list_is_sent():
    frontiers = Frontiers()
    frontiers.on_points([(1.0, 2.0)], 0.0)
    (message,) = frontiers.on_points([(1.0, 2.0), (4.0, 5.0)], 1.0)
    assert message["points"] == [[1.0, 2.0], [4.0, 5.0]]


def test_an_empty_list_clears_the_dots_once():
    frontiers = Frontiers()
    frontiers.on_points([(1.0, 2.0)], 0.0)
    (message,) = frontiers.on_points([], 1.0)
    assert message["points"] == []
    assert frontiers.on_points([], 2.0) == []


def test_tick_clears_a_list_gone_stale():
    frontiers = Frontiers()
    frontiers.on_points([(1.0, 2.0)], 10.0)
    assert frontiers.tick(10.0 + STALE_S) == []
    (message,) = frontiers.tick(10.0 + STALE_S + 0.1)
    assert message["points"] == []
    assert frontiers.tick(10.0 + STALE_S + 1.0) == []


def test_an_unchanged_list_still_keeps_the_dots_fresh():
    frontiers = Frontiers()
    frontiers.on_points([(1.0, 2.0)], 0.0)
    frontiers.on_points([(1.0, 2.0)], STALE_S)
    assert frontiers.tick(STALE_S + 1.0) == []
    assert frontiers.message()["points"] == [[1.0, 2.0]]


def test_tick_before_any_list_sends_nothing():
    assert Frontiers().tick(100.0) == []
