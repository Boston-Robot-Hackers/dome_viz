# TF16 Depth pictures in the camera panel, for Feature F16

**Date Created:** 2026-12-13

## Status

| Step | Title | Status |
|---|---|---|
| TF16.0 | Settle the look on a mockup | done (2026-12-13) |
| TF16.1 | Turn depth into a picture | done (2026-12-13) |
| TF16.2 | Offer and subscribe to the depth topics | done (2026-12-13) |
| TF16.3 | Measure the cost, and check with the robot | not done |
| TF16.4 | Write the tests | done (2026-12-13) |

## TF16.0 — Settle the look on a mockup

**Description**: save one real `/oak/depth_small` frame and show it in the camera
panel with two or three colour scales and ranges. Change it with the user until
it is settled. No test: it is looked at.

## TF16.1 — Turn depth into a picture

**Description**: a pure function from a `16UC1` image to a JPEG: distance to
colour as settled, no reading to black. An unexpected encoding is reported, not
guessed at. Adds `python3-opencv` to `package.xml`.

**Test**: near, far, beyond range and no reading get their colours; row padding
is handled; another encoding is refused.

## TF16.2 — Offer and subscribe to the depth topics

**Description**: `pictures.py` lists the two depth topics while published, by
name and type. `camera_feed.py` subscribes with the right message type and
colours each frame. `panels.js` gets the two names and the scale.

**Test**: depth topics are listed only when published as `Image`; other `Image`
topics are not listed; a picked depth topic is subscribed as `Image`.

## TF16.3 — Measure the cost, and check with the robot

**Description**: the feature's demo, with the frame rate and data rate of each
depth picture and the VM's CPU recorded. The user then keeps or drops the full
size one. No test: it needs the robot.

## TF16.4 — Write the tests

**Description**: the tests named above, once the behaviour has settled.
