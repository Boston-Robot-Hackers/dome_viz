# I08 A goal or "exploring" can stay shown after Nav2 or the explorer is gone

**Date Created:** 2026-12-23

## Symptom

* The page can show a goal as running when none is.
* The page can show "exploring" when the explorer has stopped answering.

## What has been checked (2026-12-23)

Read from the code (`dome_viz/nav_state.py`); **not reproduced**.

* `on_status` returns at once on an empty goal list. If the running goal's
  ending is never heard and the list then comes empty, as from a restarted
  Nav2, `is_active` stays true until another goal starts.
* `is_exploring` changes only in `on_explore`. Nothing clears it when the
  explorer goes silent.

Nav2 has shut down mid-run on this robot before (dome_semantic's handoff,
2026-12-21), so the first case can happen.

## Theory and proposed fix

* An empty goal list ends a running goal, with no outcome shown.
* `tick` clears `is_exploring` when no explorer status has come for a few
  seconds, as `frontiers` clears its dots.

## Test

* A running goal followed by an empty list is no longer active.
* `is_exploring` is false after the stale time with no status.
