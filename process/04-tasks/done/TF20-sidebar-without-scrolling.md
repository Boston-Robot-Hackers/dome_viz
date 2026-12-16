# TF20 A sidebar of tabs that fits without scrolling, for Feature F20

**Date Created:** 2026-12-16

## Status

| Step | Title | Status |
|---|---|---|
| TF20.0 | Settle the tabs on a mockup on the real page | done (2026-12-16): settled in two rounds (`results/TF20-results.md`) |
| TF20.1 | The tab row and switching | done (2026-12-16): `tabs.js`, the tab row |
| TF20.2 | The panels into their tabs | done (2026-12-16) |
| TF20.3 | The graphs two by two, and the larger camera | done (2026-12-16): graphs 110 px; Key open |
| TF20.4 | Layout doc and README | done (2026-12-16): `layout.md`, README |
| TF20.5 | Write the tests | done (2026-12-16): 8 tests in `test_page_look.py`; 456 passed |
| TF20.6 | Check on the simulator's page | done (2026-12-16): simulator checked; the user's look led to the revision, and is done in TF20.11 |
| TF20.7 | Settle the two panels on a mockup on the real page | done (2026-12-16): live left 300 px, tabs right 360 px, graphs two by two with two time labels |
| TF20.8 | Build the two panels | done (2026-12-16): `index.html`, `app.css`, `tabs.js`; graph time labels at the ends only (`panels.js`) |
| TF20.9 | Layout doc and README for the two panels | done (2026-12-16) |
| TF20.10 | Update the tests | done (2026-12-16): `test_page_look.py`; 462 passed |
| TF20.11 | Check on the simulator's page, then the user's look | done (2026-12-16): the user looked and approved; not measured on the simulator |

## TF20.0 — Settle the tabs on a mockup on the real page

**Description**: Measured first (F20, *Why tabs*): the page as it is cannot fit
at 1236 × 768, and widening alone leaves it 111 px too tall. Then a mockup on
the real page in the simulator: the tabs and their grouping added by a script,
a screenshot of each tab at 1236 × 768, with the content heights. Change it with
the user until settled: the width, the tabs and their order, which tab opens
first, and whether the page remembers the last one.

**Test**: none; settled by the user's eye.

## TF20.1 — The tab row and switching

**Description**: The tab row at the top of the sidebar (`index.html`, `app.css`)
and a small script (`tabs.js`) that shows one tab's panels at a time, hides tabs
with nothing in them, and does what TF20.0 settles about the first tab.

**Test**: what can be read from the files: each tab names panels that exist, and
every panel is in at least one tab. Switching is checked by eye (TF20.6).

## TF20.2 — The panels into their tabs

**Description**: Each panel gets its tab(s). A panel that already hides itself
(Navigation with nothing to say, Drive and Commands without teleop) keeps doing
so inside its tab.

**Test**: as TF20.1, from the files.

## TF20.3 — The graphs two by two, and the larger camera

**Description**: `.graphs` becomes a two-column grid, at the height TF20.0
settles. The camera's picture takes the Camera tab's width.

**Test**: checks that `.graphs` has two columns.

## TF20.4 — Layout doc and README

**Description**: `layout.md` (*Arrangement*, *This run*, *Camera*, *Drive*) and the
README's description of the sidebar.

**Test**: none; documentation.

## TF20.5 — Write the tests

**Description**: Write the tests named in TF20.1 to TF20.3, in
`test_page_look.py`. Run the full suite.

**Test**: the full suite passes.

## TF20.6 — Check on the simulator's page

**Description**: The simulator's viewer at 1236 × 768, after `colcon build` and
a hard reload: each tab measured (content no taller than the sidebar) and a
screenshot of each, for the user; then the user's own look.

**Test**: none; measured and checked by eye.

## TF20.7 — Settle the two panels on a mockup on the real page

**Description**: The user, after real use (F20, *Revision*): the camera and
the arrows always in view. A mockup on the real page in the simulator, as in
TF20.0: a script splits the sidebar into a live panel (Commands, Camera, Drive)
and a tab panel (Run, Objects), at 1236 × 768, with a screenshot and each
panel's measured height. Change it with the user until settled: both widths,
where the live panel sits, and the graphs' layout at the new width.

**Test**: none; settled by the user's eye.

## TF20.8 — Build the two panels

**Description**: `index.html` and `app.css` get the two panels as TF20.7
settles; `tabs.js` loses the Camera and Drive tabs and works on the tab panel
only. The remembered tab falls back to Run when it was Camera or Drive.
The graphs keep two by two at 360 px but label only the start and "now" on
the time axis.

**Test**: from the files: Commands, Camera and Drive sit in the live panel with
no `data-tab`; each remaining tab names panels that exist; a saved `camera` or
`drive` tab is not offered.

## TF20.9 — Layout doc and README for the two panels

**Description**: `layout.md` and the README describe the two panels.

**Test**: none; documentation.

## TF20.10 — Update the tests

**Description**: Change TF20.5's tests in `test_page_look.py` to the two
panels, and add TF20.8's. Run the full suite.

**Test**: the full suite passes.

## TF20.11 — Check on the simulator's page, then the user's look

**Description**: As TF20.6: the simulator's viewer at 1236 × 768, after
`colcon build` and a hard reload; both panels measured (no scrolling) and a
screenshot, for the user; then the user's own look.

**Test**: none; measured and checked by eye.
