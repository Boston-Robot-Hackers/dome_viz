# TF20 results

## TF20.0 — Measured and mocked up on the real page (2026-12-16)

**Setup:** `dm sim WORLD=house MAP=tf20probe` (domain 42, teleop on), a survey
running. The page was shown at **1236 × 768** (the user's `innerWidth` ×
`innerHeight`) through a local proxy, so a script could change it and measure
it; headless Firefox took the screenshots.

### Without tabs

The sidebar has **713 px** of height.

| | Sidebar | Content | Too tall by |
|---|---|---|---|
| Today | 360 px | 1119 px | 406 px |
| 460 px, graphs 2 × 2 | 460 px | — | still too tall |
| 520 px, graphs 2 × 2 at 64 px | 520 px | 824 px | 111 px |

Panels (px): Commands 100, Navigation 79, Camera 84 (off), *This run* 506
(228 two by two), Objects 90, Key 33 (closed), Drive 228.

### Tabs (mockup `~/mockups/tf20_tabs/`), sidebar 400 px

| Tab | Panels | Used | Spare |
|---|---|---|---|
| Run | tabs 41, Commands 100, Navigation 79, *This run* 264 (2 × 2, 84 px graphs) | 484 | 229 |
| Drive | tabs 41, Commands 100, Drive 228 | 369 | 344 |
| Camera | tabs 41, Camera 424 (a square picture, the tab's width) | 465 | 248 |
| Objects | tabs 41, Objects 90, Key 355 (open) | 486 | 227 |

**Every tab fits**, with over 200 px to spare; the map keeps 836 px of width.

### Round 2 (2026-12-16): Commands above the tabs, sidebar 460 px

The user: **the map can be smaller; the command buttons must not disappear.**
So Commands sits above the tab row, on every tab; graphs 110 px high.

| Tab | Below Commands (100) and the tabs (41) | Used | Spare |
|---|---|---|---|
| Run | Navigation 79, *This run* 316 | 536 | 178 |
| Drive | Drive 228 | 369 | 344 |
| Camera | Camera 484 (picture 435 px square) | 625 | 89 |
| Objects | Objects 90, Key 355 (open) | 586 | 127 |

The map keeps 776 px of width.

### Settled (2026-12-16)

The user approved round 2: grouping Run · Drive · Camera · Objects; Run opens
first and the page remembers the last tab; the camera keeps sending when its
tab is left. The Run tab's survey dot is dropped: the survey line under the
buttons is always in view.

## TF20.6 — The built page on the simulator (2026-12-16)

Same setup, after `colcon build`, at 1236 × 768, a survey running. Each tab
clicked, then measured (sidebar 459 px wide, 713 px high):

| Tab | Used | Scrolls |
|---|---|---|
| Run | 536 | no |
| Drive | 369 | no |
| Camera | 225 (off: the simulator has no camera; 625 with the picture, mocked up) | no |
| Objects | 586 | no |

- **Remembered**: Drive chosen, then reloaded: Drive showed (`domeViz.tab`).
  A fresh profile opened on Run.
- **Graphs after a hidden start**: reloaded on Drive, then Run clicked: the
  graphs drew at 211 × 110 px.
- **`tabs.js` compiles** (`new Function` in headless Firefox).
- One screenshot, taken mid-load, had no lights or STOP yet; two repeats
  showed both (stop state and lights read from the page).

## TF20.7 — Two panels, round 1 (2026-12-16)

**Setup:** the bridge already running on :8080 (teleop on), behind a mockup
proxy that injects `~/mockups/tf20_two_panels/` and drops everything the page
sends; headless Firefox at **1236 × 768**. The camera is a placeholder square.

**Live panel, 300 px** (Commands, Camera, Drive; the speed key moved above the
arrows, since at this width it ran into the pad):

| Commands | Camera (on, picture 276 px square) | Drive | Used | Spare |
|---|---|---|---|---|
| 115 | 324 | 247 | 686 | 27 |

**Tab panel, 360 px:** Run 357 (tabs 41, *This run* 316); Objects 502 (tabs
41, Objects 90, Key 371). The graphs' time labels crowd at this width.

**Map:** 576 px wide, with the live panel either left of the map or right of it.

**The user's choice (2026-12-16): the live panel on the left of the map, the
tabs on the right.** Widths: as on the mockup, live 300 px and tabs 360 px
(the user, 2026-12-16). Graphs: still two by two, with only two time labels,
the start and "now" (the user, 2026-12-16). TF20.7 settled.
