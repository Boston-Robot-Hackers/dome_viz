# TF22 results

## TF22.0 — A recording with discovered objects (2026-12-22)

**Bag:** `~/.dome/bags/f22a` (on the robot and the VM), 175 s, 833 MB, mcap.
Recorded on the robot, driven by hand with the pad, with dome_semantic's
discovery run: `bl dome2 explore.launch.py --map_name f22a --explorer False
--goals person`, `bl dome_vision_ros robot.launch.py --detection false`,
`bl dome_semantic robot.launch.py --unit discovery`.

**Topics:** `/semantic/discovered` (35), `/map` (12), `/pose` (16), `/tf`,
`/tf_static`, `/scan`, `/odom`, `/oak/image/compressed`, `/oak/camera_info`,
`/oak/depth`, `/oak/depth_small/camera_info` (1752 each).

**The message changed under us.** dome_semantic_msgs `10df697` added
`name` and `description` to `DiscoveredObject` without raising
`schema_version` (still 1). A VM built before it read the bag's objects
with garbage fields (a status of 155). F22 cannot tell the two layouts
apart by `schema_version`; it is built for `10df697` and later.

**The last message: 54 objects.** 11 promoted, 14 candidates, 14 dropped,
8 wall, 7 unknown. Promoted:

| id | x, y (m) | size, height (m) | sightings | viewpoints | hit/miss |
|---|---|---|---|---|---|
| 0 | 1.85, −0.29 | 0.15, 0.15 | 70 | 4 | 56/4 |
| 2 | 2.07, −0.58 | 0.46, 0.46 | 10 | 3 | 36/30 |
| 3 | 1.86, 0.23 | 0.29, 0.07 | 31 | 3 | 36/7 |
| 9 | 2.56, −0.75 | 0.20, 0.07 | 18 | 4 | 25/10 |
| 12 | 1.39, −1.32 | 0.31, 0.31 | 42 | 5 | 35/1 |
| 14 | 1.43, −1.75 | 0.51, 0.41 | 13 | 3 | 41/0 |
| 15 | 0.98, −2.19 | 0.15, 0.08 | 46 | 2 | 42/0 |
| 32 | 0.15, −0.97 | 0.14, 0.14 | 34 | 2 | 62/0 |
| 35 | 0.21, −1.26 | 0.20, 0.17 | 16 | 3 | 26/6 |
| 38 | −0.22, −1.47 | 0.37, 0.37 | 25 | 2 | 18/1 |
| 39 | −0.04, −2.10 | 0.22, 0.09 | 18 | 2 | 17/6 |

No ground-truth sheet was made, so which of these are real is the user's
to say.

**For F23 (TF23.0), seen in passing:**

- Every one of the 1752 pictures has a depth frame with the same stamp.
- `/oak/camera_info`: 512 by 512, frame `camera_link`, fx = fy = 651.0,
  cx 257.5, cy 255.6. Depth is 640 by 360. F13's stretched-picture scales
  (3.2 and 5.69 on the small depth camera's constants) give fx 366 and
  fy 651, which do not agree with this fx. **Unchecked which is right**;
  TF23.0 projects a known object to find out.

## TF22.1 — Map and Objects tab prototype (settled 2026-12-22)

**Mockup:** `~/mockups/tf22_discovered/` (`index.html`, `data.js` from
`extract.py` over `f22a`, screenshots in `shots/`). Standalone, the page's
own `app.css`, no ROS. **Approved by the user: "looks good".**

**The settled look:**

- **Colour:** one colour for found objects, `--found`, the can's orange
  (`#c2410c` light, `#f0804a` dark), since the class colours go with the
  detector. Ruled-out objects in grey (`--rejected`, the clutter grey).
- **Map symbols:**
  - **Found** (promoted): a solid rounded square, `size_m` on a side, never
    under 10 px, with its number in a chip.
  - **Maybe** (candidate): a dashed outline in the same colour, no chip.
  - **Ruled out** (dropped, wall, unknown): a grey dashed square with a
    small cross, only with **Show rejected**, off by default.
  - **Selected:** a ring around it, and the chip reads "12 · 31 cm tall".
  - **Squares, not circles** (the user); rotated rectangles later (F24).
- **Objects tab:**
  - Heading "Objects · 11 found".
  - Groups **Found**, **Maybe: not yet seen enough**, **Ruled out**; Ruled
    out is only a count until **Show rejected** is on.
  - A row: swatch, number, "15 cm × 15 cm" (across × height; the user,
    2026-12-22), or the name once dome_semantic gives one, and "4 views".
  - Detail: the name or "Object", the number and status word, one sentence
    on why it has that status, then Across, Height, Position, Sightings
    (and places), Seen / seen through, First seen, Last seen.
- **Key:** three entries (found, maybe, ruled out) replace the two
  can/cup entries.
- **When named** (F39's H5): the name replaces the size in the row and the
  chip, the description goes under the detail's title; the symbol does not
  change.

**Left as the page does today:** chips that collide are hidden, unless
selected (`panels.js`).

**Changed after settling (2026-12-22):** **Show rejected** became three view
buttons, **Found**, **Maybe** and **Rejected** (off by default).

## TF22.2–TF22.4 — Built, checked on the `f22a` replay (2026-12-22)

- **Run on ROS domain 77** (`ROS_DOMAIN_ID=77 make replay BAG=~/.dome/bags/f22a`),
  so the bag's `/tf` and `/map` could not reach the robot.
- Objects appear as discovery reports them: 9 at one minute, 50 at the end
  (10 found, 11 maybe). The list's groups, the detail, **Show rejected**,
  selection from the list and the dark theme were checked in screenshots.
- **Message size:** 11.7 KB for 54 objects, sent each second so the ages move
  on.
- **Fixed while checking:** chip text drawn left of its box; `map_draw.js`
  leaves `textAlign` at "center".
- **Not yet checked:** clicking an object on the map (only the list was
  clicked), and a schema mismatch on a live robot (unit-checked only).

## TF22.2–TF22.4 — The user's look on the `f22a` replay (2026-12-29)

- Replayed on ROS domain 77. The user was asked to check clicking an object
  on the map, the **Found**, **Maybe** and **Rejected** view buttons,
  selecting from the list, and the Key entry.
- **The user's verdict: "it looks fine."** No changes asked for.
- **Still not checked:** a schema mismatch on a live robot (unit-checked only).

## TF22.7 — Tests for TF22.2–TF22.4 (2026-12-29)

- **23 new tests; the suite is 520, all passing.**
- `test_discovered.py` (new): the page message's values and ages, the newest
  list replacing the last, the tick.
- `test_bridge_node.py`: each of the five statuses becomes its word; a list
  with another schema, or a status with no name, is skipped, warned about,
  and leaves the shown objects as they were.
- `test_view_state.py`: the snapshot carries the objects; they stay while
  discovery is quiet; a new run empties them.
- `test_page_look.py`: the three Key entries and their styles; found and
  ruled-out colours differ in every theme; `found.js` takes the message.
- **Not tested, and why:** the *Found* list's order and groups, the detail's
  counts and a click on the map are all in `found.js`, and there is no
  browser or JavaScript test harness (no `node` on the VM). They were checked
  by eye on the replay.
- **Still to write:** TF22.6's tests, once the overlay exists (waits on F23).
