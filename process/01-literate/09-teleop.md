---
version: "1.2"
generated: "2026-12-03"
---

# teleop: driving a robot from a web page without trusting the page

Everything else in `dome_viz` only watches. This chapter covers the one exception: four arrows and a stop button that publish `/cmd_vel`. It spans two files, `dome_viz/teleop.py` (the rules) and `static/teleop.js` (the panel), because the interesting part is how the responsibility is divided between them.

The design starts from one assumption: **the browser is the least reliable part of the system**. A tab can freeze, a laptop can sleep, Wi-Fi can drop, and a second person can open the same page. So nothing the page does is what keeps the robot safe.

## The division of labour

```mermaid
flowchart LR
    subgraph browser
        A[arrow held] -->|"drive, 10 Hz"| WS[(websocket)]
        R[released / blur / hidden] -->|"drive 0,0"| WS
    end
    subgraph "web server thread"
        WS --> D[direction_of]
        D --> OD[on_drive]
        CL[socket closed] --> OD
    end
    subgraph "rclpy thread"
        T[push_drive @ 20 Hz] -->|due| TE
        T --> CV[/cmd_vel/]
    end
    OD -->|under the lock| TE[Teleop]
```

- **The page sends only a direction**: `linear` and `angular`, each from -1 to 1. It never names a speed.
- **`Teleop` decides what to publish**, and when to stop. It has no ROS imports and no clock of its own, so every rule is testable with plain numbers.
- **The bridge's timer does the publishing**, by asking `Teleop.due(now)` twenty times a second.

## Validating at the boundary

A drive message is JSON from an untrusted source. `direction_of` is the one place it is checked, and after it the rest of the code trusts a `Direction`:

```python
parts = (message["linear"], message["angular"])
for part in parts:
    is_number = isinstance(part, (int, float)) and not isinstance(part, bool)
    if not is_number or not math.isfinite(part):
        raise ValueError(f"not a drive direction: {part!r}")
return Direction(*(max(-1.0, min(1.0, float(part))) for part in parts))
```

Two Python quirks make the check longer than it looks:

- **`json.loads` accepts `NaN` and `Infinity`**, which are not legal JSON. A NaN velocity sent to a motor controller is undefined behaviour, so it is refused.
- **`bool` is a subclass of `int`**, so `True` would otherwise pass as `1`.

Out-of-range numbers are *clamped* rather than refused. That is the one deliberate leniency: a direction of 3 means "full ahead", and the limit still holds.

## The speed lives on the robot's side

`on_drive` scales the clamped direction by `DriveLimits`, which come from the node's parameters, set in `config/bridge.yaml` (0.15 m/s and 0.35 rad/s; the turn was lowered from the pad's 0.5 on 2026-12-01):

```python
self.velocity = Velocity(
    direction.linear * self.limits.linear_mps,
    direction.angular * self.limits.angular_radps,
)
```

Because the multiplication happens here, **no message a browser can construct exceeds the limits**. A page that could send a speed would make the limit a UI convention; this makes it a property of the system.

## A dead-man's switch

The core of the module is a classic safety pattern, the *dead-man's switch* (or watchdog): motion continues only while a signal keeps arriving, so every failure mode that silences the signal is a stop.

```mermaid
stateDiagram-v2
    [*] --> Rest
    Rest --> Driving: non-zero direction
    Driving --> Driving: same page, any direction
    Driving --> StopOwed: zero direction
    Driving --> StopOwed: page closed
    Driving --> StopOwed: silent > 0.5 s
    StopOwed --> Rest: due() returns one zero
    Rest --> Rest: due() returns None
```

`due` is the whole state machine read out:

```python
if self.driver is not None and now_s - self.last_heard_s > SILENCE_S:
    self.release()
if self.driver is not None:
    return self.velocity
if self.is_stop_owed:
    self.is_stop_owed = False
    return STOPPED
return None
```

Three things are worth noticing.

- **The held velocity is republished every call**, not once per page message. The base sees a steady 20 Hz stream whatever the browser's timing does.
- **The stop is published exactly once.** `is_stop_owed` is a one-shot flag: after the zero, `due` returns `None` and the bridge publishes nothing.
- **Nothing at rest.** An idle teleop that kept sending zeros would fight the pad and Nav2 for `/cmd_vel`. Silence is what lets them coexist.

`SILENCE_S` is 0.5 s: five missed commands at the page's 10 Hz. That rides out Wi-Fi jitter but stops a frozen browser within about a pace of travel at 0.15 m/s.

### Shutting down

When the bridge stops, nothing will call `due` again, so it asks a different question:

```python
def needs_stop(self) -> bool:
    return self.driver is not None or self.is_stop_owed
```

Both halves are needed. In the diagram, *Driving* and *StopOwed* are the two states in which the robot may still be moving. Only *Rest* is safe to leave without a zero.

### Why the monotonic clock

`now_s` is the caller's `time.monotonic()`, never ROS time. The rest of the bridge uses the node's clock so replay works, but that clock can stop or jump (issue I02). A watchdog timed by a clock that can stop is not a watchdog.

## One driver at a time

A `page` is any object; `Teleop` only compares it by identity. The first page to send a non-zero direction becomes the `driver`, and until it releases, everyone else is ignored:

```python
if self.driver is not None and self.driver is not page:
    return
```

This is a lock with no queue. It prevents two people's arrows from being interleaved into a zig-zag, at the cost that a second page cannot do anything, *including stop* (see Observations).

## The panel

`teleop.js` is 78 lines and holds no safety logic. Its job is to turn "is a pointer down on this button" into the message stream:

```javascript
function hold(button) {
  release();
  ...
  send(linear, angular);
  timer = setInterval(() => send(linear, angular), SEND_PERIOD_MS);
}
```

The care goes into **every way a hold can end without a `pointerup`**:

- `pointerleave` and `pointercancel`: a pointer released outside the button never reports back to it.
- `window` `blur` and `visibilitychange`: a page that cannot see the pointer must not keep driving.
- `contextmenu` is suppressed, because a long press on a touch screen would open a menu mid-drive.

Each button carries its direction in `data-linear` and `data-angular`, so the script has no table of directions. One arrow glyph is rotated by CSS for the other three.

The panel is hidden unless the bridge's first message says teleop is on and the socket is open. It deliberately does *not* hide on "robot not connected": that status was once seen while camera images were still arriving, and a wrong status must not take the controls away.

## Observations

- **A stop from a non-driving page is ignored.** `on_drive` returns early for any message from another page, zero or not. A stop should arguably be honoured from anyone; logged in `chores.md`.
- **The Stop button does nothing at rest.** It sends a zero, which `Teleop` drops because nobody is driving. It cannot stop a robot that the pad or Nav2 is moving, which the label might suggest.
- **If the VM's network drops mid-hold, the bridge's zero cannot reach the robot either.** The dead-man's switch then depends on the base's own `/cmd_vel` timeout. The user reported this case worked on the robot on 2026-11-30.
- **`teleop.js` has no automated test.** The safety rules are all tested on the Python side; the panel itself was checked by hand, in a browser and on the robot.
- **`on_drive` calls `on_page_closed` for a zero direction**, which reads oddly: releasing an arrow is not closing a page. A neutral name such as `let_go` would say what both callers mean.
