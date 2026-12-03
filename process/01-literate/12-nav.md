---
version: "1.0"
generated: "2026-12-02"
---

# nav.js: showing where Nav2 is taking the robot

The map already shows where the robot *has been*, as a fading trail. This chapter covers the other half: where it is *going*. `static/nav.js` draws Nav2's planned path and a flag at the goal on the map, and fills a Navigation panel at the top of the sidebar in plain words (F04).

It holds **no navigation logic**. The bridge's `NavState` (`dome_viz/nav_state.py`) decides what is worth showing and sends one `nav` message whenever it changes. This file only draws what that message says.

## The `nav` message

The page never sees Nav2's topics. It sees one small JSON object, which is the whole contract:

```json
{ "type": "nav", "is_active": true,
  "goal": [3.1, 0.4], "path": [[0.2, 0.0], ... , [3.1, 0.4]],
  "distance_m": 2.3, "outcome": null, "is_exploring": false }
```

- **`path`** is already thinned and in `map` metres, so the page does no resampling and needs no frame conversion.
- **`goal` is the path's last point.** The goal itself travels in an action request that cannot be subscribed to, so the bridge borrows the plan's end.
- **`distance_m` is the plan's length**, not Nav2's feedback. The feedback arrives at 100 Hz, and subscribing would make the Pi send it over Wi-Fi.
- **`outcome`** is `arrived`, `gave_up` or `null`. The bridge clears it after a few seconds, so the page keeps no timer.

## Two hooks, no new wiring

`nav.js` loads after `app.js` and `panels.js`, and plugs into the seam from chapter 07 in three ways:

```mermaid
flowchart LR
    WS[(websocket)] -->|nav message| H[handlers.nav]
    H --> W[world.nav]
    H --> OP[onPanels 'nav']
    OP --> R[render]
    W --> R
    D[draw] --> DR[onDrawRoute]
    DR -->|toScreen| CV[canvas]
    W --> DR
```

- **`viz.handlers.nav`** is a new entry in `app.js`'s dispatch table. The handler stores the message in `world.nav`; `app.js` then calls `onPanels` and `requestDraw` as it does for every type.
- **`viz.onDrawRoute`** is a new hook that `draw` calls between the trail and the robot. The route therefore sits over the trail and under the robot.
- **`viz.onPanels` is wrapped**, not replaced, exactly as `teleop.js` does. The old function is saved and called first, so the panels from chapter 08 keep working.

```javascript
const onPanels = viz.onPanels;
viz.onPanels = (what) => {
  onPanels(what);
  if (what === "nav" || what === "status" || what === undefined) render();
};
```

Rendering is skipped for the other message types, so a laser scan does not rebuild the panel. `status` is included because the panel hides when the robot is not connected, and `undefined` covers the initial call.

## Drawing the route

Both shapes go through `toScreen`, so **pan, zoom and Square up apply for free**, the same lesson as chapter 07's transform. The path is a dashed line in the robot's colour, so it reads as the robot's own route, and is plainly different from the solid, fading trail:

```javascript
ctx.lineWidth = Math.max(1.5, .025 * state.scale);
ctx.setLineDash([7, 6]);
```

The width follows the scale with a floor in pixels, the same rule the walls use. The dash is in screen pixels, so it does not stretch when zooming.

The flag is different. It is drawn from the goal's screen position with fixed pixel sizes, so it **stays upright whatever the view's rotation**, like the object pins. A flag rotated with the room would point sideways after Square up.

`app.js` hands `ctx` across on the seam, so this file draws on the same canvas without owning it. `onDrawRoute` sets the colour and line style itself, because it cannot assume what the previous drawing routine left in the context.

## When nothing is drawn

```javascript
if (!nav?.is_active || !nav.goal || isOffline()) return;
```

- **Not active**: after a goal ends the bridge sends an empty path, and the route vanishes at once.
- **No goal yet**: a goal has started but no plan has arrived, so there is nothing to draw.
- **Robot not connected**: an old route is not where the robot is going now. This mirrors how the laser is hidden when offline.

## The panel

`render` builds up to two lines and hides the panel if there are none. The goal line comes from a small function:

```javascript
function goalLine(nav) {
  if (!nav.is_active) return OUTCOME_WORDING[nav.outcome] ?? null;
  const parts = ["Heading to the goal"];
  if (nav.distance_m !== null) parts.push(`${nav.distance_m.toFixed(1)} m left`);
  return parts.join(" · ");
}
```

- **"Exploring"** shows whenever the explorer is driving, with the goal line beneath it in a smaller `sub` style.
- **"Heading to the goal · 2.3 m left"** while a goal is active. Before the first plan the distance is `null` and the line has no number.
- **"Arrived" or "Gave up"** for the few seconds the bridge keeps the outcome. A cancelled goal has no wording, so it shows nothing: the explorer cancels each goal about a second before the next.

Lines are made with `textContent`, never `innerHTML`, though every string here is the page's own. It is a habit that costs nothing, and `replaceChildren` swaps the whole body in one step.

## Observations

- **The panel is rebuilt on every `nav` message**, including path updates that change only the distance. It is two short lines, so the cost is nil, but comparing the text first would avoid pointless DOM writes.
- **`nav.js` has no automated test.** The message is tested on the Python side (`test_nav_state.py`); the drawing and panel were checked by eye against a replayed bag.
- **The path is stroked in full on every repaint**, even while the user pans and nothing has changed. Thinning on the bridge keeps it to tens of points, so this is fine.
- **The route disappears the instant a goal ends**, while "Arrived" lingers in the panel. A short fade of the flag would tie the two together.
- **`css("--robot")` is read on every draw**, the same `getComputedStyle` cost noted in chapter 07. A shared colour cache would fix both.
