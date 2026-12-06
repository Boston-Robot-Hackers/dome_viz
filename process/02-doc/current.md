# Current status

## Open

### Pick up here (2026-12-06)

- **The trail is now a dotted line** (chore, `chores.md`): small dots,
  thinned so they stay apart at any zoom. Not yet seen in a browser; check
  it after a hard reload and tune the size/spacing in `drawTrail` if needed.
- **No feature or task is open.** Next, pick one: measure the Pi's CPU with
  dome2's `station.launch.py` (TF01's and TF05's CPU checks went
  unrecorded), file the other repos' issues below, or start a new feature.
- **Literate docs stale:** `17-map_draw.md` and `12-nav.md` (trail now
  dotted). Run `/literate` when convenient.
- **Ideas the literate docs raised** (not yet chores): the Drive panel's
  Stop vs the master STOP; the stop's republish ends when the viewer quits;
  `teleop.js` assumes `speeds` in the `teleop` message.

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
