# F22 — Show discovered objects on the map and on the camera picture

**Status: APPROVED (the user, 2026-12-22).** **The camera overlay moved to F23 (TF23.7 to TF23.10) on 2026-12-30 (D8),** so this feature closes on the map and the Objects tab. The camera passages below stay as the overlay's description; step 4 of *How to Demo* and its expected output are now F23's.

**Priority**: not set (the user's call)

**Date Created:** 2026-12-22

**Done:** no

**Tasks File Created:** yes

**Tests Written:** no

**Test Passing:** no

**Description**: Show the objects found by dome_semantic's label-free
discovery (dome_semantic F39) on the map and over the camera picture, so a
person sees what the robot found, and whether it is right. Asked for by the
user on 2026-12-22.

## Why now

- **The can and cup detector is to be deprecated** (the user, 2026-12-22).
  Everything dome_viz shows of objects today comes from it:
  `/semantic/targets`, `/oak/detections`, and `/oak/image_annotated`, whose
  boxes are drawn from that detector's detections (`dome_vision_ros/node.py`,
  `pipeline.draw`).
- **F39's only output that survives is `/semantic/discovered`**
  (`DiscoveredObjectArray`), and today nothing but rviz shows it.

## Source

- **Map:** `/semantic/discovered`, in `map`. Each object has `object_id`,
  `status` (candidate, promoted, dropped, wall, unknown), `center`, `size_m`,
  `height_m`, the sighting, viewpoint, hit and miss counts, and when it was
  first and last seen. Small; received all the time. Read only when
  `schema_version` is the one this feature was built for.
- **Camera:** a new small topic from dome_semantic (F23), **not yet written**: for
  each depth frame, the image stamp and, for each object in view, its
  `object_id`, `status` and pixel box in the colour picture.

## Where the camera overlay is worked out

**Decided (the user, 2026-12-22): the split.**

- **The robot projects:** dome_semantic's discovery node already has TF and
  the camera constants, so the boxes match the picture exactly, even while
  the robot turns.
- **The browser draws:** the boxes can be switched on and off, the object
  selected on the map can be highlighted, the style can match the map, and
  only one picture stream goes over Wi-Fi.
- **The topic is F23**, filed here by the user (2026-12-22); the work is in
  dome_semantic, by that repo's rules.

## Proposed behaviour

- **On the map:**
  - Promoted objects are solid squares, `size_m` on a side.
  - **The shape comes in stages (the user, 2026-12-22).** Squares now, since
    the message has one footprint size. Rotated rectangles, length by width
    at the object's yaw, are preferred once dome_semantic sends them (F24).
  - Candidates are faint outlines.
  - **Found**, **Maybe** and **Rejected** view buttons show or hide each kind (found and maybe start on). Dropped, wall and unknown objects are hidden unless **Rejected** is
    on.
  - A Key entry.
- **On the Objects tab:** a *Found* group, one row an object. Selecting one
  shows its height, size, sightings, viewpoints and hit and miss counts, and
  marks it on the map.
- **On the camera panel:**
  - The default picture becomes `/oak/image/compressed`.
  - **Show objects**, on by default, draws the robot's boxes over it, matched
    to the picture by stamp and styled as on the map.
  - The selected object's box is highlighted. Clicking a box selects its
    object.
- **The look is settled first** from a prototype made by hand from a real
  recording, before any code.

## Related features

- **F24** (dome_semantic sends each object's footprint as a rotated
  rectangle): stage 2 of the map symbols, and tighter camera boxes for F23.

- **F14** wanted dome_nav to publish the low objects as a small topic instead
  of the viewer clustering `/dome_nav/depth_marks`. F39 now publishes that
  topic, so this feature replaces F14's clustering rule (the user to decide
  whether F14 is closed or rewritten).
- **F13** (depth marks on the picture) can use the same topic shape and the
  same overlay, behind its own toggle.

## Not included

- **Retiring the detector's parts of dome_viz:** the `/semantic/targets`
  subscription, `class_labels.py`, the named-target symbols and the vision
  light's check on `/oak/detections`. They go when the detector does, in
  their own feature; until then older bags still replay with named targets.
- Naming discovered objects (F39's H5, dome_semantic's job).
- Projecting objects into the picture in the browser (lags while turning).

## How to Demo

**Setup**: a replay of a recording with `/semantic/discovered`, `/tf`,
`/map` and `/oak/image/compressed`. Then the robot during a discovery run.

**Steps**:
1. Open the page; watch the map as objects are found.
2. Turn on **Rejected**; the rejected objects appear. Turn off **Found** or **Maybe**; those disappear.
3. Select a found object on the Objects tab; read its counts.
4. Turn the camera on and point the robot at the object.

**Expected output**: candidates appear faint and become solid when promoted.
On the camera picture each object in view has a box, it stays on the object
while the robot turns, and the selected object's box is highlighted.

## Process Gate

After creating this feature file and the corresponding task file, **stop and present the plan to the user**. Do not write any code or content until the user gives explicit approval to proceed.
