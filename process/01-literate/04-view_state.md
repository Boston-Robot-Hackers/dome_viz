---
version: "1.5"
generated: "2026-12-03"
---

# view_state: everything the page shows, as JSON messages

`view_state` is the **heart of the viewer**. It takes robot data in, keeps the page's state, and returns small JSON messages. It is pure: no `rclpy`, no sockets, and the current time is always passed in, so tests control the clock.

## Where it sits

```mermaid
flowchart LR
    ROS[ROS topics + TF] --> B[bridge_node]
    B -- on_map, on_targets, on_pose, ... --> V[ViewState]
    V -- messages --> B
    B -- broadcast --> W[web_server]
    W -- on_connect --> V
    W --> Pages[browser pages]
```

The bridge calls three kinds of method:

- **`on_*`**, one per incoming message (`on_map`, `on_targets`, `on_pose`, `on_scan`, `on_battery`, `on_speed`, `on_camera`). Each returns the messages to broadcast.
- **`tick(now_s)`**, about once a second: status, plus the targets again, because a target's "lost" flag and "seen 2 min ago" change with time alone.
- **`snapshot(now_s)`**, for a page that has just connected.

`ViewState` is **not thread-safe**. The web server calls `snapshot` from its own thread, so the bridge must hold one lock around every call.

## Run start: a quiet gap

The run ticker, the trail and the graphs all belong to a **run**. Detecting when a new one starts was the open design question. The answer chosen is a *quiet gap*:

```python
last_s = max(self.heard_s.values(), default=None)
self.heard_s[source] = now_s
if last_s is not None and now_s - last_s <= RUN_GAP_S:
    return []
self.planner, self.trail, self.run = FloorPlanner(), Trail(), RunSeries(now_s)
self.nav = NavState()
self.lights = FunctionLights()
self.has_run_map = False
return [
    self.trail.snapshot(),
    self.run.snapshot(),
    self.nav.message(),
    self.lights.message(),
]
```

The first robot message ever, or the first after **every** source has been silent for over 30 s, starts a run. It returns empty full messages so every page clears its trail and graphs, and its function lights go back to grey.

A new run also clears **`has_run_map`**, which `on_map` sets. The bridge reads it to decide whether `odom` may still stand in for `map`, so each run waits for its own first map before the stand-in stops.

### A clock that goes back

The gap rule assumes time moves forward. Restart a bag and simulated time jumps *back*, leaving everything heard in the future, with negative ages that always look fresh. `forget_the_future` handles it:

```python
last_s = self.last_sign_of_life_s()
if last_s is None or last_s - now_s <= CLOCK_BACK_S:
    return
self.heard_s, self.saw_s = {}, {}
self.targets, self.run, self.laser_sent_s = [], None, None
```

- **It starts no run itself.** With nothing heard, the next message is "the first ever", and the existing rule does the rest.
- **`laser_sent_s` matters too.** The laser's rate limit compares against it, so a time in the future blocked every scan until the clock caught up.
- **`CLOCK_BACK_S` is 1 s**, because a live viewer runs on wall time, which NTP may nudge back slightly. That must not wipe a run.

It runs in `heard`, `tick` and `snapshot`, so no message can go out with a time from the future.

Why the gap rule:

- It needs **no cooperation** from other packages: no "run started" topic, no slam_toolbox internals.
- A robot that reboots or a bag that is restarted after a pause both produce a gap.
- It is a few lines of pure logic, tested at 29 s and 31 s.

The targets, the laser hits and the floor plan are built by plain functions in **`page_messages`** (chapter 16). What stays here is everything that needs memory: what was heard when, the run, and what was last sent.

## Status: one sentence for people

`status_message` reports seconds since each source was last heard (`None` if never), and one overall `state`:

| state | when |
|---|---|
| `not_connected` | no sign of life in the last 5 s |
| `waiting_for_map` | something heard, but never `/map` |
| `live` | otherwise |

**Any sign of life counts**, not only the seven sources with an age. `last_sign_of_life_s` takes the newest time from both `heard_s` and `saw_s`:

```python
return max([*self.heard_s.values(), *self.saw_s.values()], default=None)
```

Before, a light could be green while the status line said "not connected". Sharing the evidence makes that impossible. The same time goes out as `last_heard_ago_s`, for the page's "last heard 2 min ago".

The page turns the state into a plain sentence. The run's elapsed time goes out here too, as `run_s`, rather than as a clock time the browser would have to compare with its own.

## Nav2: held here, fed from outside

`ViewState` holds a **`NavState`** (`nav_state`, F04) for the route and the Navigation panel. It is part of the run, like the trail: a new run replaces it, the snapshot carries its message, and `tick` passes on `nav.tick`, which clears a finished goal's "Arrived" after five seconds.

What it does **not** do is call `heard`. The bridge feeds `view.nav` directly, so Nav2's topics never touch the source ages:

- They are silent whenever Nav2 is idle, so an age for them would look like a fault on a healthy robot.
- A run start should come from the robot, not from a navigation goal arriving after a long pause.

So there are no forwarding `on_nav_*` methods here. `NavState` follows the same contract as `ViewState` (time last, a list of messages back), and that is enough for the bridge's `feed`.

## Function lights: evidence kept apart

`ViewState` also holds a **`FunctionLights`** (`function_lights`, F05) and supplies its evidence on each `tick`. Every kind of evidence is reduced to one thing: **a time it was last seen**. A light is working while that time is under `QUIET_S` old.

```python
def lights_evidence(self, now_s: float) -> dict:
    times_s = {**self.heard_s, **self.saw_s}
    return {
        light: is_fresh(times_s, name, now_s)
        for light, name in LIGHT_EVIDENCE.items()
    }
```

Two dictionaries feed it, and the split matters:

- **`heard_s`** holds the robot sources. They also have ages on the page and decide when a run starts.
- **`saw_s`** holds evidence that must do neither, though it does count as a sign of life: a raw scan, a fresh `map -> odom`, the explorer's status, and a publisher on the graph for Nav2 or vision. The bridge notes it with `saw`, which only records the time.

Both the status line and the lights use `QUIET_S`, so they agree on what "quiet" means.

## Observations

- **Every `on_*` method repeats one shape**: call `heard`, update, append an optional message. A small helper for the "append if not None" tail would remove the `+ ([x] if x else [])` idiom from four places.
- **Status includes `battery` and `odom`** beyond the five sources the task listed, because they also count toward "connected" and the run gap. The page should label them or hide them.
- **The floor plan survives a run reset**, since only the planner is replaced. That is deliberate (the old map stays until a new one arrives) but invisible in the code.
- **A stopped `/clock` still pins the state at live** (I02). When a bag ends, sim time stops, so no age ever grows. Detecting it needs a second clock.
