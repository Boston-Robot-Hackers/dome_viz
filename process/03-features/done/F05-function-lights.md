# F05 — Function lights

**Priority**: Medium

**Date Created:** 2026-12-02

**Approved:** 2026-12-02, by the user.

**Done:** yes

**Tasks File Created:** yes

**Tests Written:** yes

**Test Passing:** yes

**Description**: A row of lights in the top bar, one per **key function of
the robot**, showing at a glance which are working. A function is judged by
evidence that it is doing its job, not by whether a node exists, wherever
that evidence is already at hand.

## The lights

| Light | Green when | Evidence |
|---|---|---|
| **Driving base** | odometry is fresh | `/odom`, already subscribed |
| **Lidar** | scans are fresh | `/scan`, already subscribed |
| **Localized** | something is placing the robot on the map: SLAM, AMCL or slam_toolbox localization | `map -> odom` fresh in TF (20 Hz), already received |
| **Navigation (Nav2)** | ready to take a goal, driving or idle | the navigator's action status has a publisher on the ROS graph |
| **Exploring** | the explorer is alive | `/explore/status` fresh (about 1 Hz), already subscribed by F04 |
| **Vision** (changed by F26) | the camera package, `dome_vision`, is running, can/cup detector on or off | `/oak/image/compressed` has a publisher on the ROS graph |
| **Detection** (added by F26) | `dome_vision`'s can/cup detector is running | `/oak/detections` has a publisher on the ROS graph |
| **Discovery** (added by F26) | the discovery node of `dome_semantic` is running | `/semantic/discovered` has a publisher on the ROS graph |
| **Object memory** | `dome_semantic` is keeping targets | `/semantic/targets` fresh (about 2 Hz, steady while still; TF05.0), already subscribed |
| **Battery** | telemetry is fresh | `/telemetry/battery`, already subscribed |

**No "Robot link" light** (user's call, 2026-12-03): it was the status
line's own "connected" test, shown again beside it.

**Localized, not "SLAM"** (user's call, 2026-12-03): `map -> odom` is
published by whatever localizes the robot, so a light judged by it cannot
honestly say SLAM; under AMCL it would.

## Three states

- **Green**: working.
- **Red**: it was working this run and has stopped.
- **Grey**: not seen this run, which is normal for a function not launched
  (no explorer on a plain mapping run, battery only with `b`).

A new run starts every light grey. User's call, 2026-12-02.

## Zero extra load on the Pi

**No subscription is added for the lights** (user's call, 2026-12-02). Each
is judged from topics the bridge already receives, or from the ROS graph,
which the VM discovers anyway; reading it sends nothing to the Pi.

- **Vision, Detection and Discovery are therefore presence only** (F26): the node has
  a publisher, not that messages are arriving. Subscribing to the camera
  image, every frame, would add Wi-Fi traffic from the Pi.
- **Navigation is presence by nature**: Nav2 publishes nothing while idle.

## Not in scope

- The camera image: it is only sent while the camera panel is open.
- Teleop: that is the viewer, not the robot.
- Diagnosing *why* a function stopped. The light says that it did.

## How to Demo

**Setup**: the robot running SLAM, Nav2, the explorer, vision and
`dome_semantic`; `make view`; the page open.

**Steps**:
1. Open the page: the lights for the running functions are green, battery
   grey unless launched with `b`.
2. Stop the explorer on the robot: within a few seconds its light turns red.
3. Restart it: green again.
4. Replay a bag with `make replay`: only the functions the bag recorded go
   green.

**Expected output**: the row shows which functions work, which stopped, and
which never started, and the Pi's CPU is unchanged with the lights.

## Process Gate

After creating this feature file and the corresponding task file, **stop and
present the plan to the user**. Do not write any code or content until the
user gives explicit approval to proceed.
