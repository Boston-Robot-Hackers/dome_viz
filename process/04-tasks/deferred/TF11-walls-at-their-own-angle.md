# TF11 Wall lines follow each wall's own angle, for Feature F11

> **Superseded by F27 (2026-12-29).** The map no longer fits or draws wall
> lines, so there is nothing for this feature to change. Kept for the record.

**Status: version B approved by the user 2026-12-14; TF11.1 to TF11.4 built. C (TF11.5) is not approved.**

**Date Created:** 2026-12-14

## Status

| Step | Title | Status |
|---|---|---|
| TF11.0 | Settle the pictures with the user | done (2026-12-14, user chose B) |
| TF11.1 | Direction from the wall edges, in `wall_fit.py` | done (2026-12-14) |
| TF11.2 | Re-pick the direction in `FloorPlanner` | done (2026-12-14) |
| TF11.3 | Write the tests | done (2026-12-14) |
| TF11.4 | Check on the replay of low6 and low7 | done on the map sequences (2026-12-14); live replay not done |
| TF11.5 | Optional later: strict odd-angle lines (C) | not done |

## TF11.0 — Settle the pictures with the user

**Description**: show `walls3_low6.png` and `walls3_low7.png` (A today, B, C).
Settle whether B is enough, and the 5 degree and 3 map limits.

**Test**: none; it is looked at.

## TF11.1 — Direction from the wall edges

**Description**: `edge_direction(points, resolution_m)`: a gradient histogram of
the wall mask (4-fold circular mean), then refined by 3 degrees at 0.25 degree
steps on the pile-up score. numpy only.

**Test will check**: made-up rooms turned 0 to 45 degrees give the angle within 1
degree, with 4 cm noise and clutter; a real ragged map (a fixture cut from low7)
gives 37 and not 45.

## TF11.2 — Re-pick the direction in `FloorPlanner`

**Description**: after the lock, `update` estimates the direction each map. Past
5 degrees from the held one for 3 maps in a row it is taken and the remembered
lines dropped. The constants are named at the top.

**Test will check**: a map sequence turning by 8 degrees mid-run ends on the new
direction after 3 maps, once; one that wobbles by 2 degrees never moves; a
sequence that differs for only 2 maps does not move. **The zigzag, 4 sections of
1 m with 90 degree corners at 0, 20 and 45 degrees, gives 4 lines and none across
a corner; at 0.5 m no line crosses a corner.**

## TF11.3 — Write the tests

**Description**: the tests above, in `test/test_wall_fit.py` and
`test/test_floor_plan.py`, with a made-up room and zigzag generator in
`test/conftest.py`. Written once TF11.0 to TF11.2 have settled.

## TF11.4 — Check on the replay of low6 and low7

**Description**: replay both bags; low6 changes direction once, low7 never.

## TF11.5 — Optional later: strict odd-angle lines

**Description**: only if the user asks after seeing B. `fit_odd_lines` as
prototyped (`oddfirst2.py`), then its own tests and steadiness between maps.
