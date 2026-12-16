# F20 — A sidebar of tabs that fits without scrolling

**Status: built 2026-12-16 as one tabbed sidebar; revised the same day after real use (two panels, below), built and approved by the user; closed 2026-12-16.**

**Priority**: not set (the user's call)

**Date Created:** 2026-12-16

**Done:** yes

**Tasks File Created:** yes

**Tests Written:** yes

**Test Passing:** yes

**Description**: Revise the station screen (the page `dm station` opens) so the
sidebar can be seen **without scrolling**. Asked for by the user on 2026-12-16:
first as a wider sidebar with the graphs two by two, then, after measuring,
**as tabs**, sized so that the page also fits an iPad.

## Why tabs (measured 2026-12-16)

On the real page in the simulator, at the user's window size, **1236 × 768**
(`innerWidth` × `innerHeight`), the sidebar has **713 px** of height.

| | Sidebar | Content | Too tall by |
|---|---|---|---|
| Today | 360 px | 1119 px | 406 px |
| Wider, graphs 2 × 2 at 64 px | 520 px | 824 px | 111 px |

Panel heights, teleop on, camera off: Commands 100, Navigation 79, Camera 84,
*This run* 506 (228 two by two), Objects 90, Key 33, Drive 228. With the camera
on, its 512 × 512 picture is about as tall as the sidebar is wide. **Widening
alone cannot fit, and narrows the map.** The user chose tabs.

## Proposed behaviour (to settle on the mockup)

- **The sidebar is wider, about 460 px**: the user, round 2, *the map can be
  smaller*.
- **Commands stays at the top of the sidebar, above the tabs, on every tab**:
  *the command buttons should not disappear*. (Without teleop it is hidden, as
  the spec says.)
- **A row of tabs below it**; one tab's panels show at a time, and each tab
  fits in 713 px:
  - **Run**: Navigation, *This run* (graphs two by two, about 110 px high).
  - **Drive**: the Drive pad.
  - **Camera**: the picture, the sidebar's width.
  - **Objects**: the objects list and the Key.
- **The top bar is unchanged**: STOP, the lights and the status stay visible
  on every tab.
- **Only tabs that have something show**: no Drive tab without teleop.
- **Switching tabs changes only what is shown.** The camera keeps its own
  on/off switch, so the robot sends video only when asked, as today.
- **An iPad in landscape** (about 1180 × 820) fits the same layout.

## Revision after real use (2026-12-16): two panels

The user, after using the tabbed page: **the camera and the arrows must be in
view at all times.** So the sidebar becomes **two panels**:

- **A live panel, always shown**: Commands, the camera, the Drive arrows.
  Without teleop, Commands and Drive hide themselves, so only the camera is left.
- **A tab panel**: the other information, in tabs (Run, Objects). The Camera
  and Drive tabs go away.
- **The camera keeps its own on/off switch**, so the robot sends video only
  when asked.

**Why the live panel is narrow** (from the measurements above, 713 px of
height): Commands 100 + Drive 228 + the camera's head about 35 leaves room for
a picture about 300 px square. At today's 460 px, the picture alone is 460 tall
and the panel is about 110 px too tall.

**Settled on the mockup:** the live panel is **left of the map**, the tabs on the right (the user, 2026-12-16).

**Widths settled (the user, 2026-12-16): as on the mockup**: the live panel
300 px, the tabs 360 px, the map the rest (576 px at 1236 wide).

**Graphs settled (the user, 2026-12-16): still two by two at 360 px, with
fewer time labels** (the start and "now") so they no longer crowd.

## Not included

- Moving anything into or out of the top bar.
- A layout for an iPad held upright, or below 760 px wide.
- Checking the page on a real iPad; it can follow once the layout is settled.

## How to Demo

**Setup**: `dm sim` (its viewer has teleop on), the map page at 1236 × 768.

**Steps**:
1. Open each tab in turn.
2. Start a survey on the Run tab, then go to Drive and stop it there.
3. Reload the page.

**Expected output**: no tab needs scrolling; the graphs show two by two on Run;
Stop survey works from Drive; what step 3 shows is as settled on the mockup.

## Process Gate

After creating this feature file and the corresponding task file, **stop and
present the plan to the user**. Do not write any code or content until the user
gives explicit approval to proceed.
