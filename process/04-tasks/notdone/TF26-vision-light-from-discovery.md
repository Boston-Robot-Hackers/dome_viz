# TF26 The vision status light reports label-free discovery, for F26

**Date Created:** 2026-12-29

## Status

| Step | Title | Status |
|---|---|---|
| TF26.0 | Settle D1 to D3 with the user | not done |
| TF26.1 | Judge the light from `/semantic/discovered` | not done |
| TF26.2 | Label and spec | not done |
| TF26.3 | Tests | not done |
| TF26.4 | Demo on the robot | not done |

## TF26.0 — Settle D1 to D3 with the user

**Description**: the user answers F26's decisions. With D1c, add steps before
TF26.1: in **dome_semantic**, publish a periodic status signal from
`discovery_node` (with its message in dome_semantic_msgs), by that repo's
rules; and subscribe to it in the bridge.

**Test**: none; a decision.

## TF26.1 — Judge the light from `/semantic/discovered`

**Description**: in `bridge_node.py`'s `push_tick`, check the publisher count
of `DISCOVERED_TOPIC` for the `vision` light, and remove `VISION_TOPIC`. Update
the docstrings in `bridge_node.py` and `view_state.py` that name
`/oak/detections`.

**Test** will check: with a publisher on `/semantic/discovered` the light is
working; when it goes, stopped; a publisher on `/oak/detections` alone leaves
it not seen (D3a).

## TF26.2 — Label and spec

**Description**: the label in `static/lights.js` (D2). Note in `done/F05`'s
light table that F26 changed this row.

**Test**: none; text, checked on the page.

## TF26.3 — Tests

**Description**: write the tests named in TF26.1, once the behaviour has
settled, and change any that use `/oak/detections`. Test topics stay on the
test ROS domain (`test/conftest.py`).

**Test**: the suite passes.

## TF26.4 — Demo on the robot

**Description**: F26's *How to Demo*.

**Test**: none; checked by the user.
