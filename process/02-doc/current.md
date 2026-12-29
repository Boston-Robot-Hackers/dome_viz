# Current status

## Open

### Status when we left off (2026-12-29)

- **F27 built: the map shows the map's own cells.** Every occupied cell is one
  dot; no wall lines, no wall and clutter split, no Square up. The view is
  fixed with x up and y left. `wall_fit.py` is deleted. **The page's drawing
  has not been seen**: the user's look (TF27.4) and Go to in the simulator
  (TF27.5) are owed.
- **I04 fixed** (a STOP cancels Nav2's goals only while the page's own Go to
  runs); unit-tested, not tried in the simulator or on the robot.
- **F22:** the user looked at the `f22a` replay ("it looks fine") and the
  tests for TF22.2–TF22.4 are written. It now waits on F23.
- **F23 stays a draft:** the user chose to keep to dome_viz-only work, to
  avoid conflicts with dome_semantic/F39.
- **Closed as moot by F27:** I06, I07; F11 and F18 moved to `deferred/`.
- 489 tests pass (fewer than before: the fitting's tests went with it).

### Next

**Approved to start: F22, which now waits on F23.** The user's look on the
`f22a` replay and the tests for what is built are done (2026-12-29). Order is the rank file's (dome2's `stack/backlog-rank.md`).

**Approved**

- **F22** (discovered objects on the map and the camera picture): look
  settled (`results/TF22-results.md`); TF22.2–TF22.4 built, looked at and
  tested. The camera overlay (TF22.5, TF22.6) and its tests wait on F23.
- **F25** (the camera panel opens on the plain image) and **F26** (*Vision*,
  *Detection* and *Discovery* lights): built and tested (2026-12-29); the robot demos are
  owed (TF25.5, TF26.5).

- **F27** (the map shows the map's own cells: no wall lines, no wall and
  clutter split, no Square up; x up, y left): built and tested (2026-12-29).
  Owed: the user's look on a replay (TF27.4) and Go to in the simulator
  (TF27.5). F11 and F18 are superseded, in `deferred/`.

**Ready, not approved**

- **F23** (dome_semantic publishes each object's pixel box): draft, filed here,
  work in dome_semantic.
- **F24** (dome_semantic sends a rotated footprint): draft, filed here; stage 2
  of F22's symbols.
- **F13**: proposed; needs its look settled, and a choice on where the
  depth-marks work runs (could use F23's message shape).

**Waiting on something**

- **TF19.8** (the robot, with `dm explore`): Start and Stop survey, then a
  survey ended by STOP and not resumed on Release.
- **TF09.0** (the user, at the ESP32): unplug, agent-stop and replug timings
  (`results/TF09-results.md`); then **TF09.6**, the live light.
- **TF10.5** (the robot, with `dome_vision` and `floor_clutter`): F10's demo.
- **TF21.5** (the simulator, then the robot with `dm slam`): the Save map button.
- **TF15.3, TF16.3, TF17.7** (the robot): the one-stop check; depth's Wi-Fi
  cost; Go to on the robot.

### Chores

- **Check the dotted trail** after a hard reload (35–90 % opacity).
- **Literate docs stale (2026-12-29):** 02, 04–09, 11–14, 16–18, X01, X02
  and X03. **01 covers `wall_fit`, which is deleted.** No doc yet: `camera_feed`, `depth_picture`, `discovered`,
  `frontiers`, `goal_point`, `go_to`, `local_costmap`, `map_save`,
  `map_save_state`, `page_urls`, `pictures`, `robot_controls`, `survey`,
  `survey_state`, and `commands.js`, `costmap.js`, `found.js`, `goto.js`,
  `save_map.js`, `stop.js`, `tabs.js`. Run `/literate` when asked.
- **The floor plan explainer is stale** (`from-occupancy-grid-to-floor-plan.md`):
  F27 removed the fitting it explains. Rewrite or delete, the user's call.
- **Explainers, left for the user:** keep or drop the four `viz01` numbers in
  `placing-sensing-on-the-map.md` (measured without a go); its worked ray gives
  −0.002, not the −0.004 printed; it and the floor plan one run long (about
  5,500 words).
- **`bridge_node.py` is 435 lines**, over the style guide's ~300 again; a split
  needs the user's go.

### Open issues

- **I03 fixed, unchecked on the robot:** the bridge sends `/stop false` once at
  startup. After a viewer restart the page should not say "stop state unknown".

- **I04 fixed (2026-12-29), unchecked on the robot:** a STOP after a Go to
  that has ended should leave the explorer's goal alone (see the issue's
  *Resolution* for the steps).

- **Found while writing the explainers (2026-12-23), none fixed:**
  - **I05**: the status reads "live" before a new run has a map.
  - **I08**: a goal or "exploring" can stay shown after Nav2 or the explorer goes.
  - **I09**: a release not heard back is undone after 1 s (maybe only wording).
  - **I10**: a joining page can get one trail point twice (harmless).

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
