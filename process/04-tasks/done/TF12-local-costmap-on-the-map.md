# TF12 Show the local costmap on the map, for Feature F12

**Status: approved by the user 2026-12-14; all steps done 2026-12-14; the feature closed 2026-12-16.**

**Date Created:** 2026-12-14

## Status

| Step | Title | Status |
|---|---|---|
| TF12.0 | Settle the picture with the user | done (2026-12-14, blocked cells only) |
| TF12.1 | The costmap into `map`, as a message | done (2026-12-14) |
| TF12.2 | Subscribe (always, not only while wanted) | done (2026-12-14) |
| TF12.3 | Draw it, toggle and Key | done (2026-12-14), seen on the live page |
| TF12.4 | Write the tests | done (2026-12-14) |
| TF12.5 | Check with the robot | done (2026-12-14): the user reports it working; 1.67 Hz, 6.2 KB/s from the robot |

## TF12.0 — Settle the picture with the user

**Description**: the 2026-12-14 prototype shows the whole inflated costmap. **The look is settled by the user (2026-12-14): blocked cells only, no
margins.** Settle only the colour and opacity. Make it as a page in `~/mockups/` once settled.

**Test**: none; it is looked at.

## TF12.1 — The costmap into `map`, as a message

**Description**: a new pure module (name to be settled) turns the grid and the
`map -> odom` pose into a `local_costmap` message: the lethal cells as map
metres (or the window's origin, yaw and a base64 grid, if that is smaller; to
be settled in TF12.0). `view_state.py` keeps the last one for a new page.

**Test will check**: a window turned by a made-up `map -> odom` puts a lethal
cell at the expected map point; an empty grid gives an empty message.

## TF12.2 — Subscribe

**Description**: `bridge_node.py` subscribes to `/local_costmap/costmap` all the
time, like the explorer's markers: 6 KB/s is too little for the camera's wish
mechanism. The pending costmap waits for TF at its own stamp, as the scan does.

**Test**: the bridge tests below.

## TF12.3 — Draw it, toggle and Key

**Description**: `static/map_draw.js` draws the cells; `static/index.html` and
`panels.js` get the toggle and the Key entry. If `map_draw.js` passes about 300
lines, put the layer in its own file.

**Test**: canvas drawing is checked by eye, as other layers are.

## TF12.4 — Write the tests

**Description**: tests above, written once the behaviour has settled.

## TF12.5 — Check with the robot

**Description**: on the robot, with the layer on, check the cells follow the real
can and block, and read the network rate.

**Result** (2026-12-14, live robot, `dm slam`): the user reports the display working.
Measured on the VM over 35 s: 58 messages, 1.67 Hz, 3,704 bytes each, 6.2 KB/s
over Wi-Fi from the robot, longest gap 0.71 s. What each open page receives was
not measured.
