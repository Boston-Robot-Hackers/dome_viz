# TF23 dome_semantic publishes where each discovered object falls in the camera picture, for F23

**Date Created:** 2026-12-22

The code is in dome_semantic and dome_semantic_msgs, and follows their
`CLAUDE.md` and style guide; this file tracks it.

## Status

| Step | Title | Status |
|---|---|---|
| TF23.0 | The colour picture's geometry and stamps | not done |
| TF23.1 | Settle the message with the user | not done |
| TF23.2 | Project an object into the picture | not done |
| TF23.3 | Publish from the discovery node | not done |
| TF23.4 | Measure the cost on the Pi | not done |
| TF23.5 | Tests | not done |
| TF23.6 | Check on the robot | not done |

## TF23.0 — The colour picture's geometry and stamps

**Description**: from a recording with `/oak/image/compressed`,
`/oak/camera_info` and `/oak/depth`: the picture's size and constants, and
whether colour and depth frames share stamps. Project one known object by
hand and check it lands on the object.

**Test**: none; the result goes in `results/TF23-results.md`.

## TF23.1 — Settle the message with the user

**Description**: F23's proposed `ObjectsInView`, changed as TF23.0 requires,
until the user approves it. Then add it to dome_semantic_msgs.

**Test**: none; the build checks the message.

## TF23.2 — Project an object into the picture

**Description**: a pure function: an object, the camera's pose in `map` and
the camera constants give the clipped box, the distance, and none when out of
view. A second one gives `is_hidden` from the depth frame.

**Test** will check: an object straight ahead lands in the middle; one behind
the camera or off the side is out of view; one partly in is clipped; one
behind a nearer surface is hidden.

## TF23.3 — Publish from the discovery node

**Description**: on each depth frame, while the topic has a subscriber, look
up the camera in `map` at the frame's stamp and publish the objects in view.

**Test** will check: with no subscriber nothing is computed; with one, a frame
gives one message with the frame's stamp.

## TF23.4 — Measure the cost on the Pi

**Description**: time per frame and bytes per second, with the usual number
of objects in view.

**Test**: none; a measurement, in `results/TF23-results.md`.

## TF23.5 — Tests

**Description**: write the tests named in TF23.2 and TF23.3 once the
behaviour has settled, in dome_semantic's test folder.

**Test**: dome_semantic's suite passes.

## TF23.6 — Check on the robot

**Description**: F23's *How to Demo*. **The robot moves.**

**Test**: none; checked by the user.
