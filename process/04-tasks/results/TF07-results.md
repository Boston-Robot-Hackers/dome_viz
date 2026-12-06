# TF07 results

## TF07.5 — The tests (2026-12-06, on the Pi)

- **Run on the Pi:** the pure-logic files with `--noconftest` (teleop, master_stop, view_state, floor_plan, wall_fit, nav_state, run_history, function_lights): **136 passed**, including the new teleop tests.
- **Not run:** `test_bridge_node.py`, `test_web_server.py` and the rest. The Pi has no `aiohttp`, and `conftest.py` imports the web server. Run the full suite on the VM after `make pull`.
- `ruff check` and `ruff format --check` clean on the six changed Python files.
- The JS was not syntax-checked: the Pi has no `node`.
