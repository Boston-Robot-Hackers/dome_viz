# TF21 A Save map button, for Feature F21

**Date Created:** 2026-12-17

## Status

| Step | Title | Status |
|---|---|---|
| TF21.0 | Settle the button and its line on a mockup | skipped by the user (2026-12-17): buttons match the others, two to a row |
| TF21.1 | The bridge asks for a save and follows every save | done (2026-12-17): `map_save.py`, `map_save_state.py`, `commands.py` |
| TF21.2 | The button and the line on the page | done (2026-12-17): `save_map.js`; **not yet seen in a browser** |
| TF21.3 | Spec, layout and README | done (2026-12-17) |
| TF21.4 | Write the tests | done (2026-12-17): 485 passed on the Pi |
| TF21.5 | Check in the simulator, then with the robot | not done |

## TF21.0 — Settle the button and its line on a mockup

**Description**: A mockup from the real page, in `~/mockups/` (not in the repo),
of the Commands panel with the fourth button and each state: ready, saving, saved,
failed, no result, greyed. Settle the words, where the line goes, and whether the
panel's "The robot moves" label still fits a button that moves nothing. Pull this
checkout first: F20 moved the Commands panel.

**Test**: none; settled by the user's eye.

## TF21.1 — The bridge asks for a save and follows every save

**Description**: A new module on the lines of `survey.py`, built only with teleop
on and never on replay. It takes `save_map` from the page, calls
`/dome_nav/save_map`, and listens to `/dome_nav/events`. It sends the pages the
state: whether the button can be pressed and why not, whether a save runs, and how
the last one ended, with the map's name and the time since. `survey.py` is the only
receiver of commands today, so commands must go to the module that owns each one.

**Test**: with a fake service and events topic on the test's own ROS domain: one
press makes one call; a press while saving makes none; saved, failed, "no map yet"
and no result in time each reach the page message; a save nobody pressed for is
shown; a malformed or unrelated event is ignored; survey commands still work.

## TF21.2 — The button and the line on the page

**Description**: The button and its line, as settled in TF21.0.

**Test**: what can be read from the files, as `test_page_look.py` does: the button
is in the Commands panel, its styles are defined, and its message names match the
bridge's. The behaviour is checked by eye (TF21.5): there is no browser harness.

## TF21.3 — Spec, layout and README

**Description**: Add Save map to the spec's *The command bank*, its service to
*Outputs* and `/dome_nav/events` to *Inputs*. Update `layout.md` and the README.

**Test**: none; documentation.

## TF21.4 — Write the tests

**Description**: Write the tests named in TF21.1 and TF21.2 once the behaviour has
settled, then run the full suite.

**Test**: the full suite passes.

## TF21.5 — Check in the simulator, then with the robot

**Description**: F21's demo, first in the simulator, then on the robot with
`dm slam`. The button moves nothing.

**Test**: none; the user runs the demo.
