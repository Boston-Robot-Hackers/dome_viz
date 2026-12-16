# F19 — A command bank, starting with Start and Stop survey

**Status: approved and built 2026-12-16; checked in the simulator. TF19.8 on the robot is left.** The spec change it needs was approved by the
user on 2026-12-16.

**Priority**: not set (the user's call)

**Date Created:** 2026-12-16

**Done:** no

**Tasks File Created:** yes

**Tests Written:** yes

**Test Passing:** yes

**Description**: Reorganize the page so that buttons which **ask the robot to
do something** sit together in a bank of their own, apart from the buttons that
only change the view (Square up, fit, the layers). The user will add commands
over time. The first two are **Start survey** and **Stop survey**. Asked for by
the user on 2026-12-16.

## What a survey is here

**Settled with the user, 2026-12-16:** a survey is the explorer run that
`dm explore-start` starts.

- **Start survey** sends a goal to the explorer's `/explore_area` action
  (`dome_nav_msgs/ExploreArea`, `map_name: ''`, meaning the running session's
  map). **The robot moves.**
- **Stop survey** cancels that goal. The explorer ends with `STOPPED` and the
  robot halts where it is.
- It needs the stack `dm explore` starts (slam, Nav2, the explorer). The page
  doesn't start that stack.

## Behaviour (proposed; the look is settled on a mockup first)

- **The bank is its own place on the page**, apart from the map's toolbar.
  Where it goes is settled on the mockup (TF19.0).
- **Only with teleop on, and never on replay**, like Go to (spec, *The command
  bank*).
- **Start survey is greyed** while the explorer isn't answering, while a survey
  is running, and while stopped (the master stop). A short reason says which.
- **Stop survey is live only while a survey is running.**
- **The page shows the run's state**: from the action's feedback (frontiers left,
  area explored) and its result (done, stopped, or blocked).
- **One survey at a time, whoever started it.** A second page sees the run that
  the first started, and can stop it.

## Settled with the user (2026-12-16)

- **Placement B**: a *Commands* panel, first in the sidebar, with **smaller
  buttons** so that more commands fit as they are added.
- **Go to moves into the bank**, out of the map's view toolbar.
- **The three proposals below are accepted**: a STOP also cancels a survey
  started from the page; the page shows a survey started elsewhere, and Stop
  survey ends it (cancel-all, checked in TF19.1); Go to is greyed while a survey
  runs.

## Decisions for the user (TF19.0), as proposed

- **Does the master stop also stop the survey?** Go to's goal is cancelled by a
  stop, so Release doesn't send the robot off again. F17 chose to leave the
  explorer alone. With a survey started from this page the same reason applies.
  **Proposed: yes**, a stop also cancels a survey started from the page.
- **A survey started outside the page** (`dm explore-start`, or dome_mission):
  can the page see it and stop it? An action client sees only its own goals.
  The page can see a run by `/explore/status`, which it already receives, but
  cancelling someone else's goal means cancelling all goals on the action.
  **Proposed:** show it as running, and let Stop survey cancel it.
- **Go to during a survey** overrides the explorer's goals (F17, *Not
  included*). **Proposed:** grey Go to while a survey runs.

## Not included

- **Starting the stack** (`dm explore`, `dm slam`). That launches processes on
  the Pi, a much larger change.
- **Choosing the map name**; the survey uses the running session's map.
- The commands still to come. Each is added to the spec and to this bank when
  the user asks for it.

## How to Demo

**Setup**: `dm explore MAP=viztest` on the robot (or the simulator with
`dm sim`), `make drive` on the VM, the map page open.

**Steps**:
1. Press **Start survey**.
2. Let it run for a minute, then press **Stop survey**.
3. Start again, then press the master STOP; Release.
4. Restart the viewer with `make view` (no teleop).

**Expected output**: in step 1 the robot starts exploring and the bank shows the
run's progress. In step 2 it halts and the page says "Stopped". In step 3 the
survey ends at the STOP and does not resume on Release (if the user agrees to
that rule). In step 4 there is no command bank.

## Process Gate

After creating this feature file and the corresponding task file, **stop and
present the plan to the user**. Do not write any code or content until the user
gives explicit approval to proceed.
