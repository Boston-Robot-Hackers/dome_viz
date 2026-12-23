# I05 The status reads "live" before a new run has a map

**Date Created:** 2026-12-23

## Symptom

After a run that starts from the 30 s quiet gap, the status is `live` at
once, though this run has no map yet. It should be `waiting_for_map`.

## What has been checked (2026-12-23)

* `status_message` tests `"map" in self.heard_s` (`dome_viz/view_state.py`).
* `heard` starts a new run without removing the last run's entries from
  `heard_s`; only `forget_the_future` (the clock going back) empties it.
* Run through `ViewState` with hand-built times while the explainer
  `run-status-and-lights.md` was written: the row after the gap shows `live`.

## Theory and proposed fix

The status should ask whether *this run* has a map. `has_run_map` already
says that, and a new run clears it.

## Test

* After a quiet gap and one non-map message, the state is `waiting_for_map`.
* It becomes `live` at this run's first map.
