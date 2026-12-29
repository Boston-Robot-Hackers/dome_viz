# I04 After any Go to, STOP cancels every Nav2 goal, the explorer's included

**Date Created:** 2026-12-23

## Symptom

Once a page has sent one Go to, every later STOP cancels whatever goal Nav2
holds, even if that Go to arrived long ago. A survey started with
`dm explore-start` loses its current goal on such a stop.

The docstring of `dome_viz/go_to.py` says the opposite: "Only a goal sent
from here is cancelled, so a stop leaves the explorer as it was."

## What has been checked (2026-12-23)

Read from the code; **not reproduced** in the simulator or on the robot.

* `GoTo.sent_s` is set when a goal is published (`push_goal`).
* It is cleared only in `take_cancel_answer`, so a goal that arrives, fails
  or is replaced leaves it set.
* `take_stop` cancels whenever `sent_s` is set, with an empty `CancelGoal`
  request, which means every goal.

## Theory and proposed fix

`sent_s` should end with the goal. Two options:

* Clear `sent_s` when Nav2's status shows that goal finished (the bridge
  already hears the status for `nav_state`).
* Cancel by goal id, not with an empty request. `/goal_pose` gives no id
  back, so this needs the id read from the status list.

## Test

* A stop after a Go to that has finished sends no cancel.
* A stop while the Go to's goal runs still cancels it.

## Resolution (2026-12-29)

The first option, in `dome_viz/go_to.py`:

* `GoTo.on_goals` takes Nav2's status list from the bridge
  (`take_nav_status`). Our goal is the newest one not listed before we sent,
  seen within `IN_FLIGHT_S`.
* When that goal is no longer active, `sent_s` is cleared, so a later stop
  sends no cancel.
* If no new goal shows within `IN_FLIGHT_S`, ours never reached Nav2, and
  `sent_s` is cleared at the next status heard.
* **With no status heard at all, a stop cancels as before.** One cancel too
  many is safer than a robot that drives on after Release.
* The cancel request is still empty (every goal); it now goes out only while
  our goal runs.

Tests, in `test/test_go_to.py`: the two the issue names, and four more (a
goal that replaced ours, a goal listed before ours, our second goal, a goal
Nav2 never listed).

**Not yet seen in the simulator or on the robot.** To check: `dm explore`,
one Go to that arrives, a survey started, then STOP and Release; the survey
should carry on to the goal it had.
