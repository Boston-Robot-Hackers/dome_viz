# Current status

## Open

### Pick up here (2026-12-03, third checkpoint)

- **No feature is open.** This session: dome2's `viz` turns the drive arrows
  on, new `make drive`, the make targets source the workspace themselves, and
  the stale literate docs are regenerated. 225 tests pass.
- **First**: commit and push dome2's half (under Next).
- **Then**: the robot checks below, when it is up; then the user picks.

### Next

- **dome2's half of the arrows change is not committed**: launch file, test,
  README and chores in `~/ros2_ws/src/dome2`. Its tests pass.
- **The arrows by the new routes**: `make drive` and dome2's `--options "viz"`
  show the Drive panel and move the robot. Not yet tried in a browser.
- **Shutdown stop, on the robot**: hold an arrow in the Drive panel, stop the
  viewer, and confirm the robot stops. Tested only with stand-ins so far.
- **The "last heard" text** in a browser: stop the robot's stack and read the
  status line. Its source changed on 2026-12-03.

### Open issues

- **I02**: only face 3 is left: a stopped `/clock` at a replay's end pins the
  page at live. Replay only.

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
