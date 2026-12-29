# F18 — Walls drawn like a highlighter over clear wall points

> **Superseded by F27 (2026-12-29).** The yellow lines and the wall point and
> clutter split it added are removed; every occupied cell is now drawn the
> same. Its blue frontiers stay. TF18.5 was never run. Kept for the record.

**Status: approved and built 2026-12-16; TF18.5, the check on a replay, is left.**

**Priority**: not set (the user's call)

**Date Created:** 2026-12-16

**Done:** no

**Tasks File Created:** yes

**Tests Written:** yes

**Test Passing:** yes

**Description**: Change how the walls look on the map page. The wall points
become clearer and more precise, and the fitted wall lines are drawn over them
like a yellow highlighter, as if someone were saying *"here's where the
walls are"*. Asked for by the user on 2026-12-15, while watching run `i38` on
the station; first filed as a chore (`chores.md`), made a feature on
2026-12-16.

## Today

- **Wall points and clutter look the same.** `drawWalls` in
  `static/map_draw.js` draws `wall_cells` and `clutter` together as small
  squares in `--clutter` grey.
- **The fitted lines are thin and pale**: `--wall`, a light steel blue
  (`#7f97b2` light, `#7d93ab` dark), width 2 cm on the map, at least 1 pixel.
- The Key has one entry for the lines and one for "walls and clutter" cells.

## Proposed behaviour (to settle on the mockup)

- **Wall points stand apart from clutter**: a darker or stronger colour and a
  size that follows the 5 cm cells, so a wall reads as a crisp row of points.
  Clutter stays as it is.
- **Wall lines are a highlighter stroke**: broad, yellow, partly transparent,
  drawn *over* the points so the points show through.
- **Both themes**, light and dark, each with its own yellow.
- **The Key** shows the new look, with the wall points and clutter as separate
  entries.

## Settled so far (user, 2026-12-16)

- **Round 1: C, the narrow marker.** Wall points in dark ink, one cell square
  (light ink in the dark theme); fitted lines in a strong yellow, 7 cm, round ends,
  over the points; clutter in today's grey.
- **The yellow is on the fitted lines**, not on the raw wall points. Noted by the
  user; a highlight that follows the points was offered; the user went on
  to choose C without asking for it.
- **Frontiers leave yellow** (option 1), because a yellow frontier edge would read
  as a wall. This changes F08's look, whose yellow the user had chosen on
  2026-12-06 (`TF08-results.md`). **Round 2: blue**, `#2563eb` light and
  `#60a5fa` dark.

## Not included

- **Which lines are fitted, and at what angle**: that is F11 (`floor_plan.py`,
  `wall_fit.py`). F18 changes only how the existing points and lines are drawn.
- Doors, the floor, the trail and the other layers, apart from the frontiers'
  colour.

## How to Demo

**Setup**: replay of bag `viz01` (`make replay BAG=~/.dome/bags/viz01`), the map
page open, in the light and then the dark theme.

**Steps**:
1. Let the map build, and zoom in on one wall, then zoom out to the whole run.
2. Compare a wall with the clutter beside it.
3. Open the Key.

**Expected output**: the walls read as yellow highlighter strokes with the wall
points showing through them; clutter is visibly different from wall points; the
Key matches the map, in both themes.

## Process Gate

After creating this feature file and the corresponding task file, **stop and
present the plan to the user**. Do not write any code or content until the user
gives explicit approval to proceed.
