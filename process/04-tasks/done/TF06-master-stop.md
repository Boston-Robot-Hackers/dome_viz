# TF06 Master stop, for Feature F06

**Date Created:** 2026-12-05

Feature: `process/03-features/done/F06-master-stop.md`. It is the page's half of dome2's F14 (TF14.3).

**Shape**, the same as F03's teleop:

- A small **pure class, `MasterStop`**, holds the rules: the state, the zeros owed, and when to republish. It is tested without ROS or a browser.
- The **bridge** asks it, on a timer, what to publish.
- The **page** only sends `stop` or `release`, and draws the state it is told.

## Status

| Step | Title | Status |
|---|---|---|
| TF06.0 | Bring the docs in line | done (2026-12-05) |
| TF06.1 | The stop rules, as a pure class | done (2026-12-05) |
| TF06.2 | The web server accepts stop and release | done (2026-12-05) |
| TF06.3 | The bridge: `/stop`, the zeros, the republish | done (2026-12-05); checked on an isolated domain |
| TF06.4 | The arrows on `/cmd_vel_page` | done (2026-12-05) |
| TF06.5 | The control on the page | done (2026-12-05); not yet seen by the user |
| TF06.6 | Write the tests | done (2026-12-05) |
| TF06.7 | Live check with the robot | done (2026-12-06) |

## TF06.0 — Bring the docs in line

**Description**: The docs that need changing:

- `spec.md`: the *Outputs* table and `/stop` as an input, as in F06.
- `layout.md`: the control in the top bar, and the banner.
- `README.md`: the topics, Stop and Release, and that a view-only page can stop.
- `CLAUDE.md`'s summary, if it names `/cmd_vel`.

**Test**: none; docs only.

## TF06.1 — The stop rules, as a pure class

**Description**: `dome_viz/master_stop.py`, free of ROS:

- **State:** `unknown`, `on` or `off`, set by what is heard on `/stop`.
- **`press_stop(now)`** owes `/stop` true and 5 zeros at 10 Hz.
- **`press_release()`** owes `/stop` false, cancels any zeros still owed, and owes no zeros itself.
- **`due(now)`** returns what to publish now: a `/stop` value, a zero, both, or nothing.
- **While on**, `/stop` true is due once a second.

Time is the caller's monotonic clock, as in `Teleop`.

**Test**:
- the state is unknown until `/stop` is heard;
- Stop owes exactly 5 zeros, spaced 0.1 s apart;
- Release owes none, and cancels any still owed;
- the republish happens only while on, once a second, and also after a stop heard from elsewhere;
- Stop works from the unknown state.

## TF06.2 — The web server accepts stop and release

**Description**: Two new page messages, `{"type": "stop"}` and `{"type": "release"}`, accepted whatever teleop is set to. The server passes them to the bridge, as it does `drive`.

**Test**: both messages reach the bridge's callback, and malformed ones are refused, as the existing message tests do.

## TF06.3 — The bridge: `/stop`, the zeros, the republish

**Description**: The bridge:

- subscribes to `/stop` and publishes on it;
- publishes zeros on `/cmd_vel_stop`;
- runs a 10 Hz timer that asks `MasterStop.due`;
- broadcasts `{"type": "stop_state", "state": ...}` to every page whenever the state changes, and includes it in `on_connect`'s snapshot.

There are no publishers or subscription on replay. The server's thread only updates the rules under the lock, never publishes, as with teleop.

**Test**: the topic names and message types are checked statically; the rest is checked live in TF06.7.

## TF06.4 — The arrows on `/cmd_vel_page`

**Description**: `CMD_VEL_TOPIC` becomes `/cmd_vel_page`. Update the docstrings, and the README's line about view-only pages.

**Test**: the arrows' topic name is `/cmd_vel_page`; no dome_viz source still publishes `/cmd_vel`.

## TF06.5 — The control on the page

**Description**: Port the mockup's control into `index.html`, `app.css` and a small `stop.js`:

- the three states;
- the red rule and the map banner;
- `Esc` sends `stop`;
- Release sends `release`.

The page draws the state the bridge reports. It never assumes a state after a click: it waits to hear back.

**Test**: none automated; the page has no JS test harness. Checked by eye against the mockup, then live in TF06.7.

## TF06.6 — Write the tests

**Description**: The suite for TF06.1 to TF06.4, written once the behaviour has settled.

**Test**: this step is the tests. The full suite passes.

## TF06.7 — Live check with the robot

**Description**: F06's demo, together with dome2's TF14.7. Results go in `process/04-tasks/results/TF06-results.md`.

**Test**: manual only; it moves the robot.
