---
version: "1.1"
generated: "2026-12-03"
---

# nav_state: where the robot is going, as one `nav` message

`nav_state` turns what Nav2 and the explorer say into the page's **`nav` message**: the goal flag, the route, the distance left and a short outcome. Like `view_state` it is pure: no `rclpy`, no sockets, and the time is always passed in.

Its rules come from what the robot was seen to do (TF04.0), not from what Nav2's documentation suggests. Most of the code is there to stay quiet at the right moments.

## Where it sits

```mermaid
flowchart LR
    S[action status] --> I[nav_inputs]
    P[/plan/] --> I
    E[/explore/status/] --> I
    I -- plain values --> N[NavState]
    N -- nav message --> B[bridge_node feed]
    B -- broadcast --> W[browser pages]
    V[ViewState.nav] --- N
```

`ViewState` holds a `NavState` as `self.nav`, and a new run replaces it. The bridge calls its methods **directly**, with `now_s` appended, and broadcasts the returned list. Nav2 never calls `heard`, so it cannot start a run. (A running Nav2 does count as a sign of life, through its function light; see `view_state`.)

## The shape every method shares

- **`on_status(goals, now_s)`**: the action's status list.
- **`on_plan(points_in_map, now_s)`**: Nav2's global plan.
- **`on_explore(state, now_s)`**: the explorer's state.
- **`tick(now_s)`**: clears an outcome once it has been up long enough.

Each returns `[]` or `[message]`. An empty list means *nothing the page shows has changed*, so no traffic goes out. `message()` also serves as the snapshot for a page that opens mid-goal.

## Only the newest goal counts

The status list holds several goals at once, because **ended goals linger** for about 8 s next to the new one. The explorer also preempts its own goals: a new one starts while the old is still running, and the old one then ends aborted or cancelled.

Choosing the goal with the latest stamp removes the special case. The old goal's ending is never the *newest* goal's ending, so it is never looked at.

```python
newest = max(goals, key=lambda goal: goal.stamp_s)
is_active = newest.state == ACTIVE
if newest.goal_id != self.goal_id:
    self.start_goal(newest.goal_id, is_active)
    return [self.message()]
if not self.is_active or is_active:
    return []
```

Reading the three exits:

1. **A different goal id** resets everything and announces the new goal.
2. **Same goal, not previously active, or still active**: nothing to say. The `not self.is_active` half is what keeps a goal that was *never seen running* silent, so a bridge that starts after a goal ended does not announce a stale "Arrived".
3. **Anything else** is a real ending of a goal seen running.

## What an ending shows

```python
OUTCOME_OF_ENDING = {
    "succeeded": "arrived",
    "aborted": "gave_up",
    "cancelled": None,
}
```

A cancel maps to `None`: **a cancel never shows an outcome**. It is always someone's choice. The explorer cancels its goal about 1 s *before* sending the next, so the newest-goal rule alone would have flashed "Cancelled" at every switch; on the `wed03` bag that was 5 of 33 goals. That was the user's call, and the route is still cleared.

On any ending the code clears the path and distance and stamps `outcome_s`. `tick` then removes the outcome after `OUTCOME_SHOW_S`, so the page needs no timer of its own.

```python
def tick(self, now_s: float) -> list:
    if self.outcome is None or now_s - self.outcome_s < OUTCOME_SHOW_S:
        return []
    self.outcome, self.outcome_s = None, None
    return [self.message()]
```

## The route, its goal and the distance left

Three facts about Nav2's `/plan` shape the code:

- It replans about **once a second**, always starting at the robot, so it shrinks as the robot drives.
- Its **last pose is steady** per goal (to 1 cm), and the goal itself travels only in the action's send-goal request, which cannot be subscribed to. So **the goal is the plan's last point**.
- A plan with no running goal is not the robot's route (`/plan` also carries other paths), so `on_plan` returns `[]` unless `is_active`.

Nav2's action feedback has the distance left, but at 100 Hz. Subscribing would make the Pi send it over Wi-Fi, and the viewer adds no load on the Pi (user's call). So **distance left is the plan's length**, which is the same figure at one update a second.

```python
def path_length_m(points: list) -> float:
    return sum(math.dist(start, end) for start, end in itertools.pairwise(points))
```

This is a polyline length: the sum of segment lengths, linear in the number of points.

## Thinning, and why the last point is sacred

Plans reached 98 points after thinning on `wed03`, and a long goal would be larger. `thin_path` keeps points at least `PATH_STEP_M` (10 cm) apart.

```python
kept = [points[0]]
for point in points[1:-1]:
    if math.dist(kept[-1], point) >= min_step_m:
        kept.append(point)
if len(points) > 1:
    kept.append(points[-1])
```

It is a *greedy distance filter*: one pass, compared only to the last kept point. The final point is appended unconditionally because it is the goal. `run_history`'s thinning was not reused, since it drops a last point that is too close to the previous kept one.

The distance is measured on the **unthinned** points, so thinning never shortens the figure.

## Exploring

`on_explore` only watches whether the explorer's state equals `"EXPL"`, and sends a message when that flips. It is deliberately the whole interface to the explorer: the page only needs "Exploring" or not.

## Observations

- **`now_s` is unused in `on_plan` and `on_explore`.** It is there for the shared signature that lets the bridge `feed` any method. A one-line comment would stop a reader from thinking it is a bug.
- **`outcome_s` is set on a cancel, where `outcome` is `None`.** `tick` guards on `outcome`, so it works, but the stamp is dead state in that case.
- **`on_plan` always returns a message, even if the plan is identical.** At 1 Hz that is cheap, but comparing with the previous path would avoid a redundant broadcast while the robot is stopped.
- **An empty plan while active** clears the path and sends a message with no goal. That matches a gap between replans, but the page may flicker the flag if Nav2 ever publishes an empty plan mid-goal.
- **`EXPLORING_STATE = "EXPL"` is a string copied from `dome_nav`.** If the explorer renames its states the flag silently stays off; a test against a recorded status would catch it.
