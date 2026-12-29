# I06 Corner snapping makes walls of zero length

**Date Created:** 2026-12-23

## Symptom

The floor plan can contain a wall whose two ends are the same point.

## What has been checked (2026-12-23)

* `Line.snap_end` (`dome_viz/wall_fit.py`) moves `start` and `end` each onto
  the crossing if within `CORNER_SNAP_M` (0.30 m). A line up to 0.60 m long,
  crossed near its middle, has both ends moved: a 0.5 m line crossed at
  0.25 m becomes 0.25 to 0.25.
* Run offline over the bags' maps with `FloorPlanner`: `viz01` has 1 such
  wall from map 31 on; `f22a` has 1 to 3 from map 6 on.

## Theory and proposed fix

Move only the nearer end. A line crossed in its middle then keeps its
length.

## Test

* A 0.5 m line crossed at its middle keeps a length above zero.
* An end 0.2 m short of a crossing wall is still moved onto it.

## Resolution (2026-12-29)

**Moot, not fixed.** F27 removed the wall fitting (`wall_fit.py`, and
`FloorPlanner` in `floor_plan.py`), so the code this issue is in no longer
exists. The map now draws every occupied cell as the map has it.
