---
version: "1.0"
generated: "2026-12-03"
---

# function_lights: which parts of the robot work, in three states

The status line says whether the robot is connected. It doesn't say *which part* has stopped when something goes quiet. `function_lights` answers that with one light for each of eight robot functions (F05): base, lidar, localized, Nav2, explore, vision, objects and battery.

The class is small because it decides only one thing. **It doesn't judge whether a function works.** It is told yes or no, and remembers enough to say what a "no" means.

## Why two states are not enough

A function that was never launched and one that crashed both give no evidence. To a person they are very different, so the rule needs the run's history:

```mermaid
stateDiagram-v2
    [*] --> not_seen
    not_seen --> working: evidence
    working --> stopped: no evidence
    stopped --> working: evidence
    not_seen --> not_seen: no evidence
```

- **`not_seen`** (grey) is normal. A mapping run has no Nav2, and that isn't a fault.
- **`stopped`** (red) means it worked earlier this run and doesn't now. Only this state asks for attention.
- **There is no way back to `not_seen`** within a run. A new run makes a new `FunctionLights`, so every light starts grey again.

This is a *finite state machine* whose only memory is its current state:

```python
@staticmethod
def next_state(state: str, is_working: bool) -> str:
    if is_working:
        return WORKING
    return NOT_SEEN if state == NOT_SEEN else STOPPED
```

The states are named by **meaning**, not colour. The page chooses green, red and grey.

## Where the yes/no comes from

```mermaid
flowchart LR
    T[topic arrivals] --> H[ViewState.heard_s]
    G[graph publishers, TF, raw scans] --> S[ViewState.saw_s]
    H --> E[lights_evidence: under 5 s old?]
    S --> E
    E -- yes/no per light --> F[FunctionLights.update]
    F -- lights message, if changed --> P[pages]
```

`ViewState` turns ages into booleans, so `update` takes **no time argument**. That makes it the one stateful class here whose tests need no clock at all.

## Evidence must be complete

```python
if set(is_working_by_light) != set(LIGHTS):
    raise ValueError(...)
```

A forgotten light would otherwise stay grey forever, which looks exactly like a function that was never launched. A misspelt one would fail the same way. Raising turns a *silent wrong answer* into an immediate error.

## Sending only changes

`update` returns the whole `lights` message when any light changed, and an empty list otherwise. It runs once a second, but the lights change only a few times per run.

The message always carries all eight lights, in `LIGHTS` order. With so little data, a full replacement is simpler than a delta, and a page can never drift out of step.

## Observations

- **`LIGHTS` and `LIGHT_EVIDENCE` in `view_state` list the same names.** The check in `update` catches a mismatch on the first tick, but one table could serve both.
- **A light says "running", not "healthy".** A detector that publishes nonsense is still green.
- **A brief dropout leaves no trace.** Red returns to green with no record. A "last stopped at" time in the tooltip would help after an unattended run.
