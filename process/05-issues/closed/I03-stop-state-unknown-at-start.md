# I03 The page says "stop state unknown" until someone presses STOP

## Symptom

After the viewer starts, the STOP control reads **"stop state unknown"**, and
it stays that way until someone presses STOP and then Release. This happens on
a robot that was never stopped too.

There is a worse case behind it. If a viewer died while stopped, twist_mux
keeps the robot locked: the lock is `timeout: 0.0` in dome2's
`config/twist_mux.yaml`, so it never expires. The new viewer shows the same
"unknown" and cannot tell this apart from a robot that was never stopped.

## What has been checked (2026-12-18)

* `MasterStop` starts at `unknown` and changes only when it hears something on
  `/stop` (`dome_viz/master_stop.py`).
* **dome_viz is the only publisher of `/stop` in the workspace.**
  * In dome2, twist_mux's lock and `drive_pattern.py` only subscribe.
  * In dome_control and dome_voice, "stop" is an intent, not this topic.
* The viewer publishes `/stop` only on a button press, and every second while
  stopped. While the robot is free to move, it is silent.
* The QoS is plain depth 10 (`robot_controls.py:72–74`). A late subscriber
  gets no earlier value.

## Theory and proposed fix

Nothing ever says `false` after the viewer starts, so the state is never
learned.

**Fix (option 2, chosen by the user 2026-12-18):** the bridge publishes
`/stop false` once, at startup, when the stop control is on. It never does
this on a replay.

* This clears a lock left behind by a dead viewer.
* The page shows `off` as soon as the bridge hears its own message.

**Accepted cost:** a second viewer starting up would release a stop set by
the first. The spec runs one viewer, so this is accepted.

## Test

* `MasterStop`, or the bridge's stop wiring, owes `/stop false` on its first
  `due` after startup, and only that once.
* Nothing is owed when the stop control is off, as on a replay.

## Resolution (2026-12-18)

* `MasterStop.released_at_start(now_s)` owes one `/stop false`.
* `RobotControls.master_stop_if_on` uses it, and is still skipped on a replay.
* Test: `test_the_bridge_releases_once_at_startup` in `test/test_master_stop.py`.
* Not yet seen on the robot: after a viewer restart, the page should read
  free to move within a second, not "stop state unknown".
