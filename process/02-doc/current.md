# Current status

## Open

### Pick up here (2026-12-06)

- **F06 is closed: the page's master stop passed on the robot.** All eight
  demo steps passed (TF06.7 in `process/04-tasks/results/TF06-results.md`).
  The arrows publish on `/cmd_vel_page`, behind dome2's twist_mux.
- **F07 (fast arrows) is built, uncommitted.** Each arrow is a pair: single
  0.15 m/s / 0.35 rad/s, double 0.25 / 0.45, legend under "Drive" (mockup
  option B). Open: run the full suite on the VM (the Pi lacks `aiohttp`),
  then TF07.6, the live check.
- **Open question:** the Pi's CPU cost of running dome2's `station.launch.py`
  on the Pi has never been measured (TF01's and TF05's CPU checks went
  unrecorded).

### For other repos (no issues filed yet)

- `dome_nav`: slam_manager never saves the map at run end; a manual
  `/slam_toolbox/save_map` failed ("Failed to spin map subscription").
- `dome_semantic`: confirmed 10 false cups on `viz01`, one the can; confirms
  and later withdraws targets early in a run.
- OAK-D crashed on shutdown during the `viz01` drive.
- Pi: `~/.bashrc` exports `ROBOFLOW_API_KEY` in plaintext; move it to an
  untracked sourced file.

### Watch for

- **Camera images arriving while the page says "not connected"** (seen once,
  2026-11-19, unexplained; `chores.md`). If it recurs, note the exact wording
  and the ages in the status panel.
