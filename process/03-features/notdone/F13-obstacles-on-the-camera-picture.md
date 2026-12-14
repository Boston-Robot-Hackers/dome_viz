# F13 — Mark the obstacles the robot saw on the camera picture

**Status: PROPOSED, not approved.** Depends on F10 (built 2026-12-13).

**Priority**: not set (the user's call)

**Date Created:** 2026-12-14

**Done:** no

**Tasks File Created:** yes

**Tests Written:** no

**Test Passing:** no

**Description**: On the camera panel, paint over the picture the low obstacles
the depth camera marked, so a person sees what the robot thinks it must avoid
and whether it is right. Asked for by the user on 2026-12-14.

## Source

- `/dome_nav/depth_marks` (`sensor_msgs/PointCloud2`, frame `camera_link`, the
  camera's own optical frame), about 10 Hz, from dome_nav F37. The points are
  already in the camera's frame, so projecting them into the picture needs no TF.
- Camera constants: `/oak/depth_small/camera_info` (160 by 90): fx 114.4,
  fy 114.4, cx 79.9, cy 44.6. The colour picture is 512 by 512, so the pixel is
  `u = (fx x / z + cx) * 3.2`, `v = (fy y / z + cy) * 5.69`.
- **Checked by eye only:** on the can the dots fall on the can; on the block they
  were a few pixels off (picture and marks are not from the same instant). It was not
  checked on the labelled picture `/oak/image_annotated/compressed`, which may
  differ.

## Measured cost (low7, 2026-12-14)

- The cloud is 22.9 KB a message at 9.9 Hz: **227 KB/s, about 1.8 Mbit/s**, over Wi-Fi.
  The camera picture is already 301 KB/s, so this is about three quarters more.
- Projecting and thinning (8 pixel cells) takes 0.34 ms a frame on this Pi, 690
  cells a frame on average, about 6 KB a frame as JSON (31 KB/s at 5 Hz).
- The cost is the Wi-Fi stream, not the computing. Only while the camera panel
  and the overlay are both on. To avoid it dome_nav would have to publish a
  thin pixel-space topic: a change in another repo, for the user to decide.

## Proposed behaviour

- A toggle on the camera panel, **Show obstacles**, off by default, beside the one
  F10 adds.
- Dots in `--trail` magenta at 45 percent, size growing as the obstacle is near.
- Works on any of the pictures F10 offers, if all share the geometry (to check).

## Not included

- Marks from the colour clutter detector (F54, `/dome_nav/clutter_marks`): it
  publishes only with `CLUTTER=1` and is not in the bags; **untested**.
- Anything drawn on the map; see F12 and F14.

## How to Demo

**Setup**: replay of low7, camera panel on.

**Steps**:
1. Turn **Show obstacles** on.
2. Watch the robot pass the can and the block.

**Expected output**: dots sit on the can and the block, and on the pillar base
that really is there.

## Process Gate

After creating this feature file and the corresponding task file, **stop and
present the plan to the user**. Do not write any code or content until the user
gives explicit approval to proceed.
