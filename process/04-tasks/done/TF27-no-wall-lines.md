# TF27 The map shows the map's own cells, for F27

**Date Created:** 2026-12-29

## Status

| Step | Title | Status |
|---|---|---|
| TF27.0 | Take the wall lines off the page | done (2026-12-29) |
| TF27.1 | Every occupied cell, unsorted; the fitting removed | done (2026-12-29) |
| TF27.2 | A fixed view, x up and y left; Square up removed | done (2026-12-29) |
| TF27.3 | Tests | done (2026-12-29): 489 pass |
| TF27.4 | The user's look on a replay | done (2026-12-30): on the simulator's page; the `f22a` replay checked from screenshots |
| TF27.5 | Go to lands where it is clicked, in the simulator | done (2026-12-30): confirmed by the user |

## TF27.0 — Take the wall lines off the page

**Description**: remove the drawing, the **Wall lines** button, the Key's
line and the line colours.

**Test** will check: the page has no button, no Key line and no line colours.

## TF27.1 — Every occupied cell, unsorted; the fitting removed

**Description**: `floor_plan_of` gives the floor and every occupied cell's
centre; no specks removed. Delete `wall_fit.py` and `FloorPlanner`. The page
message carries `occupied` in place of `walls`, `wall_cells`, `clutter` and
`angle_rad`; the page draws it in one colour and size.

**Test** will check: a dot is at its cell's centre; a lone cell is kept; a
real map gives one dot for each occupied cell; the message has `occupied`
and none of the old fields.

## TF27.2 — A fixed view, x up and y left; Square up removed

**Description**: the view's turn is a constant quarter turn in `app.js`; the
**Square up** button, its state and its saved setting go. The Key's origin
entry shows the new axes.

**Test** will check: the turn is the constant, and nothing of Square up is
left in the page. **The drawing itself cannot be tested**: there is no
browser or JavaScript harness; it is checked by eye in TF27.4.

## TF27.3 — Tests

**Description**: the checks above. The tests of the fitting, the steady
walls and the lines' look are removed with the code.

**Test**: the whole suite passes.

## TF27.4 — The user's look on a replay

**Description**: F27's *How to Demo*, steps 1 and 2, after a build and a
hard reload.

**Test**: none; checked by the user.

## TF27.5 — Go to lands where it is clicked, in the simulator

**Description**: the click is turned back into map coordinates through the
same view turn, which was never run at a quarter turn before. **The robot
moves**, so the simulator first.

**Test**: none; checked by the user.
