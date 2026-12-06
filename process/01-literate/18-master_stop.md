---
version: "1.0"
generated: "2026-12-06"
---

# master_stop: one button that stops every driver

The Drive panel (chapter 09) can stop only what the page itself is driving. A robot moved by the gamepad, by Nav2 or by an autonomous behaviour ignores it. F06 adds a **master STOP** in the top bar that halts the robot *whoever is driving*, and holds it halted until someone presses Release.

Like teleop, it spans two files:

- **`dome_viz/master_stop.py`**: the rules. What to publish, and when. No ROS, no clock of its own.
- **`static/stop.js`**: the button, the Stopped banner and the Esc key. No rules at all.

The bridge wires them together (`06-bridge_node.md`, "The master stop").

## Where the stop really happens

A viewer cannot stop a robot by itself. If it published zeros on `/cmd_vel`, the pad or Nav2 would override them on their next message. The lock has to sit *between* the drivers and the base, and on DOME that is **dome2's `twist_mux`** (dome2 F14):

```mermaid
flowchart LR
    PAD[/cmd_vel_pad/] --> MUX
    PAGE[/cmd_vel_page/] --> MUX
    NAV[/cmd_vel_nav2/] --> MUX
    Z[/cmd_vel_stop/] --> MUX
    STOP[/stop: Bool/] -. lock .-> MUX
    MUX[twist_mux] --> CV[/cmd_vel/] --> BASE[base driver]
```

While `/stop` is true, `twist_mux` passes nothing to `/cmd_vel` except the zeros on `/cmd_vel_stop`. So the page's job shrinks to two topics:

- **`/stop`**: true to lock, false to release.
- **`/cmd_vel_stop`**: a few zero twists, because the lock alone does not stop a moving robot.

That second point is the non-obvious one. When `twist_mux` locks, it simply *stops forwarding*. It sends no zero of its own, and the base keeps its last command until its own timeout. **The zeros are what halt the wheels.**

## The state is what was heard, never what was pressed

`MasterStop` has three states: `unknown`, `on` and `off`. The surprising rule is that **pressing a button never changes the state**:

```python
def on_heard(self, is_stopped: bool, now_s: float) -> bool:
    """A value arrived on `/stop`; returns whether the state changed."""
    self.last_seen_s = now_s
    previous = self.state
    self.state = ON if is_stopped else OFF
    return self.state != previous
```

Only `on_heard` writes `state`, and it is called for every `/stop` message from *anyone*. The bridge's own publish comes back to it through the same subscription.

This buys three things:

- **The page never claims a stop that did not happen.** If the publish is lost, the button stays red and says so.
- **Every page agrees.** Two browsers, a terminal running `ros2 topic pub /stop`, a future pad button: all show up the same way.
- **`unknown` is honest.** At start-up nothing has been heard, and the page says "stop state unknown" rather than guessing "off".

## What is owed: a small scheduler

Presses don't publish; they record a debt. `due(now)` is called every 50 ms by the bridge's timer and pays what is due:

```python
@dataclass(frozen=True)
class StopDue:
    stop: bool | None   # a value for /stop, or nothing
    is_zero: bool       # one zero on /cmd_vel_stop
```

The three inputs set up the debts:

| Event | `/stop` owed | Zeros owed |
|---|---|---|
| **Stop** pressed | true, once | `ZERO_COUNT` = 5, `ZERO_PERIOD_S` = 0.1 s apart |
| **Release** pressed | false, once | none; any still owed are cancelled |
| **State is `on`**, nothing on `/stop` for `REPUBLISH_S` = 1 s | true | none |

```python
def press_stop(self, now_s: float) -> None:
    self.owed_stop = True
    self.zeros_owed = ZERO_COUNT
    self.next_zero_s = now_s
```

**Stop works from every state**, `unknown` included. A safety control that refused to act until it was sure of the state would fail exactly when the network is confused.

### Five zeros, not one

The zeros go out over half a second rather than in a burst. A single message can be dropped on Wi-Fi, and `/stop` and `/cmd_vel_stop` are separate topics with no ordering between them. Spreading the zeros makes it very likely that at least one reaches `twist_mux` after the lock is in place.

`due` advances `next_zero_s` by a fixed step rather than setting it to `now + period`. That is the usual way to keep a periodic schedule from *drifting* when the timer fires late.

### The republish: a lock that heals itself

```python
def stop_due(self, now_s: float) -> bool | None:
    if self.owed_stop is not None:
        stop, self.owed_stop = self.owed_stop, None
    elif self.state == ON and now_s - self.last_seen_s >= REPUBLISH_S:
        stop = True
    else:
        return None
    self.last_seen_s = now_s
    return stop
```

While the state is `on`, the bridge republishes `/stop` true once a second unless someone else already has. Two failures motivate it:

- **A restarted `twist_mux` starts unlocked.** Without the republish, crashing and restarting the mux would silently release the robot.
- **A stop published by someone else may be a one-shot.** The republish keeps it alive.

Any `/stop` message resets `last_seen_s`, so with several publishers alive the topic carries about one message a second, not one per publisher.

### Release must not be undone by the republish

There is a small race. Release publishes false, but until that message comes back the state is still `on`. A republish in that gap would publish true again and undo the release. So `press_release` sets `last_seen_s = now_s`, which **holds the republish off for a second**, long enough for the false to be heard.

## The page

`stop.js` is 57 lines. It draws the state and sends two messages, `stop` and `release`; it decides nothing.

```javascript
button.addEventListener("click", () => {
  viz.send({ type: isStopped() ? "release" : "stop" });
});
document.addEventListener("keydown", (event) => {
  if (event.key === "Escape" && state.stop.isOn) viz.send({ type: "stop" });
});
```

- **Esc stops from anywhere on the page. Nothing on the keyboard releases.** A stop should be the easiest thing to do by accident; a release should need a deliberate click.
- **While the socket is closed, the page shows `unknown`**, whatever it heard last. A disconnected page cannot know the state.
- **When stopped, the whole page says so**: a red bar under the top bar, a red outline on the map, the "Stopped." banner, and the button turns into a plain Release. The banner names what is blocked (pad, arrows, Nav2, behaviours) because people otherwise assume only the page's arrows are.

The button's look is driven by `data-stop` in CSS, so `render` only sets the attribute. STOP is red in both `off` and `unknown`, because it can be pressed in both.

The banner shares a column with "Robot not connected", inside a new `.banners` container, so both can show at once without overlapping.

## Off only on a replay

The bridge creates `MasterStop` **unless the clock is simulated**, with no launch switch. Teleop is off by default because it lets anyone who can open the page move the robot. The master stop can only make the robot stop, so there is nothing to protect against.

On a replay it is off for teleop's reason: a `/stop` published while replaying would reach any real robot on the same ROS domain. `test/conftest.py` puts the tests on their own domain for the same reason.

## Shutdown keeps the stop

When the viewer quits, the bridge publishes nothing: no release, no final stop. And when a page closes, the server says nothing either, unlike drive. A stop is a promise to whoever pressed it, and they may have walked up to the robot trusting it. **Only a Release ends a stop.**

## Observations

- **The republish only runs while a viewer is running.** A stop pressed on the page and then left behind when the viewer quits is no longer kept alive. If the stop must survive a mux restart with no viewer, the lock belongs in dome2.
- **`press_release` hides a timing assumption.** It holds the republish off for `REPUBLISH_S` on the guess that the release comes back within a second. If it doesn't, the republish publishes true again. A separate "release pending" flag would say what it means.
- **`stop.js` sets `innerHTML`** for the button label. The text is fixed, so it is safe, but building the square and label once and toggling them would avoid re-parsing HTML on each render.
- **The page's state relies on hearing its own publish.** That works because the bridge both publishes and subscribes on `/stop` in one node. If a future DDS setting ignored local publications, the page would sit at `unknown` after every press.
- **The rules are well covered** by `test_master_stop.py`, using plain numbers for time. `stop.js` was checked by hand, and the whole chain on the robot in TF06.7.
