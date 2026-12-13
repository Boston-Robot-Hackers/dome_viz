# Current status

## Open

### Pick up here (2026-12-12)

- **F08, frontier dots, closed** 2026-12-12: the user validated TF08.7 live on
  the real robot. **Caveat:** TF08.6's suite run on the viewer VM was never
  done; the suite passes on the robot's Pi (282 passed).
- **F09, a light for the ESP32** (`TF09-esp32-light.md`): TF09.0 partly done,
  TF09.1 prepared. The node is `/gendrv`; recommendation is option A, if
  unplugging shows it leaves the graph within about 10 s. Findings:
  `results/TF09-results.md`; mockup: `mockup/esp32_light.html`.
- **Decided 2026-12-12: option A, label `ESP32`, just before *Base*.**
  **Waiting on the user:** the unplug and agent-stop timings listed in `results/TF09-results.md`. TF09.2 onward is not written.
- **Check the dotted trail** after a hard reload (chore, 35–90 % opacity).
- **Literate docs stale:** `17-map_draw.md`, `12-nav.md`, and those for
  `view_state`, `bridge_node`, `nav_inputs`, `app.js`; new module
  `frontiers.py` has none. Run `/literate` when asked.

### Later

- Measure the Pi's CPU with dome2's `station.launch.py` (TF01's and TF05's
  CPU checks went unrecorded).
- Ideas the literate docs raised (not yet chores): the Drive panel's Stop
  vs the master STOP; the stop's republish ends when the viewer quits;
  `teleop.js` assumes `speeds` in the `teleop` message.

### For other repos (no issues filed yet)

- `dome_nav`: slam_manager never saves the map at run end; a manual
  `/slam_toolbox/save_map` failed ("Failed to spin map subscription").
- `dome_semantic`: confirmed 10 false cups on `viz01`, one the can; confirms
  and later withdraws targets early in a run.
- `ros2 bag record` on the Pi got 0 messages on `/explore/status` and
  `/explore/markers` while a plain subscriber got both (TF08.0, 2026-12-06).
- OAK-D crashed on shutdown during the `viz01` drive.
- Pi: `~/.bashrc` exports `ROBOFLOW_API_KEY` in plaintext; move it to an
  untracked sourced file.

### Watch for

- **Camera images arriving while the page says "not connected"** (seen once,
  2026-11-19, unexplained; `chores.md`). If it recurs, note the exact wording
  and the ages in the status panel.
