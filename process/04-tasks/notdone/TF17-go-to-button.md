# TF17 A Go to button: click the map, the robot drives there, for Feature F17

**Date Created:** 2026-12-14

## Status

| Step | Title | Status |
|---|---|---|
| TF17.0 | Settle the button on a mockup | done (2026-12-14), approved by the user as it is |
| TF17.1 | Check Nav2's side in the simulator | done (2026-12-14) |
| TF17.2 | The bridge sends the goal | done (2026-12-14) |
| TF17.3 | A stop cancels the goal | done (2026-12-14) |
| TF17.4 | The button on the page | done (2026-12-14) |
| TF17.5 | Layout and spec | done (2026-12-14) |
| TF17.6 | Write the tests | done (2026-12-14): full suite, 388 passed on the VM |
| TF17.7 | Check in the simulator, then with the robot | simulator done (2026-12-14); **robot not done** |

## TF17.0 — Settle the button on a mockup

**Description**: `~/mockups/go_to_button.html`, on a real map: the button, the
crosshair, the hint, and the greyed state. The route in it is made up. No test: the
user judges it.

## TF17.1 — Check Nav2's side in the simulator

**Description**: before any code, by hand on the sim's own ROS domain:

- `bt_navigator` drives to a pose published on `/goal_pose`. *So far only read: the
  installed library contains that topic name.*
- A `CancelGoal` call with an all-zero id and stamp cancels a goal that came from
  `/goal_pose`.
- After a stop, the cancel and a release, nothing moves.
- A zero stamp on the goal is accepted, so the VM's and the Pi's clocks need not agree.

No automatic test: it is a finding about Nav2. The result decides TF17.3.

**Result** (2026-12-14, `house` world, ROS domain 42): all four hold. After a stop
and a release **without** the cancel the robot drove on 0.34 m; **with** it, 0.00 m in
6 s. A headless `vm_sim.launch.py` needs a pseudo-terminal (`script -qfc`): with
plain redirected output the launcher shut itself down before Nav2 was up.

## TF17.2 — The bridge sends the goal

**Description**: `web_server.py` accepts `{"type": "goto", "x": n, "y": n}` only
when given a handler, as for `drive`; both must be finite numbers.
`GoTo` (`go_to.py`, its own file) keeps the point under the lock and publishes it from its timer,
never from the server's thread. The heading is worked out from the robot's last
position in `map`. Refused while stopped, or before a map and a position.

**Test**: the published pose, frame and heading; refusals; teleop off and replay
have no publisher.

## TF17.3 — A stop cancels the goal

**Description**: when `/stop` is heard true, from anyone, and this viewer has sent a
goal not yet cancelled, call the cancel service without waiting for it. Repeat at each
`/stop` heard, about once a second, until Nav2 says it cancelled something, so a
lost cancel is made good. Warn if the service is not there.
**Known limit**: a viewer restarted mid-trip has forgotten that it sent the goal,
so a stop then holds the wheels but does not cancel. The explorer's goals are left alone when this viewer has sent none.

**Test**: one cancel per stop; none when no goal was sent; a missing service warns
and the stop still goes out.

## TF17.4 — The button on the page

**Description**: `static/goto.js`, the button in `index.html`, and the crosshair in
`app.css`, as settled in TF17.0. It uses `toWorld`, so *Square up* and zoom
apply. While it is on, a click on an object's pin is a goal and does not select it.

**Test**: none automatic, the page has no browser tests; by hand in TF17.7.

## TF17.5 — Layout and spec

**Description**: `layout.md` describes the button; "planned" comes out of `spec.md`
and `CLAUDE.md`, and `README.md` names the button. No test: documents.

## TF17.6 — Write the tests

**Description**: the tests named in TF17.2 and TF17.3, and one end to end from a
page's message to `/goal_pose`, on the tests' own ROS domain. If that domain does
not already cover `/goal_pose`, stop and fix that first.

## TF17.7 — Check in the simulator, then with the robot

**Description**: the feature's demo, first in Gazebo, then on the robot. No test: it
needs them running.

**Simulator result** (2026-12-14): the real viewer on port 8099, driven by the page's own
messages. Goals drove and ended "arrived"; Stop halted the robot and cancelled; a goal
while stopped was refused; after Release it moved 0.00 m in 8 s; a new goal then
drove. It stops about 0.5 m short there, the explorer's tolerance, which the sim
uses; `dm slam` and `dm nav2` use 0.25 m. The button itself was clicked in headless
Firefox: one press sent one goal, at the clicked point; greyed while stopped,
hidden with teleop off.
