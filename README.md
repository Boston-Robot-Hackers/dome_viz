# dome_viz

A friendly view of the DOME robot's map as it is built, running on a
viewer machine on the robot's network (served to any browser there): floor plan, found objects, robot position and
trail, and the camera.

It only watches the robot, with one exception you have to ask for: launched
with `--teleop True`, the page gains a Drive panel that moves the robot.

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

A **Drive** panel appears at the bottom of the sidebar. Hold an arrow to
move; let go to stop. Speeds are low (0.15 m/s, 0.35 rad/s), set in `config/bridge.yaml`.

- **The page has no login.** With teleop on, anyone who can open the page can
  drive the robot, so `make view` and a plain
  `bl dome_viz remote.launch.py` leave it off.
- **Run one teleop at a time.** The pad and navigation use the same
  `/cmd_vel`, and two sources at once fight each other.
- It is never available on a bag replay.

## Development

```bash
cd ~/ros2_ws && source install/setup.bash
python3 -m pytest src/dome_viz/test
```

## License

MIT — see [LICENSE](LICENSE)
