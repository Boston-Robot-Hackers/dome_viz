---
version: "1.0"
generated: "2026-12-03"
---

# tf_poses: asking TF where things are, and not believing old answers

`TfPoses` answers one question for the bridge: *where is this frame in that one, now?* It returns a flat `Pose2D`, or `None` when there is no current answer. Most of the module is about the word **current**.

## The absent answer that isn't an exception

TF has two ways to have no answer. One raises, and `lookup` turns it into `None`, since a missing transform is normal at startup. The other is nastier: it does *not* raise. **A `tf2` buffer only discards old transforms as new ones are inserted.** When the publishers stop, whatever it last held simply stays, and a `Time()` lookup — "latest available" — goes on returning it with no staleness limit at all.

The first live run against the robot showed what that costs. The robot's stack went away entirely, and the bridge kept emitting a pose ten times a second, all identical, while reporting the page a green `"live"`:

```
state: "live"
ages_s: {map: 42.7, odom: 38.9, pose: 0.0, ...}
```

Note `pose: 0.0` against `map: 42.7`. **The pose timer was manufacturing its own liveness**: every other source's age means "a message arrived", but `pose` is driven by our own timer, so its age meant only "the timer ran". A motionless robot presented as live is indistinguishable from a robot that is merely parked — which is precisely the distinction the status line exists to draw.

The fix is to judge the transform by its own stamp:

```python
age_s = self.now_s() - stamp_s(transform.header.stamp)
if age_s > TF_STALE_S:
    return None
```

Two things make this the right place for it rather than patching the status logic:

- **It treats the data, not the symptom.** A dead publisher's final transform is not where the robot is; returning it is returning a bad value, which the project's own error rules forbid.
- **The status then fixes itself.** No pose message means `heard("pose")` is never called, so every source falls quiet and `ViewState`'s existing `QUIET_S` logic reaches `not_connected` unaided. No change to the pure modules at all.

Measured against a publisher that genuinely dies: the robot stops being drawn `TF_STALE_S` later, and the page says `not_connected` `TF_STALE_S + QUIET_S` later. `TF_STALE_S` is 2.0 s against slam_toolbox's configured 0.05 s publish period — a factor of forty, so it cannot reject a live transform.

A pleasing side effect: the check is meaningful at *both* call sites despite measuring subtly different things. For the pose it is the transform's true staleness; for the laser, where the lookup asks at the scan's own stamp and `tf2` returns that stamp back, it becomes "don't draw a scan older than two seconds" — which is also what you want.

## A wrong clock, said once

The staleness check has a side effect. A viewer on wall time, given a bag's transforms, finds every one of them hours old. It rejects them all, and shows **no robot and no reason** (I02).

```python
if age_s <= WRONG_CLOCK_S or self.has_warned_of_clock:
    return
self.has_warned_of_clock = True
```

- **The limit is an hour**, so a robot that has just been switched off doesn't trigger it.
- **It warns once**, because lookups run ten times a second.
- **The warning names the age**, and "20.1 hours old" points straight at the cause.

## A buffer that empties itself

```python
self.buffer = Buffer(node=node)
```

Passing the node looks optional, but it gives the buffer the *node's* clock. `tf2` clears a buffer when its clock jumps back, and without the node it watches a clock of its own that never does. After a replay restart, the last run's final pose would lie in the future, and a negative age passes any "too old" test.

## Observations

- **A future stamp counts as fresh.** Clearing the buffer covers replays, but a robot whose clock runs ahead of the viewer's would also pass. Checking the size of the age, not only its sign, would catch that.
- **A bag replayed within an hour of recording gives no warning**, though its robot is hidden all the same.
- **The warning is used up once per launch.** A viewer left running beside a robot that has been off for an hour spends it on that.
