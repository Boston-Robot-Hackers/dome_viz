# F12 — Show the local costmap on the map

**Status: approved by the user 2026-12-14; built 2026-12-14; closed 2026-12-16.**

**Priority**: not set (the user's call)

**Date Created:** 2026-12-14

**Done:** yes

**Tasks File Created:** yes

**Tests Written:** yes

**Test Passing:** yes

**Description**: Draw Nav2's short-range (local) costmap on the map, so a
person sees the obstacles the robot is steering around, including the low
objects the lidar cannot see. Asked for by the user on 2026-12-14.

## Source

- `/local_costmap/costmap` (`nav_msgs/OccupancyGrid`), 3 m by 3 m, 5 cm cells,
  60 by 60, frame `odom`, a rolling window that follows the robot, published
  at about 1.7 Hz.
- The cells are in `odom`, not `map`: the bridge turns the window into `map`
  with the `map -> odom` it already looks up for the trail.
- The bridge subscribes all the time, like the explorer's markers (6 KB/s from the
  robot); the page's **Costmap** button only shows or hides the cells.

## Proposed behaviour

- One toggle, **Local costmap**, off by default.
- **Settled by the user, 2026-12-14: only the blocked cells, no coloured margins.**
  Lethal cells (cost 100) in the page's `--bad` red at about 60 percent. No
  inflation (it covered about 3000 of the 3600 cells on low7).
- Drawn above the floor and walls and under the trail and the robot.
- A Key entry. Cleared, like the frontier dots, when no costmap has arrived for a
  few seconds.

## Measured cost (low7, 2026-12-14)

- 3704 bytes a message, about 6 KB/s on the network. Nothing else is needed.
- Cells to send: lethal only 388 on average (largest 651).

## Not included

- The global costmap (48 KB a message, 0.6 Hz; much larger, a different purpose).
- Editing or sending anything to Nav2.

## How to Demo

**Setup**: replay of low7, or the robot while Nav2 runs.

**Steps**:
1. Turn the layer on.
2. Drive past a can and a block of wood that the lidar does not show.

**Expected output**: red cells appear around the can and the block and move with
the robot.

## Process Gate

After creating this feature file and the corresponding task file, **stop and
present the plan to the user**. Do not write any code or content until the user
gives explicit approval to proceed.
