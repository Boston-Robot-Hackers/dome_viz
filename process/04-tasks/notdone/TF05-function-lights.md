# TF05 Function lights, for Feature F05

**Date Created:** 2026-12-02

For each task step, add a test when feasible. If not feasible, note why.

**Shape**: a small pure class, `function_lights.py`, takes each function's
evidence (an age, or a yes/no from the ROS graph) and keeps the three-state
rule (green, red after green, grey). `ViewState` holds it and sends a
`lights` message on `tick` and in the snapshot. The bridge supplies the two
kinds of evidence it does not already record: the `map -> odom` age and the
graph checks. The page draws the row in the top bar.

## TF05.0 — Settle the evidence for two lights

**Status**: not done.

**Description**: Read-only checks on the live robot, from the VM:

- **Object memory**: how often `/semantic/targets` publishes. If only on
  change, its age cannot tell "working" from "nothing new": use the graph
  (a publisher exists) instead.
- **Graph names**: confirm `ros2 topic info` shows a publisher on
  `/oak/detections` while vision runs, and on
  `/navigate_to_pose/_action/status` while Nav2 runs, and none when they
  are stopped.
- Confirm the explorer sends `/explore/status` while idle as well (seen at
  about 1 Hz in `nav03`).

Record the findings here and correct F05 if anything differs.

*Test*: none. It's a check against the robot.

## TF05.1 — The lights, as a pure class

**Status**: not done.

**Description**: `dome_viz/function_lights.py`, no ROS imports.

- `update(evidence, now_s)`: `evidence` maps each light to whether it is
  working now. The ages are turned into yes/no by the caller against
  QUIET_S (5 s), so the rule here is only the three states.
- A light is **green** while working, **red** once it has been green this
  run and is not, **grey** if never green this run.
- Returns the `lights` message when any light changes, else nothing;
  `message()` for the snapshot.

*Test*: `test_function_lights.py`: grey to green; green to red; red back to
green; a light never green stays grey; no message without a change.

## TF05.2 — Evidence and wiring

**Status**: not done.

**Description**:

- **`ViewState`** holds the lights, replaces them on a new run, puts them
  in the snapshot, and on `tick` builds the evidence from what it already
  knows: source ages for base (`odom`), lidar (`laser`), battery, object
  memory (or the graph, per TF05.0), the explore-status age from `NavState`,
  and the robot link from `status`.
- **The bridge** records when `map -> odom` was last found fresh (it already
  looks it up 10 times a second) and, on the 1 s tick, asks the graph
  (`count_publishers`) for the Nav2 status topic and `/oak/detections`. No
  subscription is added.
- In replay, `rosbag2_player` is the graph's publisher, so a light shows
  what the bag recorded. That is the honest answer for a replay.

*Test*: `test_view_state.py` for the evidence built on `tick` and the run
reset; `test_bridge_node.py` for the graph check and the `map -> odom` age,
with the graph query patched.

## TF05.3 — The page

**Status**: not done.

**Description**: In the top bar, beside the status line: one dot per light
with a short name ("Link", "Base", "Lidar", "SLAM", "Nav2", "Explore",
"Vision", "Objects", "Battery"), green, red or grey, using the existing
`--ok` and `--bad` colours and a muted grey. A tooltip gives the plain-words
state ("Lidar · stopped"). Below 760 px only the dots show. Hidden until the
first `lights` message.

Update `process/02-doc/layout.md`'s top bar and Status sections.

*Test*: manual, in a browser (no JS test toolchain, by decision, TF01.7):
on a `wed03` replay the recorded functions go green and the rest stay grey;
when the bag ends they turn red.

## TF05.4 — Write the remaining tests

**Status**: not done.

**Description**: Make sure TF05.1 and TF05.2's tests exist and pass, `ruff`
is clean, and the manual checks are recorded here with their results.

*Test*: this step is the tests.

## TF05.5 — Live check with the robot

**Status**: not done.

**Description**: F05's How to Demo, live: stop and restart one function
(the explorer is the easiest) and watch its light. Take the Pi's CPU with
`top` with the viewer stopped and running, to confirm the lights add
nothing.

*Test*: manual, on the robot.
