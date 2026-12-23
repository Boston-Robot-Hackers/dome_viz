# F14 — A symbol on the map where a low object has been found

**Status: CLOSED, not built (2026-12-22).** Replaced by F22, which draws the low objects dome_semantic F39 publishes on `/semantic/discovered`, so the viewer needs no clustering rule of its own. Closed by the user.

**Priority**: not set (the user's call)

**Date Created:** 2026-12-14

**Done:** no

**Tasks File Created:** yes

**Tests Written:** no

**Test Passing:** no

**Description**: Put a new symbol on the map wherever the camera has found a
low object (clutter, a can, a block of wood) that the lidar cannot see, and keep
it there for the run. Asked for by the user on 2026-12-14.

## The false-mark problem

"Ever seen" on its own is useless. On low7 the marks fall in 48 clusters seen
at least 5 times, and the one probable false mark (a dark panel near
(-0.6, -0.2), seen for 11 seconds in one pass, 56 frames) would stay for ever.

## Proposed rule (tried on low7 only)

Keep a cluster of marks (5 cm cells) only if all of these hold:

- seen in at least 20 camera frames;
- seen on **at least two visits**, more than 10 s apart;
- its top, as the 95th percentile of height, is **below 25 cm** (marks reach the
  30 cm cap on tall things such as chairs and walls);
- at least 25 cm from any lidar wall or dense lidar hits.

On low7 that leaves exactly the can (12 cm, seen 47 frames over 122 s) and
the block (6 cm, 84 frames), and drops 46 others including the false mark.
**Tested on one bag with two known objects and one known false mark, so the
thresholds are a first guess.** low6 was not tried; colour clutter (F54) is untested.

## Source and cost

- `/dome_nav/depth_marks` (227 KB/s, see F13) **has to be received all the time**,
  not only while a page looks, because "ever" needs every frame; plus `map -> odom`.
- **Decision for the user:** accept that stream for the whole run, or ask
  dome_nav (F37's repository) to publish the low objects itself as a small slow
  topic (a few hundred bytes a second), which also puts the rule next to the data.
- The symbol itself costs nothing to draw.

## Proposed look

A diamond in `--warn` amber with a dark outline, larger than the object dots, with
its height ("low object, 12 cm") beside it when selected or zoomed in. A Key entry.

## Not included

- Naming the object (that is `dome_semantic`'s job).
- Forgetting an object that was removed.

## How to Demo

**Setup**: replay of low7.

**Steps**:
1. Let the run play to the end.

**Expected output**: two diamonds, at the can and the block, none at the false mark.

## Process Gate

After creating this feature file and the corresponding task file, **stop and
present the plan to the user**. Do not write any code or content until the user
gives explicit approval to proceed.
