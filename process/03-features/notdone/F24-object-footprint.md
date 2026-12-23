# F24 — dome_semantic sends each discovered object's footprint as a rotated rectangle

**Status: DRAFT, not approved.** Filed in dome_viz (2026-12-22), like F23; the
work is in dome_semantic and dome_semantic_msgs. Stage 2 of F22's map
symbols.

**Priority**: not set (the user's call)

**Date Created:** 2026-12-22

**Done:** no

**Tasks File Created:** yes

**Tests Written:** no

**Test Passing:** no

**Description**: Each `DiscoveredObject` gets its footprint on the floor as a
rectangle: its length, its width, and the direction of its length in `map`.
Then the viewer can draw a long low box as a long thin rectangle at its
angle, not as a square as wide as the box is long.

## Why

- **Today the message has one footprint number,** `size_m`, the largest
  dimension. F22 draws a square of that size (stage 1), so a 29 by 8 cm box
  looks 29 by 29 cm.
- **The user prefers rotated, proportional rectangles** to squares, and
  squares to circles (2026-12-22).
- **F23's camera boxes get tighter too:** the corners of a rotated box
  project closer to the object than those of a square.

## Proposed fields (to settle in TF24.1)

- `length_m`, `width_m`: the footprint's sides, `length_m >= width_m`,
  medians over its sightings, as `size_m` is.
- `yaw`: the direction of the length in `map`, in radians, between 0 and π
  (a rectangle turned by π is the same).
- **`schema_version` goes to 2,** and `size_m` stays for readers that have
  not changed. `10df697` (name, description) changed the layout without
  raising it; this one should not.

## Questions to answer first (TF24.0)

- **What the discovery chain keeps of each sighting:** the depth points, or
  only a centre and a size. A rectangle needs the points, or at least their
  extent along two directions. **A lead:** TF39.7's `POST /name` already
  takes `size_m` as width, depth and height, so the chain may have two
  footprint sides somewhere (unchecked).
- **How steady the yaw is:** a nearly square object's yaw jumps from one
  sighting to the next. Below some ratio of length to width (to measure,
  for example 1.3) the yaw means nothing, and the viewer draws a square.

## Not included

- An outline of the object's points (a hull): truer for odd shapes, but
  bigger, and it would wobble from one message to the next.
- Drawing it: F22.

## How to Demo

**Setup**: a recording with a long low box at an angle to the walls, run
through the discovery node.

**Steps**:
1. Read the box's `length_m`, `width_m` and `yaw` from `/semantic/discovered`.
2. Measure the box and its angle on the floor.

**Expected output**: the sides are within a few centimetres and the angle
within about 15 degrees.

## Process Gate

After creating this feature file and the corresponding task file, **stop and present the plan to the user**. Do not write any code or content until the user gives explicit approval to proceed.
