# Current status

## Open

### Status when we left off (2026-12-13)

- **F09 (ESP32 light) and F10 (camera picture dropdown) are built and
  merged;** 311 tests pass on the viewer VM. Neither has been tried with the
  real robot, so both stay in `notdone/`.
- **F09 rests on an unmeasured timing.** It is built as option A (`/gendrv` in
  the node list). If the node stays listed much past 10 s after an unplug,
  switch to option B (`TF09-esp32-light.md`, *Outstanding*).
- **F08's caveat is settled:** the full suite has now run on the viewer VM.

### Next

**Approved to start: nothing more to code.** What is left needs the user at
the robot.

**Waiting on something**

- **TF09.0** (the user, at the ESP32): the unplug, agent-stop and replug
  timings, listed in `results/TF09-results.md`.
- **TF09.6** (TF09.0, and the robot): the live light, and whether the top bar
  still fits with nine lights.
- **TF10.5** (the robot, with `dome_vision` and `floor_clutter`): F10's demo.

### Chores

- **Check the dotted trail** after a hard reload (35–90 % opacity).
- **Literate docs stale:** 04, 05, 06, 07, 08, 11, 12, 13, 14, 17 and X02.
  `frontiers.py` and `pictures.py` have none. Run `/literate` when asked.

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

- **The *Camera* age counts frames of any watched picture** (F10). With two
  pages on different pictures it can look fresh on a page whose own stopped.
- **Camera images arriving while the page says "not connected"** (seen once,
  2026-11-19, unexplained; `chores.md`). If it recurs, note the exact wording
  and the ages in the status panel.
