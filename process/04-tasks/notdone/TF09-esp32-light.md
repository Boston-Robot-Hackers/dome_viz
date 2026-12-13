# TF09 A light for the ESP32, for Feature F09

**Date Created:** 2026-12-06

Each step says what its test will check, or why there is none. The tests
are written once, in TF09.5, after the behaviour has settled.

**Shape**: F05's machinery already does most of it. `function_lights` holds
the lights and their three states, `view_state.LIGHT_EVIDENCE` names each
light's evidence, and the bridge notes graph evidence with `view.saw` on a
timer (as it does for Nav2 and vision). F09 adds one light, one piece of
evidence and one graph check.

## Status

| Step | Title | Status |
|---|---|---|
| TF09.0 | Read the node's name and what the graph shows | partly done (2026-12-12): name `/gendrv`, topics and rates read; unplug and agent-stop timings need the user |
| TF09.1 | Settle how the light is judged, and its label | settled 2026-12-12 by the user: **option A** (node `/gendrv` on the graph), label `ESP32`, just before *Base*; A still depends on TF09.0's unplug timing |
| TF09.2 | The light and its evidence | done (2026-12-13) |
| TF09.3 | The bridge checks the graph | done (2026-12-13), option A; **rests on TF09.0's unmeasured unplug timing** |
| TF09.4 | The page shows the light | code done (2026-12-13); the row checked offline in Firefox, not on the live page (TF09.6) |
| TF09.5 | Write the tests | done (2026-12-13): full suite, 290 passed on the VM |
| TF09.6 | Live check with the robot | not done |

**Outstanding: the unplug timing.** Option A was built before anyone measured
how long `/gendrv` stays on the graph after the ESP32 is unplugged (TF09.0).
The light turns red that long **plus `QUIET_S` (5 s)** after the unplug. If the
node lingers much past 10 s, A is the wrong test. Option B then replaces the
two-line check in `bridge_node.push_tick` with a subscription, and the spec's
no-subscription line changes first; the light, its label and its place stay.

## TF09.0 — Read the node's name and what the graph shows

**Description**: On the robot with base healthy, record the ESP32's node
name as `ros2 node list` gives it on the Pi and on the VM, and how long it
takes to leave the VM's graph after the ESP32 is unplugged and after the
micro-ROS agent is stopped. Also record which lights the page shows in each
case, *Driving base* above all.

**Test**: none; a measurement. Findings go in `results/TF09-results.md`.

**Progress 2026-12-12**: the no-hands part is recorded there; the unplug and
agent-stop timings are not done.

## TF09.1 — Settle how the light is judged, and its label

**Description**: With TF09.0's findings, the user chooses option A (node on
the graph) or B (messages arriving) from F09, and the light's label and its
place in the row. If B, change the spec's no-subscription line first. A
mockup of the row with the new light, changed until settled.

**Test**: none; a decision.

## TF09.2 — The light and its evidence

**Description**: Add the light to `function_lights` and its entry to
`view_state.LIGHT_EVIDENCE`. The node's name is a named constant.

**Test will check**: the light is grey before any evidence, green while the
evidence is fresh, red once it was green and the evidence is older than
`QUIET_S`; a new run starts it grey; the page message carries it.

## TF09.3 — The bridge checks the graph

**Description**: Option A: on the timer that already checks graph
publishers, note the evidence when the node's name is in the graph's node
list. Option B instead: one subscription, noting the evidence on each
message. Neither when `sim_time` is on and the bag has no such node: the
light stays grey.

**Test will check**: the pure part, a function from a list of node names to
"present" (exact name, namespace handled, an unknown-name entry does not
count). The timer itself is checked live in TF09.6.

## TF09.4 — The page shows the light

**Description**: The row draws the new light with its label and tooltip, as
settled in TF09.1.

**Test**: none automated; the page has no browser tests. Checked by eye in
TF09.6.

## TF09.5 — Write the tests

**Description**: Write the tests named in TF09.2 and TF09.3, in
`test_function_lights`, `test_view_state` and the bridge's pure-helper
tests.

**Test**: the full suite passes.

## TF09.6 — Live check with the robot

**Description**: Run F09's demo: green with base up, red after the ESP32 is
unplugged, green after it returns, grey on a page opened with no base.

**Test**: none automated; needs the robot. Result goes in
`results/TF09-results.md`.
