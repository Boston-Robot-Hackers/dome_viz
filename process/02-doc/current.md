# Current status

## Open

### Pick up here (2026-12-02)

- **Live run passed** and **F02 closed** (`history.md`).
- **Trail fix**: points are now fixed in `map` when recorded, so SLAM's
  drift corrections no longer rotate the old trail off the walls. Not yet
  seen live (below).
- **TF01.12**: the bag demo passed; the live demo and Pi CPU readings are
  parked for later, and they close F01.

### Next

- **F01**: only TF01.12's live demo and Pi CPU readings left (commands in
  TF01.12).

### Check on the next live run

- **Trail stays on the walls** over a long run with turns: points are now
  fixed in `map` when recorded (`chores.md`). Needs `colcon build`.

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
