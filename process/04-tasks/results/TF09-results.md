# TF09 results

## TF09.0 — The node's name and what the graph shows (2026-12-12, partial)

Measured by a read-only agent on the robot's Pi with the base stack
running (`base.launch.py`, pid 836; the micro-ROS agent `serial --dev
/dev/esp32 --baudrate 921600`, pid 1203). Nothing was launched, stopped,
published or called. The ESP32 was not unplugged and the agent not stopped.

### The node's name

- **`/gendrv`**, from `ros2 node list` on the Pi. The name is the
  firmware's, and also the PlatformIO environment's. The micro-ROS agent
  itself (`-r __node:=micro_ros_agent`) does **not** appear in the node list.
- dome2 agrees: `test/test_cmd_vel_check.py` fixtures name `gendrv` as the
  `/cmd_vel` subscriber, and `process/04-tasks/results/TF14-results.md` row 1
  reads "one subscriber, `gendrv`".
- Namespace `/`, so the full name is `/gendrv`.

### What the graph shows (`ros2 node info /gendrv`)

| | Topic | Type | Rate measured |
|---|---|---|---|
| Subscribes | `/cmd_vel` | `geometry_msgs/msg/Twist` | n/a |
| Publishes | `/odom/unfiltered` | `nav_msgs/msg/Odometry` | 43.5 Hz |
| Publishes | `/imu/data` | `sensor_msgs/msg/Imu` | 43.5 Hz |
| Publishes | `/battery` | `sensor_msgs/msg/BatteryState` | 0.5 Hz (2.0 s apart) |

- Publisher counts by `ros2 topic info -v`: one each on `/odom/unfiltered`
  and `/imu/data`. Both RELIABLE.
- **Node names flicker on the graph.** The same `/imu/data` publisher was
  listed as `gendrv` in one query and as `_CREATED_BY_BARE_DDS_APP_` in
  another a few seconds apart; the same happened for `/odom/unfiltered` in
  an earlier query from a session whose discovery was incomplete. So the
  publisher's node name is **not reliable alone**; `ros2 node list` after a
  few seconds' discovery did list `/gendrv`.
- The page's existing lights do not use the ESP32: *Base* is `/odom`
  (EKF, `ekf_filter_node`, 19.6 Hz); *Battery* is `/telemetry/battery`
  (`battery_telemetry_node`), not the ESP32's `/battery`.
- Other nodes in the list at the time: `battery_telemetry`, `ekf_filter_node`,
  `joint_state_publisher`, `joy_watchdog`, `ld19`, `robot_state_publisher`,
  `rosapi`, `rosbridge_websocket`, `scan_to_scan_filter_chain`,
  `teleop_twist_joy_node`, `twist_mux`, `better_launch_836`.

### Environment note for whoever measures next

From the agent's sandboxed shell, DDS discovery found no nodes until
`FASTDDS_BUILTIN_TRANSPORTS=UDPv4` was set (shared memory is evidently
blocked there). `ros2 node list --no-daemon --spin-time 8` then worked.
Without it `ros2 node list` printed only ros2cli's own nodes. Unverified
whether this affects a normal terminal.

### Existing dome_viz code (read, not run)

- `function_lights.LIGHTS` holds eight lights; `update` requires evidence
  for exactly those.
- `view_state.LIGHT_EVIDENCE` maps each light to a heard or `saw` name;
  `base` is `odom`.
- `bridge_node.push_tick` (1 s timer) already does
  `count_publishers(topic)` for Nav2 and vision and calls `view.saw`. The
  node-name check for option A fits there; `count_publishers` is a
  publisher *count*, which F09 rules out.
- `static/lights.js` `NAMES` gives the labels (Base, Lidar, ...); the page
  draws whatever lights the message carries.

### Still needs the user (hands on the robot)

Not measured, because they unplug or stop things:

1. **Unplug the ESP32's USB cable**: seconds until `/gendrv` leaves
   `ros2 node list` on the Pi, and on the VM; whether it lingers at all.
2. **Stop the micro-ROS agent** (pid 1203, launched by `base.launch.py`):
   the same two timings.
3. **Plug back in**: seconds until `/gendrv` is listed again.
4. In each case, which lights the page shows, *Base* above all (expected
   green while the EKF still publishes `/odom`; the EKF's own behaviour
   with no `/odom/unfiltered` is unverified).
5. Whether a dead ESP32's node lingers on the VM's graph: **no evidence
   either way yet**, so it is the key measurement for choosing A.

## TF09.1 — Recommendation for the user's decision (2026-12-12)

Mockup: `~/mockups/esp32_light.html` (open in a browser; it uses
`static/app.css`). Three cases: all up; ESP32 red with Base still green;
a page with no base, all grey.

**Recommendation: A (node `/gendrv` on the graph), provided TF09.0's
unplug timing shows it leaves the graph within about 10 s.**

- For A: no new subscription, no Wi-Fi load, no spec change; the user asked
  for exactly this; the node is named `/gendrv` and listed.
- Against A, from this run: the node-name column is unreliable for
  individual publishers (flicker to `_CREATED_BY_BARE_DDS_APP_`), so the
  check should use the node list, not a publisher's node name; and whether
  a dead ESP32's node lingers is **unmeasured**. If it lingers long, A
  stays green on a dead board and B is the right choice.
- For B: `/odom/unfiltered` and `/imu/data` come at 43.5 Hz, so freshness
  is a sharp test (QUIET_S is 5 s), and it also catches a live node that
  publishes nothing. Cost: one more subscription, about 43 Hz of Odometry
  over Wi-Fi to the VM, and the spec's "no subscription" line changes first.
  A lighter B: subscribe `/battery` (0.5 Hz, a few bytes) instead; but a
  0.5 Hz rate against QUIET_S 5 s would give a slow red, and it is unverified
  that `/battery` stops with the board.

**Label proposed: `ESP32`**, placed right after *Base*. Alternatives:
`Motors`, `Drive MCU`.

Decisions for the user: (1) A or B; (2) the label; (3) its place in the row.

**Decision 2026-12-12: the user chose option A.** **Label `ESP32`, placed just before *Base*** (the user, not after it as proposed). The recommendation's condition (the node leaves the graph within about 10 s of unplugging) is still unmeasured.

## TF09.0 — The VM sees the node (2026-12-13)

Read-only, from the viewer VM, with base running on the robot:

- `ros2 node list --no-daemon --spin-time 8` listed `/gendrv`.
- A fresh `rclpy` node on the VM did not have it on its first check and had
  it about 0.1 s later.

**Still not measured:** the unplug, agent-stop and replug timings above. They
need the user at the robot.
