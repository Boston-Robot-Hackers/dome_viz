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
| TF20.6 | Check on the simulator's page | simulator done (2026-12-16); **the user's own look left** |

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
