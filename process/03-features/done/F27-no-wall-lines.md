# F27 — The map shows the map's own cells: no wall lines, no sorting, no Square up

**Priority**: not set (the user's call)

**Date Created:** 2026-12-29

**Done:** yes

**Tasks File Created:** yes

**Tests Written:** yes

**Test Passing:** yes

**Description**: The dots on the map are the occupied cells of the robot's
map, as the map has them, and the view no longer turns to square the room up.
Settled with the user in three steps on 2026-12-29:

- *"Remove the wall lines feature. It is not really useful, mostly
  distracting."*
- *"The dots on the map should strictly correspond to the map. And we don't
  need the straighten up command."*
- *"x up and y left."*

## What the map shows now

- **Every occupied cell, one dot each**, one colour and one size. A cell is
  occupied when the map's value for it is above 65 %.
- **Nothing is dropped.** Groups under four cells, cleaned away before, are
  drawn.
- **A fixed view: the map's x points up the screen, y to the left**, which is
  ROS's forward and left. It is a quarter turn from the old unsquared view
  (x right, y up), and not mirrored.

## What is removed

- The yellow wall lines, the **Wall lines** button and the Key's line.
- The split into wall points and clutter, and the Key's clutter entry.
- **Square up**: the button, the turn and the saved setting.
- `wall_fit.py`, the `FloorPlanner` class with its "steady walls" rules, and
  their tests. `floor_plan.py` is now a threshold and a list of cells.
- From the `floor_plan` page message: `walls`, `wall_cells`, `clutter` and
  `angle_rad`. It gains `occupied`.

## What stays

- **The floor is still smoothed.** The page blurs the floor's edge, and an
  unknown cell with three or four free neighbours is shown as floor. That is
  the background, not the dots.

## What it changes elsewhere

- **F11** and **F18** are superseded and moved to `deferred/`. F18's blue
  frontiers stay.
- **I06** and **I07** are closed as moot: their code is gone.
- **The floor plan explainer** in `process/06-algorithms/` describes the
  removed fitting and is stale, as is the literate doc for `floor_plan`.

## How to Demo

**Setup**: `colcon build --packages-select dome_viz`, then a replay
(`ROS_DOMAIN_ID=77 make replay BAG=~/.dome/bags/f22a`) and a hard reload.

**Steps**:
1. Look at the map's dots in both themes, and at the origin's x and y arrows.
2. Look at the view buttons and open the Key.
3. With teleop on in the simulator, click **Go to** and a point on the map.

**Expected output**: dots where the map has occupied cells, none yellow or
grey; x up and y left; no **Wall lines** or **Square up** button; one Key
entry for occupied cells; the goal lands where it was clicked.

## Process Gate

The user asked for this and settled its scope on 2026-12-29, before these
files were written.
