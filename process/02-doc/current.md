# Current status

## Open

### Status when we left off (2026-12-16, later)

- **F19 (the command bank) is built and checked in the simulator:** a
  Commands panel, first in the sidebar with teleop on, with Start survey, Stop
  survey and Go to (moved from the map's toolbar). 448 tests pass on the VM.
  Only TF19.8 on the robot is left; **the robot moves**.
- **F18 is built;** its blue frontiers were seen on a simulator run. TF18.5, a
  `viz01` replay by the user, is left.
- **A survey ends only on its own goal's status** (F19): an action server's kept
  status message from an earlier explorer can arrive late. See `survey_state.py`.
- **The dome2 rank-file edit is uncommitted** in dome2 (F12's line; F15–F18
  ranked). F19 is unranked.

### Next

**Approved to start: nothing more to code.** What is left needs the user, at
the robot or at a replay. Order is the rank file's (dome2's `stack/backlog-rank.md`).

**Ready, not approved**

- **F12**: close it (`/close-feature 12`); fix its test flags on the way.
- **F11**: TF11.4's live replay, then close; C (TF11.5) is optional.
- **F13, F14**: proposed; each needs its look settled, and a choice on where
  the depth-marks work runs.

**Waiting on something**

- **TF19.8** (the robot, with `dm explore`): Start and Stop survey, then a
  survey ended by STOP and not resumed on Release.
- **TF18.5** (the user, a `viz01` replay): the new walls and Key, both themes.
- **TF09.0** (the user, at the ESP32): unplug, agent-stop and replug timings
  (`results/TF09-results.md`); then **TF09.6**, the live light.
- **TF10.5** (the robot, with `dome_vision` and `floor_clutter`): F10's demo.
- **TF15.3, TF16.3, TF17.7** (the robot): the one-stop check; depth's Wi-Fi
  cost; Go to on the robot.

### Chores

- **Check the dotted trail** after a hard reload (35–90 % opacity).
- **Literate docs stale (2026-12-16):** 01, 02, 04, 05, 06, 07, 08, 11, 12, 13,
  14, 17 and X02. No doc yet: `camera_feed`, `depth_picture`, `frontiers`,
  `goal_point`, `go_to`, `local_costmap`, `page_urls`, `pictures`,
  `robot_controls`, `survey`, `survey_state`, and `commands.js`, `costmap.js`,
  `goto.js`, `stop.js`. Run `/literate` when asked.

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
