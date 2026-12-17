# Page layout

**Agreed 2026-11-13 (TF01.1).** The reference is the mockup in `~/mockups/`
(`index.html` + `data.js`, built by `make_mockup_data.py` from the `viz01`
drive). It is also published as a private artifact:
https://claude.ai/artifact/H16mhXiNCF5SCbWkBYuQQH. TF01.7 and TF01.8 start
from it.

No screenshot is saved: the mockup was built on the robot, which has no
browser. The mockup itself is the picture; open it to see the layout.

## Arrangement

- **Top bar**: name and map name on the left, **one status line** on the
  right, with the **function lights** just left of it (added 2026-12-03,
  F05; see Status).
- **The master stop** in the top bar, between the function lights and the
  status line (added 2026-12-05, F06; see Master stop).
- **Two panels with the map between them** (F20, settled 2026-12-16). Neither
  scrolls at the user's 1236 × 768 window, or an iPad in landscape. Below
  760 px wide, both give way to floating panels.
- **The live panel, left of the map** (300 px): what must stay in view.
  **Commands** at the top, then the **camera** (its picture the panel's
  width), then **Drive** at the foot. Commands and Drive are there only with
  teleop on (F19, F03); without it only the camera is left.
- **The map in the middle** (the rest: 576 px at 1236 wide).
- **The tab sidebar, right of the map** (360 px; 460 px with four tabs, 360 px
  before F20): a **row of tabs**, one showing at a time:
  - **Run**: **Navigation**, only while Nav2 has something to say (F04), and
    **This run** (four small graphs, two by two).
  - **Objects**: the objects list and the key, open.
- **Run opens first; the page remembers the last tab** across reloads. A
  saved tab that has gone (Camera or Drive, tabs before the live panel) shows
  Run instead.
- **Run ticker** in the top bar after the map name: "Run 7:23", time since
  this run's map started. It stops counting when the robot isn't connected.
- **Map controls, bottom left**: the scale bar, then zoom + and −, Fit
  map, Follow robot, and Laser (shows or hides the scan).

## Map

- **Floor**: the area SLAM has seen, as one light fill with slightly
  softened edges. Unknown space is the page background.
- **Walls**: **straight segments**, fitted to the wall cells along the
  room's own direction, with corners closed and doorways left open. Wall
  cells that fit no line are small grey marks. Not cell-by-cell, and not
  blurred.
- **Coordinate grid**: faint lines in the `map` frame every 0.5, 1, 2, 5 or
  10 m depending on zoom, labelled in metres on the top and left edges. The
  x = 0 and y = 0 axes are stronger, in neutral grey (not red and green).
  The origin is a marked dot labelled **0, 0**.
- **Orientation** (amended 2026-11-15, F02): the view is drawn rotated so the
  room's main wall direction runs horizontally and vertically, with a **Square
  up** toggle to return to true `map` orientation. **The grid rotates with the
  map**, so x and y keep meaning `map` x and y and every label stays honest —
  x therefore points right, and y up, only when squaring is off.
- **Robot**: top view of DOME, to scale from `dome2`'s URDF: 0.30 m round
  plate, drive wheels, caster, lidar puck, camera bar at the front, and a
  heading chevron. It never shrinks below about 30 px. Grey with no halo
  when the robot isn't connected.
- **Trail**: a dotted magenta line (`--trail`), older dots fainter
  (35 % to 90 % opacity). Its own colour so it stands apart from
  the robot's teal (2026-12-06; was the robot colour).
- **Frontiers** (F08): while the explorer is exploring, each frontier cell
  as a solid 5 cm yellow square (`--frontier`, `#e8c400`, like RViz), drawn
  over the laser and under the trail, route and robot. Mockup option D
  (`~/mockups/frontiers.html`), chosen 2026-12-06. Not thinned: about 700
  points is ~10 KB/s.
- **Costmap** (F12): the cells Nav2's local costmap treats as blocked (cost
  100), each a 5 cm square in `--bad` red at 60 % opacity, turned with the
  costmap's frame; no margins (settled by the user, 2026-12-14). Off until the
  toolbar's Costmap button is pressed. Drawn over the frontiers and under the
  trail. About 5.7 KB a message at 1.7 Hz, 10 KB/s to each open page.
- **Route** (F04): while Nav2 drives the robot, its planned path as a
  dashed line in the robot colour, drawn over the trail and under the robot,
  and a small upright flag at the goal. Gone when the goal ends, and hidden
  when the robot isn't connected.
- **Go to** (F17): a button in the Commands panel (moved there from the map's
  toolbar by F19), only with teleop on. Pressed, it turns teal,
  the pointer becomes a crosshair and a teal-edged banner says to click; the next
  click on the map is Nav2's goal and the button switches off. Pressing it again
  switches it off without a goal; a drag still pans. Greyed while stopped and
  before there is a map, and while a survey runs (F19). A click on an object's
  pin is a goal too while it is on.
  Mockup `~/mockups/go_to_button.html`, approved 2026-12-14.
- **Laser**: the latest scan as faint rays from the lidar to each hit, plus
  a dot at each hit. Hidden when the robot isn't connected.

## Objects

- **On the map**: a coloured pin plus a chip with the class icon and short
  ID (`CN5`, `CP17`). The selected object's chip adds the display name
  ("CN5 · soda can"). Where chips would overlap, only the pin shows.
- **Lost objects** (not seen for more than 5 s): faded, with a dashed
  outline. Never hidden.
- **Objects list** in the sidebar: "In view now" first, then "Seen
  earlier", each row with the icon, ID, display name, and when it was last
  seen. Selecting an object shows its details (status, last seen,
  position, sightings).
- **Selecting** an object, on the map or in the list, never changes the
  zoom. The map pans smoothly only if the object is off-screen or behind a
  panel. Click it again, or click empty map, to deselect.

## This run (small graphs)

- **Four graphs, two by two** (F20; stacked before), each about 110 px
  tall: Battery (%, fixed 0–100), Power draw (W), Speed (m/s), Objects found
  (count, a step line). Each spans the run so far. The unit is in the title.
- **Axes on every graph**: a y scale on the left with rounded tick values
  (about three, from 0) and faint grid lines at them; a time axis along the
  bottom with about five ticks, **labelled only at its two ends**: the start
  (0:00) and now, in minutes:seconds since the run started (F20; a label on
  every tick crowded at 360 px).
- **Each shows its current value** beside its title, a thin line with a
  faint fill, and an emphasised end point.
- **Hover** shows a crosshair and the time and value at that point.
- One colour (the robot's) for all four: each graph is one series, named by
  its title, so no legend.

## Camera

- **Off by default.** The panel says turning it on adds load on the robot.
  A switch turns it on (the bridge subscribes) and off (it unsubscribes).
- **A list above the picture chooses which one** (added 2026-12-13, F10;
  `~/mockups/camera_picture.html`, case 1). It spans the panel and shows only
  while the camera is on. It holds the compressed pictures being published
  now, by short name (*Labelled*, *Plain*, *Floor clutter*) or else by topic;
  hovering shows the full topic.
- ***Labelled* is the default.** The page remembers the pick after a reload,
  and each open page has its own.
- **Two depth pictures** (added 2026-12-13, F16; `~/mockups/depth_picture.html`,
  case A): *Depth* and *Depth, full size*. Red is near (0.3 m), blue is far
  (3 m and beyond), black is no reading, with the scale under the picture.
- **A picked picture that goes away stays picked**, marked "(not available)",
  with a short note in place of the picture. It returns by itself.

## Navigation

Added 2026-12-02, F04.

- **At the top of the Run tab**, so what the robot is trying to do is the
  first thing read there. **Hidden** while Nav2 is idle and while the robot isn't
  connected.
- **Plain words**: "Exploring" while the explorer drives, then the goal
  line under it: "Heading to the goal · 2.3 m left" (the plan's length),
  or "Arrived" / "Gave up" for 5 s after a goal ends. **No time estimate**
  and no recovery count: they come only in Nav2's 100 Hz feedback, which
  the viewer does not subscribe to.
- **A cancel shows nothing**: the explorer cancels each goal about 1 s
  before the next.
- **Hidden below 760 px**, with the rest of the sidebar.

## Drive

Added 2026-11-30 (F03). Not in the mockup.

- **Only there when the bridge was launched with teleop on.** Otherwise the
  panel is absent, not greyed out.
- **At the foot of the live panel** (F20), left of the map, so it is always
  in view. It was a tab for a day, and at the foot of the sidebar before.
- **Four arrow pairs around a stop button** (F07, option B of
  `~/mockups/fast_arrows.html`), in a 3×3 grid of 56 px cells: forward, back,
  turn left, turn right. Each cell holds the single (normal speed) arrow next
  to the stop, and a smaller double (fast) arrow outside it, on the same axis.
- **A speed legend between the word Drive and the pad**, on one row: each
  arrow kind's icon, then m/s · rad/s, from the speeds the bridge reports. At
  300 px it no longer fits in the pad's empty top-left (F20).
- **Hold to drive.** An arrow is filled in the robot colour while held; the
  robot stops when it is released, or when the pointer leaves it.
- **Hidden below 760 px**, with the rest of the live panel. Not offered as a
  floating panel.

## Commands

Added 2026-12-16 (F19); mockup `~/mockups/command_bank.html`, settled with the user
the same day.

- **First in the live panel**, left of the map (F20), only with teleop on:
  buttons that ask the robot to do something. The map's view buttons stay at its bottom left.
- **Small buttons, all alike, two to a row** (26 px high; three to a row until
  F21): the survey's two, then Go to and Save map. *The robot moves* in amber in the panel's head.
- **Start survey** (dark, filled), **Stop survey** (red outline), **Go to**
  (teal while aiming). A greyed button says why on hover.
- **One line under the buttons** for the survey: "Ready", its progress
  (frontiers left, area explored, time) while it runs, "looking for frontiers"
  before the explorer's first count, and how the last one ended: done (green),
  stopped, blocked, failed or lost (red). "Started outside this page" when it
  wasn't started here.

- **Save map** (F21, 2026-12-17; plain outline). Its own line, under the survey's,
  says "Saving the map…", then saved (green) with the map's name, not saved or not
  confirmed (red), each with the time. No line until there is something to say.

## Master stop

Added 2026-12-05 (F06), from `~/mockups/master_stop.html`.

- **A red STOP in the top bar**, on every page, teleop on or off. Gone only
  on a replay.
- **Always pressable**, even while the state is unknown: stopping is never
  refused.
- **While stopped** it becomes a plain **Release**, with a red STOPPED label
  before it, a red rule under the top bar, a red frame round the map, and a
  banner at the top of the map: "Stopped. Nothing will drive the robot…".
  The offline banner, if shown, sits below it.
- **"stop state unknown"** beside STOP until `/stop` has been heard, or while
  the page is not connected.
- **The page shows only what it hears.** A click changes nothing until the
  bridge reports the new state.
- **`Esc` stops**, from anywhere on the page. Nothing on the keyboard
  releases.
- **The Drive panel's stop button is the same stop** (F15, 2026-12-13): it
  lets go of any held arrow and stops the robot until Release. It never
  releases; that is the top bar's button alone.

## Status

- **One plain sentence** with a coloured dot: "Live · map updated 1 s ago"
  (green), "Waiting for the map · robot connected" (amber), "Robot not
  connected · last heard 2 min ago" (red). Connected means any sign of life
  in the last 5 s: a message, or any function light working (2026-12-03).
- **Clicking it** opens a small panel with when each source was last heard
  from: Map, Robot, Objects, Laser, Camera.
- **Function lights** (F05): one dot per robot function, each with a short
  name: ESP32 (F09), Base, Lidar, Localized, Nav2, Explore, Vision,
  Objects, Battery. **Green** working, **red** worked earlier this run and stopped
  (the name turns red too), **grey** not seen this run. A tooltip says it
  in words ("Lidar · stopped"). Below 760 px only the dots show. Hidden
  until the bridge sends the first lights.
- **Robot not connected** also puts a banner over the map ("Showing the last
  map, from 2 min ago") and dims the map. **No map yet** shows a waiting
  screen in place of the map.

## Look

- **Theme follows the system setting**, light or dark. Both are designed.
- **Type**: Archivo for the interface, IBM Plex Mono for IDs, numbers and
  coordinates.
- **Colours**: robot teal, can rust, cup violet; green, amber and red only
  for status.
