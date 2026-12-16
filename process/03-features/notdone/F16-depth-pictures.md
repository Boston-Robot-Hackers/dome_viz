# F16 — Depth pictures in the camera panel

**Priority**: not set (the user's call)

**Date Created:** 2026-12-13

**Done:** no

**Tasks File Created:** yes

**Tests Written:** yes

**Test Passing:** yes

**Description**: The camera panel's list (F10) also offers the OAK-D's depth, as
a colour picture. Asked for by the user on 2026-12-13; F10 had left it out.

## Today

`/oak/depth` and `/oak/depth_small` are `sensor_msgs/Image`: uncompressed
distances in millimetres, not colours, so the page cannot show them.
dome_vision's docs give 640x360 and 160x90, at about 10 Hz.

## Behaviour

- **Two more entries**: *Depth* (`/oak/depth_small`) and *Depth, full size*
  (`/oak/depth`), listed while they are published.
- **Near and far are colours**, with a small scale in metres. No reading is
  black. **Settled 2026-12-13** on `~/mockups/depth_picture.html`, case A: red at
  0.3 m to blue at 3 m and beyond.
- **The bridge does the colouring, on the viewer VM**, so the Pi does no extra
  image work and no other repo changes.
- **As with every picture**, subscribed only while a page has picked it.

## Cost over Wi-Fi

Worked out from those sizes, not measured: *Depth* about 0.3 MB/s, *Depth, full
size* about 4.6 MB/s. The full size one may stutter or load the robot's Wi-Fi.
TF16.3 measures it, and the user then keeps or drops it.

## How to Demo

**Setup**: base and `dome_vision` with depth on; the map page open on the VM.

**Steps**:
1. Turn the camera on and pick *Depth*. Put a hand in front of the camera.
2. Pick *Depth, full size*, then *Labelled*.

**Expected output**: the hand shows in the near colour; each pick changes the
picture; after the last, neither depth topic has this bridge as a subscriber.

## Process Gate

The user approved the mockup, then settled it, on 2026-12-13.
