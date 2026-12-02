# Current status

## Open

### Pick up here (2026-12-02)

- **Live run passed**: turns at 0.35 rad/s, battery, laser overlay, "Last
  heard" and Square up panning all checked on the robot (`history.md`).
- **F02 closed.**
- **Next: TF01.12**, the live demo plus Pi CPU measurements, which closes
  F01. The two teleop gaps from the 2026-11-30 review are still open
  (below).

### Next

- **F01**: only TF01.12 left, the live demo plus Pi CPU measurements.

### Decisions pending

- **Should a stop from any page be honoured?** Today a Stop or release from a
  page that is not the driver is ignored (`chores.md`).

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
- Split `static/app.js` (592 lines; `chores.md`).
