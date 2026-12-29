#!/usr/bin/env python3
# test_page_look — the map page's look, read from its files (F18, F19, F20)
# Author: Pito Salas and Claude Code
# Version: 8
# Created: 2026-12-16
# Updated: 2026-12-29
# Open Source Under MIT license
"""The page has no browser test harness, so the look itself is checked by eye
(TF18.5). These check what can be read from the files: every theme defines the
colours, they differ where they must, and the drawing order is right."""

import pathlib
import re

import pytest

from dome_viz.bridge_node import NO_MAP_SAVE, NO_SURVEY
from dome_viz.commands import COMMANDS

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


@pytest.mark.parametrize("theme", ["dark, from the system", "dark, chosen"])
def test_each_dark_theme_sets_its_own_occupied_and_frontier_colours(theme):
    own = theme_vars(THEME_OPENINGS[theme])
    for name in ["--occupied", "--frontier"]:
        assert name in own, name


@pytest.mark.parametrize("theme", THEME_OPENINGS)
def test_frontiers_are_no_longer_the_old_yellow(theme):
    assert light_and(theme)["--frontier"] != "#e8c400"


@pytest.mark.parametrize("theme", THEME_OPENINGS)
def test_occupied_cells_stand_out_from_the_floor(theme):
    colours = light_and(theme)
    assert colours["--occupied"] != colours["--floor"]


def test_the_map_draws_occupied_cells_only_with_no_lines_or_sorting():
    """F27: no wall lines, no wall and clutter split, no Square up."""
    html = static_text("index.html")
    for gone in ['id="wallLines"', 'id="square"', 'class="k-wall"', 'class="k-cell"']:
        assert gone not in html, gone
    drawing = static_text("map_draw.js")
    assert "plan.occupied" in drawing
    for gone in ["plan.walls", "plan.wall_cells", "plan.clutter"]:
        assert gone not in drawing, gone
    for theme in THEME_OPENINGS:
        assert not {"--wall", "--wall-point", "--clutter"} & set(light_and(theme))


def test_the_key_shows_an_occupied_cell_with_its_style_defined():
    assert 'class="k-occupied"' in static_text("index.html")
    assert ".k-occupied {" in static_text("app.css")


def test_the_view_is_fixed_with_x_up_and_y_left():
    """A quarter turn; `angle_rad` and the Square up setting are gone."""
    source = static_text("app.js")
    assert "const VIEW_ROT = Math.PI / 2;" in source
    assert "isSquared" not in source
    assert "angle_rad" not in source


@pytest.mark.parametrize("key_class", ["k-found", "k-maybe", "k-ruled-out"])
def test_the_key_shows_each_kind_of_found_object_with_styles_defined(key_class):
    assert f'class="{key_class}"' in static_text("index.html")
    assert f".{key_class} {{" in static_text("app.css")


@pytest.mark.parametrize("theme", THEME_OPENINGS)
def test_found_and_ruled_out_objects_have_colours_apart(theme):
    colours = light_and(theme)
    assert colours["--found"] != colours["--rejected"]


def test_found_js_takes_the_discovered_message_and_loads_after_app_js():
    html = static_text("index.html")
    assert "handlers.discovered =" in static_text("found.js")
    assert html.index("/static/app.js") < html.index("/static/found.js")


def section(html: str, element_id: str) -> str:
    """The HTML from the element with `element_id` to its section's end."""
    start = html.index(f'id="{element_id}"')
    return html[start : html.index("</section>", start)]


@pytest.mark.parametrize("button_id", ["startSurvey", "stopSurvey", "goto", "saveMap"])
def test_the_command_buttons_sit_in_the_commands_panel(button_id):
    assert f'id="{button_id}"' in section(static_text("index.html"), "commands")


def test_go_to_left_the_map_view_buttons():
    html = static_text("index.html")
    controls = html[html.index('class="controls"') : html.index('id="sidebar"')]
    assert 'id="goto"' not in controls


@pytest.mark.parametrize(
    "button_id, is_on",
    [("showFound", "true"), ("showMaybe", "true"), ("showRejected", "false")],
)
def test_view_buttons_show_each_kind_of_found_object(button_id, is_on):
    html = static_text("index.html")
    controls = html[html.index('class="controls"') : html.index('id="sidebar"')]
    assert f'id="{button_id}"' in controls
    tag = re.search(rf'<button[^>]*id="{button_id}"[^>]*>', controls).group(0)
    assert f'aria-pressed="{is_on}"' in tag
    assert f'"{button_id}"' in static_text("found.js")


def test_the_commands_panel_comes_first_in_the_live_panel():
    first = re.search(r"<section[^>]*>", live_html()).group(0)
    assert 'id="commands"' in first


def test_the_page_sends_only_commands_the_bridge_reads():
    scripts = static_text("commands.js") + static_text("save_map.js")
    sent = set(re.findall(r'name: "([a-z_]+)"', scripts))
    assert sent == set(COMMANDS)


@pytest.mark.parametrize(
    ("message", "script"),
    [(NO_SURVEY, "commands.js"), (NO_MAP_SAVE, "save_map.js")],
)
def test_the_page_handles_the_message_the_bridge_sends(message, script):
    assert f"handlers.{message['type']} =" in static_text(script)


def test_commands_js_loads_between_stop_js_and_goto_js():
    html = static_text("index.html")
    order = [html.index(f"/static/{name}.js") for name in ["stop", "commands", "goto"]]
    assert order == sorted(order)


@pytest.mark.parametrize("css_class", ["cmd", "cmd-grid", "cmd-body", "run-line"])
def test_the_command_bank_styles_are_defined(css_class):
    assert f".{css_class} {{" in static_text("app.css")


def aside_html(element_id: str) -> str:
    html = static_text("index.html")
    start = html.index(f'id="{element_id}"')
    return html[start : html.index("</aside>", start)]


def live_html() -> str:
    return aside_html("live")


def sidebar_html() -> str:
    return aside_html("sidebar")


def panel_tags(html: str) -> list[str]:
    """The opening tag of each panel in `html`."""
    return re.findall(r'<(?:section|details) class="panel[^>]*>', html)


def tab_names() -> list[str]:
    return re.findall(r'role="tab" data-tab="([a-z]+)"', sidebar_html())


@pytest.mark.parametrize(
    "label", ['id="commands"', 'aria-label="Camera"', 'id="drive"']
)
def test_commands_camera_and_drive_sit_untabbed_in_the_live_panel(label):
    tags = [tag for tag in panel_tags(live_html()) if label in tag]
    assert len(tags) == 1 and "data-tab" not in tags[0]


def test_the_live_panel_is_left_of_the_map_and_the_tabs_right_of_it():
    html = static_text("index.html")
    order = [html.index(f'id="{name}"') for name in ["live", "stage", "sidebar"]]
    assert order == sorted(order)


def test_every_sidebar_panel_names_a_tab_with_a_button():
    for tag in panel_tags(sidebar_html()):
        named = re.search(r'data-tab="([a-z]+)"', tag)
        assert named and named.group(1) in tab_names(), tag


def test_every_tab_has_a_panel():
    named = {
        re.search(r'data-tab="([a-z]+)"', tag).group(1)
        for tag in panel_tags(sidebar_html())
    }
    assert set(tab_names()) == named


def test_the_camera_and_drive_tabs_are_gone():
    assert not {"camera", "drive"} & set(tab_names())


def test_the_tab_row_comes_first_in_the_sidebar():
    sidebar = sidebar_html()
    assert sidebar.index('id="tabs"') < sidebar.index("<section")


def test_the_first_tab_is_run_and_has_a_button():
    first = re.search(r'FIRST_TAB = "([a-z]+)"', static_text("tabs.js")).group(1)
    assert first == "run" and first in tab_names()


def test_tabs_js_loads_last():
    html = static_text("index.html")
    scripts = re.findall(r'<script src="/static/([a-z_]+)\.js"', html)
    assert scripts[-1] == "tabs"


def test_a_panel_off_its_tab_is_not_shown():
    assert re.search(
        r"\.sidebar > \.off-tab \{ display: none; \}", static_text("app.css")
    )


def test_the_live_panel_is_300_px_and_the_sidebar_360_px():
    assert re.search(
        r"\.main \{[^}]*grid-template-columns: 300px 1fr 360px;",
        static_text("app.css"),
    )


def test_both_panels_give_way_on_a_narrow_screen():
    css = static_text("app.css")
    narrow = css[css.index("@media (max-width: 760px)") :]
    assert ".live, .sidebar { display: none; }" in narrow[: narrow.index("\n}")]


def test_the_graphs_sit_two_by_two():
    assert re.search(
        r"\.graphs \{[^}]*grid-template-columns: 1fr 1fr;", static_text("app.css")
    )


def test_no_key_sends_the_master_stop():
    """Esc stopped the robot when meant for something else (2026-12-18)."""
    for name in ("stop.js", "teleop.js", "app.js"):
        assert '"Escape"' not in static_text(name), name
