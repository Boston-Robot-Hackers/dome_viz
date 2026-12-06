# TF07 Fast arrows and a speed legend, for Feature F07

**Date Created:** 2026-12-06

Feature: `process/03-features/notdone/F07-fast-arrows.md`.

## Status

| Step | Title | Status |
|---|---|---|
| TF07.0 | Mockup of the pairs and the legend, agreed with the user | done (2026-12-06); option B |
| TF07.1 | `Teleop` takes a fast flag and fast limits | done (2026-12-06) |
| TF07.2 | The bridge's fast parameters, and the speeds in the snapshot | done (2026-12-06) |
| TF07.3 | The page: arrow pairs and the legend | done (2026-12-06) |
| TF07.4 | Docs | done (2026-12-06) |
| TF07.5 | Write the tests | written (2026-12-06); bridge and web server tests not yet run (need the VM) |
| TF07.6 | Live check with the robot | done (2026-12-06), after a forced reload |

## TF07.0 — Mockup of the pairs and the legend

**Description**: A standalone `mockup/fast_arrows.html`, like `master_stop.html`, since `mockup/index.html` has no Drive panel. It shows the four pairs and the legend. Revise it with the user until it is settled. No code until then.

**Test**: none; the user approves it by eye.

## TF07.1 — `Teleop` takes a fast flag and fast limits

**Description**: In `dome_viz/teleop.py`:

- `Teleop` takes a second `DriveLimits`, `fast_limits`. (Planned as two new `DriveLimits` fields; a second instance keeps `DriveLimits` one speed pair, and the bridge sends both to the page as they are.)
- `direction_of` reads an optional `fast`, which must be a bool if present. `Direction` carries it.
- Scaling uses the fast limits when `fast` is true. Clamping to -1..1 is unchanged.

**Test**: a fast direction scales by the fast limits and a plain one by the normal limits; a missing `fast` means normal; a non-bool `fast` is refused; a direction beyond ±1 is still clamped.

## TF07.2 — The bridge: fast parameters and the speeds in the snapshot

**Description**:

- `config/bridge.yaml` and `bridge_node.py` declare `teleop_fast_linear_mps` (0.25) and `teleop_fast_angular_radps` (0.45).
- The bridge sends the four speeds to each page on connect, for the legend.

**Test**: the parameter names and defaults are checked statically; the snapshot contains the four speeds.

## TF07.3 — The page: arrow pairs and the legend

**Description**: Port the agreed mockup into `index.html`, `app.css` and `teleop.js`. A double arrow sends `"fast": true`. The legend is filled from the snapshot's speeds.

**Test**: none automated; the page has no JS test harness. Checked against the mockup, then live in TF07.6.

## TF07.4 — Docs

**Description**: `spec.md` (the drive message's `fast`), `layout.md` (the pairs and the legend), and README's teleop section and parameters.

**Test**: none; docs only.

## TF07.5 — Write the tests

**Description**: The suite for TF07.1 and TF07.2, once the behaviour has settled.

**Test**: this step is the tests. The full suite passes.

## TF07.6 — Live check with the robot

**Description**: F07's demo. Results go in `process/04-tasks/results/TF07-results.md`.

**Test**: manual only; it moves the robot.
