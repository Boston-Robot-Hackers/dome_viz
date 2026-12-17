# dome_viz

A friendly view of the DOME robot's map as it is built, running on a
viewer machine on the robot's network (served to any browser there): floor plan, found objects, robot position and
trail, and the camera.

It only watches the robot, apart from a Stop button that is always there and one
exception you have to ask for: launched with `--teleop True`, the page gains a
Drive panel and a Commands panel (Start and Stop survey, Go to, which move the
robot, and Save map).

## Installation

A ROS 2 package. On the viewer machine, in a ROS 2 workspace:

```bash
cd ~/ros2_ws/src
git clone <repo url> dome_viz
cd ~/ros2_ws
colcon build --packages-select dome_viz
source install/setup.bash
```

## Usage

```bash
make          # list targets
make view     # live robot, view only
make drive    # live robot, and the page can drive it
```

The targets source the workspace themselves. From any other directory, use
`make -C ~/ros2_ws/src/dome_viz view`.

### Driving the robot from the page

```bash
make drive                                  # or: bl dome_viz remote.launch.py --teleop True
bl dome2 station.launch.py                  # dome2's station turns it on too
```

A **Drive** panel appears at the foot of the live panel, left of the map. Hold
an arrow to move; let go to stop. Each direction has two arrows: the single arrow drives
at 0.15 m/s or 0.35 rad/s, the smaller double arrow at 0.25 m/s or 0.45 rad/s.
All four speeds are set in `config/bridge.yaml`, and the panel's legend shows
them.

- **The page has no login.** With teleop on, anyone who can open the page can
  drive the robot, so `make view` and a plain
  `bl dome_viz remote.launch.py` leave it off.
- **The arrows publish `/cmd_vel_page`**, one of dome2's `twist_mux`
  inputs. The pad wins over the arrows, and the arrows over Nav2.
- It is never available on a bag replay.

### Commands

With teleop on, a **Commands** panel sits first in the live panel, left of the
map: buttons that ask the robot to do something, apart from the
map's own view buttons.

- **Start survey** starts the explorer, as `dm explore-start` does. It needs the
  stack `dm explore` starts; the panel says so when the explorer isn't
  answering. **The robot moves**, with nobody holding a control.
- **Stop survey** ends the survey, whoever started it; the robot halts where it
  is. The panel shows the survey's progress and how it ended.
- **Go to**: press it, then click the map, and Nav2 drives the robot there.
  Greyed while a survey runs, whose goals it would override.
- **Save map** saves the map being made, as `dm save-map` does, over the saved one
  of the same name. Nothing moves. A line says how the last save ended, whoever
  asked for it. Greyed when no map is being made, as with `dm nav2`.
- **STOP also ends a survey this page started**, so Release doesn't send the
  robot off again.

### Master stop

A red **STOP** sits in the top bar on every page, **teleop on or off**. Press it, or `Esc`, and **nothing drives the robot**: not the pad, the arrows, Nav2 or dome_control's behaviours.

- **Release** lets them drive again. Whatever is still sending, Nav2 mid-goal for example, drives at once.
- The stop needs dome2's base, whose `twist_mux` does the blocking. The page publishes `/stop` (`std_msgs/Bool`) and 5 zero velocities on `/cmd_vel_stop`.
- **It holds until released**, even if the page or the viewer goes away. From a terminal: `ros2 topic pub --once /stop std_msgs/msg/Bool "{data: false}"`.
- The label says "stop state unknown" until something has been heard on `/stop`. STOP still works then.

## Development

```bash
cd ~/ros2_ws && source install/setup.bash
python3 -m pytest src/dome_viz/test
```

## License

MIT — see [LICENSE](LICENSE)
