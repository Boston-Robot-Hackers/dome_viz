# F21 — A Save map button in the command bank

**Status: approved and built 2026-12-17 (the user skipped the mockup). The look and
the run with the robot, TF21.5, are left.**

**Priority**: not set (the user's call)

**Date Created:** 2026-12-17

**Done:** no

**Tasks File Created:** yes

**Tests Written:** yes

**Test Passing:** yes

**Description**: A **Save map** button in the Commands panel (F19), beside Start
survey, Stop survey and Go to. It does what `dm save-map` does: asks for the
running map to be saved, and says how the save ended. Asked for by the user on
2026-12-17.

## Why

- **The save at shutdown fails under a launch** (dome_nav I30). With `dm slam`,
  mapping is lost unless the user saves by hand.
- **Today that takes a second terminal** and `dm save-map`.

## Behaviour

- **One press asks for one save**: a call to slam_manager's `/dome_nav/save_map`
  (`std_srvs/Trigger`), which answers only "save started".
- **How it ended** comes as a `map_saved` or `map_save_failed` row on
  `/dome_nav/events`, which the bridge doesn't read today.
- **The panel gets a line for the map**, apart from the survey's: *Saving the
  map…*, *Map saved: thu02, 17:32*, or *Map not saved* with the reason. No result in 60 s is
  said as such; that is `dm save-map`'s limit.
- **The line follows every save**, whoever asked: this page, another page,
  `dm save-map`, or the explorer at the end of a survey.
- **Greyed while a save runs**, and when slam_manager isn't answering, as with
  `dm nav2`, which never changes its map. The tooltip says which.
- **It works while stopped** and during a survey: it doesn't move the robot.
- **Only with teleop on, and never on replay**, like the rest of the bank.
- **The buttons all match** (user, 2026-12-17): four alike, two to a row.

## Limits

- **It overwrites the saved map of the same name**, as `dm save-map` does.
- **"Saved" can be wrong** until dome_nav I47's fix (in its source,
  uncommitted on 2026-12-17) is built on the robot: slam_manager announces
  `map_saved` even when slam_toolbox says it failed to write.
- **"Saved" means the pose graph**, which `dm slam` and `dm nav2` load. The
  `.pgm` and `.yaml` are written just after and not reported (dome_nav I16).

## Not included

- Choosing another name for the map.
- Saving at intervals; that is dome_nav's F55.

## How to Demo

**Setup**: `dm slam MAP=viztest` on the robot (or `dm sim` on the VM),
`dm station` on the VM, the map page open.

**Steps**:
1. Press **Save map**.
2. On the robot, run `ls -l ~/.dome/slam_maps/viztest.*`.
3. Run `dm save-map` in a terminal and watch the page.
4. Stop `dm slam`.

**Expected output**: in step 1 the line says *Saving the map…*, then that viztest is
saved. In step 2 the files have the time of the press. In step 3 the line shows
the new save. In step 4 the button is greyed, with the reason.

## Process Gate

After creating this feature file and the corresponding task file, **stop and
present the plan to the user**. Do not write any code or content until the user
gives explicit approval to proceed.
