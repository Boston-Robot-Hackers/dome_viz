# TF05 Function lights, for Feature F05

**Date Created:** 2026-12-02

For each task step, add a test when feasible. If not feasible, note why.

**Shape**: a small pure class, `function_lights.py`, takes each function's
evidence (an age, or a yes/no from the ROS graph) and keeps the three-state
rule (green, red after green, grey). `ViewState` holds it and sends a
`lights` message on `tick` and in the snapshot. The bridge supplies the two
kinds of evidence it does not already record: the `map -> odom` age and the
graph checks. The page draws the row in the top bar.

## Status

| Step | Title | Status |
|---|---|---|
| TF05.0 | Settle the evidence for two lights | done (2026-12-03) |
| TF05.1 | The lights, as a pure class | done (2026-12-03) |
| TF05.2 | Evidence and wiring | done (2026-12-03) |
| TF05.3 | The page | done (2026-12-03) |
| TF05.4 | Write the remaining tests | done (2026-12-03) |
| TF05.5 | Live check with the robot | done (2026-12-03) |

## TF05.0 — Settle the evidence for two lights

**Result**: done 2026-12-03. Read-only checks from the VM. Robot first on
drivers and SLAM only, then on `--preset "semantic explore"`, standing
still:

- **Object memory publishes steadily, not only on change**: 39 messages on
  `/semantic/targets` in 20 s (about 2 Hz, longest gap 0.5 s) with the robot
  standing still. So **its age works**: no graph check needed.
- **Graph names confirmed**: `/oak/detections` and
  `/navigate_to_pose/_action/status` each have 1 publisher while vision
  and Nav2 run. With them stopped, Nav2's status has 0 publishers and
  `/oak/detections` is not on the graph at all; both read as "none".
- **Explorer sends while idle**: 20 messages on `/explore/status` in 20 s
  (gaps 0.44–1.0 s) in state `IDLE`; 0 publishers once it is stopped.
- Method: `ros2 topic info` for publishers. For rates, a 20 s counting
  script, because `ros2 topic hz` lost its output when stopped by `timeout`.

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

**Result**: done 2026-12-03. 9 tests in `test_function_lights.py`; 194 in
all; `ruff` clean.

- **States are named by meaning**: `working`, `stopped`, `not_seen`. The
  page maps them to green, red and grey.
- **`update` takes no time**: the caller turns ages into yes/no, so the
  rule needs none.
- **Evidence must name every light, no others**, else `ValueError`. That
  catches a misspelt or forgotten light in TF05.2's wiring.
- Message: `{"type": "lights", "states": {light: state}}`, in `LIGHTS`
  order.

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

**Result**: done 2026-12-03. 205 tests pass (6 new in `test_view_state.py`,
5 in `test_bridge_node.py`); `ruff` clean.

- **All evidence is a time.** `ViewState.saw(name, now_s)` notes evidence
  that is not one of `SOURCES` (`localized`, `scan`, `explore`, `nav2`,
  `vision`) in `saw_s`, apart from `heard_s`, so it never counts towards
  "connected" or starts a run. A light is working while its evidence is
  under QUIET_S old (`LIGHT_EVIDENCE`). **No `link` light** (user,
  2026-12-03): it repeated the status line's "connected".
- **Graph lights use the same rule**: the bridge calls `saw` on each 1 s
  tick while the topic has a publisher, so the light turns red QUIET_S after
  the publisher goes.
- **Lidar is the raw `/scan` arrival**, not the TF-placed scan, so a dead
  SLAM does not also turn the lidar red.
- **Localized is a fresh real `map -> odom`**; `odom` standing in before
  the first map does not count. **Renamed from "SLAM"** (user, 2026-12-03):
  SLAM, AMCL or slam_toolbox localization all publish that transform.
- `view_state.py` is now 320 lines; added to the split chore.

**Description**:

- **`ViewState`** holds the lights, replaces them on a new run, puts them
  in the snapshot, and on `tick` builds the evidence from what it already
  knows: source ages for base (`odom`), lidar (`laser`), battery, object
  memory (or the graph, per TF05.0), and the explore-status age from
  `NavState`.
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

**Result**: done 2026-12-03, approved by the user in the browser.

- **New `static/lights.js`**, loaded after `nav.js`, fills `handlers.lights`
  and wraps `onPanels`; the row sits in the top bar just left of the status
  line, hidden until the first message.
- **Eight lights**: "Link" was dropped (user, 2026-12-03) as a repeat of
  the status line. A stopped light's name turns red too, not only its dot.
- `app.css` styles; `layout.md` top bar and Status sections.
- No JavaScript syntax check: `node` is not installed on the VM.

**Description**: In the top bar, beside the status line: one dot per light
with a short name ("Base", "Lidar", "Localized", "Nav2", "Explore",
"Vision", "Objects", "Battery"), green, red or grey, using the existing
`--ok` and `--bad` colours and a muted grey. A tooltip gives the plain-words
state ("Lidar · stopped"). Below 760 px only the dots show. Hidden until the
first `lights` message.

Update `process/02-doc/layout.md`'s top bar and Status sections.

*Test*: manual, in a browser (no JS test toolchain, by decision, TF01.7):
on a `wed03` replay the recorded functions go green and the rest stay grey;
when the bag ends they turn red.

## TF05.4 — Write the remaining tests

**Result**: done 2026-12-03. 205 tests pass: `test_function_lights.py`
(9), and the lights tests in `test_view_state.py` (6) and
`test_bridge_node.py` (5); `ruff` clean on the changed files. Manual
results are in TF05.3, and TF05.5 for the live run.

**Description**: Make sure TF05.1 and TF05.2's tests exist and pass, `ruff`
is clean, and the manual checks are recorded here with their results.

*Test*: this step is the tests.

## TF05.5 — Live check with the robot

**Result**: done 2026-12-03. **Passed on the robot**, reported by the user:
the light check and the Pi CPU comparison. The CPU figures were not recorded.

**Description**: F05's How to Demo, live: stop and restart one function
(the explorer is the easiest) and watch its light. Take the Pi's CPU with
`top` with the viewer stopped and running, to confirm the lights add
nothing.

*Test*: manual, on the robot.
