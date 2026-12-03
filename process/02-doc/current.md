# Current status

## Open

### Pick up here (2026-12-03)

- **F05 and F01 closed**: their live checks passed on the robot. 205 tests
  pass.
- **No feature is open.** What is left is I02 and the chores below; the user
  picks what comes next.

### Open issues

- **I02**: a backwards or stopped `/clock` misreports source ages, and a
  wrong clock hides the robot silently. Read it before touching `lookup` or
  the status logic.

### For other repos (no issues filed yet)

- `dome_nav`: slam_manager never saves the map at run end; a manual
  `/slam_toolbox/save_map` failed ("Failed to spin map subscription").
- `dome_semantic`: confirmed 10 false cups on `viz01`, one the can; confirms
  and later withdraws targets early in a run.
- OAK-D crashed on shutdown during the `viz01` drive.
- Pi: `~/.bashrc` exports `ROBOFLOW_API_KEY` in plaintext; move it to an
  untracked sourced file.

### Chores

- **Shutdown stop can be lost** if an arrow was released within 50 ms of
  shutdown (`chores.md`). Needs a regression test.
- **Warn once when transforms are rejected as stale** (I02's first fix,
  `chores.md`).
- **"Robot not connected" shows while topics still arrive** (`chores.md`).
- Split `static/app.js` (595 lines), `dome_viz/bridge_node.py` (496) and
  `dome_viz/view_state.py` (320) (`chores.md`).
