# TF26 Separate Vision, Detection and Discovery lights, for F26

**Date Created:** 2026-12-29

## Status

| Step | Title | Status |
|---|---|---|
| TF26.0 | Settle D35 and D36 with the user | done: settled by the user, 2026-12-29 (D17) |
| TF26.1 | Judge *Vision* from the camera's own topic | done (2026-12-29) |
| TF26.2 | Add the *Discovery* light | done (2026-12-29) |
| TF26.3 | Spec and F05's light table | done (2026-12-29) |
| TF26.4 | Tests | done (2026-12-29) |
| TF26.5 | Demo on the robot | not done: needs the robot and the viewer |
| TF26.6 | Add the *Detection* light | done (2026-12-29) |

## TF26.0 — Settle D35 and D36 with the user

**Description**: settled by the user, 2026-12-29 (D17): D35a, no light for
the can/cup detector (superseded the same day, see TF26.6); D36a, *Discovery* green means the discovery node is
running.

**Test**: none; a decision.

## TF26.1 — Judge *Vision* from the camera's own topic

**Description**: in `bridge_node.py`, `VISION_TOPIC` becomes
`/oak/image/compressed`; `push_tick` still checks only its publisher count.
Update the docstrings in `bridge_node.py` and `view_state.py` that name
`/oak/detections`.

**Test** checks: with a publisher on `/oak/image/compressed` the light
is working; when it goes, stopped; a publisher on `/oak/detections` alone
leaves it not seen.

## TF26.2 — Add the *Discovery* light

**Description**: a new light, `discovery`, in `function_lights.py` and the
page's light list, labelled *Discovery*, placed after *Vision*. `push_tick`
marks it seen while `DISCOVERED_TOPIC` (`/semantic/discovered`) has a
publisher.

**Test** checks: with a publisher on `/semantic/discovered` the light is
working; when it goes, stopped; with a camera publisher alone it is not
seen; the two lights change independently.

## TF26.3 — Spec and F05's light table

**Description**: add the *Discovery* row and the changed *Vision* row to the
spec and to the light table in `done/F05`, noting F26.

**Test**: none; text, checked on the page.

## TF26.4 — Tests

**Description**: write the tests named in TF26.1 and TF26.2, once the
behaviour has settled, and change any that use `/oak/detections` for the
light. Test topics stay on the test ROS domain (`test/conftest.py`).

**Test**: the suite passes.

## TF26.5 — Demo on the robot

**Description**: F26's *How to Demo*.

**Test**: none; checked by the user.

## TF26.6 — Add the *Detection* light

**Description**: added by the user, 2026-12-29 (D35, superseded). Built
before TF26.5, which demonstrates it too. A new light, `detection`, placed
between *Vision* and *Discovery*. `push_tick` marks it seen while
`DETECTION_TOPIC` (`/oak/detections`) has a publisher.

**Test** checks: `/oak/detections` alone turns *Detection* working and leaves
*Vision* not seen; when it goes, stopped; the three lights change
independently. The top bar has eleven lights; their fit is not checked.
