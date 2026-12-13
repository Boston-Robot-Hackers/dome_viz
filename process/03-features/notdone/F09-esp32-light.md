# F09 — A light for the ESP32 (`gendrv`)

**Priority**: Medium

**Date Created:** 2026-12-06

**Done:** no

**Tasks File Created:** yes

**Tests Written:** yes

**Test Passing:** yes

**Description**: The map page shows whether the **ESP32 motor controller**
(the `gendrv` firmware, reached through the micro-ROS agent) is up, as one
more light in F05's row. The user's request, 2026-12-06: *"add a feature for
dome_viz to include checking that the gendrv node is running."*

## Why

On 2026-12-06 an exploration run was started and the robot did not move. The
explorer sat in `EXPL` with no goal; Nav2 was inactive and TF had no `map`
frame. The user noticed the ESP32's node was missing from the graph; the
page did not point at it.

**The existing lights do not cover it.** *Driving base* is judged by `/odom`,
which the EKF publishes, not the ESP32. The EKF can keep publishing after
the ESP32's wheel odometry and IMU have stopped, so *Driving base* can be
green with the ESP32 gone.

## What it shows

One light, **ESP32**, with F05's three states: green (up), red (was up this
run, now gone), grey (not seen this run).

## How it is judged: option A

**Decided by the user, 2026-12-12: A**, label `ESP32`, just before *Base*. It
holds only if the node leaves the graph within about 10 s of an unplug, which
is not measured yet (TF09.0).

F05's rule, in the spec, is that **the lights add no subscription**: they
use what the bridge already receives, or the ROS graph. Two candidates fit
or break that rule:

- **A. The node is on the graph** (proposed). Green while the ESP32's node
  name is listed. No traffic from the Pi. This is what the user asked for,
  and on 2026-12-06 it would have gone grey or red, as the node was not
  listed.
- **B. Its messages are arriving.** Subscribe to `/odom/unfiltered` or
  `/imu/data` and judge by freshness. Stronger evidence, but it adds Wi-Fi
  traffic from the Pi and needs the spec's no-subscription rule changed.

**Not a publisher count.** On 2026-12-06 `/odom/unfiltered` and `/imu/data`
each still listed one publisher, with the node name unknown and no messages
arriving. A light judged by publisher count would have been green and wrong.

## What it does not cover

- **The 2026-12-06 fault was wider than the ESP32**: nothing from
  `dome-base` (`/scan`, `/odom`, `/odom/unfiltered`, `/imu/data`) reached
  nodes started later, though every base process was running. *Driving
  base* and *Lidar* should have been red or grey for that; whether they
  were is not recorded. TF09.0 checks it. The cause belongs to dome2, not
  here.
- The ESP32's node name is **unverified**: `gendrv` is the firmware's
  PlatformIO environment, and the node may be named otherwise. TF09.0
  reads it from the robot.

## Spec

Covered by the spec's "which of the robot's key functions are working, as a
row of lights (F05)". Option B contradicts "No subscription is added for
them" and would need that line changed first.

## How to Demo

**Setup**: `base.launch.py` running on the robot, `station.launch.py` on the
VM, the map page open.

**Steps**:
1. Look at the lights: **ESP32** is green.
2. Unplug the ESP32's USB cable (or stop the micro-ROS agent).
3. Plug it back in.

**Expected output**: the light turns red within a few seconds of step 2,
and green again after step 3. On a page opened with no base running it is
grey.

## Process Gate

After creating this feature file and the corresponding task file, **stop and present the plan to the user**. Do not write any code or content until the user gives explicit approval to proceed.
