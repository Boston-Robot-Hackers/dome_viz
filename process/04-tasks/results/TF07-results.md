# TF07 results

## TF07.5 — The tests (2026-12-06, on the Pi)

- **Run on the Pi:** the pure-logic files with `--noconftest` (teleop, master_stop, view_state, floor_plan, wall_fit, nav_state, run_history, function_lights): **136 passed**, including the new teleop tests.
- **Not run:** `test_bridge_node.py`, `test_web_server.py` and the rest. The Pi has no `aiohttp`, and `conftest.py` imports the web server. Run the full suite on the VM after `make pull`.
- `ruff check` and `ruff format --check` clean on the six changed Python files.
- The JS was not syntax-checked: the Pi has no `node`.

## TF07.6 — Live check with the robot (2026-12-06)

- **First try failed:** the legend showed its icons but no text, and the double arrows drove at the normal speed. A 60 s recording on the Pi saw only 0.15 m/s and 0.35 rad/s on `/cmd_vel_page`, the same on `/cmd_vel`; the running bridge reported the right fast parameters (0.25, 0.45).
- **Cause:** the browser kept the old `teleop.js`. Static files are served with no cache headers and no version stamp, so a rebuild can leave a page on old JS.
- **After a forced reload** (Ctrl+Shift+R), the user reported the legend and the fast speeds working.

## TF07.5 — Full suite on the VM (2026-12-06)

The user ran the full suite on the VM after the pull and rebuild, including the bridge, web server and no-cache tests: all pass.
