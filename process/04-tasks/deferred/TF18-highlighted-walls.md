# TF18 Walls drawn like a highlighter, for Feature F18

> **Superseded by F27 (2026-12-29).** The yellow lines and the wall point and
> clutter split it added are removed; every occupied cell is now drawn the
> same. Its blue frontiers stay. TF18.5 was never run. Kept for the record.

**Date Created:** 2026-12-16

## Status

| Step | Title | Status |
|---|---|---|
| TF18.0 | Settle the look on a mockup from a real bag | done (2026-12-16): C, the narrow marker; frontiers blue |
| TF18.1 | Wall points apart from clutter | done (2026-12-16) |
| TF18.2 | Wall lines as a highlighter | done (2026-12-16): the narrow marker |
| TF18.2a | Frontiers in their new colour | done (2026-12-16): blue |
| TF18.3 | The Key | done (2026-12-16) |
| TF18.4 | Write the tests | done (2026-12-16): `test_page_look.py`, 15 tests; full suite, 403 passed on the VM |
| TF18.5 | Check on a replay, both themes | not done |

## TF18.0 — Settle the look on a mockup from a real bag

**Description**: Make `~/mockups/walls_highlighter.html` from the real floor plan
of `low7` (and `low6`, which has tilted walls), with two or three versions of
the points and the highlighter, in both themes, zoomed in and out. Change it
with the user until they say it is settled. Record the settled colours, widths
and opacity in F18.

**Done so far (2026-12-16):** `low6` and `low7` are not on this machine, so the
mockup uses `viz01` (`~/.dome/bags/viz01`). `~/mockups/make_walls_data.py` plays its
`/map` through the real `FloorPlanner` and writes `~/mockups/walls_data.js`: 33 lines,
781 wall points, 134 clutter. Four cases: A today, B broad highlighter, C narrow
marker, D highlighter under the points. A third row compares each with a
frontier edge, which is also yellow (`--frontier`, 5 cm squares).

**Round 1 (2026-12-16):** the user chose **C, the narrow marker**, and option 1
for the frontiers: give them a colour other than yellow.

**Round 2 (2026-12-16):** the mockup now draws every case with the marker, and
compares frontier colours: today's yellow, blue, green, violet. viz01 has no
frontier data, so the frontiers are found on its map (free cells next to unknown,
15 cm clear of wall and clutter points).

**Round 2 (2026-12-16):** the user chose **blue**: `#2563eb` light, `#60a5fa`
dark.

**Settled look:** wall points `#3d4652` light, `#d9dfe6` dark, 0.9 of a cell;
marker `rgb(255 214 0 / .85)` light (multiplied), `rgb(255 222 60 / .80)` dark,
7 cm, at least 3 px, round ends, over the points; clutter unchanged.

**Test**: none; settled by the user's eye.

## TF18.1 — Wall points apart from clutter

**Description**: In `drawWalls` (`static/map_draw.js`), draw `wall_cells` and
`clutter` separately, wall points in the settled colour and size; add the
colour to `static/app.css` for both themes. Clutter is unchanged.

**Test**: checks that the light and dark themes each define the new wall-point
colour, and that it differs from `--clutter`.

## TF18.2 — Wall lines as a highlighter

**Description**: Draw `plan.walls` after the points, with the settled yellow,
width and opacity, in both themes. The offline dimming (`isOffline`) still
applies.

**Test**: checks that both themes define the highlighter colour, and that
`drawWalls` draws the lines after the points (order in the source). The look
itself is checked by eye in TF18.5: the page has no browser test harness.

## TF18.2a — Frontiers in their new colour

**Description**: Set `--frontier` in `static/app.css`, both themes, to the colour
settled in TF18.0, and its Key entry follows. `drawFrontiers` is unchanged.

**Test**: checks that both themes define `--frontier` and that it is not the
wall marker's yellow.

## TF18.3 — The Key

**Description**: Update the Key in `static/index.html` and `.k-wall` in
`app.css`: a highlighter wall entry, and separate wall-point and clutter entries.

**Test**: checks that the Key has the wall, wall-point and clutter entries and
that their classes are defined in `app.css`.

## TF18.4 — Write the tests

**Description**: Write the tests named in TF18.1 to TF18.3, TF18.2a included, once the look has
settled. Run the full suite.

**Test**: the full suite passes.

## TF18.5 — Check on a replay, both themes

**Description**: `make replay BAG=~/.dome/bags/viz01` (`low6` and
`low7` are not on the VM), after `colcon build` and a hard reload; the user runs F18's demo in both themes.

**Test**: none; checked by the user's eye on the live page.
