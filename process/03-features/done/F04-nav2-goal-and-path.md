# F04 — Nav2 goal and path

**Priority**: Medium

**Date Created:** 2026-12-02

**Approved:** 2026-12-02, by the user.

**Done:** yes

**Tasks File Created:** yes

**Tests Written:** yes

**Test Passing:** yes

**Description**: When Nav2 is driving the robot, show **where it is going**:
the goal, the planned path, and a status line in plain words. A person
watching should see at a glance what the robot is trying to do, not Nav2's
internals.

## What it shows

1. **The goal**: a flag on the map where the robot is heading.
2. **The planned path**: Nav2's global plan as a thin dashed line from the
   robot to the goal, styled apart from the trail (where it *has been* versus
   where it *is going*).
3. **A status line**, for example:
   - "Heading to the goal · 2.3 m left", the distance being the plan's
     length;
   - "Arrived" or "Gave up" briefly when the goal ends. **A cancel shows
     nothing**: it is always someone's choice, and the explorer cancels its
     goal about 1 s before each new one (user's call, 2026-12-02);
   - "Exploring" while `dome_nav`'s explorer is driving.
4. **Nothing when Nav2 isn't running.** A plain SLAM run looks exactly as it
   does today.

## Inputs

All already published on the robot; the viewer only subscribes
(`spec.md`, Inputs):

- `/plan` (`nav_msgs/Path`): the path. **Its last pose is the goal**, since
  the goal itself travels in the action's send-goal request, which cannot be
  subscribed to.
- **Not the action's feedback**: it comes at 100 Hz, and subscribing would
  make the Pi send it over Wi-Fi. The distance left is the plan's length
  instead, and there is no recovery count (user's call, 2026-12-02: no
  extra load on the Pi).
- `/navigate_to_pose/_action/status`: active, succeeded, aborted, cancelled.
- `/explore/status`: JSON from the explorer, with its state (`EXPL`, `IDLE`,
  `DONE`).

## Not in scope

- Costmaps, the local plan, footprints, controller detail: RViz territory.
- `dome_mission`'s intent ("Going to the kitchen cup"): user's call,
  2026-12-02.
- Sending, cancelling or editing goals. The page stays read-only apart from
  F03's teleop.

## Decisions taken

- **Read-only**, and no extra work on the Pi beyond DDS delivering topics Nav2
  already publishes. TF01.12's CPU check covers it.
- **No time estimate**: Nav2's is too noisy to show (TF04.0, user's call
  2026-12-02).
- **Nav2 sources do not count towards "connected" or run start.** They are
  silent whenever Nav2 is idle, so they must not make the robot look
  disconnected or end a run.

## How to Demo

**Setup**: a bag recorded during a Nav2 run with the inputs above added
to the usual topics (TF04.0), played with `make replay BAG=<bag>`; the page
open. Then live: the robot running SLAM plus Nav2, and `make view`.

**Steps**:
1. Open the page before the robot gets a goal: no flag, no path, no status.
2. Send a goal (RViz, or the explorer): the flag and dashed path appear and
   the status line counts down the distance.
3. Watch the path redraw as Nav2 replans.
4. Let the goal finish: "Arrived" shows briefly, then the flag and path
   clear.
5. Start the explorer: the status reads "Exploring" and each frontier goal
   shows as above.

**Expected output**: the robot's goal and route are clear at a glance, the
status is in plain words, and with Nav2 idle the page is unchanged from today.

## Process Gate

After creating this feature file and the corresponding task file, **stop and
present the plan to the user**. Do not write any code or content until the
user gives explicit approval to proceed.
