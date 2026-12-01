# Current status

## Open

### Pick up here (2026-12-01)

- **The Drive panel turns at 0.25 rad/s** (was 0.50). Both speeds are now set
  in `config/bridge.yaml`, which `remote.launch.py` loads. Checked on the VM
  by launching the bridge and reading the parameters back.
- **Not yet felt on the robot**: try the slower turn at the next live run.
- **Next: the live session**, TF01.12 and F02's deferred check. The two
  teleop gaps from the 2026-11-30 review are still open (below).

### Next

- **F01**: only TF01.12 left, the live demo plus Pi CPU measurements.
- **F02**: closes after its one deferred check, at the live session.

### Decisions pending

- **Should a stop from any page be honoured?** Today a Stop or release from a
  page that is not the driver is ignored (`chores.md`).

### Open issues

- **I02**: a backwards or stopped `/clock` misreports source ages, and a
  wrong clock hides the robot silently. Read it before touching `lookup` or
  the status logic.

### Check on the next live run

- **Last heard**: stop the robot's stack and confirm the status line counts
  up from then, not from the camera's older age (`chores.md`).
- **Selecting an off-screen object** pans it gently into view with Square up
  on (TF02.2).
- **Battery** comes as `/battery`; the bridge reads `/telemetry/battery`,
  which is temporarily off. See which one returns before changing anything.
- **Laser overlay missing live**: SLAM published `/map` but no `map -> odom`
  transform. If it is still missing, file it against `dome_nav`.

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
