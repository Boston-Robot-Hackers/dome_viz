# TF22 Show discovered objects on the map and on the camera picture, for F22

**Date Created:** 2026-12-22

## Status

| Step | Title | Status |
|---|---|---|
| TF22.0 | A recording with discovered objects | done (2026-12-22): `f22a`, 175 s, 54 objects |
| TF22.1 | Map and Objects tab prototype, settled with the user | done (2026-12-22): `~/mockups/tf22_discovered/` |
| TF22.2 | The bridge receives `/semantic/discovered` | done (2026-12-22): checked on the `f22a` replay |
| TF22.3 | Discovered objects on the map | done (2026-12-22): checked on the `f22a` replay |
| TF22.4 | The *Found* group on the Objects tab | done (2026-12-22): checked on the `f22a` replay |
| TF22.5 | Camera overlay prototype, settled with the user | not done |
| TF22.6 | The robot's boxes over the camera picture | not done |
| TF22.7 | Tests | part done (2026-12-29): TF22.2–TF22.4's written, 520 pass; TF22.6's wait on F23 |
| TF22.8 | Demo on a replay, then on the robot | not done |

## TF22.0 — A recording with discovered objects

**Description**: find or make a bag with `/semantic/discovered`, `/tf`,
`/tf_static`, `/map` and `/oak/image/compressed`.

- **None of the three bags on the VM has it** (`f36run6`, `viz01`, `wed03`;
  checked 2026-12-22).
- dome_semantic's TF38/TF39 name `disc1`, `disc3` and `f38dry*`, which are not
  on the VM. They predate the discovery node, so they could only give
  `/semantic/discovered` if the node is run over them on replay. **Unverified.**
- Else: record during an F39 rerun on the robot (**the robot moves**).

**Test**: none; checked with `ros2 bag info`.

## TF22.1 — Map and Objects tab prototype, settled with the user

**Description**: a hand-made page in `~/mockups/` from the recording's real
objects: the symbols for each status, **Show rejected**, the Key entry and the
*Found* rows and details. Changed with the user until settled.

**Test**: none; it is the user's approval.

## TF22.2 — The bridge receives `/semantic/discovered`

**Description**: subscribe to it all the time. Turn each message into a page
message; skip messages with an unknown `schema_version` and log it once.

**Test** will check: a `DiscoveredObjectArray` becomes the expected page
message, the status becomes its name, and an unknown schema is skipped.

## TF22.3 — Discovered objects on the map

**Description**: draw them as settled in TF22.1, with **Found**, **Maybe** and
**Rejected** view buttons (2026-12-22, replacing **Show rejected**) and a Key entry.

**Test** will check: the page-look test finds the toggle and the Key entry;
the drawing is checked by eye on the replay.

## TF22.4 — The *Found* group on the Objects tab

**Description**: one row an object; selecting it shows its counts and marks
it on the map.

**Test** will check: rows are sorted and grouped as settled, and a selected
object's details show its counts.

## TF22.5 — Camera overlay prototype, settled with the user

**Description**: **Waits on F23, dome_semantic's pixel-box topic** (see F22,
*Source*). With it recorded, a hand-made overlay on real pictures: box style
for each status, the selected highlight. Changed with the user until settled.

**Test**: none; it is the user's approval.

## TF22.6 — The robot's boxes over the camera picture

**Description**: the default picture is already `/oak/image/compressed`
(done by F25, TF25.1).
Subscribe to the pixel-box topic only while a page shows the camera, as
`camera_feed` does. The page draws the boxes matched to the picture by stamp,
behind **Show objects**, and links them with the selection both ways.

**Test** will check: the topic is subscribed only while a camera page is
open; a box message becomes the expected page message; the default picture
is the plain one.

## TF22.7 — Tests

**Description**: write the tests named in TF22.2 to TF22.6, once the
behaviour has settled.

**Test**: the whole suite passes.

## TF22.8 — Demo on a replay, then on the robot

**Description**: F22's *How to Demo*. On the robot, **the robot moves**.

**Test**: none; checked by the user.
