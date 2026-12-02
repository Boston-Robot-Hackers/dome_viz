---
version: "1.1"
generated: "2026-12-02"
---

# run_history: the trail and the graphs, sent in pieces

Two things on the page grow for a whole run: the robot's **trail** and four small **graphs** (battery, power, speed, objects found). Resending them in full ten times a second would be wasteful, so they go out as **deltas**. This module holds them and decides what each send contains.

## History: a capped, thinned list that knows what's been sent

Both the trail and the graphs are built on one small class:

```python
class History:
    def __init__(self, max_points: int, min_step: float, step: Callable):
        self.points: deque = deque(maxlen=max_points)
        ...
        self.unsent_count = 0
```

- **Capped**: a `deque(maxlen=...)` drops the oldest point automatically.
- **Thinned**: `add` skips a point closer than `min_step` to the last one. *Closer* is defined by the `step` function: distance in metres for the trail, seconds for the graphs.
- **Unsent count**: the number of newest points not yet broadcast.

The unsent count is the trick that lets the server work with **no per-page state**:

- `take_unsent()` returns the newest points for a broadcast and resets the count.
- `sent()` returns everything *except* the unsent tail. That is exactly what every open page already has.

So a page that opens mid-run gets `sent()` as its snapshot, and then the same next delta as everyone else. **No point arrives twice, and none is missed.**

```mermaid
sequenceDiagram
    participant H as History
    participant A as Page A (open)
    participant B as Page B (new)
    H->>A: delta [p1 p2]
    Note over H: p3 added, unsent=1
    B->>H: connect
    H->>B: snapshot = sent() = [p1 p2]
    H->>A: delta [p3]
    H->>B: delta [p3]
```

## The trail is fixed in `map` when each point is recorded

`Trail.add` takes the robot's pose **already in `map`**, worked out by `ViewState` from `odom → robot` and the `map → odom` of that same moment, and stores its x, y:

```python
def add(self, robot_in_map: Pose2D) -> dict | None:
    self.history.add((round(robot_in_map.x_m, 3), round(robot_in_map.y_m, 3)))
    new = self.history.take_unsent()
    return self.message(new, is_full=False) if new else None
```

### Why not store `odom` and convert on send

That was the first design, and it was wrong. **`map → odom` is not a fixed offset.** It is SLAM's *running* correction for wheel-odometry drift, and it changes all run:

- A point recorded at time *t* belongs at `map_from_odom(t) · p`.
- Converting it later with `map_from_odom(now) · p` applies corrections for drift that happened *after* the point was recorded.
- Yaw drift on turns is the worst case: each correction **rotates the whole old trail about the `odom` origin**, so the older part swings off the walls while the recent part looks fine.

Fixing each point at record time uses exactly the correction SLAM had for it.

### The trade-off: loop closures

At a **loop closure** SLAM re-estimates *past* poses too. The trail does not follow: old segments stay where SLAM had them at the time.

- That is a small, *local* offset, unlike the wholesale rotation of the old design.
- Doing it properly would mean redrawing from SLAM's pose graph, which this viewer has no access to.

With no transform state left, every message is either a delta of new points or a full snapshot (`is_full`), and the page needs no change.

## Pose2D and compose

`Pose2D(x_m, y_m, yaw_rad)` is a 2-D rigid transform. `compose(parent, child)` applies the standard **SE(2) composition**: rotate the child by the parent's yaw, then translate. It is used for the trail, the robot pose and the laser hits, so it lives here at the bottom of the dependency chain.

## RunSeries: four graphs, one clock

`RunSeries` holds one `History` per graph, keyed by name, with points as `[seconds since run start, value]`. Times are relative to the run start, so the page doesn't need to know the robot's clock. That matters under **bag replay**, where the clock is simulated.

`add` takes any subset of series at once, for example battery percent and power from one battery message, and returns one delta with only the series that gained a point.

## Observations

- **Loop closures are not followed**: old trail segments keep the position SLAM gave them when recorded. If that ever looks wrong in practice, the fix needs SLAM's corrected pose history, not a different transform.
- **A cap overflow between sends** clamps `unsent_count` to the deque's length. A trail cap of 2000 points at 5 cm spacing is 100 m of driving, so this is unlikely, but it would be the first place to look if a trail ever came out short.
- **The page must cap too**: `max_points` is in every message so the page drops its oldest points in step with the server. The rule lives in two places, and TF01.7 must remember it.
