---
system: "The navigation system's list of Goals with their states, its Plans and the Explorer's state go in; one summary of where the robot is going, how far it has left and how its last Goal ended comes out"
version: 1
last_update: 2026-12-22
---

# Inferring What Navigation Is Doing

*Version 1. Last updated 2026-12-22.*

## Abstract

A person watching the robot wants one plain answer: where is it going, how
far is that, and did it get there. The navigation system does not say this
in one place. It reports a *Goal List* (every Goal it currently knows, each
with a state), and separately a *Plan* (the path it has just computed, as a
list of points). Reading the newest report at face value gives wrong
answers: the Explorer, which picks the Goals during exploration, replaces
its own Goals before they finish, so a healthy run is full of Goals that
end aborted or canceled; ended Goals stay in the Goal List next to the
running one; and a Goal that ended before the viewer started still appears
as freshly ended.

**Approach.** Only the *Newest Goal*, the one with the latest start time,
counts. Its ending is shown as an *Outcome* only if that same Goal was
earlier seen running, and never when it was canceled. The Goal's position
is not reported anywhere the viewer can read it, so it is taken as the last
point of the Plan, and the distance left is the length of the Plan, which
is recomputed from the robot's position about once a second. An Outcome is
kept for 5 s and then withdrawn.

**Inputs and outputs.** The inputs are the Goal List, produced by the
navigation system each time a Goal changes state; the Plan, produced by its
planner about once a second while a Goal runs; the *Explorer State*, a
short word produced by the Explorer about once a second; and the time. The
output is the *Nav Summary*: whether a Goal is running, the *Route* (the
Plan with fewer points), the Goal's position, the distance left, the
Outcome and whether the robot is exploring. The page draws the Route and
the Goal on the map and states the rest in words.

## The stages

```mermaid
flowchart LR
    GL[Goal List] --> R[Reading]
    PL[Plan] --> R
    ES[Explorer State] --> R
    R -->|goals| F[Following the Newest Goal]
    R -->|points_in_map| T[Route and distance]
    F -->|is_active| T
    R -->|state| S[Summary]
    F --> S
    T --> S
    CL[time] --> S
    S --> NS[Nav Summary]
```

| Stage | Inputs | Outputs | Assumes about its inputs |
|---|---|---|---|
| Reading | the Goal List, a Plan, an Explorer State, each as received | `goals`; `points_in_map`; `state` | every Goal state is one of the seven known codes; a Plan's points are in the map's coordinates when the Plan says so |
| Following the Newest Goal | `goals`; the time | `goal_id`, `is_active`, `outcome` | Goal start times are comparable and the latest belongs to the Goal the robot is now on; a Goal that ends is reported ended at least once while it is still the newest; one Goal runs at a time |
| Route and distance | `points_in_map`; `is_active` | `path`, `distance_m` | every Plan that arrives while a Goal runs is that Goal's, starts at the robot and ends at the Goal |
| Summary | the above; `state`; the time | the Nav Summary | the time does not go backward while an Outcome is shown |

The second row carries the most weight. Everything shown follows from
which Goal is taken as the Newest Goal and from seeing its ending; the
section on that stage says what happens when either fails.

## Stage: Reading

### The idea

Each input is reduced to plain values and checked once. A Goal state has
seven possible codes; three of them mean the robot is still on the Goal and
are merged into one state, `active`. A Plan in any coordinate frame other
than the map's is refused, not converted: a conversion would need the
robot's position at the Plan's time, and a wrong one would draw a Route
through walls.

### The data structures

The Goal List is the input. Each entry becomes one **Goal** (`GoalData`):

| Field | Kind | Unit | Holds |
|---|---|---|---|
| `goal_id` | scalar, text | none | the Goal's identifier, 32 hexadecimal digits, unique per Goal |
| `stamp_s` | scalar | s | the time the navigation system accepted the Goal |
| `state` | scalar, text | none | `active`, or an ending: `succeeded`, `aborted` or `cancelled` |

`goals` is the list of these, possibly empty. An empty list means the
navigation system knows no Goal; it says nothing about earlier ones.

The mapping from the seven codes (`STATE_OF_STATUS`):

| Code | Meaning | `state` |
|---|---|---|
| 0 | unknown | the entry is left out |
| 1, 2, 3 | accepted, executing, being canceled | `active` |
| 4 | succeeded | `succeeded` |
| 5 | canceled | `cancelled` |
| 6 | aborted | `aborted` |

The Plan becomes `points_in_map`:

| Field | Kind | Unit | Holds |
|---|---|---|---|
| `points_in_map` | list of pairs (x, y), or nothing | m | the Plan's points in the map's coordinates, in order from the robot to the Goal. An empty list is a Plan with no points. Nothing means the Plan was in another frame and is refused |

The Explorer State becomes `state`, one word. Seen on the robot: `IDLE`,
`EXPL` while exploring, and `DONE` (recording `wed03`).

Real values, from the recordings `nav01`, `nav02` and `wed03`: codes 2, 4,
5 and 6 were seen; one Plan held 18 points for a Goal about 1 m away, the
largest 62 points for about 3 m; every Plan was in the map's frame.

### The algorithms

**GOALS-OF.** Turn the Goal List into Goals (`nav_inputs.py:48`).

- **In:** the Goal List: per entry an identifier, a start time and a code
- **Out:** *goals*, a list of Goal, possibly empty, in the list's order

1. **for each** entry of the Goal List **do**
   1. **drop** the entry **if** its code is 0, unknown
   2. *goal_id* ← the entry's identifier as hexadecimal digits
   3. *stamp_s* ← the entry's start time in seconds
   4. *state* ← the `state` the table above gives for the entry's code
   5. append the Goal (*goal_id*, *stamp_s*, *state*) to *goals*

**PLAN-POINTS-OF.** Turn a Plan into points on the map, or refuse it
(`nav_inputs.py:60`).

- **In:** a Plan: a frame name and a list of poses, possibly empty
- **Out:** *points_in_map*, a list of (x, y) in m, or nothing

1. **if** the Plan has poses **and** its frame is not the map's **then
   return** nothing
2. **return** the (x, y) of each pose, in order

**EXPLORE-STATE-OF.** Read the Explorer State (`nav_inputs.py:66`).

- **In:** the Explorer's report, text holding named values
- **Out:** *state*, one word

1. **return** the value named `state` in the report; a report that cannot
   be read, or has no such value, is an error, reported and not guessed at

### Tunable constants

None. The code table is the navigation system's own.

### What it gets wrong on its own

- **A Goal being canceled still counts as running**, so the Route stays
  drawn until the cancel completes (read from the code).
- **A Plan in another frame is lost, not shown.** None was seen in the
  recordings.

## Stage: Following the Newest Goal

### The idea

Take the Goal with the latest `stamp_s` and ignore the rest. Remember its
`goal_id` and whether it was seen `active`. When the Newest Goal has a
different `goal_id` from the remembered one, a new Goal has started:
everything about the old one is discarded. When the remembered Goal goes
from `active` to an ending, that ending becomes the Outcome.

Three behaviors of the robot shape this, all seen on recordings:

- **The Goal List holds several Goals.** An ended Goal stays in it for up
  to about 8 s beside the running one (`nav02`), so the list cannot be read
  as "the current Goal".
- **The Explorer replaces its own Goals.** In `nav02` a new Goal arrived
  while the old one was still running, and the old one then ended aborted,
  the same code as a real failure. Because the new Goal is by then the
  Newest Goal, the old one's ending is never looked at.
- **The Explorer also cancels first and sends later.** In `wed03` it
  canceled its Goal about 1.1 s before sending the next, 5 times in 33
  Goals. For that second the canceled Goal is still the Newest Goal, so the
  newest-Goal rule alone reports it. A cancel is always a choice, the
  Explorer's or a person's, so a cancel gives no Outcome at all.

An ending counts only for a Goal that was seen running. The navigation
system hands the last Goal List to anyone who starts listening late; a
viewer started after a Goal ended would otherwise announce an arrival that
happened before it was looking.

### The data structures

The input is `goals` and the time, `now_s`, in seconds. The stage keeps:

| Field | Kind | Unit | Holds |
|---|---|---|---|
| `goal_id` | scalar, text, or nothing | none | the `goal_id` of the Newest Goal last seen. Nothing until a first Goal is seen |
| `is_active` | boolean | none | whether that Goal was `active` when last seen |
| `outcome` | scalar, text, or nothing | none | `arrived` or `gave_up`, how the Goal ended. Nothing while a Goal runs, after a cancel, or once withdrawn |
| `outcome_s` | scalar, or nothing | s | the time the ending was seen, set even when `outcome` is nothing |

`path` and `distance_m` belong to the next stage; this stage empties them.

The mapping from an ending to an Outcome (`OUTCOME_OF_ENDING`):

| `state` | `outcome` |
|---|---|
| `succeeded` | `arrived` |
| `aborted` | `gave_up` |
| `cancelled` | nothing |

### The algorithms

**ON-STATUS.** Follow the Newest Goal through one Goal List
(`nav_state.py:98`).

- **In:** *goals*, a list of Goal, possibly empty
- **In:** *now_s*, the time, s
- **Out:** the Nav Summary if anything shown changed, else nothing

1. **if** *goals* is empty **then return** nothing
2. *newest* ← the Goal of *goals* with the largest *stamp_s*
3. *is_active* ← *newest.state* = `active`
4. **if** *newest.goal_id* ≠ *goal_id* **then**
   1. START-GOAL(*newest.goal_id*, *is_active*)
   2. **return** the Nav Summary
5. **if** the remembered *is_active* is false, **or** *is_active* is true,
   **then return** nothing: the Goal had already ended, or still runs
6. the remembered *is_active* ← false
7. *path* ← empty; *distance_m* ← nothing
8. *outcome* ← the Outcome the table above gives for *newest.state*
9. *outcome_s* ← *now_s*
10. **return** the Nav Summary

**START-GOAL.** Forget the previous Goal (`nav_state.py:113`).

- **In:** *goal_id*, the new Goal's identifier
- **In:** *is_active*, whether it is running
- **Out:** none; the kept fields are replaced

1. the remembered *goal_id* ← *goal_id*; the remembered *is_active* ←
   *is_active*
2. *path* ← empty; *distance_m* ← nothing
3. *outcome* ← nothing; *outcome_s* ← nothing

Step 4 of ON-STATUS covers a Goal first seen already ended: it is
remembered with `is_active` false, so step 5 ignores every later report of
it and no Outcome is ever shown.

A worked sequence, **hand-built** from the behaviors above and run through
`NavState` itself; times in seconds, Goals named A to F:

| Time | Input | `is_active` | `distance_m` | `outcome` | Why |
|---|---|---|---|---|---|
| 1.0 | a Plan, no Goal yet | false | nothing | nothing | a Plan with no running Goal is ignored |
| 2.0 | A `active` | true | nothing | nothing | a new Newest Goal |
| 2.5 | Plan, 2.0 m long | true | 2.0 | nothing | |
| 3.5 | Plan, 1.0 m long | true | 1.0 | nothing | the Plan shrinks as the robot drives |
| 4.0 | A `active`, B `active` | true | nothing | nothing | B is newer: A's Route is dropped |
| 4.2 | A `aborted`, B `active` | true | nothing | nothing | A's ending is not the Newest Goal's: suppressed |
| 4.5 | Plan, 1.5 m long | true | 1.5 | nothing | |
| 6.0 | B `cancelled` | false | nothing | nothing | a cancel clears the Route and shows no Outcome |
| 6.5 | a late Plan | false | nothing | nothing | ignored |
| 7.1 | B `cancelled`, C `active` | true | nothing | nothing | 1.1 s after the cancel, the next Goal |
| 9.0 | C `succeeded` | false | nothing | `arrived` | seen running, then ended |
| 14.0 | the time alone | false | nothing | nothing | 5 s have passed: withdrawn |
| 15.0 | D `aborted`, never seen running | false | nothing | nothing | no Outcome for a Goal not seen running |
| 17.0 | E `active` | true | nothing | nothing | |
| 18.0 | E `aborted` | false | nothing | `gave_up` | a real failure: no newer Goal |
| 19.0 | F `active` | true | nothing | nothing | a new Goal withdraws the Outcome early |

### Tunable constants

| Tunable constant | Value | How it was chosen |
|---|---|---|
| `OUTCOME_OF_ENDING`, which endings are shown | succeeded and aborted; never canceled | the user's decision after `wed03`: with cancels shown, its 33 Goals gave 28 arrivals and 5 cancels; with the rule, 28 arrivals and nothing else (task record) |

### What it gets wrong on its own

- **A real failure followed at once by a new Goal looks like the Explorer
  moving on.** An aborted Goal is shown as `gave_up` only while no newer
  Goal exists; step 3 of START-GOAL withdraws it when one starts. In the
  sequence above, `gave_up` at 18.0 lasts 1 s. For the same reason an
  `arrived` during exploration lasts only until the next Goal.
- **A person's cancel shows nothing.** The Route disappears with no word
  why; that is the price of hiding the Explorer's cancels.
- **An ending that is never reported leaves the Goal running forever.** An
  empty Goal List changes nothing (step 1), and ended Goals do drop off the
  list (one reading held a single canceled Goal shortly after it had held
  two). If the Newest Goal's ending is missed and the list then empties,
  `is_active` stays true until another Goal starts. Inferred from the code;
  not seen.
- **If the Newest Goal drops off the list while an older ended one
  remains**, that older Goal becomes the newest, counts as a new Goal, and
  clears the Route with no Outcome. Inferred from the code; not seen.
- **Two Goals running at once** are not handled: the later-started one is
  shown. The navigation system was seen to run one at a time.

## Stage: Route and distance

### The idea

The position of a Goal is sent to the navigation system in a request that
an onlooker cannot read. The Plan ends at the Goal, and its last point was
steady to 1 cm through each Goal (`nav01`), so the last point of the Plan
is taken as the Goal.

The navigation system does report a distance left, but about 100 times a
second, and taking that over the robot's radio link would load the robot,
which the viewer must not do. The same report reads 0 when the distance is
unknown, and it was seen to lose reports over the link. The Plan is
recomputed about once a second from where the robot is, so its length is
the distance left along the path, at no extra cost.

The planner also produces Plans for paths the robot is not following, so a
Plan is used only while a Goal runs.

The Route is the Plan with points closer than 10 cm to the last kept one
removed, which keeps it small to send. The final point is kept whatever its
spacing, because it is the Goal. The distance is measured on the full Plan,
before thinning.

### The data structures

The input is `points_in_map` from the Reading stage, and `is_active`. The
stage keeps:

| Field | Kind | Unit | Holds |
|---|---|---|---|
| `path` | list of pairs (x, y) | m | the Route: the thinned Plan, from the robot to the Goal, in the map's coordinates. Empty when no Goal runs or no Plan has arrived for this Goal |
| `distance_m` | scalar, or nothing | m | the length of the newest Plan, rounded to 0.1 m. Nothing whenever `path` is empty |

Real values: over the 339 Plans of `wed03`, the Route never exceeded 98
points (task record).

### The algorithms

**ON-PLAN.** Take a Plan as the running Goal's Route (`nav_state.py:118`).

- **In:** *points_in_map*, a list of (x, y) in m, possibly empty
- **In:** *now_s*, the time, s; not used
- **Out:** the Nav Summary, or nothing when no Goal runs

1. **if** *is_active* is false **then return** nothing
2. *path* ← THIN-PATH(*points_in_map*, 0.10 m)
3. **if** *path* is empty **then** *distance_m* ← nothing
4. **else** *distance_m* ← PATH-LENGTH-M(*points_in_map*), rounded to
   0.1 m
5. **return** the Nav Summary

**THIN-PATH.** Keep points a minimum distance apart, and always the last
(`nav_state.py:73`).

- **In:** *points*, a list of (x, y) in m, possibly empty
- **In:** *min_step_m*, the least distance between kept points, m
- **Out:** *kept*, a list of (x, y): the first point, the last point, and
  those between that are far enough from the one kept before

1. **if** *points* is empty **then return** an empty list
2. *kept* ← the first point of *points*
3. **for each** *point* of *points* except the first and the last **do**
   1. **if** the distance from the last of *kept* to *point* ≥
      *min_step_m* **then** append *point* to *kept*
4. **if** *points* has more than one point **then** append its last point
   to *kept*
5. **return** *kept*

**PATH-LENGTH-M.** The length of a path (`nav_state.py:69`).

- **In:** *points*, a list of (x, y) in m
- **Out:** the sum of the straight distances between neighbors, m; 0 for
  fewer than two points

1. **return** the sum, over each pair of neighboring points *start* and
   *end*, of the distance from *start* to *end*

The last point is appended outside the spacing test because the test
compares with the last kept point: a Goal 4 cm past a kept point would
fail it and the Route would stop short of the Goal. Checked with a
two-point path 1 cm long: both points are kept.

### Tunable constants

| Tunable constant | Value | How it was chosen |
|---|---|---|
| `PATH_STEP_M`, the least spacing of Route points | 0.10 m | from the design, not tuned: small enough to draw a smooth line, large enough to keep a long Plan short |
| the rounding of `distance_m` | 0.1 m | from the code; how it was chosen is not recorded |

### What it gets wrong on its own

- **A Plan for a path the robot is not following, arriving while a Goal
  runs, is drawn as the Route.** The stage tells such Plans apart only by
  whether a Goal runs. Every Plan in `nav01` fitted its Goal.
- **Between a Goal's start and its first Plan there is no Goal position
  and no distance**, up to about a second.
- **The distance is the planned path's length, not what is left to
  drive.** It lags by up to the time between Plans, and Plans stop about a
  second before a Goal ends (`nav01`), so the last figure shown is not 0.
- **While the robot is recovering from being stuck the Plan may not be
  renewed**, and the Route and distance stay as they were. Inferred; not
  measured.

## Stage: Summary

### The idea

One Nav Summary is produced each time something in it changes, and holds
everything, so a page that opens late needs only the latest one. The
Outcome is withdrawn here, by the clock, 5 s after the ending was seen, so
that a page opening later does not show an old arrival and the page needs
no timer of its own. The Explorer State is reduced to one fact, exploring
or not, and reported only when that changes.

### The data structures

The inputs are the fields kept by the two stages before, `state` from the
Reading stage, and `now_s`. The stage keeps:

| Field | Kind | Unit | Holds |
|---|---|---|---|
| `is_exploring` | boolean | none | whether the last Explorer State was `EXPL` |

The **Nav Summary** is the output:

| Field | Kind | Unit | Holds |
|---|---|---|---|
| `is_active` | boolean | none | whether a Goal is running |
| `path` | list of pairs (x, y) | m | the Route, each coordinate rounded to 1 mm; empty when there is none |
| `goal` | pair (x, y), or nothing | m | the last point of `path`; nothing when `path` is empty |
| `distance_m` | scalar, or nothing | m | the distance left |
| `outcome` | scalar, text, or nothing | none | `arrived`, `gave_up`, or nothing |
| `is_exploring` | boolean | none | whether the robot is exploring |

A real shape, from the sequence above at 2.5 s: `is_active` true, `goal`
(2.0, 0.0), `distance_m` 2.0, `outcome` nothing, `is_exploring` true.

### The algorithms

**TICK.** Withdraw an Outcome that has been shown long enough
(`nav_state.py:132`).

- **In:** *now_s*, the time, s
- **Out:** the Nav Summary if the Outcome was withdrawn, else nothing

1. **if** *outcome* is nothing **or** *now_s* − *outcome_s* < 5 s **then
   return** nothing
2. *outcome* ← nothing; *outcome_s* ← nothing
3. **return** the Nav Summary

**ON-EXPLORE.** Note whether the robot is exploring (`nav_state.py:125`).

- **In:** *state*, the Explorer State, one word
- **In:** *now_s*, the time, s; not used
- **Out:** the Nav Summary if *is_exploring* changed, else nothing

1. *is_exploring* ← *state* = `EXPL`
2. **if** that equals the remembered *is_exploring* **then return**
   nothing
3. remember it and **return** the Nav Summary

**MESSAGE.** Build the Nav Summary (`nav_state.py:139`).

- **In:** the kept fields
- **Out:** the Nav Summary

1. *path* ← the Route with each coordinate rounded to 1 mm
2. *goal* ← the last point of *path*, or nothing **if** *path* is empty
3. **return** *is_active*, *goal*, *path*, *distance_m*, *outcome* and
   *is_exploring*

### Tunable constants

| Tunable constant | Value | How it was chosen |
|---|---|---|
| `OUTCOME_SHOW_S`, how long an Outcome is shown | 5.0 s | from the design ("about 5 s"), not tuned |
| `EXPLORING_STATE`, the word that means exploring | `EXPL` | read from the Explorer; seen in `nav03` and `wed03` |

### What it gets wrong on its own

- **The Outcome is withdrawn only when TICK is run**, about once a second,
  so it is shown for 5 to 6 s.
- **The exploring flag is never withdrawn by silence.** If the Explorer
  stops reporting while its last word was `EXPL`, the robot is shown as
  exploring until the run ends. Read from the code; not seen.
- **Any Explorer State other than `EXPL` reads as not exploring**,
  including one the Explorer might add later for a pause.

## Where it lives

| Stage | File | Function or class |
|---|---|---|
| Reading | `dome_viz/nav_inputs.py` | `STATE_OF_STATUS`, `goals_of`, `plan_points_of`, `explore_state_of` |
| Following the Newest Goal | `dome_viz/nav_state.py` | `GoalData`, `OUTCOME_OF_ENDING`, `NavState.on_status`, `NavState.start_goal` |
| Route and distance | `dome_viz/nav_state.py` | `NavState.on_plan`, `thin_path`, `path_length_m` |
| Summary | `dome_viz/nav_state.py` | `NavState.tick`, `NavState.on_explore`, `NavState.message` |

Checked against commit `45631d4`.
