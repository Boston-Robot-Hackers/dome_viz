---
system: "Presses of Stop and Release, the values heard on the Stop Signal and the time go in; the Stop Signal, a burst of zero velocities and cancel requests for the viewer's own Goal and Survey come out"
version: 1
last_update: 2026-12-22
---

# The Master Stop and What It Cancels

*Version 1. Last updated 2026-12-22.*

## Abstract

Several sources command the robot's wheels at once: a game pad, the
viewer's arrows, the navigator and other behaviors. A person watching the
map needs one control that halts the robot whatever is driving it, holds
it halted when the viewer or the network goes away, and shows the same
truth to every open page. Sending a zero velocity is not enough: the next
command from any other source moves the robot again. Blocking the sources
is not enough either: the base keeps the last velocity it was given, and a
navigator that still holds its goal drives on the moment the block is
lifted.

**Approach.** The block itself is outside this Mechanism: a *Velocity
Multiplexer* on the robot passes one source at a time to the base and has
a *Lock* that closes every source while the *Stop Signal*, a true-or-false
value anyone may send, is true. This Mechanism decides what the viewer
sends and when. Its *State* is whatever was last heard on the Stop Signal,
never what was pressed. A press of Stop owes the Stop Signal true and a
burst of *Zeros*, zero velocities on an input the Lock does not close. A
press of Release owes the Stop Signal false. While the State is on, the
Stop Signal is sent again every second. Each time true is heard, the
viewer also asks the navigator to cancel a *Goal* the viewer sent, and the
explorer to cancel a *Survey* the viewer started, until each is confirmed
gone.

**Inputs and outputs.** The inputs are the presses of Stop and Release
from the pages, every value heard on the Stop Signal (the viewer's own
included), and a monotonic clock. A Goal is a point a page asked the robot
to drive to; a Survey is an exploration run of the explorer. The outputs
are the Stop Signal and the Zeros, consumed by the Velocity Multiplexer;
cancel requests, consumed by the navigator and the explorer; refusals of a
new Goal or Survey while stopped; and the State, shown by every page. The
viewer's arrows share no data with this Mechanism and are not part of it:
they are one more source that the Lock closes.

## The stages

```mermaid
flowchart LR
    P[Presses] --> D[Debts]
    H[Stop Signal heard] --> S[State]
    S --> U[Publication]
    D --> U
    U -->|Stop Signal, Zeros| M[Velocity Multiplexer]
    M -.->|Stop Signal, heard by all| H
    H --> G[Goal Cancel]
    H --> V[Survey Cancel]
    G -->|cancel request| N[navigator]
    V -->|cancel request| E[explorer]
```

*Schematic. The dotted line is not a reply from the Velocity Multiplexer:
the Stop Signal is a shared line, and the viewer hears what it sends.*

| Stage | Inputs | Outputs | Assumes about its inputs |
|---|---|---|---|
| State | each value heard on the Stop Signal; the time | the State; the time the Stop Signal was last seen | every sender's value reaches the viewer, the viewer's own included; a late listener is not given earlier values |
| Debts | presses of Stop and Release; the viewer's start | what is owed: one Stop Signal value, a count of Zeros | a press is meant; nothing else releases |
| Publication | the State, the debts, the time, every 0.05 s | the Stop Signal and the Zeros | the Lock has no timeout; the Zeros' input ranks above the Lock; a restarted Velocity Multiplexer starts unlocked; the base holds its last command |
| Goal Cancel | each value heard; the time the viewer's Goal went out | cancel requests to the navigator; refusal of a new Goal | an empty cancel request cancels every goal the navigator holds; the navigator's answer lists the goals it is canceling |
| Survey Cancel | each value heard; the Surveys the viewer started; the running Survey | cancel requests to the explorer; refusal of a new Survey | the explorer runs one Survey at a time; its status names the running one |

The assumptions about the Velocity Multiplexer carry the most weight, and
all four were measured on it before this Mechanism was written (see
*Tunable constants*). The first row's assumption is why the State starts
unknown: nobody repeats the Stop Signal while it is false, so a viewer
that starts late hears nothing.

## Stage: State

### The idea

The State is what was last heard on the Stop Signal, from any sender. A
press does not change it; hearing the result does. Every viewer and every
page therefore shows the same value, and a stop sent from a terminal shows
like one sent from a page.

### The data structures

The input is one heard value:

| Field | Kind | Unit | Holds |
|---|---|---|---|
| `is_stopped` | boolean | none | the value heard on the Stop Signal |
| `now_s` | scalar | s | the viewer's monotonic clock when it was heard. Never the robot's clock, which can stop or jump |

The **Master Stop** (`MasterStop`) holds the State and the debts of the
next two stages:

| Field | Kind | Unit | Holds |
|---|---|---|---|
| `state` | one of `unknown`, `on`, `off` | none | the State. `unknown` until a value is heard |
| `last_seen_s` | scalar | s | when the Stop Signal was last heard or sent by this viewer. −∞ at the start |
| `owed_stop` | boolean, or none | none | the Stop Signal value still to send; none when nothing is owed |
| `zeros_owed` | scalar | count | the Zeros still to send |
| `next_zero_s` | scalar | s | the time the next Zero is due |

```mermaid
stateDiagram-v2
    [*] --> unknown
    unknown --> on: true heard
    unknown --> off: false heard
    on --> off: false heard
    off --> on: true heard
```

### The algorithms

**ON-HEARD.** Take one value heard on the Stop Signal and say whether the
State changed (`master_stop.py:69`).

- **In:** *is_stopped*, the value heard
- **In:** *now_s*, the time, s
- **Out:** true if *state* changed

1. *last_seen_s* ← *now_s*
2. *previous* ← *state*
3. *state* ← `on` **if** *is_stopped*, **else** `off`
4. **return** *state* ≠ *previous*

The pages are told the State only when ON-HEARD returns true
(`robot_controls.py:152`).

### Tunable constants

None.

### What it gets wrong on its own

- **A value that does not reach the viewer leaves the State stale.** The
  State is then wrong until the next value is heard: at most one second
  while the Lock is on, because of the republish, and indefinitely while
  it is off (read from the code).
- **It cannot tell who stopped.** A stop sent by a second viewer or from a
  terminal is the same State.

## Stage: Debts

### The idea

A press records what the viewer owes and sends nothing itself; the
Publication stage pays. A press of Stop owes the Stop Signal true and five
Zeros. The Zeros are needed because the Velocity Multiplexer sends nothing
of its own when the Lock closes: measured on it, a source commanding
0.5 m/s was passed until the Lock, then nothing, so the base kept
0.5 m/s. A press of Release owes the Stop Signal false and withdraws any
Zeros not yet sent, so a quick Stop then Release does not go on braking.

The viewer starts as if Release had just been pressed. Without that, a
viewer on a robot that was never stopped would show `unknown` until
someone pressed Stop and then Release, and a Lock left on by a viewer that
died while stopped would look the same as no Lock at all.

### The data structures

The Master Stop's `owed_stop`, `zeros_owed`, `next_zero_s` and
`last_seen_s`, in the table above.

### The algorithms

**PRESS-STOP.** Owe a stop (`master_stop.py:76`).

- **In:** *now_s*, the time of the press, s

1. *owed_stop* ← true
2. *zeros_owed* ← 5
3. *next_zero_s* ← *now_s*

**PRESS-RELEASE.** Owe a release, and withdraw the Zeros
(`master_stop.py:81`).

- **In:** *now_s*, the time of the press, s

1. *owed_stop* ← false
2. *zeros_owed* ← 0
3. *last_seen_s* ← *now_s*

**RELEASED-AT-START.** The Master Stop a viewer starts with
(`master_stop.py:63`).

- **In:** *now_s*, the time the viewer starts, s
- **Out:** a Master Stop with *state* `unknown` that owes one Stop Signal
  false

1. *stop* ← a new Master Stop
2. PRESS-RELEASE(*now_s*) on *stop*
3. **return** *stop*

A second press of Stop while Zeros are still owed starts the burst again:
pressed at 1.00 s and at 1.20 s, the viewer sends two Zeros, then five
more (run on `MasterStop`).

### Tunable constants

| Tunable constant | Value | How it was chosen |
|---|---|---|
| `ZERO_COUNT`, the Zeros in a burst | 5 | set in the design of the Lock: "a few over about half a second", so that one lost on the wireless link does not matter. Not tuned; that 5 Zeros pass a closed Lock was measured on the Velocity Multiplexer |

### What it gets wrong on its own

- **A starting viewer releases a stop someone else set.** With two
  viewers, the second to start lifts the first one's stop. Accepted in the
  design, which runs one viewer.
- **Only a press owes Zeros.** A stop heard from another sender closes the
  Lock and is kept alive by this viewer, which sends no Zeros for it (read
  from the code). Halting the base is then the other sender's task.

## Stage: Publication

### The idea

Every 0.05 s the viewer asks the Master Stop what is due and sends it. A
debt is paid first. With no debt, the Stop Signal true is due again
whenever the State is on and the Stop Signal has been neither heard nor
sent for one second. The repeat exists because a restarted Velocity
Multiplexer starts unlocked (measured: a fresh one passed 0.5 m/s with no
Stop Signal heard); the next repeat closes its Lock again. Because any
hearing counts, the repeat also keeps alive a stop that someone else sent
once.

Sending a value sets `last_seen_s` too. After a release is sent, the
repeat is therefore held off for one second even though the State is still
on until the release is heard back.

### The data structures

What is due at one moment is a **Stop Due** (`StopDue`), or nothing:

| Field | Kind | Unit | Holds |
|---|---|---|---|
| `stop` | boolean, or none | none | the value to send on the Stop Signal now; none for no value |
| `is_zero` | boolean | none | whether to send one Zero now |

Real values, from the viewer run alone on an isolated network, Stop
pressed at 1.00 s and Release at 4.51 s (measured; results file):

| Time (s) | Sent | State shown by the page |
|---|---|---|
| 1.03 | Stop Signal true, and the first Zero | `on` at 1.03 |
| 1.13, 1.23, 1.33, 1.43 | the other four Zeros | `on` |
| 2.08, 3.08, 4.13 | Stop Signal true, repeated | `on` |
| 4.53 | Stop Signal false; nothing after it | `off` at 4.53 |

In that run the page showed `unknown` from its connection until 1.03 s;
the release at the start was added later.

### The algorithms

**DUE.** What to send now, if anything (`master_stop.py:87`).

- **In:** *now_s*, the time, s
- **Out:** a Stop Due, or nothing

1. *stop* ← STOP-DUE(*now_s*)
2. *is_zero* ← *zeros_owed* > 0 **and** *now_s* ≥ *next_zero_s*
3. **if** *is_zero* **then**
   1. *zeros_owed* ← *zeros_owed* − 1
   2. *next_zero_s* ← *next_zero_s* + 0.1 s
4. **if** *stop* is none **and not** *is_zero* **then return** nothing
5. **return** a Stop Due with *stop* and *is_zero*

**STOP-DUE.** The Stop Signal value to send now, a debt before a repeat
(`master_stop.py:97`).

- **In:** *now_s*, the time, s
- **Out:** true, false, or none for no value

1. **if** *owed_stop* is not none **then**
   1. *stop* ← *owed_stop*
   2. *owed_stop* ← none
2. **else if** *state* = `on` **and** *now_s* − *last_seen_s* ≥ 1.0 s
   **then** *stop* ← true
3. **else return** none
4. *last_seen_s* ← *now_s*
5. **return** *stop*

**PUSH-STOP.** Send what is due; run every 0.05 s
(`robot_controls.py:159`).

1. *due* ← DUE(the monotonic time now)
2. **if** *due* is nothing **then** stop here
3. **if** *due.stop* is not none **then** send *due.stop* on the Stop
   Signal
4. **if** *due.is_zero* **then** send one Zero

The Zeros are timed from the press, not from one another: `next_zero_s`
advances by 0.1 s from the press time, so a late call does not push the
rest of the burst later, and the fifth Zero is due 0.4 s after the press.

A worked example of the repeat, run on `MasterStop` with a call every
0.05 s. True is heard once at 1.00 s from another sender, and nothing is
pressed: the viewer sends true at 2.00 s and at 3.00 s, and no Zeros. With
the viewer's own stop at 1.00 s and each sent value heard back at once,
the repeats fall at 2.00, 3.00 and 4.00 s; in the measured run above they
drift (2.08, 3.08, 4.13) because each is timed from the last hearing.

### Tunable constants

| Tunable constant | Value | How it was chosen |
|---|---|---|
| `ZERO_PERIOD_S`, the spacing of the Zeros | 0.1 s | set in the design with `ZERO_COUNT`: a burst over about half a second. The Velocity Multiplexer forgets a source after 0.5 s; the five Zeros span 0.4 s. Not tuned |
| `REPUBLISH_S`, the silence after which true is sent again | 1.0 s | set in the design, after the measurement that a restarted Velocity Multiplexer starts unlocked: the stop is back within a second. Not tuned |
| `STOP_PERIOD_S`, how often DUE is asked | 0.05 s | from the code: half the Zeros' spacing, so each Zero goes out within 50 ms of its time |

On the robot, true was seen arriving "about once a second" and a restarted
base stayed stopped; no timings were recorded for either (results file).

### What it gets wrong on its own

- **A release that is not heard back is undone.** The State stays on, and
  one second after the release was sent, true is sent again. Run on
  `MasterStop`: release sent at 2.00 s and not heard, true sent at 3.00 s
  and 4.00 s. The failure is toward stopped.
- **The repeat lasts only while the viewer runs.** With the viewer gone
  and the Velocity Multiplexer restarted, the robot comes back released.
  Accepted in the design: restarting the base is deliberate.
- **If all five Zeros are lost, the base keeps its last velocity** with
  the Lock closed. Inferred from the measurement that the Velocity
  Multiplexer sends no zero of its own; not seen.

## Stage: Goal Cancel

### The idea

The Lock holds the wheels and nothing else. A navigator that was driving
to a Goal still holds it, and goes on computing velocities that the Lock
discards; at Release they pass again. Measured in the simulator (the
`house` world): after a stop and a release without a cancel, the robot
drove on 0.34 m; with the cancel, 0.00 m in 6 s.

So each time true is heard, from anyone, the viewer asks the navigator to
cancel, as long as it has a Goal of its own on record. The request is
repeated at each hearing, about once a second because of the repeat above,
until the navigator's answer lists a goal it is canceling. A viewer that
has sent no Goal asks nothing, which leaves an explorer's own goals alone.
While true is the value last heard, a new Goal from a page is refused.

An answer that lists nothing is ambiguous: the Goal has already ended, or
the request reached the navigator before the Goal did. The viewer tells
them apart by the Goal's age. Under 2 s old, it is taken to be still on
its way and stays on record for the next hearing; older, it is taken to
have ended. Walked through the code: a Goal sent at 0.0 s and a stop heard
at 0.1 s give an empty answer if the navigator has not yet accepted the
Goal; the record is kept (0.1 s < 2 s), and the hearing at about 1.1 s
cancels it. Without the age rule the record would be dropped at 0.1 s and
the robot would drive to the Goal after Release. That a request can
overtake a Goal is inferred, not measured.

### The data structures

| Field | Kind | Unit | Holds |
|---|---|---|---|
| `wanted_xy` | pair, or none | m | the point a page last asked for, on the map; none when none is waiting |
| `is_stopped` | boolean | none | the last value heard on the Stop Signal; false until one is heard |
| `sent_s` | scalar, or none | s | the monotonic time the viewer's Goal went out; none when there is no Goal to cancel |
| `robot_xy` | pair, or none | m | the robot's place on the map; none before a map with the robot placed on it |

The navigator's answer to a cancel request carries `goals_canceling`, a
list of the goals it has begun to cancel, empty when it found none.

### The algorithms

**PUSH-GOAL.** Send a waiting Goal, or refuse it; run every 0.05 s
(`go_to.py:78`).

1. *goal_xy* ← *wanted_xy*; *wanted_xy* ← none
2. **if** *goal_xy* is none **then** stop here
3. **drop** the Goal, with a warning, **if** *is_stopped* **or**
   *robot_xy* is none
4. *sent_s* ← the monotonic time now
5. send the Goal: *goal_xy*, facing along the line from *robot_xy* to it

**TAKE-STOP.** On each value heard on the Stop Signal, cancel the
viewer's Goal if one is on record (`go_to.py:94`).

- **In:** the value heard

1. *is_stopped* ← the value heard
2. **if not** *is_stopped* **or** *sent_s* is none **then** stop here
3. **if** the navigator is not answering **then** warn that the robot may
   drive on after Release, and stop here
4. ask the navigator to cancel every goal it holds, without waiting; its
   answer goes to TAKE-CANCEL-ANSWER

**TAKE-CANCEL-ANSWER.** Decide from the navigator's answer whether the
Goal is gone (`go_to.py:108`).

- **In:** *answer*, with *goals_canceling*

1. **if** *sent_s* is none **then** stop here
2. *is_in_flight* ← the monotonic time now − *sent_s* < 2.0 s
3. **if** *goals_canceling* is not empty **or not** *is_in_flight*
   **then** *sent_s* ← none

### Tunable constants

| Tunable constant | Value | How it was chosen |
|---|---|---|
| `IN_FLIGHT_S`, the age under which an empty answer means "not there yet" | 2.0 s | not recorded |

### What it gets wrong on its own

- **A restarted viewer has forgotten its Goal.** `sent_s` starts as none,
  so a stop then holds the wheels and cancels nothing, and the robot
  drives on at Release (recorded as a known limit).
- **A navigator that is not answering is only warned about.** The request
  is tried again at the next hearing; if the stop is released first, the
  Goal stands.
- **Goals from other senders are left to drive on at Release**, by
  design: the stop is not theirs to cancel.
- **Before any value is heard, a Goal is not refused**, because
  `is_stopped` starts false. The release at the viewer's start is heard
  within one publication period in the usual case (inferred).

## Stage: Survey Cancel

### The idea

A Survey is the same problem one level up: the explorer picks goal after
goal, and at Release it would send the robot off again. A stop therefore
cancels a Survey that this viewer started, and only that; one started
elsewhere is left as it was. The request is repeated at each hearing of
true while that Survey is still listed as running. Measured in the
simulator (the `house` world): the Survey was canceled within 0.3 s of
the stop, and no run came back in the 6 s after Release.

The repeat also covers the order of arrival. The viewer learns that a
Survey is its own only when the explorer accepts the request to start it;
a stop heard before that finds a running Survey that is not yet known to
be the viewer's, and cancels nothing. The hearing a second later does
(inferred from the code).

While true is the value last heard, a page's request to start a Survey is
refused, and the refusal's reason, `stopped`, comes before the others.

### The data structures

The part of the **Survey State** (`SurveyState`) this stage reads:

| Field | Kind | Unit | Holds |
|---|---|---|---|
| `is_stopped` | boolean | none | the last value heard on the Stop Signal; false until one is heard |
| `is_server_up` | boolean | none | whether the explorer is answering |
| `run` | a Run, or none | none | the Survey the explorer lists as running, whoever started it. Its `goal_id` is the Survey's identifier, a hexadecimal string |
| `our_goals` | set of identifiers | none | the Surveys this viewer started and the explorer accepted |

### The algorithms

**START-REFUSAL.** Why a Survey cannot be started now
(`survey_state.py:125`).

- **Out:** `stopped`, `no_server`, `running`, or none if it can

1. **if** *is_stopped* **then return** `stopped`
2. **if not** *is_server_up* **then return** `no_server`
3. **if** *run* is not none **then return** `running`
4. **return** none

**IS-OURS.** Whether the running Survey is this viewer's
(`survey_state.py:122`).

- **Out:** true or false

1. **return** *run* is not none **and** *run.goal_id* is in *our_goals*

**TAKE-STOP.** On each value heard on the Stop Signal, cancel the
viewer's own running Survey (`survey.py:181`).

- **In:** the value heard

1. *is_stopped* ← the value heard
2. *is_ours_running* ← the value heard **and** IS-OURS()
3. **if** *is_ours_running* **then** CANCEL-ALL()

**CANCEL-ALL.** Ask the explorer to cancel every Survey it holds
(`survey.py:123`).

1. **if** the explorer is not answering **then** warn, and stop here
2. ask the explorer to cancel every goal it holds, without waiting for
   the answer

No answer is examined here: the Survey leaves `run` when the explorer's
own status shows it finished, and until then each hearing asks again. In
the simulator the explorer answered a cancel in 0.10 s (results file).

### Tunable constants

None of its own. The repeat is paced by `REPUBLISH_S`.

### What it gets wrong on its own

- **A Survey started elsewhere runs on at Release.** By design: the
  viewer cancels only what it started.
- **A restarted viewer has forgotten its Survey.** `our_goals` starts
  empty, so the running Survey is no longer the viewer's, and a stop
  leaves it (read from the code).
- **An explorer that is not answering is only warned about**, as with the
  navigator.

## Where it lives

| Stage | File | Function or class |
|---|---|---|
| State | `dome_viz/master_stop.py` | `MasterStop`, `on_heard` |
| State | `dome_viz/robot_controls.py` | `take_stop`, `stop_message` |
| Debts | `dome_viz/master_stop.py` | `press_stop`, `press_release`, `released_at_start` |
| Debts | `dome_viz/robot_controls.py` | `master_stop_if_on`, `on_stop` |
| Publication | `dome_viz/master_stop.py` | `StopDue`, `due`, `stop_due` |
| Publication | `dome_viz/robot_controls.py` | `push_stop` |
| Goal Cancel | `dome_viz/go_to.py` | `GoTo`, `push_goal`, `take_stop`, `take_cancel_answer` |
| Survey Cancel | `dome_viz/survey.py` | `Survey`, `start`, `take_stop`, `cancel_all` |
| Survey Cancel | `dome_viz/survey_state.py` | `SurveyState`, `start_refusal`, `is_ours` |

Checked against commit `45631d4`.
