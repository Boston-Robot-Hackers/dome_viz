# F07 — A fast speed on the drive arrows, with a speed legend

**Priority**: Medium

**Date Created:** 2026-12-06

**Done:** yes

**Tasks File Created:** yes

**Tests Written:** yes

**Test Passing:** yes

**Description**: Each of the Drive panel's four arrows becomes a pair: a single arrow that drives at today's speed, and a double arrow that drives at a faster one. A small legend in the panel gives both speeds.

## Behaviour

- **Single arrow:** unchanged, 0.15 m/s forward and back, 0.35 rad/s turning (`config/bridge.yaml`).
- **Double arrow:** the fast speed, set by two new bridge parameters, `teleop_fast_linear_mps` and `teleop_fast_angular_radps`. **Default: 0.25 m/s and 0.45 rad/s** (user, 2026-12-06).
- **The speed is still set by the bridge, not the page.** The page's `drive` message gains an optional `"fast": true`. Without it, the normal speed applies. A browser can still never exceed the configured limits.
- **The legend shows the bridge's real values**, sent to the page in its connect snapshot, so it can't drift from `bridge.yaml`.
- Everything else about teleop is unchanged: hold to move, one driver at a time, stop on release or silence, behind the master stop (F06).

## Layout

**Agreed on 2026-12-06: option B** of `~/mockups/fast_arrows.html` (TF07.0).

- **Today's 3×3 pad is kept.** Each arrow cell holds a pair: the single arrow next to the stop square, the double arrow on the outside.
- **The double arrow is smaller**, a thinner strip centred on the same axis as its single arrow.
- **The legend sits under the word Drive**, over the pad's empty top-left, so the panel is no bigger than today: one row per arrow kind, its icon, then m/s · rad/s.

## Out of scope

- Keyboard driving, and a speed slider.

## How to Demo

**Setup**: base running on the Pi. On the VM: `bl dome2 station.launch.py`, and the page open. **For the first try, keep the wheels off the ground.**

**Steps**:
1. The Drive panel shows four arrow pairs and the legend with 0.15 / 0.35 and 0.25 / 0.45.
2. Hold the single forward arrow: `ros2 topic echo /cmd_vel_page` shows `linear.x` 0.15.
3. Hold the double forward arrow: `linear.x` 0.25.
4. Repeat for back, left and right (turns: `angular.z` ±0.35 and ±0.45).
5. Release: one zero, then silence, as before.

**Expected output**: the double arrows drive at the fast speed, the single arrows as before, and the legend matches what is published.

## Process Gate

After creating this feature file and the corresponding task file, **stop and present the plan to the user**. Do not write any code or content until the user gives explicit approval to proceed.
