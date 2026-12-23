# TF24 dome_semantic sends each discovered object's footprint as a rotated rectangle, for F24

**Date Created:** 2026-12-22

The code is in dome_semantic and dome_semantic_msgs, and follows their
`CLAUDE.md` and style guide; this file tracks it.

## Status

| Step | Title | Status |
|---|---|---|
| TF24.0 | What a sighting keeps, and how steady a yaw is | not done |
| TF24.1 | Settle the fields with the user | not done |
| TF24.2 | Fit a rectangle to each sighting | not done |
| TF24.3 | Join the sightings' rectangles into the object's | not done |
| TF24.4 | Send it, `schema_version` 2 | not done |
| TF24.5 | Tests | not done |
| TF24.6 | Check on a recording, then on the robot | not done |

## TF24.0 — What a sighting keeps, and how steady a yaw is

**Description**: read dome_semantic's discovery chain (`proposer`,
`placement`, `objects`) for what each sighting carries. Fit rectangles
offline to `f22a`'s or `sun01`'s sightings and see how much the length,
width and yaw move between sightings of one object.

**Test**: none; the result goes in `results/TF24-results.md`.

## TF24.1 — Settle the fields with the user

**Description**: F24's proposed fields, changed as TF24.0 requires, until
the user approves them.

**Test**: none; the build checks the message.

## TF24.2 — Fit a rectangle to each sighting

**Description**: a pure function from a sighting's floor points to length,
width and yaw (a minimum-area rectangle, or the points' main directions).

**Test** will check: points from a known rectangle at a known angle give its
sides and angle back; a square gives equal sides.

## TF24.3 — Join the sightings' rectangles into the object's

**Description**: medians of length and width, and a mean of yaw on the half
circle (angles 0 and π are the same), as `size_m` is joined today.

**Test** will check: yaws on either side of 0 and π join to near 0, not π/2.

## TF24.4 — Send it, `schema_version` 2

**Description**: add the fields to `DiscoveredObject`, raise
`schema_version` to 2, fill them in the discovery node.

**Test** will check: a published object carries the fields and version 2.

## TF24.5 — Tests

**Description**: write the tests named in TF24.2 to TF24.4 once the
behaviour has settled, in dome_semantic's test folder.

**Test**: dome_semantic's suite passes.

## TF24.6 — Check on a recording, then on the robot

**Description**: F24's *How to Demo*.

**Test**: none; checked by the user.
