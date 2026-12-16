# TF19 A command bank, with Start and Stop survey, for Feature F19

**Date Created:** 2026-12-16

## Status

| Step | Title | Status |
|---|---|---|
| TF19.0 | Settle the bank and the decisions on a mockup | done (2026-12-16): B, smaller buttons; the three proposals accepted |
| TF19.1 | Check the explorer's action in the simulator | done (2026-12-16): `results/TF19-results.md` |
| TF19.2 | Depend on `dome_nav_msgs` | done (2026-12-16) |
| TF19.3 | The bridge starts, follows and stops a survey | done (2026-12-16): `survey.py`, `survey_state.py` |
| TF19.4 | A stop cancels the survey (if agreed in TF19.0) | done (2026-12-16) |
| TF19.5 | The bank on the page | done (2026-12-16): `commands.js`; seen on the simulator's page |
| TF19.6 | Layout, spec and README | done (2026-12-16) |
| TF19.7 | Write the tests | done (2026-12-16): 448 passed on the VM |
| TF19.8 | Check in the simulator, then with the robot | simulator done (2026-12-16); **robot not done** |

## TF19.0 — Settle the bank and the decisions on a mockup

**Description**: A mockup from the real page (`~/mockups/command_bank.html`) with
two or three places for the bank, the buttons in each state (ready, running,
greyed with a reason) and the run's progress. Change it with the user until it is
settled. Also settle F19's three decisions: whether a stop cancels the survey,
whether the page stops a survey started elsewhere, and whether Go to is greyed
during a survey.

**Round 1 (2026-12-16):** three placements (a strip under the top bar, a sidebar
panel, a card on the map). The user chose **B, the sidebar panel**, with smaller
buttons; Go to moves into the bank; the three proposed decisions are accepted.

**Round 2 (2026-12-16):** B only, buttons 26 px high, three to a row; a switch
shows the panel with nine (six placeholders).

**Test**: none; settled by the user's eye.

## TF19.1 — Check the explorer's action in the simulator

**Description**: In the simulator (`dm sim`, its own ROS domain), send and cancel
an `ExploreArea` goal by hand. Record: how fast the server answers, what the
feedback carries and how often, the result after a cancel, and what
`/explore/status` says before, during and after. Also: what a second client sees,
and whether cancelling all goals stops a run that another client started.

**Test**: none; a measurement. Results in `results/TF19-results.md`.

## TF19.2 — Depend on `dome_nav_msgs`

**Description**: Add `dome_nav_msgs` to `package.xml`, and its path to the
`rosdep` line in CLAUDE.md. Build.

**Test**: the existing import test also imports `dome_nav_msgs.action.ExploreArea`.

## TF19.3 — The bridge starts, follows and stops a survey

**Description**: A new module (on the lines of `go_to.py`): an action client for
`/explore_area`, built only with teleop on and never on replay. It takes Start and
Stop from the page, refuses Start while stopped, while a run is going or while
the server isn't answering, and sends the page the survey's state: idle,
starting, running (with feedback), or ended (with its outcome).

**Test**: with a fake action server on the test's own ROS domain (`conftest.py`),
check that Start sends one goal, a second Start while running sends nothing,
Stop cancels, Start while stopped is refused, and each outcome reaches the page
message.

## TF19.4 — A stop cancels the survey (if agreed in TF19.0)

**Description**: As Go to does: on `/stop` true, cancel the running survey, and
repeat until the explorer answers. Skipped if the user decides otherwise.

**Test**: with the fake server, `/stop` true cancels a running survey once, and
Release doesn't start it again.

## TF19.5 — The bank on the page

**Description**: The bank, placed as settled in TF19.0: its own JS module (like
`goto.js`), the buttons, their greyed reasons, the run's progress and outcome.
Hidden without teleop. Go to greyed during a survey, if agreed.

**Test**: what can be read from the files, as `test_page_look.py` does: the bank
is in `index.html`, its styles are defined, and the page message names match the
bridge's. The behaviour on the page is checked by eye (TF19.8): the page has no
browser test harness.

## TF19.6 — Layout, spec and README

**Description**: Update `layout.md` for the bank, the spec's *Command bank*
section for the decisions in TF19.0, and the README's list of what the page can
do.

**Test**: none; documentation.

## TF19.7 — Write the tests

**Description**: Write the tests named in TF19.2 to TF19.5, once the behaviour has
settled. Run the full suite.

**Test**: the full suite passes.

## TF19.8 — Check in the simulator, then with the robot

**Description**: F19's demo, first in the simulator, then on the robot with
`dm explore`. **The robot moves**: the user is at the robot with the pad or the
master STOP at hand.

**Test**: none; the user runs the demo.
