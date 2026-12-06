---
version: "1.5"
generated: "2026-12-06"
---

# app.js: the live map's state, from websocket to view

`bridge_node` ends its chapter by putting JSON on a websocket. This file picks it up in the browser. It keeps what the robot has said, where the viewer is looking, and decides when to repaint. The painting is in `map_draw.js`.

It is **plain JavaScript and one `<canvas>`, with no library and no build step** (`notes.md`, "Web stack"). The page must work on a LAN with no internet, so there is nothing to fetch from a CDN and nothing to vendor. The whole file is one IIFE, so none of its names leak into the page. The single exception is the seam described below.

## Seven files, one seam

The page is split in seven:

- **`app.js` owns the state**: the websocket, the view transform and the map's own buttons.
- **`map_draw.js` paints the canvas** (chapter 17), by filling the `drawMap` hook.
- **`panels.js` owns everything else**: the object markers, the objects list, the camera, the status line and the run graphs (chapter 08).
- **`teleop.js` owns the Drive panel** (chapter 09). It *wraps* `onPanels` rather than replacing it. `app.js`'s whole share is one handler, which records the bridge's `teleop` message as `state.isTeleopOn` and the arrow speeds for the legend as `state.teleopSpeeds`.
- **`nav.js` owns Nav2's route** (chapter 12): the dashed path and goal flag on the canvas, and the Navigation panel. It adds a `nav` entry to `handlers`, fills `onDrawRoute`, and wraps `onPanels` as `teleop.js` does.
- **`stop.js` owns the master stop** (chapter 18): the STOP / Release button in the top bar, the Stopped banner and the Esc key. Unlike `teleop.js`, it registers its own `master_stop` handler, as `nav.js` does, and wraps `onPanels`.
- **`lights.js` owns the function lights** (chapter 14), in the same way.

They talk through one object on `window`:

```javascript
const api = {
  world, state, ctx, canvas, stage,
  drawMap: () => {},
  onPanels: () => {},
  onDraw: () => {},
  onDrawRoute: () => {},
  onCameraFrame: () => {},
  send: (message) => socket?.readyState === WebSocket.OPEN
    && socket.send(JSON.stringify(message)),
};
window.domeViz = api;
```

This is a *hook object*. `app.js` installs no-op hooks, and the files loaded after it replace them. Data flows in one direction: `app.js` mutates `world`, then calls the hooks, and `panels.js` reads `world` without writing it.

The only calls that go the other way are `select`, `send`, `toScreen`, `toWorld`, `viewRot`, `requestDraw` and `handlers`, added to `api` later in the file. `handlers` is the dispatch table below, exposed so `nav.js` and `stop.js` can register a message type; `ctx` lets it draw on the map canvas. Because `map_draw.js` arrives after the first paint could have happened, it ends by asking for one.

`onDrawRoute` is the one hook that runs *inside* `draw`, between the trail and the robot. `onDraw` runs after the repaint and only moves DOM markers.

```mermaid
flowchart LR
    WS[(websocket)] -->|JSON| H[handlers]
    WS -->|binary JPEG| CF[onCameraFrame]
    H --> W[world]
    H --> OP[onPanels type]
    H --> RD[requestDraw]
    RD --> D[draw]
    D --> OD[onDraw]
    D --> ODR[onDrawRoute]
    subgraph panels.js, nav.js, stop.js
        CF
        OP
        OD
        ODR
    end
    OD -.->|toScreen| D
    OP -.->|select / send| H
```

## Two kinds of state

The file keeps two plain objects, and the split between them is deliberate:

- **`world`** is what the robot has said: `plan`, `robot`, `trail`, `laser`, `targets`, `series`, `status` and `nav`. Only the message handlers write it.
- **`state`** is what the viewer is doing: `scale` (pixels per metre), the view centre `cx, cy` in map metres, `follow`, `showLaser`, `selected`, and two connection flags.

Keeping them apart means a new message can never reset the user's zoom, and panning can never corrupt the robot's data.

## Messages: a dispatch table

Each JSON message has a `type`, and `handlers` maps that type to a function. An unknown type is ignored, so a newer bridge can add a type without breaking an older page.

```javascript
socket.addEventListener("message", (event) => {
  if (typeof event.data !== "string") {
    api.onCameraFrame(event.data);
    return;
  }
  const message = JSON.parse(event.data);
  const handler = handlers[message.type];
  if (!handler) return;
  handler(message);
  api.onPanels(message.type);
  requestDraw();
});
```

**Binary frames are always camera JPEGs.** A text/binary split costs nothing, and it saves base64-encoding a few hundred kilobytes of image per frame.

### Snapshots and deltas

`trail` and `run` messages carry an `is_full` flag. This mirrors `run_history`'s design (chapter 03):

- A full message, sent on connect or at a new run, **replaces** the data.
- A delta **appends** to it.

Either way the result is trimmed to the server's `max_points`, so the page cannot grow without bound over a long run.

```javascript
trail(message) {
  world.trailMax = message.max_points;
  world.trail = message.is_full ? message.points : world.trail.concat(message.points);
  if (world.trail.length > world.trailMax) {
    world.trail = world.trail.slice(world.trail.length - world.trailMax);
  }
},
```

### Reconnecting

When the socket closes, `connect` runs again a second later, forever. **The page needs no reload when the bridge restarts.** The server sends a snapshot to every new connection (`ViewState.snapshot`), so a reconnected page rebuilds its whole `world` from that.

The snapshot rebuilds the data, but not the code. A reconnect after a rebuild keeps running the old scripts until the page is reloaded. Since the server sends `Cache-Control: no-cache` (chapter 05), an ordinary reload is then enough to load the new ones.

## The view transform

Every drawing routine goes through two functions:

```javascript
const viewRot = () => (state.isSquared && world.plan ? -world.plan.angle_rad : 0);
const toScreen = (x, y) => {
  const rot = viewRot(), c = Math.cos(rot), s = Math.sin(rot);
  const dx = x - state.cx, dy = y - state.cy;
  return [
    stage.clientWidth / 2 + (dx * c - dy * s) * state.scale,
    stage.clientHeight / 2 - (dx * s + dy * c) * state.scale,
  ];
};
```

`toWorld` is its exact inverse; a numeric round trip at several angles comes back within 10⁻¹⁵. Four choices are built into it:

- **The view centre, not a corner, is the anchor.** Resizing the window keeps what you were looking at in the middle, and the Square up turn pivots there too, so toggling it leaves the same spot in the middle.
- **The minus on `y`** is the one place the coordinate systems meet. Map y points up, as ROS has it; canvas y points down. Nothing else in the file needs to know.
- **One rotation, `viewRot`, squares the room up** (F02). It turns the view by minus the room's wall angle, so the walls run across and down the screen. Map coordinates never change: every number on screen stays in the `map` frame, and the grid turns with the map rather than staying aligned to the window.
- **Everything else asks the transform** rather than doing its own arithmetic, which is what lets one rotation reach the whole page. The pieces that had to change are listed below.

### Zooming toward the pointer

The wheel zooms toward whatever is under the cursor. `zoomAt` records the world point under the pointer, changes the scale, and then solves for the centre that puts that point back under the pointer:

```javascript
const [wx, wy] = toWorld(sx, sy);
state.scale = clampScale(state.scale * factor);
const [nx, ny] = toWorld(sx, sy);
state.cx += wx - nx; state.cy += wy - ny;
```

Rather than rearranging `toScreen` by hand, it asks `toWorld` again at the new scale and shifts the centre by the difference. That stays exact whatever the rotation. `Math.exp(-deltaY * .0015)` makes zoom *multiplicative*: equal wheel movements give equal ratios, so zooming in and back out returns you to the same scale. `clampScale` limits it to 15–600 px/m.

**When Follow is on, the centre is not moved.** The robot owns the centre then, and zoom happens around it.

### Pan, pinch and Follow

Pointer events cover the mouse, touch and pen in one code path. `pointers` maps each active pointer to its last position:

- **One pointer pans.** The centre moves by the map distance between the previous and current pointer positions, both found with `toWorld`, so the map tracks the finger exactly even when the view is turned.
- **Two pointers pinch.** The scale is the starting scale times the ratio of the current finger spread to the starting spread.

**Any drag turns Follow off.** Otherwise the next pose would snap the view straight back, and the drag would seem to have done nothing. That was step 4 of TF01.7's checklist.

**A drag must not also count as a click.** The browser ends every drag with a `click` on the stage, and the stage's click handler deselects. So a pan sets `hasDragged`, the next `pointerdown` clears it, and the click handler returns early while it is set. Without it, panning around a selected object threw the selection away.

### Fit

`fit` frames the *known* cells, not the whole grid. The SLAM grid is usually far larger than what has been explored, so framing the grid would leave the room as a speck. It scans every cell, takes the bounding box of the free ones, and leaves 80 px of horizontal and 120 px of vertical margin for the controls.

**The box is taken in the turned frame**, as the screen will show it: each cell is rotated before it is measured, and the box's centre is rotated back into `map` metres. A box measured in `map` axes would frame a tilted room badly, off-centre or clipped.

It runs by itself only on the **first** floor plan. Later maps leave the view alone, because the user may have moved it.

## Decoding the floor: one row flip

```javascript
// The message is in OccupancyGrid order, row 0 at the LOWEST y.
field[(h - 1 - row) * w + col] = bytes[row * w + col] ? 1 : 0;
```

`nav_msgs/OccupancyGrid` stores row 0 at the bottom. A canvas's row 0 is the top. The flip happens **once, at decode**, so every later routine (`fit` included) can treat field row 0 as the top of the picture. Getting this wrong mirrors the map vertically, which is why it was step 1 of the checklist.

## Repaints: coalesced

```javascript
function requestDraw() {
  if (isDrawPending) return;
  isDrawPending = true;
  requestAnimationFrame(() => { isDrawPending = false; draw(); });
}
```

Messages arrive in bursts: a pose, a laser scan and a status can land within milliseconds of each other. **Every handler asks for a draw, but only one happens per animation frame.** This is the *dirty flag* pattern: a burst costs one repaint, and nothing is drawn faster than the display refreshes.

`draw` itself is only `api.drawMap()`. The painting is `map_draw.js`'s (chapter 17).

**The Square up button** sets `state.isSquared`, and keeps the choice in `localStorage` so it survives a reload. It is a per-viewer preference, not robot state, so browser storage is the right home; every read and write is wrapped in try/catch, because storage can be blocked, and the view works without it.

## Selection and the gentle pan

`api.select` toggles the selection: clicking the same object again deselects it. Clicking empty map deselects too. `bringIntoView` follows `layout.md`'s rule: **never zoom, and pan only if the object is within 56 px of the edge or off the screen**, and then only far enough to bring it inside that margin.

The pan runs for 350 ms with a *cubic ease-out*, `1 − (1 − t)³`, which starts fast and settles gently. It skips the animation entirely when the user has asked for reduced motion. It calls `draw` directly rather than `requestDraw`, because it is already running inside an animation frame.

## Observations

1. **`fit` scans the whole grid** to find the known cells. That's fine once per first map, but the bridge holds the same grid in numpy, and sending the bounds in `floor_plan` would make `fit` trivial.
2. **The load order is a contract kept only in `index.html`.** A file loaded before `app.js` fails at once, but two files that fill the same hook in the wrong order would fail quietly. Four files now wrap `onPanels` in a chain. ES modules, or an `onPanels` list that each file appends to, would make it explicit.
3. **`requestDraw` repaints the whole canvas** for any message, even one that changes only a panel, such as `lights`. Marking which types touch the map would save those repaints.
4. **There is no automated test.** The split was checked by comparing headless Firefox screenshots taken before and after it, also after using the controls.
