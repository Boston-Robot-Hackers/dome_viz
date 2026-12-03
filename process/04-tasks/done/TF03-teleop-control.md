# TF03 Teleop control, for Feature F03

**Date Created:** 2026-11-30

For each task step, add a test when feasible. If not feasible, note why.

**Shape**: the page sends a *direction* over the websocket it already has;
the web server passes it to the bridge; a small pure class decides what
velocity to publish and when to stop; the bridge publishes it on `/cmd_vel`.
The safety rules live in that one class, so they can be tested without ROS or
a browser.

## Status

| Step | Title | Status |
|---|---|---|
| TF03.0 | Bring the docs in line | done (2026-11-30) |
| TF03.1 | The drive rules, as a pure class | done (2026-11-30) |
| TF03.2 | The web server accepts drive messages | done (2026-11-30) |
| TF03.3 | The bridge publishes `/cmd_vel` | done (2026-11-30) |
| TF03.4 | The `teleop` launch argument | done (2026-11-30) |
| TF03.5 | The Drive panel on the page | done (2026-11-30) |
| TF03.6 | Write the remaining tests | done (2026-11-30) |
| TF03.7 | Live check with the robot | done (2026-11-30) |

## TF03.0 — Bring the docs in line

### What was done

- `layout.md` has the panel in the sidebar order and a new *Drive* section.
- **Below 760 px the panel is hidden** with the rest of the sidebar (the
  recommendation; the user did not ask for a floating panel).
- F01's two "read-only" lines point at F03.
- `README.md` (with a new usage section), `setup.py`, `package.xml`,
  `dome_viz/__init__.py` and `CLAUDE.md` no longer say plain "read-only".

**Description**: The rest of the docs still say the page never commands the
robot.

- `process/02-doc/layout.md`: add the Drive panel to "Sidebar, top to
  bottom", and say what it does **below 760 px**, where the sidebar gives way
  to floating panels. Recommendation to put to the user: **hide it on narrow
  screens** for now.
- `F01-live-map-view.md`: its "Read-only" and "Not in scope: teleop" lines
  get a pointer to F03.
- `README.md`, `setup.py`, `package.xml`: descriptions that say "read-only".
- `CLAUDE.md`: its one-line summary of the app.

*Test*: none. Docs only.

## TF03.1 — The drive rules, as a pure class

### What was done

- **`dome_viz/teleop.py`**: `Teleop`, `DriveLimits`, `Direction`, `Velocity`
  and `direction_of`.
- **The bridge asks `Teleop.due()` on a timer** and publishes what it
  returns: the held velocity every call, one zero to stop, otherwise nothing.
  So a held arrow is republished at the timer's rate, not once per page
  message.
- **Time is the monotonic clock**, not ROS time: a stopped `/clock` (I02)
  must not hold off stop-on-silence.
- **Tests**: `test/test_teleop.py`, 20 cases.

**Description**: A new module, `dome_viz/teleop.py`, with no ROS imports.
Given drive messages and the time, it says what to publish.

- **Scales and clamps**: a direction of `linear` and `angular`, each from -1
  to 1, becomes a velocity at the configured limits. Out-of-range input is
  clamped; anything that is not a finite number is rejected.
- **Stop on release**: a zero direction yields one zero velocity, then
  nothing.
- **Stop on silence**: with no message for 0.5 s while moving, it yields one
  zero velocity, then nothing.
- **Stop on disconnect**: told that the driving page has gone, it yields the
  zero.
- **One driver at a time**: while one page is driving, messages from another
  are ignored.
- **Nothing at rest**: it never yields a velocity when nobody is holding.

*Test*: `test/test_teleop.py`, one test per rule above.

## TF03.2 — The web server accepts drive messages

### What was done

- `WebServer` takes an optional **`on_drive(page, direction)`**. It is called
  with `direction=None` when a page closes, so one callback covers both.
- Without `on_drive` the server does not know the `drive` type at all.
- **Tests** in `test/test_web_server.py`:
  - `test_a_drive_message_reaches_the_callback`;
  - `test_a_closing_page_is_reported_to_the_drive_callback`;
  - `test_a_malformed_drive_message_is_not_passed_on` (4 cases);
  - `test_without_teleop_a_drive_message_is_unexpected`.

**Description**: `handle_page_message` today accepts only the camera message
and warns on anything else.

- Accept `{"type": "drive", "linear": n, "angular": n}` and pass it, with
  which page sent it, to a new `on_drive` callback.
- Tell the callback when a page's socket closes, so a hold cannot outlive its
  page.
- **With teleop off, drive messages are dropped with a warning**, the same as
  any unexpected message.
- Malformed drive messages are rejected, never passed on.

*Test*: `test/test_web_server.py`: a drive message reaches the callback; a
malformed one does not; a closing socket reports the page gone; with teleop
off, nothing reaches the callback.

## TF03.3 — The bridge publishes `/cmd_vel`

### What was done

- Parameters, publisher, the `push_drive` timer (20 Hz) and the `teleop`
  message, as described below. The `teleop` message is the **first** message
  a page gets.
- **`main` now handles SIGINT and SIGTERM itself.** `rclpy`'s own handler
  invalidates the context before `destroy_node` runs, and a publish then
  fails ("publisher's context is invalid"), so the stop owed on shutdown
  could not be sent. Checked by hand on a test domain: a listener heard the
  zero after both signals, and the real node exits with code 0 on both.
- `BridgeNode` takes `parameter_overrides`, so tests can turn teleop on.
- **`test/conftest.py` puts every test on ROS domain 97**, local only. The
  tests publish `/cmd_vel` and may be run on the robot's own computer.
- **Tests** in `test/test_bridge_node.py`: nine, from
  `test_by_default_nothing_can_drive_the_robot` to
  `test_shutting_down_at_rest_publishes_nothing`.

**Description**: Wire TF03.1 into `bridge_node.py`.

- **Parameters**: `teleop` (bool, default false), `teleop_linear_mps`
  (default 0.15), `teleop_angular_radps` (default 0.50).
- **The publisher exists only when teleop is on**, so a default launch shows
  no `dome_viz` publisher on `/cmd_vel`.
- **Forced off with `use_sim_time`**, with one log line saying why.
- A timer runs the stop-on-silence check.
- Drive messages arrive on the web server's thread; hand them to the node the
  way the camera on/off change already is.
- The first message to a new page says whether teleop is on, so the page
  knows whether to show the panel.
- **On shutdown, send a zero** if the robot was being driven.

*Test*: `test/test_bridge_node.py`: no publisher by default; a publisher with
`teleop` on; none with `teleop` and `use_sim_time` both on; a drive message
comes out as a `Twist` at the configured speed; the connect message carries
the flag.

## TF03.4 — The `teleop` launch argument

**Result**: done 2026-11-30. No `make` target was added.

- **Tests** in `test/test_launch.py`:
  `test_declares_sim_time_host_port_and_teleop`,
  `test_teleop_is_off_unless_asked_for`, and
  `test_the_arguments_reach_the_node_as_parameters` (extended).

**Description**: `remote.launch.py` gains `teleop: bool = False`, passed
through `params` like `sim_time`. Add the usage line to the file's header
comment and a `make` target only if the user wants one.

*Test*: `test/test_launch.py`: the argument is declared, defaults to false,
and reaches the node's parameters.

## TF03.5 — The Drive panel on the page

**Result**: done 2026-11-30. The user checked it in a browser on the VM
with no robot connected: the panel shows, and holding an arrow publishes
`/cmd_vel` for as long as it is held. Driving the real robot is TF03.7.

### What was done

- `static/teleop.js`, the panel in `index.html`, its styles in `app.css`, and
  a one-line `teleop` handler in `app.js`.
- **Changed from the plan: the panel does not hide when the robot is "not
  connected".** That status is known to show wrongly while topics are still
  arriving (`chores.md`), and it would have taken the controls away exactly
  when they are wanted. It hides only when teleop is off or the page has lost
  the bridge.
- The stop button sends a zero even when nothing is held.

**Description**: A fourth sidebar panel, at the bottom, in `index.html`,
`app.css` and a new `static/teleop.js` (not `app.js`, which is already over
its size and waiting to be split).

- Four arrows around a stop button.
- **Hold to drive**: pointer down starts sending the direction at 10 Hz;
  pointer up, pointer leaving the button, the window losing focus, or the
  tab being hidden sends a zero and stops.
- Works with touch as well as a mouse.
- **Hidden unless the bridge says teleop is on**, and when the robot is not
  connected.
- The panel stays at the bottom of the sidebar when the objects list is long.

*Test*: by eye, on a replay for layout (panel forced visible) and in TF03.7
for behaviour. The repo has no JavaScript test harness; the rules that matter
for safety are enforced and tested on the bridge side (TF03.1).

## TF03.6 — Write the remaining tests

**Result**: done 2026-11-30. Whole suite: 145 passed, 1 skipped (the
existing `dome_vision_ros` skip).

- **Tests** in `test/test_end_to_end.py`, against a stand-in base
  subscribed to `/cmd_vel`:
  - `test_holding_an_arrow_drives_at_the_configured_speed`;
  - `test_letting_go_stops_the_robot`;
  - `test_a_page_closed_mid_hold_stops_the_robot`;
  - `test_a_page_gone_silent_mid_hold_stops_the_robot`;
  - `test_without_teleop_a_drive_message_moves_nothing`.

**Description**: The dedicated test task. Fill any gaps left by TF03.1 to
TF03.4, and add to `test/test_end_to_end.py`:

- A websocket client sends a drive message and a `Twist` appears on
  `/cmd_vel` at the configured speed.
- The client disconnects mid-hold and a zero `Twist` follows.
- The client goes silent mid-hold and a zero `Twist` follows within the
  timeout.
- With teleop off, a drive message produces nothing on `/cmd_vel`.

Run the whole suite; it must pass before the feature closes.

## TF03.7 — Live check with the robot

**Result**: done 2026-11-30, by the user on the real robot.

### What was done

- **The user drove the real robot from the page.** So the base does take
  `geometry_msgs/Twist` on `/cmd_vel`.
- **The user reported that all three remaining checks worked**: the stop
  when the tab is closed mid-hold, the VM's Wi-Fi dropping mid-hold, and the
  relaunch without `--teleop True`. No detail was recorded beyond that.

**Description**: Needs the user and the robot. **Wheels off the ground
first.**

- Confirm `/cmd_vel` is `geometry_msgs/Twist` with `ros2 topic info /cmd_vel`
  before driving. If it is `TwistStamped`, stop and fix that first.
- Run F03's demo steps.
- Check the stop when the tab is closed mid-hold, and when the VM's Wi-Fi
  drops mid-hold. In the second case the bridge's zero cannot reach the
  robot either, so **record what the base does when `/cmd_vel` goes quiet**.
  If it keeps moving, that is a hazard to file against `dome2`.

*Test*: by eye. It needs the real robot.
