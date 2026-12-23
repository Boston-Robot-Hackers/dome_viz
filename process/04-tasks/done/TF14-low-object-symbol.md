# TF14 A symbol on the map where a low object has been found, for Feature F14

**Status: CLOSED, not built (2026-12-22).** Replaced by F22, which draws the low objects dome_semantic F39 publishes on `/semantic/discovered`, so the viewer needs no clustering rule of its own. Closed by the user.

**Date Created:** 2026-12-14

## Status

| Step | Title | Status |
|---|---|---|
| TF14.0 | Settle the symbol and the rule with the user | not done |
| TF14.1 | Decide where the rule runs (viewer or dome_nav) | not done |
| TF14.2 | Collect marks and find the low objects | not done |
| TF14.3 | The message and the symbol on the page | not done |
| TF14.4 | Try the rule on more runs | not done |
| TF14.5 | Write the tests | not done |
| TF14.6 | Check with the robot | not done |

## TF14.0 — Settle the symbol and the rule with the user

**Description**: show the 2026-12-14 prototype; settle the symbol, colour, and
the four limits. Make it a page in `~/mockups/`.

**Test**: none; it is looked at.

## TF14.1 — Decide where the rule runs

**Description**: the user decides: in dome_viz's bridge (receives 227 KB/s all run)
or a small topic from dome_nav. This changes TF14.2 and TF14.3.

## TF14.2 — Collect marks and find the low objects

**Description**: a pure module puts each cloud into `map` with the pose at its
stamp, counts distinct frames and visits per 5 cm cell, joins neighbouring
cells, and returns the clusters that pass the rule. Resets on a new run.

**Test will check**: made-up marks seen on one visit give none; the same seen
on two visits gives one; a tall cluster (top 29 cm) gives none; a cluster
next to a lidar wall gives none.

## TF14.3 — The message and the symbol on the page

**Description**: a `low_objects` message in `page_messages.py`, kept for a new
page in `view_state.py`; the diamond, its Key entry and the label in
`map_draw.js`.

**Test will check**: the message for a given cluster list; the page snapshot has
it. The drawing is checked by eye.

## TF14.4 — Try the rule on more runs

**Description**: run on low6 and any run with colour clutter (`CLUTTER=1`) and
report what is kept and dropped, before the limits are fixed.

## TF14.5 — Write the tests

**Description**: tests above, written once the behaviour has settled.

## TF14.6 — Check with the robot

**Description**: put a can and a block on the floor and drive past them.
