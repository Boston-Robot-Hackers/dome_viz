# TF08 Frontier dots, for Feature F08

**Date Created:** 2026-12-06

Each step says what its test will check, or why there is none. The tests
are written once, in TF08.6, after the behaviour has settled.

**Shape**: a pure converter turns a `MarkerArray` into a list of frontier
points (or "cleared"); a small piece of view state keeps the latest list and
its age; the bridge subscribes and feeds it; the page draws the dots. The
rules (which marker, ADD vs DELETE, staleness, thinning) live in pure code,
so they can be tested without ROS or a browser.

## Status

| Step | Title | Status |
|---|---|---|
| TF08.0 | Confirm the topic and record a bag | done (2026-12-06), no bag |
| TF08.1 | Mockup of the dots, settled with the user | done (2026-12-06) |
| TF08.2 | Converter: MarkerArray to frontier points | done (2026-12-06) |
| TF08.3 | View state: keep, clear, go stale; page message | done (2026-12-06) |
| TF08.4 | The bridge subscribes | done (2026-12-06) |
| TF08.5 | The page draws the dots and the Key entry | done (2026-12-06), not yet seen |
| TF08.6 | Write the tests | done (2026-12-08), 280 pass on the Pi; VM not run (2026-12-12: 282 pass on the robot's Pi; still not run on the VM) |
| TF08.7 | Live check with the robot | done (2026-12-12), validated by the user on the real robot |

## TF08.0 — Confirm the topic and record a bag

**Description**: With the explorer running, check `/explore/markers`: its
publisher, QoS, rate, and a typical frontier point count. Record a short
replay bag that includes it (in `~/.dome/bags/`, never `git add`ed).

**Test**: none; a measurement. Findings go in `results/TF08-results.md`.

## TF08.1 — Mockup of the dots, settled with the user

**Description**: From a real frame in the bag, draw the frontier dots over
the map by hand: colour, size, opacity, and where they sit in the drawing
order. Change it with the user until settled. Also settle whether points
are thinned and to how many.

**Test**: none; agreed by eye. The agreed look goes in `layout.md`.

## TF08.2 — Converter: MarkerArray to frontier points

**Description**: A pure function, beside the other converters
(`nav_inputs.py` or a new module), that finds the `frontiers` marker and
returns its points as `(x, y)` pairs, or "cleared" when its action is
DELETE or the marker is absent. Thins the points if TF08.1 said so.

**Test will check**: points come out in `map` coordinates; other namespaces
are ignored; DELETE gives cleared; thinning keeps at most the agreed count.

## TF08.3 — View state: keep, clear, go stale; page message

**Description**: Keep the latest frontier list. Send a `frontiers` message
to the page when it changes, and an empty one when it is cleared, when no
marker has arrived for a few seconds, or at run start. A newly connected
page gets the current list.

**Test will check**: a new list is sent; cleared and stale both send an
empty list; run start empties it; a new page gets the current list.

## TF08.4 — The bridge subscribes

**Description**: Subscribe to `/explore/markers` in `bridge_node.py` and
feed the converter and view state. The topic is optional: with no explorer
the page looks as it does today.

**Test will check**: with the topic absent, no `frontiers` dots are sent;
a published marker reaches the view state (in `test_bridge_node.py`'s
style).

## TF08.5 — The page draws the dots and the Key entry

**Description**: `app.js` stores the list; `map_draw.js` draws the dots in
the agreed style and order, through `toScreen` so pan, zoom and Square up
apply; a new `--frontier` colour token in `app.css`; a Key entry in
`index.html`.

**Test**: none automated; canvas drawing is checked by eye against the
mockup, as for the trail.

## TF08.6 — Write the tests

**Description**: Write the tests named in TF08.2–TF08.4 once the behaviour
has settled. Run the full suite on the VM (the Pi lacks `aiohttp`).

**Test will check**: as listed in each step; all pass.

## TF08.7 — Live check with the robot

**Description**: Run the demo in F08: explore, watch the dots, stop the
explorer. Compare with RViz's yellow frontier points.

**Test**: none; a live check. Results in `results/TF08-results.md`.
