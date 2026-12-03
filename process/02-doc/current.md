# Current status

## Open

### Pick up here (2026-12-02, later)

- **F04, Nav2 goal and path**: TF04.0–TF04.6 done. The map shows Nav2's
  route and goal flag, and a Navigation panel says "Exploring" / "Heading
  to the goal · 2.3 m left" / "Arrived". Checked on a `wed03` replay.
- **No extra Pi load**: Nav2's 100 Hz feedback is not subscribed; the
  distance is the plan's length.
- **F05, function lights**: approved, starts after F04's live check.
- Earlier today: live run passed, F02 closed, trail fix (`history.md`).

### Next

- **F04**: TF04.0–TF04.6 done; only TF04.7, the live check on the robot,
  is left (send a goal, watch it end, run the explorer, and a SLAM-only
  run looks unchanged).
- **F05, function lights**: approved 2026-12-02; starts after F04, with
  TF05.0's read-only checks on the robot.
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
- Split `static/app.js` (592 lines) and `dome_viz/bridge_node.py` (497
  lines) (`chores.md`).
