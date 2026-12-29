# F11 — Wall lines follow each wall's own angle

> **Superseded by F27 (2026-12-29).** The map no longer fits or draws wall
> lines, so there is nothing for this feature to change. Kept for the record.

**Status: version B (step 1) approved and built 2026-12-14; step 2 (C) is not approved.**

**Priority**: not set (the user's call)

**Date Created:** 2026-12-14

**Done:** no

**Tasks File Created:** yes

**Tests Written:** no

**Test Passing:** no

**Description**: The straight wall lines on the map are drawn only along the
room's one main direction and the direction square to it. A wall that lies at
any other angle comes out as short stair-step stubs, or is left as grey dots.
The user asked (2026-12-14) that a wall should be matched to *its own*
direction, not to a fixed grid.

## What is wrong today (measured 2026-12-14)

- `floor_plan.py:177-187` picks the room's main direction until the map has
  200 wall cells or 3 m of fitted wall, then **holds it for the rest of the run**.
- On bag `low6` the map turned by about 8 degrees at map number 84 (loop closure
  or new area). The planner stayed on 2 degrees; the right and bottom walls are
  drawn axis-aligned across the tilted walls (100 lines, 65 % of cells within 8 cm).
- Pictures `walls3_low6.png` (A today, B, C). *An earlier picture
  (`walls2_before_after_low6.png`) labelled "now" fitted a fresh map at the locked
  angle without the planner's remembered lines, so it was not what the page draws.*

## Proposed behaviour, step 1 (B): pick the direction again when the map has turned

- After the lock, estimate the direction on every map from the wall-edge
  directions (gradient histogram, refined by 3 degrees). **The pile-up score
  alone is not used: on low7 it flips to 45 degrees against the true 37.**
- If it differs from the held direction by more than **5 degrees on 3 maps in a
  row**, take it, drop the remembered lines, and fit again. Otherwise hold.
- Nothing else changes: same line fitting, same stability rules.
- Measured: low6 changes direction **once** (2 to 83 degrees, the map turning), low7
  **never** (stays 37). So walls jump once on low6, at the turn, and never on low7.
  Lines 100 to 90, coverage 65 % to 70 % on low6; low7 unchanged (88 lines, 77 %).
  Update time 42 to 50 ms on low6, 35 to 43 ms on low7.
- The right and bottom walls of low6 are single tilted lines in B.
- The zigzag (4 sections, 1 m and 0.5 m, 0, 20, 45 degrees) is **identical** to
  today: a single map never reaches the re-pick.

## Step 2 (C), optional and later: strict odd-angle lines

For single walls at an angle of their own (8 degrees or more off both axes, over
0.6 m, no gap over 15 cm, cells' own direction agrees, clearly better than the
main-frame fit). On top of B it adds 2 lines on low6 and 1 on low7, and costs
about 0.37 s a map. **Only if the user wants it** after seeing B.

## Known weakness, not fixed by either

A zigzag with sections under 1 m: today's code gives 3 of 4 lines at 0.5 m and
a diagonal across the corners at 0.3 m or less (see `zigzag_L0.3.png`). C avoids
the diagonal in most cases; B does not change it.

## Not included

- Curved walls.
- Any change to the clutter dots, the doors or the page's square-up button.

## How to Demo

**Setup**: replay of bag `low6` (`make replay`), and the same for `low7`.

**Steps**:
1. Open the page, square the map up, and let the map finish.
2. Compare the right-hand and bottom walls of low6 with the picture in the
   prototype.

**Expected output**: the walls that are turned from the main direction are single
straight lines, not stubs; the aligned walls are unchanged.

## Process Gate

After creating this feature file and the corresponding task file, **stop and
present the plan to the user**. Do not write any code or content until the user
gives explicit approval to proceed.
