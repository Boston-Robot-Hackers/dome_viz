---
version: "1.2"
generated: "2026-12-03"
---

# Appendix: the package skeleton

These files make `dome_viz` an installable ROS 2 `ament_python` package. There is little logic in them, but a few choices matter.

## `bridge_node.py`'s entry point

The node itself is the subject of `06-bridge_node.md`. What belongs here is only its `main`, the package's one console script:

```python
def main():
    rclpy.init(signal_handler_options=SignalHandlerOptions.NO)
    signal.signal(signal.SIGTERM, stop_on_sigterm)
    node = BridgeNode()
    try:
        rclpy.spin(node)
    except (KeyboardInterrupt, ExternalShutdownException):
        pass  # Ctrl-C or the launcher's SIGTERM: a normal stop
    finally:
        node.destroy_node()
        rclpy.try_shutdown()
```

**The order of the shutdown is the point.** `rclpy`'s own signal handlers shut the context down first, and a node can't publish on a dead context. This node may owe the robot a zero velocity when it stops, so it has to speak *before* the context goes.

- **`SignalHandlerOptions.NO`** keeps `rclpy` from installing handlers. Ctrl-C then raises `KeyboardInterrupt`, as Python always does.
- **`stop_on_sigterm`** raises the same exception for SIGTERM, which is what a launcher sends. Both signals take one path.
- **`finally`** destroys the node while the context is still valid. `destroy_node` is where the last stop is published.
- **`ExternalShutdownException`** covers a context shut down by something else. It also counts as a normal stop, so no traceback is printed.
- **`try_shutdown`**, not `shutdown`, because in that last case the context is already down.

`test_main_shutdown.py` runs `main` with `rclpy` and the node replaced by mocks, once for each exception, and checks that the node is destroyed and `rclpy` shut down both times.

## `setup.py`

- **`static/`, `launch/` and `config/`** are installed into `share/dome_viz/` by glob, so a new page file, launch file or yaml needs no edit here.
- **They are installed, not read from the source tree.** An edit under `static/` reaches the browser only after `colcon build` and a hard reload.
- **One console script**, `bridge_node`.

## `package.xml`

| Kind | What | Why |
|---|---|---|
| `<depend>` | `rclpy`, `ament_index_python`, `tf2_ros` | the node, finding its installed files, robot poses |
| `<depend>` | `geometry_msgs`, `nav_msgs`, `action_msgs`, `std_msgs`, `sensor_msgs` | standard messages |
| `<depend>` | `dome_semantic_msgs`, `dome_telemetry_msgs` | the DOME stack's own messages |
| `<exec_depend>` | `better_launch` | runs the launchfile |
| `<exec_depend>` | `dome_semantic` | the class profiles behind target names |
| `<exec_depend>` | `python3-aiohttp`, `python3-numpy` | the web server, the floor plan |
| `<test_depend>` | `python3-pytest`, `python3-yaml` | the tests and their fixtures |

Installing the system packages on a new machine takes a longer command than usual:

```bash
rosdep install --from-paths src/dome_viz src/dome_semantic_msgs \
  src/dome_telemetry_msgs src/dome_semantic --ignore-src -y
```

The three sibling packages are built from source and have no apt package. Given only `src/dome_viz`, `rosdep` tries to resolve them as system packages and fails. Listing their paths with `--ignore-src` tells it they are already here.

## `test/test_imports.py`

It lists every module in the package with `pkgutil.iter_modules` and imports each in its own parametrised test. **A new module is covered automatically**, and a missing dependency shows up as one clearly named failure.

## Observations

- **`dome_semantic` is a full runtime dependency** for its class profiles alone. If it ever grows heavy imports at package level, moving the profiles into `dome_semantic_msgs` or a shared config package would keep the viewer light.
- **The package description is written twice**, in `setup.py` and `package.xml`, and the two already differ slightly. Nothing checks them against each other.
- **The import test fails on a machine without `aiohttp`.** That is correct, since it is a declared dependency, but it means the suite is meant for the viewer VM, not the robot.
