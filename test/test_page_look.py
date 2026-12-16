#!/usr/bin/env python3
# test_page_look — the map page's wall and frontier look, read from its files (F18)
# Author: Pito Salas and Claude Code
# Version: 2
# Created: 2026-12-16
# Updated: 2026-12-16
# Open Source Under MIT license
"""The page has no browser test harness, so the look itself is checked by eye
(TF18.5). These check what can be read from the files: every theme defines the
colours, they differ where they must, and the drawing order is right."""

import pathlib
import re

import pytest

STATIC = pathlib.Path(__file__).resolve().parents[1] / "static"
THEME_OPENINGS = {
    "light": ":root {",
    "dark, from the system": ':root:not([data-theme="light"]) {',
    "dark, chosen": ':root[data-theme="dark"] {',
}


def static_text(name: str) -> str:
    return (STATIC / name).read_text()


def theme_vars(opening: str) -> dict:
    css = static_text("app.css")
    start = css.index(opening) + len(opening)
    block = css[start : css.index("}", start)]
    return dict(re.findall(r"(--[a-z-]+):\s*([^;]+);", block))


def light_and(theme: str) -> dict:
    """A dark block only overrides, so it is read over the light one."""
    return theme_vars(THEME_OPENINGS["light"]) | theme_vars(THEME_OPENINGS[theme])


@pytest.mark.parametrize("theme", THEME_OPENINGS)
def test_wall_points_have_their_own_colour_apart_from_clutter(theme):
    colours = light_and(theme)
    assert colours["--wall-point"] != colours["--clutter"]


@pytest.mark.parametrize("theme", ["dark, from the system", "dark, chosen"])
def test_each_dark_theme_sets_its_own_wall_frontier_and_blend(theme):
    own = theme_vars(THEME_OPENINGS[theme])
    for name in ["--wall", "--wall-point", "--wall-blend", "--frontier"]:
        assert name in own, name


@pytest.mark.parametrize("theme", THEME_OPENINGS)
def test_the_marker_blend_is_one_the_canvas_and_the_key_both_take(theme):
    assert light_and(theme)["--wall-blend"] in {"multiply", "normal"}


@pytest.mark.parametrize("theme", THEME_OPENINGS)
def test_frontiers_are_no_longer_the_old_yellow_nor_the_wall_colour(theme):
    colours = light_and(theme)
    assert colours["--frontier"] not in {"#e8c400", colours["--wall"]}


def test_the_marker_is_drawn_after_the_wall_points():
    source = static_text("map_draw.js")
    body = source[source.index("function drawWalls()") :]
    assert body.index('css("--wall-point")') < body.index('css("--wall")')


@pytest.mark.parametrize("key_class", ["k-wall", "k-wall-point", "k-cell"])
def test_the_key_shows_walls_and_clutter_apart_with_styles_defined(key_class):
    assert f'class="{key_class}"' in static_text("index.html")
    assert f".{key_class} {{" in static_text("app.css")
