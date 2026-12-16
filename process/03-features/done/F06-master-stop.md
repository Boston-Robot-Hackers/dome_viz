# F06 — Master stop on the page, and the arrows on their own topic

**Priority**: High

**Date Created:** 2026-12-05

**Done:** yes

**Tasks File Created:** yes

**Tests Written:** yes

**Test Passing:** yes

**Description**: The page's half of **dome2's F14** (`dome2/process/03-features/done/F14-master-stop.md`).

- A **Stop** button in the top bar stops the robot. While it is on, **nothing drives the robot**: not the pad, the page's arrows, Nav2 or dome_control.
- **Release** lets them drive again.
- The page's **arrows move from `/cmd_vel` to `/cmd_vel_page`**.

The blocking itself is not done here. It is done by `twist_mux`, which dome2's base runs as the only publisher of `/cmd_vel`. The page only sets the lock and sends the zeros.

## Why

Six nodes publish velocity commands, and the base obeys whichever spoke last. A stop needs one gate in front of the base: twist_mux, with a lock on `/stop`. This feature gives that gate its button.

## Scope

### The control (settled in dome2's TF14.0)

The control is as in `~/mockups/master_stop.html`:

- **A red STOP in the top bar**, left of the status line, whether or not the Drive panel is shown. **It is always pressable**, even when the state is unknown.
- **While stopped**, it becomes **Release**, with:
  - a STOPPED label;
  - a red rule under the top bar;
  - a banner on the map saying nothing will drive the robot.
- **Unknown** until the bridge has heard `/stop`. The label says "stop state unknown", and STOP still works.
- **`Esc` stops**, from anywhere on the page. **Nothing on the keyboard releases.**
- The Drive panel's own stop button is unchanged: it only ends the page's arrow drive.

### The bridge

- **It subscribes to `/stop`** (`std_msgs/Bool`) and tells every page its value. A reloaded page, or a second one, shows the truth.
- **Stop** publishes `/stop` true, and **5 zero `Twist`s at 10 Hz on `/cmd_vel_stop`**. twist_mux sends no zero of its own when the lock turns on, so these zeros are what halt a moving robot.
- **Release** publishes `/stop` false, and **no zeros**.
- **While stopped, it republishes `/stop` true once a second.** A restarted twist_mux starts unlocked; the republish puts the stop back within a second.
  - *Stopped* here means the last value heard on `/stop`, whoever published it. So a stop typed by hand is also kept alive.
  - The bridge republishes only while it is running. If the VM is gone and base restarts, the robot comes back released (accepted in F14).
- **The arrows publish on `/cmd_vel_page`.** `Teleop`'s rules don't change.

### When the control is there

- **Always, teleop on or off.** A view-only page (`remote.launch.py` without `--teleop True`) can still stop the robot. *A view-only page can therefore release a stop too.* With one operator, that is the same person.
- **Never on replay.** With `sim_time` on, there is no control and no publisher, like teleop.

## Spec change

`process/02-doc/spec.md`'s *Outputs* section today lists one output, `/cmd_vel`, and only with teleop on. It becomes:

| Topic | Type | When |
|---|---|---|
| `/cmd_vel_page` | `geometry_msgs/Twist` | teleop on, while an arrow is held |
| `/stop` | `std_msgs/Bool` | on Stop and Release; once a second while stopped |
| `/cmd_vel_stop` | `geometry_msgs/Twist` | 5 zeros on each Stop |

`/stop` also becomes an input.

## Not in scope

- The gate itself, its config and the other publishers' remaps: dome2's F14.
- A login, or limiting who may release.
- A stop on the pad.

## How to Demo

**Setup**:
- dome2's F14 config is in base, which is running on the Pi. **For the first try, keep the wheels off the ground.**
- On the VM: `bl dome2 station.launch.py`, and the page open.

**Steps**:
1. The top bar shows a red STOP, and the state is shown as released.
2. Hold the forward arrow: the robot moves. While still holding it, press `Esc`. The robot halts. The page shows STOPPED, the red rule and the banner.
3. Hold an arrow, then drive with the pad: nothing moves.
4. Reload the page: it still shows STOPPED. Open a second page: it shows STOPPED as well.
5. On the Pi, run `ros2 topic echo /stop`: `true` arrives about once a second.
6. Restart base (`make base-restart`). Within a second of twist_mux coming back, the pad still can't drive.
7. Press Release: the arrows and the pad drive again, and `/stop` falls silent.
8. Launch `bl dome_viz remote.launch.py` alone, view-only: STOP is still there and works.

**Expected output**: while stopped, nothing moves the robot, and every page shows the same state. On Release, driving works again.

## Process Gate

After creating this feature file and the corresponding task file, **stop and present the plan to the user**. Do not write any code or content until the user gives explicit approval to proceed.
