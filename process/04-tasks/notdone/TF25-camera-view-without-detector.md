# TF25 The camera panel shows a live image with the can/cup detector off, for F25

**Date Created:** 2026-12-29

## Status

| Step | Title | Status |
|---|---|---|
| TF25.0 | Settle D1 to D3 with the user | not done |
| TF25.1 | The default view is the plain image | not done |
| TF25.2 | A stored *Labelled* pick | not done |
| TF25.3 | Spec | not done |
| TF25.4 | Tests | not done |
| TF25.5 | Demo on the robot | not done |

## TF25.0 — Settle D1 to D3 with the user

**Description**: the user answers F25's decisions. The only visible change is
which existing view opens, so no prototype is needed unless the user chooses
D1b.

**Test**: none; a decision.

## TF25.1 — The default view is the plain image

**Description**: set `DEFAULT_PICTURE` to `/oak/image/compressed` in
`dome_viz/pictures.py` and `static/panels.js`. Note in TF22.6 that this part
is done.

**Test** will check: a camera wish with no topic gives
`/oak/image/compressed`.

## TF25.2 — A stored *Labelled* pick

**Description**: with D3a, when the stored pick is
`/oak/image_annotated/compressed` and the `pictures` message does not list it,
drop the stored pick and use the default. Skip with D3b.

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
