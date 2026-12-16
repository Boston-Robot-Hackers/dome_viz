# TF15 The Drive panel's Stop is the master stop, for Feature F15

**Date Created:** 2026-12-13

## Status

| Step | Title | Status |
|---|---|---|
| TF15.0 | The button sends the stop | done (2026-12-13) |
| TF15.1 | Spec and layout | done (2026-12-13) |
| TF15.2 | Write the tests | done (2026-12-13) |
| TF15.3 | Check with the robot | not done |

## TF15.0 — The button sends the stop

**Description**: in `teleop.js`, the Drive panel's Stop lets go of any held arrow
and sends `stop`, the message STOP sends, in place of a zero drive. Its tooltip
says it holds until Release. The server and bridge already handle `stop`.

**Test**: none automatic, the page has no browser tests; by hand in TF15.3.

## TF15.1 — Spec and layout

**Description**: `layout.md` says the Drive panel's stop ends only the arrows'
command; change it, and the spec if it says the same. No test: documents.

## TF15.2 — Write the tests

**Description**: a `stop` sent while an arrow is held puts out `/stop` true and
the zeros, and the drive publishes no more motion once the arrow is let go.

## TF15.3 — Check with the robot

**Description**: the feature's demo. No test: it needs the robot.
