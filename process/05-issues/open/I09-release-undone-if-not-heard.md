# I09 A release that is not heard back is undone after one second

**Date Created:** 2026-12-23

## Symptom

`MasterStop.press_release` says it holds off the republish "until the
release is heard". It holds it off for `REPUBLISH_S` (1 s) only. If the
viewer does not hear its own `/stop` false within that second, the state is
still `on` and `/stop` true is published again.

## What has been checked (2026-12-23)

Read from the code (`dome_viz/master_stop.py`); **not seen on the robot**.

* `press_release` sets `last_seen_s`, and so does `stop_due` when the false
  is sent. Only `on_heard` changes `state`.
* `test_release_is_not_undone_before_it_is_heard` covers half a second
  after the release, not the time past `REPUBLISH_S`.

## Theory and proposed fix

It may be the wording that is wrong, not the rule: if the false was lost,
the lock is still on and saying so again is true. **The user's call:**

* correct the docstring to "for `REPUBLISH_S`", or
* send the false again until it is heard.

## Test

* Whichever is chosen: what is published from 1 s to 3 s after a release
  that is never heard.
