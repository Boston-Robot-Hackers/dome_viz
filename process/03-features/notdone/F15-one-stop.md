# F15 — The Drive panel's Stop is the master stop

**Priority**: not set (the user's call)

**Date Created:** 2026-12-13

**Done:** no

**Tasks File Created:** yes

**Tests Written:** yes

**Test Passing:** yes

**Description**: Both stop buttons on the page do the same thing: the master
stop (F06). Asked for by the user on 2026-12-13.

## Today

The Drive panel's Stop only ends the page's own drive command. Nav2, the pad
or an arrow can move the robot again straight away. It looks like the STOP in
the top bar and does much less.

## Behaviour

- **Pressing the Drive panel's Stop is pressing STOP**: any held arrow is let
  go, and the robot stays stopped until Release.
- **It only ever stops.** Release stays in the top bar alone, as with `Esc`, so
  a second press in a hurry cannot free the robot. *Agreed by the user,
  2026-12-13.*
- **Letting go of an arrow is unchanged**: the robot halts, and nothing latches.

## How to Demo

**Setup**: base on the robot, the viewer with teleop on.

**Steps**:
1. Drive with an arrow, let go, drive again.
2. Press the Drive panel's Stop, then try an arrow.
3. Press Stop again, then Release in the top bar, then an arrow.

**Expected output**: step 1 drives twice. In step 2 the top bar says STOPPED and
the arrow does nothing. In step 3 the second Stop changes nothing, and the
arrow drives after Release.

## Process Gate

Plan approved by the user, 2026-12-13.
