# F08 — Frontier dots

**Priority**: Medium

**Date Created:** 2026-12-06

**Done:** yes

**Tasks File Created:** yes

**Tests Written:** yes

**Test Passing:** yes

**Description**: While the explorer is exploring, show **the frontiers it is
choosing between** as small dots on the map: the edges between known floor
and unknown space. A person watching sees why the robot heads where it does.

## What it shows

1. **Frontier dots**: one small dot per frontier point, in a colour of their
   own (amber suggested, echoing RViz's yellow), drawn under the trail, the
   route and the robot.

2. **Only while exploring**: the dots show while the explorer's `frontiers`
   marker is ADD. They clear when it is DELETE (the explorer has stopped
   exploring) or when no marker has arrived for a few seconds (explorer gone).

3. **A Key entry**, like the trail's, so the dots are explained.

## Source

- `/explore/markers` (`visualization_msgs/MarkerArray`), published by
  `dome_nav`'s `explorer_manager_node` at 1 Hz on every tick, whether or not
  anyone listens. **No new load on the Pi** beyond one more network copy.
- Only the marker with namespace `frontiers` (type POINTS, `map` frame) is
  used.

## Decisions

- **Left out**: the `blacklist` points and the explorer's `goal` sphere. The
  goal is already shown by F04's flag.
- **Fewer points than the explorer sends** if needed: the bridge may thin
  them so a large map doesn't flood the websocket. Settled in the tasks.
- **Look settled by mockup first**, from a real `/explore/markers` frame,
  before code (`.claude/process.md`).

## How to Demo

**Setup**: dome2 running with `dome_nav`'s explorer; `make view` on the VM;
the page open.

**Steps**:
1. Start exploring.
2. Watch the map while the robot explores.
3. Stop the explorer.

**Expected output**: while exploring, small amber dots line the edges of
the known map and move as the map grows; they match RViz's yellow frontier
points. When exploring stops they disappear within a few seconds. The Key
explains them.

## Process Gate

After creating this feature file and the corresponding task file, **stop and present the plan to the user**. Do not write any code or content until the user gives explicit approval to proceed.
