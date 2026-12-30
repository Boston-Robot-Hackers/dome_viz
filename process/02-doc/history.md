# History

## 2026-11-13

- **Bootstrapped** from the j3 kit (`~/j3`). Public GitHub repo
  `Boston-Robot-Hackers/dome_viz` created.
- **F01, live map view, approved.** Task file TF01 (TF01.0–TF01.12).
- **TF01.0 done**: aiohttp + plain canvas (`notes.md`, "Web stack").
- **TF01.1 done**: layout agreed (`process/02-doc/layout.md`), mockup in
  `~/mockups/`, published at https://claude.ai/artifact/H16mhXiNCF5SCbWkBYuQQH,
  then extended with a run ticker and four graphs.
- **Replay bag `viz01` recorded** on the robot: 446 s, with `/map` and
  `/oak/image_annotated_compressed`.

## 2026-11-14

- **TF01.2 done**: `ament_python` package skeleton; builds, import test
  passes. `ruff.toml` ignores `ERA001` (it reads the stamped header lines as
  code).
- **TF01.3 done**: `floor_plan.py` and `wall_fit.py` (thresholds, specks,
  holes, straight wall segments, steady walls between map updates).
  `package.xml` gained `python3-numpy` and `python3-yaml`.
- **TF01.3 bug fix** (`chores.md`): the room's direction now locks only once
  there is enough wall (200 cells or 3 m fitted). It used to lock on the
  first 6-cell map, tilting every wall for the run.
- **TF01.4 done**: `view_state.py` and `run_history.py`. **Run start is a
  quiet gap**: all robot sources silent over 30 s, then a message.
- **Development moved to the viewer VM**: the Pi lacks `aiohttp` and `ruff`.
  Test data copied into `test/fixtures/` (the `f36run6` map; semantic maps
  `f36run6`, `viz01`, `viz01replay`).
- **The VM is set up and verified**: ROS kilted, Python 3.12, `aiohttp`
  3.9.1, `ruff` 0.16.1, `pydantic` 2.13.4; `dome_semantic_msgs`,
  `dome_telemetry_msgs` and `dome_semantic` all present in `~/ros2_ws/src`;
  `core.hooksPath` set to `.githooks`.
- **`CLAUDE.md`'s `rosdep` command was wrong** and could never have worked:
  three `package.xml` deps are workspace source packages, so all four paths
  and `--ignore-src` are needed (`chores.md`).
- **TF01.5 done**: `web_server.py` ran for the first time and needed no
  changes. One test did — `caplog` captures nothing in this workspace
  because ROS's `launch.logging` sets `propagate = False` on every logger
  (`notes.md`). First `ruff` run on the package: clean, two lines reflowed.
- **TF01.6 done**: `bridge_node.py` and 11 tests, passing first run. The
  camera subscription is reconciled on the executor's thread from the pose
  timer, because `on_camera_change` arrives on the web server's thread.
  `package.xml` gained `ament_index_python` and a `geometry_msgs` test dep.
- **TF01.7's page written**: `static/index.html`, `app.css`, `app.js`. The
  map renders correctly from live data — **confirmed in a browser** (the
  `OccupancyGrid` row flip is right). Two bugs found and fixed while testing:
  `element.hidden` could not hide the "waiting for the map" overlay, because
  an author `display: grid` beats the UA stylesheet's `[hidden]` rule on
  origin precedence; and the page's assets must be `colcon build`-ed to reach
  the browser (`notes.md`, "Editing `static/` needs a `colcon build`").
- **First live run against the robot**, rather than a bag. The map, pose and
  run ticker all worked. It exposed **I01**: a dead robot still reports
  "live" at a frozen pose, because `Time()` TF lookups keep succeeding from a
  stale buffer and the pose timer then refreshes its own liveness.
- **Replay bags copied to the VM's `~/.dome/bags/`** (see below)

## 2026-11-15

- **I01 fixed and closed**: `bridge_node.lookup` rejects any transform older
  than `TF_STALE_S` (2 s), because a `tf2` buffer only prunes as new
  transforms arrive, so a dead publisher's last one was returned for ever.
  `ViewState` needed no change — with no pose message, every source falls
  quiet and `QUIET_S` reaches `not_connected` unaided. Verified against a
  publisher that genuinely dies: robot undrawn after 2 s, `not_connected`
  after 7 s.
- **TF01.7 done**: the page's manual browser test passed on all eight steps,
  against live robot data and `viz01`. Laser rays darkened at the user's
  request (a chore).
- **TF01.8 done as far as `viz01` can show it**: `static/panels.js` — object
  markers, objects list and detail, camera panel, status line with
  per-source details, offline banner, and the four run graphs. The user
  approved the page. **The objects half is unverified**, because `viz01`
  carries no `/semantic/targets`. `view_state` gained one field, the raw
  `label`, which the page needs for each object's icon and colour.
  **The camera round-trip is proven**: 2373 JPEG frames after a toggle.
- **TF01.9 done**: `launch/view.launch.py`, `make view`, `make replay`.
  **Rewritten to use `better_launch`** after the user pointed out that every
  DOME package launches with `bl` — which also removed all the substitution
  handling, and moved `page_urls` into the package because a `better_launch`
  launchfile runs at import time and so cannot be unit tested.
- **TF01.10 done**: `viz01` confirmed to carry `/map` and the camera; record
  and replay commands written into `notes.md`.
- **TF01.11 done**: 87 tests, `ruff` clean, including an end-to-end test that
  drives the real bridge and real web server and asserts over a websocket.
- **I02 filed** (open): a backwards `/clock` makes source ages negative, and
  a wrong clock now hides the robot entirely — the second half being a
  consequence of I01's fix that fails silently.
- **F02 filed** (not approved): square up the map so the walls run
  horizontal and vertical. The angle already exists in
  `FloorPlanner.angle_rad`. The user chose to have the grid rotate with the
  map; `layout.md` amended. (`viz01` 172 MB with
  `/map` and the camera, `f36run6` 30 MB). Transfers first failed with
  `Received message too long`: the Pi's `~/.bashrc` printed on
  non-interactive sessions, which breaks `rsync`, `scp` and `sftp` alike.
  The `~/rosutils/*.bash` echoes are now guarded with `case $- in *i*)`.

## 2026-11-16

- **TF01.8 done.** The objects half checked by the user against `viz01`
  replayed with `dome_semantic` live on the VM: pins and chips, selection,
  lost-object fading, chip collisions and list grouping all pass. Recipe in
  `current.md`, "Replaying with objects and a floor plan".
- **Decided: the objects list mirrors `dome_semantic`'s confirmed map**
  (F01, Decisions). Targets it withdraws vanish from the page.
- **Two page bugs fixed** (`chores.md`), both found by the literate docs:
  dragging the map no longer deselects (checked in the browser), and "last
  heard" reports the newest source age (check deferred to TF01.12, since a
  replay never leaves "live").
- **I02 gained a third face**: a stopped `/clock` at the end of a replay pins
  the state at live.
- **`/start` slimmed** to read only `current.md`, synced from `~/j3`;
  `CLAUDE.md` gained the template's "Hazards before any edit" section.
- **Laser no longer lags** (`chores.md`): ~96 % of scans were dropped
  because each was looked up before TF reached its stamp. The newest scan
  now waits and is retried on the pose timer. Measured with a probe on
  `viz01` (24 of 647 resolved before); user confirmed the rays keep up.
- **F01 page tweaks, all approved**: walls thinner and light steel blue
  (TF01.13), every occupied cell drawn as a grey square (TF01.14), a Key
  panel in the sidebar (TF01.15). The object class colours, defined in the
  mockup but never in `app.css`, now are.
- **F02 approved and built**: the view squares the room up, with a Square up
  toggle. Every replay check passed but one, deferred to the live session.
- **`make view` / `make replay`** now say which clock each uses and refuse
  the mix-ups that silently drew no robot (twice today).
- **TF01.16 done** (by-eye check passed on a replay): the robot, trail, laser
  and object markers show from the first odometry, with `odom` standing in
  for `map` until the run's first map. Markers had been gated on the map
  alone, so cans listed "in view" had no pin.
- **Diagnosed a blank page**: a bag played from another machine after
  `make view` started, so the wall-time bridge rejected every transform as
  three days stale. Chore logged to warn on this.

## 2026-11-17 to 2026-11-19

- **Fix**: the bridge exits cleanly when a launch is stopped
  (`ExternalShutdownException`).
- **`view.launch.py` renamed to `remote.launch.py`** (commit `b3992ec`).
- **Chore logged**: "Robot not connected" shows while topics are still
  arriving.

## 2026-11-30

- **F03, teleop control, approved and built**, with a spec amendment: the
  page's first and only output to the robot (`spec.md`, *Outputs*).
- **TF03.0 to TF03.4 and TF03.6 done**: docs brought in line, the `Teleop`
  rules class, drive messages in the web server, the bridge publishing
  `/cmd_vel`, the `teleop` launch argument, end-to-end tests. Suite: 145
  passed, 1 skipped.
- **`main` handles SIGINT and SIGTERM itself**, so the stop owed on shutdown
  can still be published.
- **Tests moved to ROS domain 97** (`test/conftest.py`), since they now
  publish `/cmd_vel`.
- **TF03.5 written on the Pi, unseen in any browser.** Pushed so it can be
  tried on the VM.
- **Checkpoint review found two teleop gaps**, both logged in `chores.md`: a
  lost stop when shutdown follows a release within 50 ms, and a stop from a
  non-driving page being ignored.
- **TF03.5 and TF03.7 done, F03 closed.** The user saw the Drive panel on
  the VM, then drove the real robot from the page and reported the tab-close,
  Wi-Fi-drop and teleop-off checks all worked. The base takes `Twist`.

## 2026-12-01

- **Drive panel turn speed 0.50 → 0.25 → 0.35 rad/s**, at the user's
  request. The teleop speed parameters moved into `config/bridge.yaml`, loaded by
  `remote.launch.py` (chore). A test checks every yaml key is a declared
  parameter at the same default.

## 2026-12-02

- **Live run, all passing** (checked by the user):
  - Drive panel turns at 0.35 rad/s feel right on the robot.
  - Battery shows; it arrives on `/telemetry/battery`, which the bridge
    reads, so no change was needed.
  - The laser overlay is correct, so `map -> odom` is published; nothing to
    file against `dome_nav`.
  - "Last heard" counts up from when the robot's stack stopped
    (`chores.md`).
  - Selecting an off-screen object pans it into view with Square up on.
- **F02 closed**: the deferred TF02.2 check passed; 148 tests pass. F02 and
  TF02 moved to `done/`.
- **Trail fix** (chore): the trail stored `odom` points and drew them all
  through the current `map -> odom`, so each SLAM drift correction rotated
  the old trail off the walls. Points are now fixed in `map` when recorded.
- **TF01.12 step 1 passed**: the `viz01` bag demo, in the VM's browser and
  on the Mac. The live demo and Pi CPU readings are parked.
- **F04, Nav2 goal and path, approved and built to TF04.6.** Checked on the
  robot (TF04.0) with three recordings; kept `wed03`. Findings that shaped
  it: the explorer preempts its own goals by aborting or by cancelling
  ~1 s before the next; ended goals linger in the status list; Nav2's time
  estimate is too noisy to show. Decisions: no time estimate; a cancel
  shows nothing; **Nav2's 100 Hz feedback dropped** to add no load on the
  Pi, the distance left is the plan's length. New `nav_state.py`,
  `nav_inputs.py`, `static/nav.js`; route and Navigation panel checked by
  the user on a `wed03` replay. 184 tests.
- **F05, function lights, approved**: a row of green/red/grey lights for
  nine robot functions, judged with no extra load on the Pi.

## 2026-12-03

- **F04 closed**: TF04.7's live check passed on the robot — RViz goal,
  explorer (started with the `/explore_area` action, `explore-split`
  preset), and a SLAM-only run unchanged. 184 tests.
- **Decided: a stop from a page that isn't the driver stays ignored** —
  only one viewer is used in practice (`chores.md`).
- **Trail fix checked live**: after the RViz goal and an explorer run the
  trail "seems better" (user). Watch it on longer runs.
- **F05, function lights, built to TF05.4**: eight lights in the top bar,
  green, red or grey, approved by the user in the browser. New
  `function_lights.py` and `static/lights.js`. TF05.0's checks on the robot
  settled the evidence. Decisions: **no "Link" light** (it repeated the
  status line); **"Localized", not "SLAM"** (AMCL publishes the same
  transform). 205 tests. Only the live check, TF05.5, is left.
- **F05 and F01 closed**: TF05.5 and TF01.12 passed on the robot (user): the
  lights, the live demo and the Pi CPU checks. CPU figures not recorded.
  205 tests.
- **Shutdown stop fixed**: shutting down with an arrow held, or just let go,
  always sends the zero now.
- **I02, two of its three faces fixed**: a restarted replay starts a new run,
  and a viewer on the wrong clock says so once. Only the stopped `/clock` at
  a replay's end is left.
- **Decided: any sign of life counts as connected** (user), a message or any
  working function light, so the status line and the lights always agree.
- **Files split**, no behaviour change: `robot_inputs.py`, `class_labels.py`,
  `tf_poses.py`, `page_messages.py` and `static/map_draw.js`. 220 tests.
- **Decided: dome2's `viz` includes the drive arrows** (user); the default in
  this package stays off. New `make drive`.
- **`make view` and `make replay` fixed** for a terminal that has not sourced
  the workspace (`chores.md`). 225 tests.
- **Literate docs brought up to date**: `X01`, `X02` (new Makefile section)
  and `02-floor_plan`.

## 2026-12-04

- **Three robot checks passed** (user): the Drive panel shows and moves the
  robot by both new routes (`make drive`, dome2's `--options "viz"`); the
  robot stops when the viewer is stopped mid-hold; the "last heard" text
  reads correctly in a browser with the robot's stack stopped.
- **I02 closed** (user's decision): face 3, the stopped `/clock` at a
  replay's end, is accepted with no code change. `make replay` ends the
  viewer with the bag, so the page reads "Not connected to the viewer".

## 2026-12-05

- **F06, master stop on the page, built** (TF06.0 to TF06.6): `MasterStop`
  rules class, `stop`/`release` page messages, the bridge on `/stop` and
  `/cmd_vel_stop`, the arrows moved to `/cmd_vel_page`, the STOP control and
  banner. The page's half of dome2's F14.

## 2026-12-06

- **F06 closed.** TF06.7, the live check, passed: steps 1, 3 and 7 in
  dome2's F14 demo on 2026-12-05, the rest reported passing by the user.
- **F07 closed**: fast double arrows (0.25 m/s, 0.45 rad/s) beside the
  single ones, a speed legend under "Drive" (mockup option B). Full suite
  passed on the VM. A browser kept the old `teleop.js` after the rebuild;
  the server now sends `Cache-Control: no-cache` (`chores.md`).
- **Literate docs current.** New chapter `18-master_stop.md`; 05, 06, 07,
  09, 17 and X02 refreshed for F06/F07.
- **Robot marker froze with no trail** after the robot stack restarted: the
  `odom` frame did not exist yet. It recovered by itself; no dome_viz fault
  found.
- **Trail drawn as a dotted line**: one small dot per point, thinned so dots
  stay about three diameters apart on screen at any zoom; the Key's swatch
  matches (`chores.md`).
- **Trail dots**: the thinning was dropped again and the dots made more
  opaque (35–90 %).
- **F08, frontier dots, started**: spec extended with `/explore/markers`;
  TF08.0–.5 done (mockup option D chosen, code written, not yet seen live).

## 2026-12-12

- **F08, frontier dots, closed.** TF08.6 (tests, 2026-12-08) and TF08.7: the
  user validated the dots live on the real robot (their report, no details
  recorded). Caveat: the full suite was never run on the viewer VM; it
  passes on the robot's Pi, 282 tests.
- **Camera topic renamed** in `bridge_node.py`, the spec and the mockup:
  `/oak/image_annotated_compressed` became `/oak/image_annotated/compressed`.
- **F09, ESP32 light**: TF09.0 read the node (`/gendrv`), its topics and
  rates; TF09.1 prepared with a mockup, awaiting the user's choice.

## 2026-12-13

- **F10, choose the camera picture**: mockup settled, then TF10.1–.4 done. New
  `pictures.py`; each page picks its own topic, and the bridge subscribes only
  to picked topics that are published. TF10.2 corrected: an unavailable pick
  is kept, not refused. TF10.5 (the robot) is open.
- **F09, ESP32 light**: TF09.2–.5 done as option A, the user's choice of
  2026-12-12. The unplug timing it rests on is still unmeasured.
- **F08's caveat settled**: the full suite ran on the viewer VM, 311 passed
  with F09 and F10 in.

## 2026-12-13 to 2026-12-14 (recorded 2026-12-16 from the task files)

- **F15, one stop**: TF15.0–.2 done; the Drive panel's Stop is the master stop.
- **F16, depth pictures**: TF16.0–.2 and .4 done; the bridge colours depth on
  the VM.
- **F17, Go to button**: TF17.0–.6 done and checked in the simulator; 388
  passed on the VM.
- **F11, walls at their own angle**: version B built (TF11.1–.3); checked on the
  low6 and low7 map sequences.
- **F12, local costmap**: built, and TF12.5 checked on the robot by the user
  (1.67 Hz, 6.2 KB/s).

## 2026-12-16

- **F18, walls drawn like a highlighter**, from the chore of 2026-12-15. Mockup
  `~/mockups/walls_highlighter.html` from viz01, two rounds: the user chose C, the
  narrow marker (7 cm yellow over ink wall points), and **blue frontiers**
  (`#2563eb` / `#60a5fa`), replacing F08's yellow, which would read as a wall.
- TF18.1–.4 done: `drawWalls`, `app.css`, the Key; new `test_page_look.py`
  (15 tests). Full suite 403 passed on the VM.
- **F19, the command bank**, asked for by the user: the spec change approved
  (commands with teleop on, never on replay). TF19.1 checked the explorer's
  action in the simulator (`results/TF19-results.md`). Mockup
  `~/mockups/command_bank.html`, two rounds: **B, a Commands panel first in the
  sidebar, small buttons**; Go to moves in; a STOP cancels a survey started
  here; the page follows and can stop any survey; Go to greyed during one.
- TF19.2–.7 done: `dome_nav_msgs` dependency; `survey.py` and `survey_state.py`;
  `commands.js`; spec, layout and README. A flaky test found that a late,
  kept status message could end a live survey: a run now ends only on its own
  goal's status. 448 passed on the VM. TF19.8 done in the simulator; the robot
  is left.
- **F20, the sidebar in tabs**, asked for by the user (2026-12-16): first a
  wider sidebar with the graphs two by two; measured at the user's 1236 × 768,
  that was still 111 px too tall, so tabs. Mocked up on the real page in the
  simulator, two rounds: the map may shrink (460 px sidebar); **Commands never
  disappears**, so it sits above the tabs. Run · Drive · Camera · Objects; Run
  first, the last tab remembered; the camera keeps sending off its tab.
  `static/tabs.js`; 8 page tests; 456 passed. Checked on the simulator's page
  (`results/TF20-results.md`); the user's look is left.

- **F12 closed** (`/close-feature 12`): 456 tests pass, 15 of them on the
  costmap; task and feature files moved to `done/`.
- **F20 rebuilt as two panels** (TF20.7–TF20.11): a live panel left of the map
  (Commands, camera, Drive; 300 px) and Run and Objects tabs right of it
  (360 px); graph time labels at the ends only. 462 tests pass. The user
  approved the look.
- **F20 closed** (`/close-feature 20`): 41 page tests pass; task and feature files
  moved to `done/`.

## 2026-12-17

- **F21, the Save map button**, built: `map_save.py`, `map_save_state.py`,
  `save_map.js`; buttons two to a row. 485 tests passed on the Pi. TF21.5
  (the simulator, then the robot) is left.

## 2026-12-18

- **I03 fixed:** the bridge sends `/stop false` once at startup, so the page
  learns the stop's state, and a lock left by a dead viewer is cleared.
- **`Esc` no longer stops the robot:** it fired when meant for something else.

## 2026-12-22

- **Object view after the can and cup detector goes:** `/oak/image_annotated`
  and `/semantic/targets` both come from that detector, which is to be
  deprecated. **F22** (discovered objects from dome_semantic F39 on the map
  and the camera picture) approved. **F23** drafted: dome_semantic projects
  each object into the picture, the browser draws it (the user chose this
  split).
- **F14 closed, not built:** replaced by F22, since F39 publishes the low
  objects itself.
- **F22's map layer and *Found* list built** (TF22.0–TF22.4) and checked on
  the `f22a` replay: `discovered.py`, `found.js`, and **Found**, **Maybe** and
  **Rejected** view buttons (`results/TF22-results.md`).
- **F24** drafted: a rotated footprint for each object, from dome_semantic.
- **Wall lines** thinner and see-through, with a view button to hide them; wall
  points smaller. Asked for on the live robot.
- 492 tests pass on the VM.

## 2026-12-23

- **Module docstrings audited:** seven corrected (`robot_controls`,
  `view_state`, `bridge_node`, `depth_picture`, `floor_plan`,
  `remote.launch.py`, `__init__`).
- **`.claude/algorithm.md` added** (the guide for Mechanism explainers) and
  **five explainers written** in `process/06-algorithms/`, by five parallel
  writers; pictures from `viz01`. All 72 pseudocode listings then checked
  against the code at `45631d4`; three explainers corrected in small ways
  (version 2).
- **Issues I04 to I10 filed** from what the writers found; each confirmed by
  reading the code or by running the planner over `viz01` and `f22a`.

## 2026-12-29

- **F25 and F26 built and tested** (commit `20898b7`): the plain camera view,
  and the *Vision*, *Detection* and *Discovery* lights. Robot demos owed.
- **F22:** the user's look on the `f22a` replay; 23 tests written for
  TF22.2–TF22.4 (`test_discovered.py` is new).
- **I04 fixed:** `GoTo.on_goals` follows the page's goal in Nav2's status
  list, so a stop after it has ended sends no cancel. Six tests.
- **F27 built:** the yellow wall lines, the wall and clutter split and Square
  up removed; every occupied cell drawn; the view fixed with x up and y left.
  `wall_fit.py` and `FloorPlanner` deleted.
- **Closed as moot:** I06 and I07. **Superseded, in `deferred/`:** F11, F18.

## 2026-12-30

- **F27 closed:** the user confirmed the drawing (TF27.4) and Go to in the
  simulator (TF27.5), both on the simulator's page.
- **Import fix:** `class_profiles` is now imported from
  `dome_semantic.tracker`, after dome_semantic/F44 moved it; the viewer had
  stopped starting.
- **Decisions get ids:** `decisions.md` holds the questions asked of the
  user, and the rule is in `.claude/process.md`.
- **D7:** F10 and TF10 corrected: a *Labelled* choice is dropped when the
  annotated image stops being published.
- **D8:** the camera overlay moved from F22 (TF22.5, TF22.6) to F23 (TF23.7
  to TF23.10). TF22.7, F22's tests, done.
- **D9:** `test/test_page_scripts.py`: `lights.js` names every light the
  bridge sends, and every `static/*.js` parses in headless Firefox. 492 pass.
