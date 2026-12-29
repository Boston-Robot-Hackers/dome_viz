# dome_viz — Spec

## What it is

A **friendly view of the DOME robot's map as it is built**, for people
watching the robot work, not for debugging. It is **read-only apart from its
controls** (see Outputs): the optional teleop arrows, the master stop, the
Go to button (F17), and the command bank (F19), which come with teleop. It
shows:

- the **floor plan** SLAM is building,
- the **objects** the robot has found (`dome_semantic`'s confirmed targets),
- **where the robot is**, and where it has been,
- **where it is going**, when Nav2 is driving it: the goal, the planned
  path, and a plain-words status (F04),
- **the frontiers the explorer is choosing between**, while it is
  exploring (F08),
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
- **Read-only except its controls**: it sends the robot only the arrows'
  velocity commands, the master stop, the Go to button's goals and their
  cancel, and the command bank's commands (see Outputs).
- **Topic-driven**, so it works the same against the live robot and against
  `ros2 bag play` of a recorded run.

## Inputs

| Topic | Type | From |
|---|---|---|
| `/map` | `nav_msgs/OccupancyGrid` | slam_toolbox (`dome_nav`) |
| `/semantic/targets` | `dome_semantic_msgs/SemanticTargetArray` | `dome_semantic` |
| `/semantic/discovered` | `dome_semantic_msgs/DiscoveredObjectArray` | `dome_semantic`'s discovery node; every object it holds, with its status (F22) |
| `/tf`, `/tf_static` (`map → base_footprint`) | `tf2_msgs/TFMessage` | SLAM + `dome2` |
| `/telemetry/battery` | `dome_telemetry_msgs/BatteryStats` | `dome_telemetry` (2 Hz, when launched with `b`) |
| `/odom` | `nav_msgs/Odometry` | `dome2` (EKF) |
| `/scan` | `sensor_msgs/LaserScan` | lidar driver (`dome2`); already published, no extra Pi load |
| any compressed image being published; `/oak/image/compressed` (the camera image with nothing drawn on it) by default (F25) | `sensor_msgs/CompressedImage` | `dome_vision`, `dome_nav` and others; each only while a page with its camera panel on has picked it (F10) |
| `/oak/depth_small`, `/oak/depth` | `sensor_msgs/Image` | `dome_vision`; each only while a page has picked it; coloured here, on the VM (F16) |
| `/plan` | `nav_msgs/Path` | Nav2 planner (`dome_nav`), only while navigating |
| `/navigate_to_pose/_action/status` | `action_msgs/GoalStatusArray` | Nav2 `bt_navigator` |
| `/explore/status` | `std_msgs/String` (JSON) | `dome_nav`'s explorer |
| `/explore/markers` | `visualization_msgs/MarkerArray` | `dome_nav`'s explorer, 1 Hz; only its `frontiers` marker is used (F08) |
| `/stop` | `std_msgs/Bool` | the master stop's state: this bridge, or anyone (F06) |
| `/explore_area/_action/status`, `/explore_area/_action/feedback` | `action_msgs/GoalStatusArray`, `ExploreArea` feedback | `dome_nav`'s explorer; teleop on only; every survey's state and its progress at 2 Hz (F19) |
| `/dome_nav/events` | `std_msgs/String` (JSON) | `dome_nav`'s slam_manager; teleop on only; how each map save ended (F21) |

**The Nav2 and explorer inputs are optional.** With Nav2 not running the page looks as it
does without them. With teleop on, the viewer can also send Nav2 one goal at a
time, from the Go to button, and cancel it (F17; approved by the user,
2026-12-14). With teleop off, or on a replay, it never sends goals.

Display names and abbrevs for objects come from `dome_semantic`'s
`config/class_profiles.yaml`.

## Outputs

None reach the base directly. Velocities and the stop go to dome2's
`twist_mux`, the only publisher of `/cmd_vel` (dome2's F14); goals go to Nav2,
the command bank's to the explorer, and its Save map to slam_manager:

| Topic | Type | When |
|---|---|---|
| `/cmd_vel_page` | `geometry_msgs/Twist` | teleop on, while an arrow is held (F03) |
| `/stop` | `std_msgs/Bool` | on Stop and Release; once a second while stopped (F06) |
| `/cmd_vel_stop` | `geometry_msgs/Twist` | 5 zeros at 10 Hz on each Stop (F06) |
| `/goal_pose` | `geometry_msgs/PoseStamped` | teleop on, once per Go to click (F17) |
| `/navigate_to_pose/_action/cancel_goal` (service call) | `action_msgs/CancelGoal` | about once a second while stopped, if this viewer has sent a goal, until Nav2 has cancelled it (F17) |
| `/explore_area` (action goal) | `dome_nav_msgs/ExploreArea` | teleop on, on Start survey (F19) |
| `/explore_area/_action/cancel_goal` (service call) | `action_msgs/CancelGoal` | teleop on, on Stop survey, and on each `/stop` true while a survey started here runs (F19) |
| `/explore_area/_action/get_result` (service call) | `ExploreArea` result | teleop on, once per finished survey (F19) |
| `/dome_nav/save_map` (service call) | `std_srvs/Trigger` | teleop on, on Save map (F21) |

### Teleop

- **Off by default.** The page has no login, so anyone on the network could
  drive the robot; a launch argument turns teleop on. dome2's `viz` subsystem
  passes that argument, so a viewer started through dome2 can drive.
- **Only while the control is held.** Nothing is published at rest.
- **Stops by itself**: a zero velocity goes out when the control is released,
  when the page's websocket drops, or when commands stop arriving.
- **Capped speeds**: low linear and angular limits, set by parameters.
- **Two speeds (F07)**: each arrow has a single (normal) and a double (fast)
  button. A drive message marked `"fast": true` uses the fast limits, also
  parameters. The page sends only the flag; the bridge sets the speed, and
  sends both pairs of limits to the page for its legend.
- **Never on replay**: with `sim_time` on there is no robot to drive, so the
  control is not shown and nothing is published.

### Go to (F17)

- **Only with teleop on**, for teleop's reason: the page has no login.
- **Unlike the arrows, nobody holds it**: the robot keeps driving to the goal
  after the page closes.
- **A stop cancels it**, so Release does not send the robot off again. No goal is
  accepted while stopped.
- **Never on replay**, like teleop.

### The command bank (F19)

- **A bank of buttons that ask the robot to do something**, apart from the
  map's own toolbar, which only changes the view (Square up, fit and the
  layers). Commands are added one at a time; each is listed here.
- **Only with teleop on, and never on replay**, for Go to's reasons: the page
  has no login, and a command can make the robot move with nobody holding a
  control.
- **Start survey**: sends a goal to the explorer's `/explore_area` action
  (`dome_nav_msgs/ExploreArea`, empty `map_name`), as `dm explore-start` does.
  It needs the stack `dm explore` starts; the page says so when the explorer
  is not answering. **The robot moves.**
- **Stop survey**: cancels every goal on the action, so it also ends a survey
  started elsewhere; the explorer ends with `STOPPED`.
- **The page follows any survey**, whoever started it, from the action's status
  and feedback topics, and asks for each finished one's result to tell done from
  blocked. A run ends only when its own goal is shown finished, or as *lost* if
  the explorer goes away.
- **A stop cancels a survey started from this viewer**, repeated with each
  `/stop` heard while it is still active, so Release doesn't send the robot off.
  A survey started elsewhere is left to its starter.
- **Go to is greyed while a survey runs**: its goal would override the
  explorer's.
- **Save map** (F21): calls slam_manager's `/dome_nav/save_map`, as `dm save-map`
  does, saving over the map of the same name. The reply says only that the save
  started; its ending comes on `/dome_nav/events`, so the page shows every save's,
  whoever asked. Nothing moves, so it also works while stopped and during a survey.
  Greyed while a save runs or slam_manager isn't answering.

### The master stop (F06)

- **On whatever `teleop` says**: stopping is never harder than driving. So a
  view-only page can also release a stop.
- **While `/stop` is true, nothing drives the robot**: twist_mux blocks every
  input except the zeros on `/cmd_vel_stop`.
- **The page shows what was last heard on `/stop`**, from anyone; "unknown"
  until something is heard.
- **The stop holds until released**, even when the page or the bridge goes
  away. While stopped, the bridge republishes it once a second, so a
  restarted twist_mux locks again.
- **Every Stop on the page is this one** (F15): the top bar's and the Drive
  panel's. Only the top bar's button releases. No key stops: `Esc` did until
  2026-12-18, and caused stops nobody meant.
- **Never on replay**, like teleop.

## Function lights (F05)

Each light is green (working), red (worked earlier in this run, not now) or
grey (not seen in this run). Three are judged only from whether a topic has a
publisher on the ROS graph, with no subscription added for them (F26):

| Light | Green while | So green means |
|---|---|---|
| *Vision* | `/oak/image/compressed` has a publisher | the camera package `dome_vision` is running, can/cup detector on or off |
| *Detection* | `/oak/detections` has a publisher | dome_vision's can/cup detector is running |
| *Discovery* | `/semantic/discovered` has a publisher | dome_semantic's discovery node is running |

A publisher shows that the node is up, not that messages are arriving. The
bridge reads the graph on the viewer VM, so these add no work for the Pi. The
full list of lights is in
`process/03-features/done/F05-function-lights.md`.

## Dependencies

- `dome_semantic_msgs` and `dome_semantic` (for its class profiles) on the
  VM; `dome_nav_msgs`, for the explorer's action (F19). No robot package
  depends on `dome_viz`.
