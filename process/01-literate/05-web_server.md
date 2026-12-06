---
version: "1.3"
generated: "2026-12-06"
---

# web_server: one port for the page and its websocket

`web_server` serves the page's files and a single websocket, using `aiohttp`. It knows nothing about ROS or about what the messages mean. The bridge gives it two callbacks, plus one each for driving and the master stop when those are on, and pushes messages to it.

## Two threads, two concurrency models

`rclpy` runs callbacks on its executor's thread. `aiohttp` needs an asyncio event loop. Rather than mix them, the server runs **its own loop in its own thread**.

```mermaid
flowchart LR
    subgraph ROS thread
        B[bridge callbacks]
    end
    subgraph server thread
        L[asyncio loop]
        Q1[page 1 outbox] --> W1[writer task 1]
        Q2[page 2 outbox] --> W2[writer task 2]
    end
    B -- call_soon_threadsafe --> L
    L --> Q1
    L --> Q2
```

The only way across is `loop.call_soon_threadsafe`, the asyncio primitive for scheduling a plain function on a loop from another thread. `broadcast` and `send_camera` serialise on the calling thread, then hand the results to `enqueue` on the loop.

## Starting and failing loudly

`start()` launches the thread and **waits** for the loop to report back. If binding the port fails (port in use, bad host), the `OSError` is captured on the server thread and re-raised on the caller's as a `RuntimeError` naming host and port:

```python
if self.start_error is not None:
    self.thread.join()
    raise RuntimeError(
        f"web server failed on {self.config.host}:{self.config.port}"
    ) from self.start_error
```

Without this handshake, a bind failure would kill the background thread silently and the node would run with no page.

## Never a stale page

Every response carries **`Cache-Control: no-cache`**, set once by an `on_response_prepare` hook rather than in each handler:

```python
async def no_cache(request: web.Request, response: web.StreamResponse) -> None:
    response.headers["Cache-Control"] = "no-cache"

app.on_response_prepare.append(no_cache)
```

Despite its name, `no-cache` does not forbid caching. It tells the browser to **revalidate before reusing** a stored copy. aiohttp's static handler answers with `304 Not Modified` when the file is unchanged, so the cost is one small round trip per file per load.

The reason is a bug seen in F07: after a `colcon build`, a browser kept the previous `teleop.js` from its heuristic cache. The page had the new HTML but the old script, so the speed legend was empty and the double arrows drove at the normal speed until a forced reload. With revalidation, a rebuild plus an ordinary reload is always enough.

## One queue per page

Each websocket gets a `Page` with its own `asyncio.Queue` and a **writer task** that drains it. Broadcasting is then just `put_nowait` into every queue, which is synchronous on the loop.

This buys two things:

- **Ordering**: the snapshot from `on_connect()` is queued *before* the page is registered for broadcasts, so it always arrives first.
- **Isolation**: a slow page only backs up its own queue; the others keep receiving.

## The camera: count pages, not messages

The page's main message is `{"type": "camera", "is_on": bool}`. The server records the flag per page and calls `on_camera_change(is_wanted)` only when the **number of pages with the camera on** crosses zero:

```python
was_wanted = any(other.is_camera_on for other in self.pages)
page.is_camera_on = is_on
is_wanted = any(other.is_camera_on for other in self.pages)
if is_wanted != was_wanted:
    self.on_camera_change(is_wanted)
```

A page that **closes** with the camera on goes through the same path. So the bridge can subscribe to the camera topic exactly while someone is watching, which keeps the Pi's cost at zero otherwise. Camera JPEGs go as binary frames, only to pages that asked.

## Messages: a table of kinds

Incoming messages are dispatched through a small table, *message type → (read, act)*. `read` validates the message and returns its value or raises; `act` takes the page and that value:

```python
self.message_kinds = {"camera": (camera_wish_of, self.set_camera)}
if on_drive is not None:
    self.message_kinds["drive"] = (direction_of, on_drive)
if on_stop is not None:
    self.message_kinds["stop"] = (lambda message: True, self.press_stop)
    self.message_kinds["release"] = (lambda message: False, self.press_stop)
```

The stop's two kinds share one `act`; their `read` is a constant that turns the message's *type* into the value `True` or `False`. So `press_stop(page, is_stop)` just calls `on_stop(is_stop)`.

```python
try:
    message = json.loads(text)
    read, act = self.message_kinds[message["type"]]
    value = read(message)
except (ValueError, KeyError, TypeError):
    logger.warning(f"ignoring unexpected page message: {text[:200]!r}")
    return
act(page, value)
```

Anything that fails to parse, names an unknown type, or fails its `read` is **logged as a warning and ignored**, never acted on.

## Control messages exist only when asked for

The `drive` kind is added **only when the bridge passes `on_drive`**, which it does only with teleop on. Without it the server does not know the type at all, so a drive message is unexpected like any other. That is stronger than checking a flag in a handler: there is no code path to forget.

A drive message is `{"type": "drive", "linear": n, "angular": n}`, with an optional `"fast": true` for the double arrows (F07). Validating it is `teleop.direction_of`'s job, not the server's.

`stop` and `release` follow the same rule: they exist **only when the bridge passes `on_stop`**, which it does except on a replay (F06, `18-master_stop.md`).

### Closing a page: drive ends, a stop holds

The two controls differ deliberately when a socket closes:

- **Drive**: the server calls `on_drive(page, None)`. A held arrow therefore cannot outlive its page (see `09-teleop.md`).
- **Stop**: the server says nothing. A stop is meant to hold until someone presses Release, so a closed tab must not release it.

## Observations

- **Queues are unbounded.** A page that stops reading without closing would grow its queue until the heartbeat (10 s) drops it. A `maxsize` with drop-oldest would bound memory, especially for camera frames.
- **A bind failure leaves the runner un-cleaned** before the loop closes. Harmless when the process then exits, but worth a `cleanup()` if the server is ever restarted in-process.
- **Snapshot timing**: a delta computed just before a snapshot but scheduled after it can reach a new page twice. For trails and graphs that is a duplicate point, invisible on screen; for anything stateful it would matter.
- **`on_connect`, `on_camera_change`, `on_drive` and `on_stop` run on the server thread**. The bridge answers this with a lock around every `ViewState` call, and by *deferring* subscription changes to its own timer rather than touching `rclpy` from here — see `06-bridge_node.md`.
- **The no-cache hook also touches the websocket's `101` upgrade response.** Harmless, since browsers never cache an upgrade, but a check for `isinstance(response, web.WebSocketResponse)` would make the intent exact.
- **One test had to stop using `caplog`.** Pytest's log capture sees nothing in this workspace: ROS's `launch.logging` installs a logger class with `propagate = False`, so records never reach the root handler. The test attaches a handler directly to the module's logger instead.
