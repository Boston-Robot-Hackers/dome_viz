# I07 Walls are refitted when they should be held

**Date Created:** 2026-12-23

## Symptom

Two cases where the "steady walls" rule of `dome_viz/floor_plan.py` does
not hold:

* **The same map twice gives different lines.**
* **When the map's origin moves by part of a cell, no line is held.**

## What has been checked (2026-12-23)

Run offline over the bags' maps with `FloorPlanner`.

* **Same map twice:** on `f22a`, feeding map 5 again changes the lines, and
  so does map 9. `keep_steady` returns the previous lines, already snapped,
  and `snap_corners` then snaps them again.
* **Origin shift:** `cell_keys` takes `floor(point / resolution)`, so a
  shift of part of a cell changes every key and every wall cell counts as
  changed.

| Bag, map | Origin shift (part of a cell) | Lines held |
|---|---|---|
| `viz01`, 13 | 0.43 in x | 0 of 27 |
| `viz01`, 27 | 0.39 in y | 0 of 27 |
| `f22a`, 2 | 0.04, 0.39 | 0 of 1 |
| `f22a`, 3 | 0.47 in y | 0 of 12 |
| `f22a`, 11 | 0.03 in x | 6 of 30 |

## Theory and proposed fix

* Snap only the lines that are new this update, against all lines.
* Compare wall cells by position with a tolerance, or key them from a fixed
  point, not from zero.

## Test

* The same map twice gives the same lines.
* A map moved by half a cell, otherwise the same, keeps its lines.

## Resolution (2026-12-29)

**Moot, not fixed.** F27 removed the wall fitting (`wall_fit.py`, and
`FloorPlanner` in `floor_plan.py`), so the code this issue is in no longer
exists. The map now draws every occupied cell as the map has it.
