# TF25 The camera panel shows a live image with the can/cup detector off, for F25

**Date Created:** 2026-12-29

## Status

| Step | Title | Status |
|---|---|---|
| TF25.0 | Settle D32 to D34 with the user | done: settled by the user, 2026-12-29 (D17) |
| TF25.1 | The default view is the plain image | done (2026-12-29) |
| TF25.2 | A stored *Labelled* pick | done (2026-12-29) |
| TF25.3 | Spec | done (2026-12-29) |
| TF25.4 | Tests | done (2026-12-29) |
| TF25.5 | Demo on the robot | not done: needs the robot and the viewer |

## TF25.0 — Settle D32 to D34 with the user

**Description**: settled by the user, 2026-12-29 (D17): D32a, D33a, D34a. The
only visible change is which existing view opens, so no prototype.

**Test**: none; a decision.

## TF25.1 — The default view is the plain image

**Description**: set `DEFAULT_PICTURE` to `/oak/image/compressed` in
`dome_viz/pictures.py` and `static/panels.js`. Note in TF22.6 that this part
is done.

**Test** checks: a camera wish with no topic gives
`/oak/image/compressed`, and `panels.js` has the same default.

## TF25.2 — A stored *Labelled* pick

**Description**: when the stored pick is
`/oak/image_annotated/compressed` and the `pictures` message does not list it,
drop the stored pick and use the default (D34). It waits until the message
lists `/oak/image/compressed`: an empty list says nothing about the detector.

**Test**: none automated; the repo has no browser test for `panels.js`.
Checked by hand in TF25.5.

## TF25.3 — Spec

**Description**: in `process/02-doc/spec.md`'s Inputs table, make
`/oak/image/compressed` the default view.

**Test**: none; a document.

## TF25.4 — Tests

**Description**: change `test/test_pictures.py` for TF25.1, once the
behaviour has settled.

**Test**: the suite passes.

## TF25.5 — Demo on the robot

**Description**: F25's *How to Demo*, after `colcon build` and a hard reload.

**Test**: none; checked by the user.
