# TF13 Mark the obstacles the robot saw on the camera picture, for Feature F13

**Status: PROPOSED, not approved.**

**Date Created:** 2026-12-14

## Status

| Step | Title | Status |
|---|---|---|
| TF13.0 | Settle the picture with the user | not done |
| TF13.1 | Decide how the picture and the marks are matched in time | not done |
| TF13.2 | Project and thin the cloud | not done |
| TF13.3 | Subscribe only while wanted | not done |
| TF13.4 | Draw it over the picture | not done |
| TF13.5 | Write the tests | not done |
| TF13.6 | Check with the robot | not done |

## TF13.0 — Settle the picture with the user

**Description**: the 2026-12-14 prototype uses real camera pictures, **which must
not go into the repository** (they show the inside of the user's home and the
repo is public). The page mockup in `~/mockups/` must use a made-up picture. Settle
dot colour, size and opacity.

**Test**: none; it is looked at.

## TF13.1 — Decide how the picture and the marks are matched in time

**Description**: the JPEG is sent as a bare binary message today, with no
stamp (`web_server.py` `send_camera`). Pick: send the picture's stamp with it
and the marks of the nearest cloud in one message, or send marks on their
own and let the page pair them. Measure the lag between picture and cloud
stamps first (0 ms on the three frames tried).

**Test will check**: the pairing picks the cloud nearest the picture's stamp and
none when the gap is over a limit.

## TF13.2 — Project and thin the cloud

**Description**: a pure module projects `camera_link` points to pixels with the
constants above, drops points behind or outside the picture, and keeps one point per
8 by 8 pixel cell (with the nearest range).

**Test will check**: a point at a known place lands on the expected pixel; a point
with z at or below 0.1 m, or outside, is dropped; the thinning keeps the nearest.

## TF13.3 — Subscribe only while wanted

**Description**: subscribe to `/dome_nav/depth_marks` and `/oak/depth_small/camera_info`
only while a page has both the camera and the overlay on. Read the camera
constants once.

**Test will check**: the subscription follows the wish count.

## TF13.4 — Draw it over the picture

**Description**: a canvas over the `<img>` in `panels.js`, scaled with the
picture; the toggle on the panel.

**Test**: checked by eye.

## TF13.5 — Write the tests

**Description**: tests above, written once the behaviour has settled.

## TF13.6 — Check with the robot

**Description**: with the robot, read the Wi-Fi rate and the viewer VM's CPU with the overlay on and off.
