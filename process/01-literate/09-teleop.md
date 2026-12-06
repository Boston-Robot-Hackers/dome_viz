---
version: "1.3"
generated: "2026-12-06"
---

# teleop: driving a robot from a web page without trusting the page

Everything else in `dome_viz` only watches. This chapter covers the one exception: four pairs of arrows and a stop button that publish `/cmd_vel_page`. It spans two files, `dome_viz/teleop.py` (the rules) and `static/teleop.js` (the panel), because the interesting part is how the responsibility is divided between them.

**`/cmd_vel_page` is one input of dome2's `twist_mux`** (F06), alongside the pad's and Nav2's. The mux picks one source at a time by priority and is where the master stop locks every source at once (`18-master_stop.md`). This chapter's rules don't depend on that; they would be the same publishing `/cmd_vel` directly.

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
        T --> CV[/cmd_vel_page/]
    end
    OD -->|under the lock| TE[Teleop]
```

- **The page sends only a direction**: `linear` and `angular`, each from -1 to 1, and whether the arrow is a fast one. It never names a speed.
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
is_fast = message.get("fast", False)
if not isinstance(is_fast, bool):
    raise ValueError(f"not a drive speed flag: {is_fast!r}")
linear, angular = (max(-1.0, min(1.0, float(part))) for part in parts)
return Direction(linear, angular, is_fast)
```

Two Python quirks make the check longer than it looks:

- **`json.loads` accepts `NaN` and `Infinity`**, which are not legal JSON. A NaN velocity sent to a motor controller is undefined behaviour, so it is refused.
- **`bool` is a subclass of `int`**, so `True` would otherwise pass as `1`.

`fast` is optional, so a page from before F07 still drives at the normal speed. When present it must be a real bool: `"true"` or `1` is refused, not read as truthy.

Out-of-range numbers are *clamped* rather than refused. That is the one deliberate leniency: a direction of 3 means "full ahead", and the limit still holds.

## The speed lives on the robot's side

`Teleop` holds two `DriveLimits`, both from the node's parameters in `config/bridge.yaml`:

| Arrow | Linear | Angular |
|---|---|---|
| single (normal) | 0.15 m/s | 0.35 rad/s |
| double (fast, F07) | 0.25 m/s | 0.45 rad/s |

`on_drive` picks one pair by the direction's flag and scales the clamped direction by it:

```python
limits = self.fast_limits if direction.is_fast else self.limits
self.velocity = Velocity(
    direction.linear * limits.linear_mps,
    direction.angular * limits.angular_radps,
)
```

Because the multiplication happens here, **no message a browser can construct exceeds the fast limits**. The page's `fast` flag only chooses between two speeds the robot's owner has set; it cannot ask for a third. A page that could send a speed would make the limit a UI convention; this makes it a property of the system.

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
- **Nothing at rest.** An idle teleop that kept sending zeros would hold its input on `twist_mux` and lock out any lower-priority source. Silence is what lets the pad and Nav2 take over.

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

`teleop.js` is 89 lines and holds no safety logic. Its job is to turn "is a pointer down on this button" into the message stream:

```javascript
function hold(button) {
  release();
  ...
  const fast = button.dataset.fast === "true";
  ...
  send(linear, angular, fast);
  timer = setInterval(() => send(linear, angular, fast), SEND_PERIOD_MS);
}
```

The care goes into **every way a hold can end without a `pointerup`**:

- `pointerleave` and `pointercancel`: a pointer released outside the button never reports back to it.
- `window` `blur` and `visibilitychange`: a page that cannot see the pointer must not keep driving.
- `contextmenu` is suppressed, because a long press on a touch screen would open a menu mid-drive.

Each button carries its direction in `data-linear` and `data-angular`, and a fast one also `data-fast="true"`, so the script has no table of directions. One arrow glyph is rotated by CSS for the other three.

### Pairs of arrows and a legend (F07)

Each direction is a **pair**: the single arrow next to the stop button, and a smaller double arrow outside it on the same axis. The double arrow is two copies of the same glyph stacked nose to tail, so it rotates with its pair and needs no new icon. Putting the fast arrow *outside* means a thumb reaches the normal speed first.

A small legend in the panel's empty top-left corner shows both speeds:

```javascript
const speedText = (speed) =>
  `${speed.linear_mps.toFixed(2)} m/s · ${speed.angular_radps.toFixed(2)} rad/s`;
```

The numbers come from the bridge's `teleop` message, the same `DriveLimits` that `Teleop` multiplies by. **The legend cannot drift from the robot's behaviour**, because no speed is written in the page.

The panel is hidden unless the bridge's first message says teleop is on and the socket is open. It deliberately does *not* hide on "robot not connected": that status was once seen while camera images were still arriving, and a wrong status must not take the controls away.

## Observations

- **A stop from a non-driving page is ignored.** `on_drive` returns early for any message from another page, zero or not. A stop should arguably be honoured from anyone; logged in `chores.md`.
- **The panel's Stop button does nothing at rest.** It sends a zero, which `Teleop` drops because nobody is driving. It cannot stop a robot that the pad or Nav2 is moving. The master STOP in the top bar (chapter 18) now does that, so two buttons called "stop" do different things; the panel's could be relabelled or dropped.
- **If the VM's network drops mid-hold, the bridge's zero cannot reach the robot either.** The dead-man's switch then depends on the base's own `/cmd_vel` timeout. The user reported this case worked on the robot on 2026-11-30.
- **`render` trusts `state.teleopSpeeds`.** A bridge from before F07 sends no `speeds`, and the legend would throw. A version skew the no-cache header (chapter 05) makes unlikely, but a guard would cost one line.
- **`teleop.js` has no automated test.** The safety rules are all tested on the Python side; the panel itself was checked by hand, in a browser and on the robot.
- **`on_drive` calls `on_page_closed` for a zero direction**, which reads oddly: releasing an arrow is not closing a page. A neutral name such as `let_go` would say what both callers mean.
