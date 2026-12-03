# dome_viz — Spec

## What it is

A **friendly view of the DOME robot's map as it is built**, for people
watching the robot work, not for debugging. It is **read-only apart from one
optional teleop control** (see Outputs). It shows:

- the **floor plan** SLAM is building,
- the **objects** the robot has found (`dome_semantic`'s confirmed targets),
- **where the robot is**, and where it has been,
- **where it is going**, when Nav2 is driving it: the goal, the planned
  path, and a plain-words status (F04),
- **which of the robot's key functions are working**, as a row of lights
  (F05),
- **what the camera sees**, on request.

Everything is **cleaned up and less detailed than the raw topics** RViz shows.

## Where it runs

- **On a viewer machine, never on the robot's Pi**: an Ubuntu VM in VMware
  on the Mac mini. The Pi has no CPU to spare, so all rendering and serving
  happens on the VM.
- The VM reaches the robot over the same Wi-Fi ROS 2 (DDS) link RViz
  uses, so VMware needs bridged networking. The Pi only publishes topics it already publishes.
- **The function lights (F05) add no load on the Pi**: they are judged only
  from what the bridge already receives, and from the ROS graph the VM
  already discovers. No subscription is added for them.

## Architecture

- **A bridge node on the VM** subscribes to the robot's topics and pushes
  a simplified state to the browser over a websocket.
- **A web page the VM serves on the local network**, opened in the VM's
  browser or any browser on that network (e.g. on the Mac). No login; for a
  trusted network. Its HTML, CSS and JS live in their own files.
- **Read-only except teleop**: the only thing it ever publishes to the robot
  is the teleop control's velocity commands (see Outputs).
- **Topic-driven**, so it works the same against the live robot and against
  `ros2 bag play` of a recorded run.

## Inputs

| Topic | Type | From |
|---|---|---|
| `/map` | `nav_msgs/OccupancyGrid` | slam_toolbox (`dome_nav`) |
| `/semantic/targets` | `dome_semantic_msgs/SemanticTargetArray` | `dome_semantic` |
| `/tf`, `/tf_static` (`map → base_footprint`) | `tf2_msgs/TFMessage` | SLAM + `dome2` |
| `/telemetry/battery` | `dome_telemetry_msgs/BatteryStats` | `dome_telemetry` (2 Hz, when launched with `b`) |
| `/odom` | `nav_msgs/Odometry` | `dome2` (EKF) |
| `/scan` | `sensor_msgs/LaserScan` | lidar driver (`dome2`); already published, no extra Pi load |
| `/oak/image_annotated_compressed` | `sensor_msgs/CompressedImage` | `dome_vision` (only while the camera panel is open) |
| `/plan` | `nav_msgs/Path` | Nav2 planner (`dome_nav`), only while navigating |
| `/navigate_to_pose/_action/status` | `action_msgs/GoalStatusArray` | Nav2 `bt_navigator` |
| `/explore/status` | `std_msgs/String` (JSON) | `dome_nav`'s explorer |

**The Nav2 inputs are optional.** With Nav2 not running the page looks as it
does without them. The viewer only listens; it never sends goals.

Display names and abbrevs for objects come from `dome_semantic`'s
`config/class_profiles.yaml`.

## Outputs

One, and only when the bridge is launched with teleop turned on (F03):

| Topic | Type | To |
|---|---|---|
| `/cmd_vel` | `geometry_msgs/Twist` | the base (`dome2`) |

- **Off by default.** The page has no login, so anyone on the network could
  drive the robot; a launch argument turns teleop on. dome2's `viz` subsystem
  passes that argument, so a viewer started through dome2 can drive.
- **Only while the control is held.** Nothing is published at rest.
- **Stops by itself**: a zero velocity goes out when the control is released,
  when the page's websocket drops, or when commands stop arriving.
- **Capped speeds**: low linear and angular limits, set by parameters.
- **Never on replay**: with `sim_time` on there is no robot to drive, so the
  control is not shown and nothing is published.

## Dependencies

- `dome_semantic_msgs` and `dome_semantic` (for its class profiles) on the
  VM. No robot package depends on `dome_viz`.
