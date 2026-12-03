# Current status

## Open

### Pick up here (2026-12-03)

- **F04 closed**: the live check passed on the robot (RViz goal, explorer,
  SLAM-only run). Files in `done/`; 184 tests pass.
- **Next is F05, function lights**, starting with TF05.0's read-only checks
  on the robot.
- Also today: a stop from a non-driver page stays ignored (decided); the
  trail fix "seems better" live (`history.md`).

### Next

- **F05, function lights**: approved 2026-12-02; TF05.0's read-only checks
  on the robot first.
- **F01**: only TF01.12's live demo and Pi CPU readings left (commands in
  TF01.12).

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
- Split `static/app.js` (592 lines) and `dome_viz/bridge_node.py` (497
  lines) (`chores.md`).
