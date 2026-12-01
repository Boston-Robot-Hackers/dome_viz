# F03 — Teleop control

**Priority**: Medium

**Approved:** 2026-11-30, by the user, with the spec change it needs.

**Done:** no

**Tasks File Created:** yes

**Tests Written:** yes

**Test Passing:** yes

**Description**: A **teleop control at the bottom of the sidebar** (the right
pane): four arrows and a stop button that drive the robot while one is held.

It is the page's **first and only output to the robot**. Until now the view
was strictly read-only; `spec.md` was amended on 2026-11-30 to allow this one
exception (its new *Outputs* section).

## Why

Someone watching the map often wants to nudge the robot: turn it to face
something, move it a little to fill a gap in the map. Today that means
finding the pad or opening a terminal.

## Scope

- **A Drive panel at the bottom of the sidebar**, below the objects list:
  forward, back, left, right, and stop.
- **Hold to drive.** The robot moves only while an arrow is held down, and
  stops on release.
- **The bridge publishes `geometry_msgs/Twist` on `/cmd_vel`**, the same topic
  and type `dome_pad`'s teleop uses.
- **Fixed, low speeds**, set by parameters. Defaults match the pad's:
  **0.15 m/s** and **0.50 rad/s** (`dome_pad/process/02-doc/notes.md`).
- **Off by default.** A `teleop` launch argument turns it on. When it is off,
  the panel is not shown and the bridge creates no publisher.
- **Never on replay.** With `sim_time` on, teleop stays off whatever the
  argument says.

## Safety rules

- **Stop on release**: one zero-velocity message, then silence.
- **Stop on shutdown**: a bridge stopped mid-hold sends the zero on its way
  out.
- **Stop on disconnect**: if the driving page's websocket closes, the bridge
  sends the zero itself.
- **Stop on silence**: the page repeats its command while held; if the bridge
  hears nothing for about half a second, it sends the zero.
- **The bridge sets the speed, not the page.** The page sends only a
  direction; the bridge scales and clamps it, so nothing a browser sends can
  exceed the limits.
- **One driver at a time.** While one page is holding an arrow, drive
  messages from other pages are ignored.
- **Nothing is published at rest**, so an idle page never competes with the
  pad or Nav2.

## Not in scope

- Speed sliders, a joystick, or keyboard driving.
- Goals, `/intent`, or any other command to the robot.
- Arbitration with other `/cmd_vel` publishers. As with the pad, **run one
  teleop at a time**: holding an arrow while the pad or Nav2 is also
  commanding will fight it.
- A login. Teleop being off by default is the only protection.

## Unverified until the live session

- **That the base takes `Twist`, not `TwistStamped`.** The evidence is
  indirect: `dome_semantic/process/02-doc/history.md` records that `gendrv`
  subscribes `Twist`, and `dome_pad` publishes `Twist`. Confirm with
  `ros2 topic info /cmd_vel` on the robot before driving.

## How to Demo

**Setup**: the robot's drivers running, **wheels off the ground for the first
try**. On the VM: `bl dome_viz remote.launch.py --teleop True`, the page open.

**Steps**:
1. Find the Drive panel at the bottom of the sidebar.
2. Hold the forward arrow for two seconds, then release.
3. Hold left, then right, then back.
4. Hold forward and close the browser tab.
5. Relaunch without `--teleop True` and reload the page.

**Expected output**: the robot moves while an arrow is held and stops within
half a second of release. It also stops when the tab is closed mid-hold.
Without the argument, the Drive panel is absent and
`ros2 topic info /cmd_vel` shows no publisher from `dome_viz`.

## Process Gate

After creating this feature file and the corresponding task file, **stop and
present the plan to the user**. Do not write any code or content until the
user gives explicit approval to proceed.
