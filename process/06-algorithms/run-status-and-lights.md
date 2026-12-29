---
system: "The time each kind of robot data last arrived goes in; where a Run starts, whether the robot is connected, and one three-state Light per robot function come out"
version: 2
last_update: 2026-12-29
---

# From Arrival Times to Run, Status and Lights

*Version 2. Last updated 2026-12-29.*

## Abstract

A viewer of a robot must say three things that the robot never states:
whether the robot is there at all, whether what is on the screen belongs
to the present session or to an earlier one, and which of the robot's
functions are working. The robot sends no "started", "stopped" or
"healthy" signal. Asking it would add load to its small computer and its
wireless link, and a function that has crashed cannot answer anyway.

**Approach.** The Mechanism keeps one number per kind of input: the time
it last arrived. Everything else is derived from those times and the
clock. A *Source* is a kind of robot data the viewer receives and draws; an
*Evidence* is a cheaper sign that a function is up, which the viewer does
not draw. A *Sign of Life* is an arrival of either. A *Run* (one session
of the robot, with its own trail, graphs and floor plan) starts at the
first Source ever, at the first Source after 30 s without any, or after
the clock has gone back. The *Status* says connected while the newest Sign
of Life is at most 5 s old. A *Light* per function is working while its
Sign of Life is at most 5 s old, and otherwise distinguishes "stopped"
from "never seen in this Run".

**Inputs and outputs.** The inputs are the arrivals of seven Sources (the
map, the object list, the robot's pose, the laser scan, a camera picture,
the battery reading, the odometry), eight kinds of Evidence gathered by the
viewer itself, and the clock. The outputs are the moment a Run starts,
which empties everything the other Mechanisms have accumulated; the
Status, sent to the page once a second; and the eleven Lights, sent when one
changes.

## The stages

```mermaid
flowchart LR
    S[Source arrives] --> R1[1 Recording Signs of Life]
    E[Evidence noted] --> R1
    C[clock] --> R1
    R1 -->|heard_s| R2[2 Run boundary]
    R1 -->|heard_s, saw_s| R3[3 Status]
    R1 -->|heard_s, saw_s| R4[4 Lights]
    R2 -->|new Run: empty Lights| R4
    R2 --> O1[Run start]
    R3 --> O2[Status, each second]
    R4 --> O3[Lights, on change]
```

| Stage | Inputs | Outputs | Assumes about its inputs |
|---|---|---|---|
| 1. Recording Signs of Life | an arriving Source or Evidence; the clock | `heard_s`, `saw_s` | every time comes from one clock; a Source is recorded only when real data arrived, never on a timer |
| 2. Run boundary | `heard_s` before the arrival; the clock | a new Run, or none | a robot in use is never silent on all seven Sources for 30 s; the clock goes back by more than 1 s only when a recording is restarted |
| 3. Status | `heard_s`, `saw_s`, the Run, the clock | the Status | a connected robot produces some Sign of Life at least every 5 s |
| 4. Lights | `heard_s`, `saw_s`, the previous Lights, the clock | the Lights | each function's Sign of Life repeats at least every 5 s while the function works, and stops when it does not |

The single-clock assumption carries the most weight. The clock is the
robot's wall time when the robot is live and a recording's own time when a
recording is replayed. All ages are differences against it, so a clock
that stops freezes every age, and a clock that goes back makes every
recorded time lie in the future. Stage 2 handles the second case; nothing
handles the first.

## Stage 1: Recording Signs of Life

### The idea

Each arrival overwrites one time. Sources and Evidence are kept in two
separate tables because they differ in what they are allowed to cause: a
Source can start a Run, an Evidence cannot. Evidence exists so that a
Light can be judged without receiving the function's data over the
wireless link: three kinds of Evidence are read from the network's own
directory of running programs and of what each offers, which costs the
robot nothing.

### The data structures

| Field | Kind | Unit | Holds |
|---|---|---|---|
| `now_s` | scalar | s | the clock at the arrival. Wall time with a live robot; the recording's time on a replay |
| `heard_s` | mapping from Source name to scalar | s | the time each Source last arrived. A missing name means that Source has not arrived since the viewer started or since the clock last went back |
| `saw_s` | mapping from Evidence name to scalar | s | the time each Evidence was last noted. A missing name means never, in the same sense |

The seven Sources (`SOURCES`), with what counts as an arrival:

| Source | An arrival is | Rate while up |
|---|---|---|
| `map` | a map from the mapping software | every few seconds, while the map changes |
| `targets` | the list of confirmed objects | about 2 a second (measured, robot standing still) |
| `pose` | a robot pose found from current transforms; a lookup that finds only a stale transform is not an arrival | up to 10 a second |
| `laser` | a laser scan that could be placed on the map | the scanner's rate |
| `camera` | a camera picture, received only while a page is showing the camera | the camera's rate |
| `battery` | a battery reading | 2 a second |
| `odom` | an odometry reading, from the filter that fuses wheel and inertial data | 19.6 a second (measured) |

The eight kinds of Evidence, with how each is noted:

| Evidence | Noted when | Checked |
|---|---|---|
| `scan` | a laser scan arrives, before any attempt to place it | on each scan |
| `localized` | a current transform from the map to the odometry frame is found | 10 times a second |
| `explore` | the exploration software reports its state, which it does also while idle | on each report, about 1 a second (measured) |
| `nav2` | the network's directory lists a program offering navigation's goal status | once a second |
| `vision` | the network's directory lists a program offering the camera image; the image itself is not received for this | once a second |
| `detection` | the directory lists a program offering the can/cup detector's output; the output itself is never received | once a second |
| `discovery` | the directory lists a program offering the label-free discovery object list | once a second |
| `esp32` | the directory's list of running programs has the motor controller's program, `gendrv` | once a second |

### The algorithms

**SAW.** Note one Evidence (`view_state.py:170`).

- **In:** *evidence*, an Evidence name
- **In:** *now_s*, the clock, s
- **Out:** nothing for the page

1. *saw_s*[*evidence*] ← *now_s*

A Source is recorded by HEARD, in Stage 2, because recording it and
testing for a Run start are one step.

### Tunable constants

| Tunable constant | Value | How it was chosen |
|---|---|---|
| the directory check period | 1 s | not recorded |
| the pose lookup period | 0.1 s | not recorded |
| `ESP32_NODE`, the motor controller's program name | `gendrv` | read from the robot's list of running programs |

### What it gets wrong on its own

- **The `camera` Source is silent whenever no page shows the camera**,
  because the picture is received only on demand. Its age then says
  nothing about the camera (read from the code).
- **The directory says a program is announced, not that it works.** A
  program that hangs stays listed. On one occasion the motor controller's
  two sensor outputs were each still listed with one sender while no data
  arrived and the program's name was unknown; that is why `esp32` is
  judged by the list of running programs and not by a count of senders
  (recorded observation). How long a dead motor controller stays in that
  list has not been measured.

## Stage 2: The Run boundary

### The idea

A Run starts where the robot's data resumes after a silence too long to
be a dropped link, or where time itself restarts. The first is a gap
test on the newest Source time, made at the moment a Source arrives, so a
Run always starts with data and never on a timer. The second covers a
recording that is replayed again: its clock goes back to its start, every
recorded time is then in the future, and a gap test on a negative
difference would never fire. All recorded times are dropped instead, which
makes the next Source the first ever.

Evidence is left out of the gap test. Three kinds of Evidence are
re-noted once a second for as long as a program is merely listed; if they
counted, a robot whose navigation software idles with everything else
stopped would never end its Run.

### The data structures

| Field | Kind | Unit | Holds |
|---|---|---|---|
| `source` | scalar | none | the name of the Source that arrived |
| `last_s` | scalar, or none | s | in HEARD, the newest time in `heard_s` before this arrival; in FORGET-THE-FUTURE, the newest time in `heard_s` and `saw_s` together. None when there is no time at all |
| `run` | record, or none | | the Run. Its `start_s` is the clock at the arrival that started it. None before the first Source and after the clock has gone back |
| `lights` | record | | the Lights of Stage 4; replaced by a new one, all `not_seen`, at a Run start |

A Run start also replaces the floor planner, the trail, the graph series
and the navigation, frontier, costmap and discovered-object state with
empty ones. Those belong to other Mechanisms.

### The algorithms

**HEARD.** Record one Source arrival and start a Run if it follows a
quiet gap (`view_state.py:135`).

- **In:** *source*, a Source name
- **In:** *now_s*, the clock, s
- **Out:** the emptied state for the page when a Run started; otherwise
  nothing

1. FORGET-THE-FUTURE(*now_s*)
2. *last_s* ← the largest time in *heard_s*, or none when *heard_s* is
   empty
3. *heard_s*[*source*] ← *now_s*
4. **if** *last_s* is not none **and** *now_s* − *last_s* ≤ 30 s **then**
   return nothing
5. *run* ← a new Run with *start_s* = *now_s*
6. *lights* ← new Lights, every one `not_seen`
7. replace the other Mechanisms' accumulated state with empty state
8. return the emptied state

**FORGET-THE-FUTURE.** Drop every recorded time when the clock has gone
back (`view_state.py:161`).

- **In:** *now_s*, the clock, s
- **Out:** none; *heard_s*, *saw_s* and *run* may be emptied

1. *last_s* ← LAST-SIGN-OF-LIFE-S()
2. **if** *last_s* is none **or** *last_s* − *now_s* ≤ 1 s **then** return
3. *heard_s* ← empty; *saw_s* ← empty
4. *run* ← none; the object list ← empty; the time the laser was last
   sent ← none

**LAST-SIGN-OF-LIFE-S.** The newest Sign of Life
(`view_state.py:270`).

- **Out:** the largest time in *heard_s* and *saw_s* together, s; none
  when both are empty

FORGET-THE-FUTURE runs at every Source arrival and at every one-second
tick, so a restarted recording is noticed within a second even if its
first data is late.

### Tunable constants

| Tunable constant | Value | How it was chosen |
|---|---|---|
| `RUN_GAP_S`, the silence that ends a Run | 30 s | a design decision, not measured |
| `CLOCK_BACK_S`, the backward step tolerated | 1 s | chosen to leave room for clock corrections on a live robot; checked on `wed03`, stopped and replayed: the Run's elapsed time went from 13.2 s back to 1.0 s with no negative age |

### What it gets wrong on its own

- **A robot restarted within 30 s continues the old Run**, with the old
  trail and graphs, because no Source gap reached the threshold (inferred
  from the rule).
- **Fresh Evidence does not hold a Run open.** In the worked example
  below, Evidence is noted at 20 s, the Status is connected, and the
  Source at 45 s still starts a new Run, because the gap is measured from
  the Source at 10 s.
- **Between a clock reset and the next Source there is no Run, yet the
  Lights are the old ones.** They are replaced only by HEARD. In the
  worked example the `base` Light stays `stopped` from 44.5 s on the old
  clock until a Source arrives.
- **A backward step of 1 s or less is kept**, and until the clock catches
  up, ages are negative by up to that step (checked by running the code: a
  step of 1.0 s keeps the times, 1.1 s drops them).

## Stage 3: The Status

### The idea

One word for the whole robot, recomputed every second. Connected is
judged by the newest Sign of Life, Evidence included, so that the Status
cannot say "not connected" while a Light, judged by the same times and the
same 5 s, says working. Among connected robots, one whose map has not
arrived is set apart, because until then the page has nothing to draw the
robot on.

### The data structures

The Status (`status_message`), the output:

| Field | Kind | Unit | Holds |
|---|---|---|---|
| `state` | one of `not_connected`, `waiting_for_map`, `live` | none | the one-word Status |
| `ages_s` | mapping from each of the seven Sources to scalar or none | s, to 0.1 | `now_s` minus that Source's time in `heard_s`; none when the Source is missing from `heard_s` |
| `last_heard_ago_s` | scalar, or none | s, to 0.1 | `now_s` minus the newest Sign of Life; none when there is none |
| `run_s` | scalar, or none | s, to 0.1 | `now_s` minus the Run's `start_s`; none when there is no Run |

Values from the hand-built example below, at the tick at 15 s: `state`
`live`, `ages_s` with `odom` 5.0 and `map` 13.0 and the other five none,
`last_heard_ago_s` 5.0, `run_s` 14.0.

### The algorithms

**STATUS-MESSAGE.** Build the Status (`view_state.py:247`).

- **In:** *now_s*, the clock, s
- **Out:** the Status

1. **for each** *source* of the seven Sources **do**
   1. *ages*[*source*] ← *now_s* − *heard_s*[*source*], rounded to 0.1 s;
      none when *source* is missing from *heard_s*
2. *last_s* ← LAST-SIGN-OF-LIFE-S()
3. **if** *last_s* is none **or** *now_s* − *last_s* > 5 s **then**
   *state* ← `not_connected`
4. **else if** `map` is missing from *heard_s* **then** *state* ←
   `waiting_for_map`
5. **else** *state* ← `live`
6. return *state*, *ages*, *now_s* − *last_s* and *now_s* − *run.start_s*,
   the last two none when *last_s* or *run* is none

The map test in step 4 asks whether `map` is in `heard_s`, not how old it
is: a finished map is not sent again, so its age grows without the map
being lost. `heard_s` is emptied only by FORGET-THE-FUTURE, so `map`
stays in it across a Run start made by HEARD.

### Tunable constants

| Tunable constant | Value | How it was chosen |
|---|---|---|
| `QUIET_S`, the oldest Sign of Life that still counts | 5 s | not recorded |
| the tick period | 1 s | not recorded |

### What it gets wrong on its own

- **"Not connected" does not say what failed.** The robot switched off, a
  dropped wireless link and a stopped clock all look the same (read from
  the code).
- **A stopped clock keeps the Status as it was.** On a replay that is
  paused, no age grows, so a `live` Status stays `live` (inferred from
  the rule).
- **The Status lags by up to a second.** It is computed on the tick, not
  when a Sign of Life arrives or expires: in the worked example the last
  Source is at 10 s and the Status turns at the tick at 16 s.

## Stage 4: The Lights

### The idea

Each of eleven functions gets a Light in one of three states. Whether the
function works now is the same freshness test as the Status, applied to
the one Source or Evidence that stands for it. The third state needs
memory: a function that is not working is `stopped` if it worked earlier
in this Run and `not_seen` if it never did. The difference matters because
most Runs use only some of the functions; a function never launched is
normal and one that has gone away is not.

```mermaid
stateDiagram-v2
    [*] --> not_seen: Run start
    not_seen --> working: fresh
    working --> stopped: not fresh
    stopped --> working: fresh
    not_seen --> not_seen: not fresh
```

### The data structures

Which Sign of Life stands for each Light (`LIGHT_EVIDENCE`):

| Light | Function | Judged by | Kind |
|---|---|---|---|
| `esp32` | the motor controller | `esp32` | Evidence |
| `base` | odometry | `odom` | Source |
| `lidar` | the laser scanner | `scan` | Evidence |
| `localized` | the robot is placed on the map | `localized` | Evidence |
| `nav2` | navigation | `nav2` | Evidence |
| `explore` | exploration | `explore` | Evidence |
| `vision` | the camera package | `vision` | Evidence |
| `detection` | the can/cup detector | `detection` | Evidence |
| `discovery` | label-free discovery | `discovery` | Evidence |
| `objects` | the object list | `targets` | Source |
| `battery` | battery readings | `battery` | Source |

The `lidar` Light uses the `scan` Evidence and not the `laser` Source: a
scan counts as the `laser` Source only once it has been placed on the
map, so the Source would also go quiet when the transforms do, with the
scanner working. The `esp32` Light is separate from `base` because the
odometry comes from a filter running on the robot's computer, not from
the motor controller itself.

| Field | Kind | Unit | Holds |
|---|---|---|---|
| `times_s` | mapping from name to scalar | s | `heard_s` and `saw_s` merged; a name in both takes the `saw_s` time. No Source and Evidence share a name today |
| `is_working_by_light` | mapping from each of the eleven Lights to boolean | none | whether that Light's Sign of Life is at most 5 s old |
| `states` | mapping from each of the eleven Lights to one of `working`, `stopped`, `not_seen` | none | the Lights; the output. Every Light is `not_seen` in a new Run |

### The algorithms

**IS-FRESH.** Whether one named time is recent enough
(`view_state.py:109`).

- **In:** *heard_s*, a mapping from name to time, s
- **In:** *name*, a Source or Evidence name
- **In:** *now_s*, the clock, s
- **Out:** a boolean

1. return true **if** *name* is in *heard_s* **and** *now_s* −
   *heard_s*[*name*] ≤ 5 s; otherwise false

**LIGHTS-EVIDENCE.** One yes or no per Light (`view_state.py:275`).

- **In:** *now_s*, the clock, s
- **Out:** *is_working_by_light*

1. *times_s* ← *heard_s* merged with *saw_s*
2. **for each** *light* and the *name* that stands for it **do**
   1. *is_working_by_light*[*light*] ← IS-FRESH(*times_s*, *name*,
      *now_s*)

**UPDATE.** Apply one round of yes and no to the Lights
(`function_lights.py:58`).

- **In:** *is_working_by_light*; it must name exactly the eleven Lights
- **Out:** *states* for the page when any Light changed; otherwise nothing

1. **if** the Lights named are not exactly the eleven **then** stop with an
   error
2. *changed* ← false
3. **for each** *light*, *is_working* in *is_working_by_light* **do**
   1. *state* ← NEXT-STATE(*states*[*light*], *is_working*)
   2. *changed* ← *changed* **or** *state* ≠ *states*[*light*]
   3. *states*[*light*] ← *state*
4. return *states* **if** *changed*; otherwise nothing

**NEXT-STATE.** The three-state rule (`function_lights.py:73`).

- **In:** *state*, the Light's present state
- **In:** *is_working*, a boolean
- **Out:** the Light's next state

1. **if** *is_working* **then** return `working`
2. **if** *state* = `not_seen` **then** return `not_seen`
3. return `stopped`

**TICK.** Once a second (`view_state.py:282`); only the steps of this
Mechanism are listed.

- **In:** *now_s*, the clock, s
- **Out:** the Status, and the Lights when one changed

1. FORGET-THE-FUTURE(*now_s*)
2. STATUS-MESSAGE(*now_s*)
3. UPDATE(LIGHTS-EVIDENCE(*now_s*))

### A worked example

Hand-built, not from a recording: the times below were fed to the
Mechanism's own code, and the Status and three of the eleven Lights read
back. Before 44.5 s the clock runs forward; then it goes back, as when a
recording is restarted.

| Clock, s | Event | Run | `state` | `base` | `lidar` | `nav2` |
|---|---|---|---|---|---|---|
| 0.0 | tick, nothing has arrived | none | `not_connected` | `not_seen` | `not_seen` | `not_seen` |
| 1.0 | `odom` arrives, `scan` noted, tick | starts | `waiting_for_map` | `working` | `working` | `not_seen` |
| 2.0 | `map` and `odom` arrive, `scan` noted, tick | 1.0 s old | `live` | `working` | `working` | `not_seen` |
| 10.0 | `odom` arrives, `scan` noted; then silence | | | | | |
| 15.0 | tick; newest Sign of Life 5.0 s old | 14.0 s old | `live` | `working` | `working` | `not_seen` |
| 16.0 | tick; 6.0 s old | 15.0 s old | `not_connected` | `stopped` | `stopped` | `not_seen` |
| 20.0 | `nav2` noted, tick | 19.0 s old | `live` | `stopped` | `stopped` | `working` |
| 26.0 | tick | 25.0 s old | `not_connected` | `stopped` | `stopped` | `stopped` |
| 45.0 | `odom` arrives, 35 s after the last Source; tick | starts | `live` | `working` | `not_seen` | `not_seen` |
| 46.0 | `odom` arrives, tick | 1.0 s old | `live` | `working` | `not_seen` | `not_seen` |
| 44.5 | tick; the clock is 1.5 s behind the newest time | none | `not_connected` | `stopped` | `not_seen` | `not_seen` |
| 3.0 | tick | none | `not_connected` | `stopped` | `not_seen` | `not_seen` |
| 3.6 | `scan` noted at 3.5; tick | none | `waiting_for_map` | `stopped` | `working` | `not_seen` |
| 4.0 | `odom` arrives, tick | starts | `waiting_for_map` | `working` | `working` | `not_seen` |

At 45.0 s the `state` is `live` although the new Run has received no map:
`map` is still in `heard_s` from 2.0 s. At 4.0 s it is `waiting_for_map`,
because the clock going back emptied `heard_s`.

### Tunable constants

| Tunable constant | Value | How it was chosen |
|---|---|---|
| `QUIET_S`, the oldest Sign of Life that keeps a Light working | 5 s | not recorded; shared with the Status |

### What it gets wrong on its own

- **A Light turns `stopped` 5 to 6 s after its last Sign of Life**, the
  5 s plus the wait for the next tick. For the five Lights judged from
  the network's directory, add the time a dead program stays listed, which
  is unmeasured for the motor controller.
- **A Sign of Life slower than once in 5 s would make its Light flicker.**
  None is that slow today: the slowest measured are the exploration report
  and the directory checks, each about once a second.
- **A dropped link turns every working Light `stopped` at once.** The
  Lights cannot tell one failed function from a robot that cannot be
  heard; the Status says which (read from the code).
- **`stopped` is forgotten at a Run start.** A function that died before a
  30 s silence shows `not_seen` afterwards, as if never launched (read
  from the code).
- **`base` may stay `working` with the motor controller gone**, if the
  odometry filter goes on producing output without its inputs. Whether it
  does is not verified.

## Where it lives

| Stage | File | Function or class |
|---|---|---|
| 1. Recording Signs of Life | `dome_viz/view_state.py` | `ViewState.saw`, `ViewState.heard`, `SOURCES` |
| 1. Recording Signs of Life | `dome_viz/bridge_node.py` | `BridgeNode.take_scan`, `take_explore`, `push_pose`, `push_tick` |
| 1. Recording Signs of Life | `dome_viz/function_lights.py` | `is_esp32_listed`, `ESP32_NODE` |
| 2. Run boundary | `dome_viz/view_state.py` | `ViewState.heard`, `ViewState.forget_the_future`, `ViewState.last_sign_of_life_s` |
| 3. Status | `dome_viz/view_state.py` | `ViewState.status_message`, `ViewState.tick` |
| 4. Lights | `dome_viz/view_state.py` | `is_fresh`, `ViewState.lights_evidence`, `LIGHT_EVIDENCE` |
| 4. Lights | `dome_viz/function_lights.py` | `FunctionLights`, `LIGHTS` |

Checked against commit `45631d4`.
