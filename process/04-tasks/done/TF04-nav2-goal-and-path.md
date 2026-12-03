# TF04 Nav2 goal and path, for Feature F04

**Date Created:** 2026-12-02

For each task step, add a test when feasible. If not feasible, note why.

**Shape**: a small pure class, `nav_state.py`, turns the three Nav2 and
explorer inputs (feedback was dropped) into one `nav` message for the page.
The bridge subscribes and feeds it; the page draws the flag and path and
shows the status line. The rules (what counts as active, when to clear, how
much path to send) live in the pure class, so they can be tested without ROS
or a browser.

## Status

| Step | Title | Status |
|---|---|---|
| TF04.0 | Confirm the topics and record a bag | done (2026-12-02) |
| TF04.1 | Nav state, as a pure class | done (2026-12-02) |
| TF04.2 | Wire it into view state and run start | done (2026-12-02) |
| TF04.3 | The bridge subscribes | done (2026-12-02) |
| TF04.4 | The page draws the goal and the path | done (2026-12-02) |
| TF04.5 | The status line | done (2026-12-02) |
| TF04.6 | Write the remaining tests | done (2026-12-02) |
| TF04.7 | Live check with the robot | done (2026-12-03) |

## TF04.0 — Confirm the topics and record a bag

**Result**: done 2026-12-02. Findings below; the replay bag is `wed03`.

### Found so far

- **`/plan`** (`nav_msgs/Path`), reliable, volatile, **two publishers**:
  `planner_server` and `route_server`. RViz subscribes to it.
- Also present: `/plan_smoothed` (`smoother_server`), `/unsmoothed_plan`,
  `/controller_server/transformed_global_plan`. F04 keeps to `/plan`.
- **`/navigate_to_pose/_action/status`**: reliable, **transient local**,
  from `bt_navigator`. A late subscriber gets the last list at once; the
  newest entry read `status: 6` (aborted).
- **`/navigate_to_pose/_action/feedback`**: reliable, volatile, from
  `bt_navigator`.
- **`/navigate_through_poses`** also exists (`waypoint_follower` uses it).
  Out of F04 unless TF04.0 shows `dome_mission` or the explorer driving
  through it.
- **`/explore/status` was absent**: the explorer was not running.

### With a goal active (2026-12-02)

- **`/plan` is in `map`**; one plan had 18 poses for a goal about 1 m
  away. Small, but thinning still matters for long goals.
- **Feedback** carries `current_pose` (in `map`), `navigation_time`,
  `estimated_time_remaining`, `number_of_recoveries`, `distance_remaining`,
  as F04 assumed.
- **`ros2 topic echo` of feedback reported "A message was lost!!!" eight
  times** before the first one got through, over Wi-Fi. The status line must
  cope with gaps: show the last values, never treat a gap as an ending.
- **The status list holds several goals**: one read showed a cancelled
  (`5`) and an executing (`2`) goal together, so "newest by stamp" (TF04.3)
  is needed. Shortly after, only one entry was left, a cancelled one, so
  **ended goals drop off the list**. The page must catch an ending when it
  happens; a page opened later sees no outcome, which is fine.

### From the first `nav01` (2026-12-02, 161 s, four goals, all arrived)

- **`/plan` replans at 1 Hz**, always in `map`, and stops about a second
  before the goal ends. No plan is published between goals.
- **Each plan starts at the robot**, so it shrinks as the robot drives.
  Largest plan: 62 poses for about 3 m. Thinning (TF04.1) is cheap insurance
  at these sizes; keep it simple.
- **The last pose is steady per goal** (to 1 cm), so taking the goal from it
  works.
- No sign of `route_server` publishing: every plan fits one goal.
- **The bag missed the action topics.** This `ros2 bag` (kilted) drops
  `_action` topics given by name, even with `--include-hidden-topics`
  ("Actions: 0"); actions need `--actions /navigate_to_pose`. `/explore/status`,
  `/semantic/targets` and battery were absent because nothing published them.

### From `nav02` (2026-12-02, 439 s, 20 goals, mostly the explorer's)

`nav02` holds **only the two action topics**: `--actions` takes a list, so
it swallowed the topic names after it. Put `--actions /navigate_to_pose`
last.

- **Feedback arrives at 100 Hz** per goal. The bridge must throttle it
  before the page, and should subscribe **best effort** (as RViz does), so
  the Pi is not asked to deliver 100 Hz reliably over Wi-Fi.
- **`distance_remaining` is 0 when unknown**: in the first ~0.1 s of a goal,
  and throughout recoveries. Treat 0 as "no figure", not "arrived".
- **`estimated_time_remaining` is too noisy to show**: within one goal it
  read 25, 16, 69, 346, 70, 309, 159, 0 s from one second to the next, and is
  0 often.
- **The explorer preempts its own goals**: a new goal arrives while the old
  one is still executing, and the old one then ends **aborted (6)**, the same
  code as a real failure. Only an abort with no newer goal running is a real
  "Gave up".
- **Real failures happen**: one goal aborted after 16 recoveries.
- **Ended goals stay in the status list** for up to about 8 s, next to the
  new one, so "newest by stamp" (TF04.3) is needed.
- Statuses seen: executing (2), succeeded (4), aborted (6). No cancel
  (5) in this run.

### From `nav03` (2026-12-02, 52 s)

- **`/explore/status` is JSON, about 1 Hz**, with `state` (`IDLE`, then
  `EXPL` once the explore goal arrived), `reached`, `failed`, and while
  exploring `goal_num`, `blacklisted`, `no_frontier_ticks`. With a goal it
  adds `goal_xy`, `dist_m`, `elapsed_s` (`explorer_manager_node.py`).
  **`state == "EXPL"` is all F04 needs.**
- The explorer reached `EXPL` but sent no Nav2 goal in the 28 s recorded,
  so `/plan` and the action topics have 0 messages. `/map` and `/odom` also
  recorded 0 (they had thousands in `nav01`); not explained.

### From `wed03` (2026-12-02, 495 s, the explorer driving)

The combined bag for TF04.4 and TF04.5, in `~/.dome/bags/wed03`.

- Explorer `IDLE` → `EXPL` at 14 s → **`DONE`** at 392 s.
- **33 goals: 28 succeeded, 5 cancelled.** Here the explorer ended goals
  early by **cancelling (5)**, where in `nav02` they ended aborted (6). So
  the rule is general: **any non-success ending with a newer goal running is
  the explorer moving on**, shown as neither "Gave up" nor "Cancelled".
- 339 plans, `map -> odom` present in `/tf`.
- **`/map` and `/scan` are missing**, though both were on the command line;
  not explained. Replayed, the page will show robot, trail, path and goal
  without the floor plan, enough for the TF04.4 and TF04.5 checks.

**Description**: The inputs in F04 come from reading `dome_nav`, not from the
robot. During a live Nav2 run, on the VM:

- `ros2 topic list` and `ros2 topic info -v` for the four topics: confirm
  names, types and **QoS** (the action status topic is normally transient
  local).
- `ros2 topic echo --once` each: check `/plan`'s `header.frame_id` is `map`,
  how often it replans, how many poses a plan has, and the explorer's status
  JSON keys and states.
- Check whether `dome_mission` or the explorer uses `navigate_to_pose` only,
  or `navigate_through_poses` too.
- Record a bag with the usual topics plus the four inputs, driving to at
  least one goal and running the explorer briefly, in `~/.dome/bags/`
  (never `git add` it).

Record the findings here and correct F04 and `spec.md` if anything differs.

*Test*: none. It's a check against the robot; the bag is what later steps
test against.

## TF04.1 — Nav state, as a pure class

**Result**: done 2026-12-02. 17 tests in `test_nav_state.py`; 164 in all
pass, `ruff` clean.

### What was done, and where it differs from the plan

- **`on_status(goals, now_s)` takes the whole status list** as `GoalData`
  (id, stamp, state) and uses only the newest goal. Preemption then needs no
  special case: the old goal's ending is never the newest.
- **An ending is shown only if that goal was seen running**, so a bridge
  started after a goal ended does not announce a stale "Arrived".
- **`tick(now_s)` clears the outcome** after `OUTCOME_SHOW_S` (5 s), so the
  page needs no timer and a page opening later doesn't see an old one.
- **Own `thin_path`**, not `run_history`'s `History`: that drops a final
  point too close to the last kept one, which here is the goal.
- **Every method takes `now_s` last and returns a list**, as `ViewState`'s
  do, so the bridge can `feed` `view.nav` directly (changed in TF04.2).
  `message()` doubles as the snapshot.

**Description**: `dome_viz/nav_state.py`, no ROS imports, in the style of
`view_state.py`. Inputs arrive as plain values, the bridge converting them:

- `on_plan(points_in_map, now_s)`: the path, **thinned** to points at least
  ~10 cm apart (reusing `run_history`'s thinning) so a long plan stays small
  on the websocket. The goal is its last point.
- ~~`on_feedback`~~: dropped 2026-12-02 (user's call, no extra load on the
  Pi). The distance left is the plan's length.
- `on_status(state, now_s)`: one of active, succeeded, aborted, cancelled.
- `on_explore(state, now_s)`: the explorer's state.

Each returns the `nav` message to broadcast, or None if nothing changed:
`{"type": "nav", "is_active", "goal": [x, y] | None, "path": [...],
"distance_m", "outcome", "is_exploring"}`.

Rules:

- **Cleared when the goal ends**: on succeeded, aborted or cancelled, the
  path and goal go, and `outcome` is set so the page can say "Arrived" or
  "Gave up" for a few seconds.
- **An abort or cancel with a newer goal running is not an ending**: the
  explorer preempts its own goals both ways (TF04.0). It just moves on to the
  new goal.
- **A path arriving with no active goal is ignored**, so a stray `/plan` (for
  example from `ComputePathToPose`, which the explorer also calls) does not
  draw a route the robot isn't following.
- **`snapshot()`** for a page that opens mid-goal.

*Test*: `test_nav_state.py`: thinning; goal is the last point; distance
is the plan's length; each ending clears and sets the
outcome; a preempted abort or cancel shows no outcome; a path with no active goal
is ignored; snapshot mid-goal; exploring on and off.

## TF04.2 — Wire it into view state and run start

**Result**: done 2026-12-02. 168 tests pass, `ruff` clean.

- `ViewState.nav` is a `NavState`; a new run replaces it and sends its empty
  message. The snapshot carries `nav`, and `tick` passes on `nav.tick`.
- No forwarding methods: the bridge will feed `view.nav` directly, so Nav2
  never calls `heard`.
- Tests: snapshot order, a goal in the snapshot, a new run clears it, nav
  alone leaves the status `not_connected` and starts no run, `tick` clears an
  outcome.

**Description**: `ViewState` holds a `NavState`, resets it on a new run, and
includes it in `snapshot`. **Nav2 sources are not added to `SOURCES`** and do
not call `heard`, so they never affect "connected" or start a run (F04,
Decisions taken).

*Test*: `test_view_state.py`: the snapshot carries `nav`; a new run clears
it; nav messages alone do not make the status "live" or start a run.

## TF04.3 — The bridge subscribes

**Result**: done 2026-12-02. 185 tests pass, `ruff` clean.

- **Converters in a new `nav_inputs.py`**, not `bridge_node.py` (already
  439 lines, now 497 with the subscriptions). Accepted, executing and
  canceling count as active; STATUS_UNKNOWN entries are left out.
- The status subscription is reliable and transient local. (A best-effort
  feedback subscription was added, then dropped the same day: see TF04.1.)
  A plan outside `map` or bad explorer JSON is logged once and
  dropped.
- `package.xml` gains `nav2_msgs`, `action_msgs`, `std_msgs`.
- Tests: `test_nav_inputs.py` (13) and two in `test_bridge_node.py`.
- **Run over all of `wed03`'s Nav2 messages**: no errors, no plan refused,
  339 plans passed on, at most 98 points after thinning; 28 "arrived" and
  **5 "cancelled"**. The explorer cancels its goal about 1.1 s *before*
  sending the next, so the newest-goal rule does not hide those cancels.
  **User's call: a cancel never shows an outcome**; it still clears the
  route. Re-run over `wed03`: 28 "arrived", nothing else.

**Description**: In `bridge_node.py`, subscribe to the four topics with the
QoS found in TF04.0, convert each message to plain values and `feed` the
nav state.

- `/plan` poses are taken as `map` coordinates, as TF04.0 confirms; a plan
  in any other frame is logged once and dropped, not transformed by guess.
- The action status array may hold several goals: use the newest by stamp,
  and pass whether a newer goal is executing.
- **No feedback subscription**: it would make the Pi send 100 Hz over
  Wi-Fi.
- `/explore/status` is JSON; a message that fails to parse is logged and
  skipped.

*Test*: the converters are module-level functions, tested in
`test_bridge_node.py` with hand-built messages: frame check, newest goal
chosen, bad JSON skipped. The subscriptions themselves are checked against
`wed03` in TF04.4 and live in TF04.7.

## TF04.4 — The page draws the goal and the path

**Result**: done 2026-12-02. The user checked it on a `wed03` replay:
route and flag show, follow replans, clear between goals, and turn with
Square up. (A first look showed nothing; the bridge was sending the route,
so most likely a page loaded before the rebuild.)

- **`static/nav.js`**: fills `handlers.nav` and draws through a new
  `onDrawRoute` hook, called between the trail and the robot. `app.js` only
  gained the hook, `ctx` and `handlers` on `window.domeViz`, and `world.nav`.
- **Dashed line in the robot colour** (no new colour), flag upright on
  screen, hidden while the robot isn't connected.
- Key entry and `.k-route` / `.k-flag` styles; `layout.md` Map section.
- No JavaScript syntax check: `node` is not installed on the VM.

**Description**: In the page, a `nav` message handler; draw the path as a
thin dashed line and the goal as a small flag, both through `toScreen` so
Square up (F02) applies. The path is drawn under the robot and over the
trail.

- `app.js` is 592 lines and already has a chore to split it, so the nav
  drawing goes in a **new `static/nav.js`**, loaded the way `teleop.js` is.
- Add both to the Key (TF01.15).
- Update `process/02-doc/layout.md`'s Map section.

*Test*: manual, in a browser against `wed03` (no JS test toolchain, by
decision, TF01.7): flag and path appear with a goal, follow replans, clear
when it ends, rotate with Square up, and show in the Key.

## TF04.5 — The status line

**Result**: done 2026-12-02. The user checked it on a `wed03` replay,
after the feedback was dropped: hidden before the explorer starts,
"Exploring" with the goal line and distance updating, "Arrived" after each
goal, hidden once the robot is not connected.

- A **Navigation** panel at the **top** of the sidebar, rendered by
  `nav.js` (wrapping `onPanels`, as `teleop.js` does), hidden when there is
  nothing to say or the robot isn't connected.
- `layout.md`: sidebar order and a new *Navigation* section.

**Description**: In the sidebar, a one-line Nav status in plain words, hidden
while Nav2 is idle:

- active: "Heading to the goal · 2.3 m left", the distance left out until
  the first plan;
- ended: "Arrived" or "Gave up" for about 5 s, then hidden (a cancel shows
  nothing);
- exploring: "Exploring", with the current goal line under it.

Update `layout.md`'s sidebar order.

*Test*: manual, against `wed03`: each wording appears in its state and the
line hides when idle.

## TF04.6 — Write the remaining tests

**Result**: done 2026-12-02. 184 tests pass (`test_nav_state.py`,
`test_nav_inputs.py`, and the nav tests in `test_view_state.py` and
`test_bridge_node.py`), `ruff` clean on the changed files. Manual results
are recorded in TF04.4 and TF04.5.

**Description**: Make sure TF04.1 to TF04.3's tests exist and pass, `ruff` is
clean, and the manual checks from TF04.4 and TF04.5 are recorded here with
their results.

*Test*: this step is the tests.

## TF04.7 — Live check with the robot

**Result**: done 2026-12-03. The user ran every demo step live, robot on
`explore-split` (`d sl n`), viewer via `dome2`'s `remote.launch.py --options
viz`; all passed:

- **Before any goal**: no flag, path or Navigation panel.
- **RViz goal**: flag and dashed path appear, distance counts down,
  "Arrived", then both clear.
- **Explorer**, started with `ros2 action send_goal --feedback /explore_area
  dome_nav_msgs/action/ExploreArea "{map_name: ''}"`: "Exploring", each
  frontier goal shown as above.
- **SLAM only** (`--options "d sl"`, Nav2 off): the page is unchanged.

184 tests pass.

**Description**: F04's How to Demo, live: send a goal, watch it to the end,
run the explorer. Also confirm the page is unchanged on a plain SLAM run with
Nav2 off.

*Test*: manual, on the robot. Pass when every demo step reads as F04 says.
