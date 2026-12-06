---
version: "1.8"
generated: "2026-12-06"
---

# bridge_node: the only place ROS and the page meet

Every other module in `dome_viz` is deliberately ignorant. `floor_plan` and `wall_fit` know about numpy grids; `view_state` and `run_history` know about dictionaries that happen to serialise as JSON; `web_server` knows about sockets. **None of them import `rclpy`.** `bridge_node` is where that ignorance is paid for: it is the single adapter that turns the robot's topics into `ViewState` calls, and `ViewState`'s messages into websocket traffic.

This is the *ports and adapters* shape, and the payoff is visible in the test suite: most of the project's tests need no ROS graph at all.

## The shape of the thing

```mermaid
flowchart TB
    subgraph rclpy executor thread
        T1[/map, /scan, /semantic/targets/]
        T2[/telemetry/battery, /odom/]
        TF[TF buffer]
        P[push_pose @ 10 Hz]
        K[push_tick @ 1 Hz]
        D[push_drive @ 20 Hz]
        S[push_stop @ 20 Hz]
    end
    subgraph shared
        V[ViewState]
    end
    subgraph web server thread
        C[on_connect]
        M[on_camera_change]
        R[on_drive, on_stop]
    end
    T1 --> F[feed]
    T2 --> F
    P --> F
    K --> F
    TF --> P
    F -- under self.lock --> V
    C -- under self.lock --> V
    V --> B[broadcast to pages]
    M -. records a wish .-> P
    R -. under self.lock: updates the rules .-> D
    R -. under self.lock .-> S
```

Two threads reach `ViewState`, and that is the central fact the module is built around.

## One lock, one funnel

`ViewState` is explicitly not thread-safe — its docstring says the bridge holds a lock. The temptation is to sprinkle `with self.lock:` through six callbacks. Instead there is one funnel:

```python
def feed(self, method, *view_args) -> None:
    """One `ViewState` call under the lock, and its messages to the pages."""
    with self.lock:
        messages = method(*view_args, self.now_s())
    if messages:
        self.server.broadcast(messages)
```

Three things are worth noticing:

- **The lock is held for the `ViewState` call only**, not the broadcast. `broadcast` just serialises and hands off via `call_soon_threadsafe`, so holding the lock across it would serialise the two threads for no reason.
- **`now_s()` is read inside the lock**, so the timestamps a `ViewState` sees are ordered the same way its calls are.
- **`method` is a bound method of `view`**, passed in rather than named by string. Each callback reads as `self.feed(self.view.on_map, occupancy_of(grid))` — the ROS-to-plain-data conversion sits in the call, and the locking discipline sits in one place.

The `if messages` guard does double duty as the module's rate limiting. `ViewState` already throttles the laser to ~5 Hz and thins graph series to a point every two seconds; when it has nothing new it returns an empty list, and nothing crosses to the browser. **No throttling code was added here**, because there was nothing left to throttle.

## Time, so replay works

```python
def now_s(self) -> float:
    """Node time, so `use_sim_time` carries through to bag replay."""
    return self.get_clock().now().nanoseconds * 1e-9
```

Reading the *node's* clock rather than `time.time()` is what makes `ros2 bag play --clock` work: with `use_sim_time` set, "now" is the bag's time. `ViewState`'s run ticker, lost-target timeouts and quiet-gap run detection are all expressed in these seconds, so they all follow replay for free.

## Pose is a TF question, not a topic

There is no pose topic. The robot's position is a TF lookup on a timer, and it takes **two** of them:

```python
robot_in_odom = self.tf_poses.lookup(ODOM_FRAME, ROBOT_FRAME, latest)
map_from_odom = self.tf_poses.lookup(MAP_FRAME, ODOM_FRAME, latest)
if map_from_odom is not None:
    self.feed(self.view.saw, "localized")
else:
    map_from_odom = self.lookup_in_map(ODOM_FRAME, latest)
if robot_in_odom is None or map_from_odom is None:
    return
```

`ViewState.on_pose` composes the two into the robot's pose in `map`, and the trail stores that pose as it is (see `run_history`). The trail once kept `odom` points and re-projected them through the current `map → odom`; that turned SLAM's drift corrections into a rotation of the whole old trail, so it was dropped. A single `lookup_in_map(ROBOT_FRAME)` would give the same pose, but asking for `map → odom` by itself has a second use: **only the real transform counts as "localized"** for the function lights. The stand-in described below does not.

A failed lookup returns `None` and the push is skipped.

This is the one place where "return `None` on a problem" is the right answer rather than a style violation: TF not yet having a transform is a **normal startup and replay condition**, not an error, and the alternative — inventing a pose — would draw the robot somewhere it has never been.

### Before the first map, odom stands in for map

Until SLAM is up, nothing publishes `map → odom`, so the second lookup above has no answer and the robot would stay hidden. Instead, **until this run's first map, `odom` is taken to coincide with `map`**:

```python
pose = self.tf_poses.lookup(MAP_FRAME, child, when)
if pose is not None:
    return pose
with self.lock:
    has_map = self.view.has_run_map
if has_map:
    return None
if child == ODOM_FRAME:
    return Pose2D(0.0, 0.0, 0.0)
return self.tf_poses.lookup(ODOM_FRAME, child, when)
```

This is a **reasoned assumption, not a guess**: the robot starts at the map's origin anyway, so the two frames coincide when SLAM starts. Once a map has arrived the stand-in switches off. After that, a missing `map → odom` means SLAM has died, and the robot must vanish rather than be drawn in the wrong place.

When SLAM does start, the robot is placed by the real `map → odom` from then on. Trail points recorded before that keep their stand-in positions; since the robot started at the map's origin, they are close to right.

A transform that exists but is old also counts as absent. That rule, and the warning about a wrong clock, live in **`tf_poses`** (chapter 15).

The laser follows the same pattern but asks at the scan's *own* stamp, `Time.from_msg(scan.header.stamp)`, so rays are placed where the lidar was when it swept, not where the robot is now.

### A scan waits for its transform

Asking at the scan's own stamp has a cost: **`/scan` arrives before TF reaches it.** On `viz01` each scan was stamped about 45 ms after the newest `map -> laser` transform, so looking it up on arrival was asking `tf2` about the future, and it raised `ExtrapolationException`. A probe counted 24 of 647 scans resolved; the page showed a scan every 20 s or so, and the rays trailed far behind the robot.

The obvious cure, a lookup with a timeout, cannot work here. The `TransformListener` is built with the default `spin_thread=False`, so transforms arrive on the same single-threaded executor as the scan callback. A wait inside the callback would block the very messages it is waiting for.

So the scan waits instead of the thread:

```python
def take_scan(self, scan: LaserScan) -> None:
    self.pending_scan = scan
    self.resolve_scan()
```

`resolve_scan` tries the pending scan's lookup and, only on success, clears it and feeds `on_scan`. It runs on arrival and again on every 10 Hz pose timer tick, by which time TF has usually caught up. A newer scan simply replaces an unresolved one: only the latest matters, and `ViewState` would throttle the rest anyway. Rays now trail the robot by about a timer tick, placed where the lidar really was.

## The camera, and a thread you must not touch

The project's governing constraint is that the viewer must cost the Pi nothing when nobody is looking (`notes.md`, "Keep the Pi's load unchanged"). `dome_vision` only encodes images when something subscribes, so the bridge subscribes **only while a page has the panel open**.

The obvious implementation is to create and destroy the subscription inside `on_camera_change`. That callback, however, arrives on the *web server's* thread, and `rclpy`'s node is not safe to mutate from under its spinning executor. So the callback refuses to do the work:

```python
def on_camera_change(self, is_wanted: bool) -> None:
    """Also the server's thread: only record the wish, never subscribe."""
    with self.lock:
        self.is_camera_wanted = is_wanted
```

and the pose timer — which already runs on the executor at 10 Hz — reconciles it:

```python
if is_wanted and self.camera_subscription is None:
    self.camera_subscription = self.create_subscription(...)
elif not is_wanted and self.camera_subscription is not None:
    self.destroy_subscription(self.camera_subscription)
    self.camera_subscription = None
```

This is the *deferred reconciliation* pattern: a foreign thread writes desired state, the owning thread converges actual state onto it. The cost is up to 100 ms of latency on a panel toggle, which no user can perceive. The benefit is that no framework object is ever mutated from the wrong thread.

The test encodes exactly this, including the part that would be invisible otherwise:

```python
node.on_camera_change(True)
assert node.camera_subscription is None, "must wait for our own thread"
node.reconcile_camera()
assert node.camera_subscription is not None
```

## Teleop: the one output, and the stop it owes

With the `teleop` parameter on, the node publishes **`/cmd_vel_page`**. It no longer publishes `/cmd_vel` directly: since F06, dome2's `twist_mux` merges the page, the gamepad and Nav2 into `/cmd_vel`, and `/cmd_vel_page` is the page's input to it. That is what lets the master stop below lock every source at once. The rules live in `Teleop` (`09-teleop.md`); the bridge only wires them in, and the wiring repeats the camera's lesson.

### Off means absent

`teleop_if_on` returns the rules object or `None`, and everything else keys off that:

```python
if not is_wanted:
    return None
if self.get_parameter("use_sim_time").value:
    self.get_logger().warning("teleop stays off: this is a replay")
    return None
return Teleop(limits, fast_limits)
```

Both speed pairs, normal and fast (F07's double arrows), are parameters read from `config/bridge.yaml`. They are **declared before the early returns**, so the node has the same parameters whether teleop is on or off, which keeps the yaml-matches-declarations test simple.

With `None` there is **no publisher, no timer and no `on_drive` callback** given to the server. A default launch shows no `dome_viz` drive publisher at all. Sim time forces it off because a replay has no robot, and a command published then would reach any real one on the network.

### The same thread discipline as the camera

`on_drive` arrives on the web server's thread, so it only updates the rules under the lock. A 20 Hz timer on the executor's thread does the publishing:

```python
def push_drive(self) -> None:
    with self.lock:
        velocity = self.teleop.due(time.monotonic())
    if velocity is not None:
        self.publish_velocity(velocity)
```

The publish happens *outside* the lock, so a slow publish cannot block the server's thread. The clock is `time.monotonic()`, not `now_s()`: a stopped `/clock` must not hold off the stop-on-silence.

### Why `main` takes the signals itself

A node stopped mid-hold owes the robot a zero. `destroy_node` sends it, but with `rclpy`'s default signal handling that publish fails: its handler **invalidates the context first**, and a publisher on an invalid context raises.

```python
rclpy.init(signal_handler_options=SignalHandlerOptions.NO)
signal.signal(signal.SIGTERM, stop_on_sigterm)
```

So `rclpy` installs no handlers. SIGINT raises `KeyboardInterrupt` as Python always does, SIGTERM is turned into one, and `main`'s `finally` destroys the node while the context is still valid.

`destroy_node` asks `Teleop.needs_stop()`, not merely whether a page is driving. **Stopping the server closes every page first**, and a closed page lets go of its arrow. By the time the zero is considered there is no driver, only a stop still owed. Checking the driver alone lost the stop in exactly the case it was written for.

### What a new page is told first

`on_connect` puts two control messages ahead of the snapshot:

```python
return [self.teleop_message(), stop_message, *snapshot]
```

- **`teleop`**: whether the Drive panel exists and, when it does, both speed pairs as `speeds: {normal, fast}`. The page's legend shows these numbers, so it can never disagree with what the bridge will actually publish.
- **`master_stop`**: whether the stop control exists and its current state (next section).

## The master stop: a lock on every driver

F06 puts a STOP button on the page that halts the robot whatever is driving it: the pad, the arrows, Nav2 or a behaviour. The bridge cannot do that by publishing zeros alone, since another source would override them a moment later. The lock is **dome2's `twist_mux`**: while `/stop` is true it passes nothing to `/cmd_vel` except the zeros on `/cmd_vel_stop`. The rules for what to publish, and when, live in `MasterStop` (`18-master_stop.md`).

### On unless replaying

```python
def master_stop_if_on(self) -> MasterStop | None:
    if self.get_parameter("use_sim_time").value:
        return None
    return MasterStop()
```

Unlike teleop, **the stop does not need to be asked for.** A control that can only make the robot stop is safe to offer to anyone who can open the page. It is off on a replay for teleop's reason: a published `/stop` would reach any real robot on the network.

### The same three-part wiring

When on, the node creates two publishers, one subscription and a timer:

- **`take_stop`** listens to `/stop` from *anyone*, the page's own publish included. `MasterStop.on_heard` says whether the state changed, and only then is a `master_stop` message broadcast.
- **`on_stop`**, on the server's thread, only presses the button under the lock, exactly as `on_drive` does.
- **`push_stop`**, every 50 ms on the executor, publishes whatever `MasterStop.due` returns: a `Bool` on `/stop`, a zero `Twist` on `/cmd_vel_stop`, or both.

The 50 ms period is half the 0.1 s spacing of the zeros, so each zero goes out within 50 ms of its time.

### The page shows what was heard

Pressing Stop does not change the state the page shows. The bridge publishes `/stop` true, hears its own message come back, and *that* changes the state and tells every page. So **a page never claims a stop that did not reach the ROS graph**, and a stop published by someone else (a terminal, the pad) shows on the page too.

### Shutdown leaves it as it was

The node never releases by itself, not even in `destroy_node`. A stop holds when the viewer quits, because the person who pressed it may have walked away from the robot on that assumption.

## Nav2: three more subscriptions, and one left out

F04 adds `subscribe_nav`: the `navigate_to_pose` action status, `/plan`, and the explorer's `/explore/status`. Each callback converts with a function from **`nav_inputs`** and feeds `view.nav` directly, never through `heard` (see `view_state`).

- **The action status is latched** (reliable, transient local), like the map, so a viewer started mid-goal learns of it at once. `NAV_STATUS_QOS` is simply `MAP_QOS`.
- **A plan outside `map`**, or explorer status that is not its JSON, is logged **once** (`once=True`) and dropped, not guessed at.
- **The action's feedback is deliberately not subscribed to.** It arrives at 100 Hz, and only a subscriber makes the Pi send it over Wi-Fi. The distance left comes from the plan's length instead, which `nav_state` works out. Same principle as the camera: the viewer costs the Pi nothing.

The converters live in `nav_inputs`, and those for the map, scan and targets in `robot_inputs` (X03). This file keeps the wiring only.

## Function lights: evidence without a subscription

The function lights (F05) need to know whether Nav2 and the object detector are up. Subscribing would tell us, but `/oak/detections` would then cross the Wi-Fi only to be thrown away. The bridge asks the **ROS graph** instead, on the 1 s tick:

```python
for light, topic in (("nav2", NAV_STATUS_TOPIC), ("vision", VISION_TOPIC)):
    if self.count_publishers(topic):
        self.feed(self.view.saw, light)
```

Discovery already keeps the graph on the VM, so the question sends nothing to the Pi. It also suits Nav2, whose status topic is silent while idle: *a publisher exists* means "ready to take a goal".

The other evidence is noted where it already passes through:

- **Lidar** is the raw `/scan` arrival in `take_scan`, before TF places it. Otherwise a dead SLAM would turn the lidar red too.
- **Explore** is any explorer status, even one that can't be parsed: the explorer is alive either way.
- **Localized** is the fresh `map → odom` above. It is not called "SLAM" because AMCL publishes the same transform.

In a replay, `rosbag2_player` is the publisher, so these lights show what the bag recorded.

## Observations

- **The 10 Hz pose timer does two jobs** — pose pushes and camera reconciliation. It works and it avoids a second timer, but the coupling is incidental; a reader could reasonably expect `reconcile_camera` to live on its own timer.
- **`on_connect` takes the stop's state under the lock but builds the teleop message outside it.** Harmless today, as `Teleop`'s limits never change, but one `with` around both would make the rule plain.
- **Topic names are constants, not parameters.** Fine for one robot; the moment a second namespace appears they should become declared parameters.
- **A silent source is handled, but by `ViewState`, not here.** `/telemetry/battery` is currently disabled on the robot and simply never arrives. Nothing in the bridge notices or needs to, because any one sign of life counts as connected and the run-gap check uses the most recent message from *any* source.
- **Under `use_sim_time` nothing can ever go stale**, because a stopped bag stops `/clock` and the node's clock freezes with it, so `TF_STALE_S` is never exceeded. That is the right behaviour for a paused replay, but it does mean the staleness guard protects live running only.
