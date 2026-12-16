# F17 — A Go to button: click the map, the robot drives there

**Priority**: not set (the user's call)

**Date Created:** 2026-12-14

**Done:** no

**Tasks File Created:** yes

**Tests Written:** yes

**Test Passing:** yes

**Description**: Press *Go to*, click the map, and Nav2 drives the robot there.
Asked for by the user on 2026-12-14 as the simplest and cheapest way to set a
goal from the page `dm station` opens. The spec change it needs was approved the
same day.

## Today

A goal can only come from the explorer or from rviz2's *2D Goal Pose*. The page
already draws Nav2's route, its goal flag, and "Arrived" or "Gave up".

## Behaviour

- **The button is in the map's toolbar**, and only when teleop is on.
- **One press, one goal.** Press it and the pointer becomes a crosshair; the next
  click on the map is the goal, and the button switches off. Pressing it again
  instead of clicking the map switches it off. Dragging still pans.
- **The final heading is not chosen.** The robot ends up facing along the straight
  line from where it was to the goal.
- **A new goal replaces the old one.**
- **A stop cancels the goal**, whoever pressed it (this page, another page, or the
  pad), so Release does not send the robot off again.
- **No goal while stopped**: the button is greyed, and the bridge refuses one anyway.
- **No goal before there is a map** and the robot's place in it is known.
- **An unreachable spot is Nav2's to refuse**; the page shows its "Gave up".

## Not included

- **Choosing the heading**, going to a labelled object, and saved places.
- **A cancel button.** Stop cancels.
- **Sharing with the explorer.** While `dm explore` explores it sends its own goals,
  and the two override each other. Use Go to with `dm slam` or `dm nav2`.

## Safety

- **The robot drives with nobody holding a control**, also after the page closes.
- **The page has no login**: anyone on the network can use the button when teleop
  is on, as with the arrows.
- **If the cancel fails** (Nav2 unreachable), the stop still holds the wheels. The
  bridge logs a warning and tries again each second; if it never succeeds, the goal
  may resume on Release.
- **A viewer restarted mid-trip** has forgotten its goal, so a stop does not cancel it.

## How to Demo

**Setup**: base and `dm slam MAP=viztest` on the robot, `make drive` on the VM.

**Steps**:
1. Press *Go to* and click open floor about 1 m away.
2. Send a longer goal, and press STOP on the way. Wait 5 s, then press Release.
3. While stopped, try the button.
4. Restart with `make view`.

**Expected output**: in step 1 the route and flag appear, the robot drives there,
and the panel says "Arrived". In step 2 it stops, and does **not** move after
Release. In step 3 the button is greyed. In step 4 there is no button.

## Process Gate

Mockup (`~/mockups/go_to_button.html`) and plan approved by the user, 2026-12-14.
