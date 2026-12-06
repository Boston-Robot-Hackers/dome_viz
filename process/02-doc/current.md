# Current status

## Open

### Pick up here (2026-12-06)

- **F08, frontier dots, in progress** (`TF08-frontier-dots.md`). TF08.0–.5
  done: style D (solid 5 cm yellow squares, like RViz) chosen from
  `mockup/frontiers.html`; bridge, `frontiers.py`, view state and page code
  written. **Not yet seen on a page** (the Pi has no browser or `aiohttp`).
- **Next:** pull and build on the VM, explore, check the dots (TF08.7); then
  TF08.6, the tests, and the full suite on the VM.
- **No replay bag for F08:** `ros2 bag record` missed the `/explore` topics
  (below, and `results/TF08-results.md`).
- **Check the dotted trail** after a hard reload (chore, 35–90 % opacity).
- **Literate docs stale:** `17-map_draw.md`, `12-nav.md`, and those for
  `view_state`, `bridge_node`, `nav_inputs`, `app.js`; new module
  `frontiers.py` has none. Run `/literate` when F08 closes.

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
