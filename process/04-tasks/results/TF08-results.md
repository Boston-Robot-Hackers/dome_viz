# TF08 results

## TF08.0 — Confirm the topic and record a bag

### 2026-12-06, explorer idle

- **Publisher**: `explore_manager` (one), type `visualization_msgs/MarkerArray`.
- **QoS**: reliable, keep last 10, **volatile**. A late subscriber gets
  nothing until the next tick, at most 1 s later.
- **Rate**: 1.0 Hz, also while idle.
- **While idle** (`/explore/status` state `IDLE`): the `frontiers` and
  `goal` markers have action 2 (DELETE); `blacklist` is ADD.
- **Still to do**: a frame while exploring (point count) and the bag.

### 2026-12-06, first explore attempt

- The state went to `EXPL` already at `no_frontier_ticks: 13`, then to
  `DONE` with `reached: 0`. The explorer found no frontiers.
- All 21 frames sampled over 20 s had `frontiers` as DELETE with 0 points.
  No point count yet, and no bag recorded.

### 2026-12-06, exploring

- **Point count**: 347, then 683 points per frame over 20 s (`reached: 4`);
  5 cm cells (`scale.x` 0.05), spread over about 4 m x 6 m. The list only
  changes every several seconds. A frame is saved in the session
  scratchpad, not the repo.
- **Bag not usable**: two 90 s `ros2 bag record` runs on the Pi
  (`~/bags/tf08_frontiers`) recorded `/map`, `/tf`, `/odom`, `/scan` and
  the action, but **0 messages on `/explore/status` and
  `/explore/markers`**. A direct subscriber received both before and after.
  It happened with topics given as positional arguments and again with
  `--topics`. Cause unknown.

## TF08.1 — Mockup of the dots

- `~/mockups/frontiers.html` (data `~/mockups/frontiers_data.js`: the last `/map`
  of the run plus one 683-point frame), published privately at
  https://claude.ai/artifact/KcGtCeaBbctdzhVvb4H4uA.
- Four styles: amber dots, soft amber cells, amber rings, RViz yellow.
- **Chosen 2026-12-06: D**, solid 5 cm yellow squares (`#e8c400`). No
  thinning. Drawn under the trail and route.

## TF08.2–TF08.5 — Code

- `nav_inputs.frontier_points_of`, new `frontiers.py` (`Frontiers`: send on
  change, clear when stale over 5 s), wired into `view_state` (run start,
  tick, snapshot) and `bridge_node` (`/explore/markers`). Page: `app.js`
  stores `frontiers`, `map_draw.js` `drawFrontiers`, `--frontier` token,
  Key entry.
- Existing suite on the Pi: 171 passed, 2 failed (`aiohttp` missing, as
  before). `test_snapshot_has_what_a_new_page_needs` updated for the new
  message.

## TF08.7 — Live check with the robot (2026-12-12)

- **Validated on the real robot by the user**, reported 2026-12-12. This
  is the user's report; no measurements or details were given with it and
  none are recorded here.
- **Caveat**: TF08.6's full-suite run on the viewer VM was never done. On
  2026-12-12 the suite ran on the robot's Pi instead: 282 passed.

