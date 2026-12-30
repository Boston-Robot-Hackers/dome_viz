# F23 — dome_semantic publishes where each discovered object falls in the camera picture

**Status: DRAFT, not approved.** Filed in dome_viz by the user
(2026-12-22); the topic's work is in dome_semantic and dome_semantic_msgs.

**The camera overlay that uses the topic is part of this feature since
2026-12-30 (D8):** TF23.7 to TF23.10, in dome_viz, moved from F22 (TF22.5,
TF22.6). Its behaviour is described in F22, under *On the camera panel*.

**Priority**: not set (the user's call)

**Date Created:** 2026-12-22

**Done:** no

**Tasks File Created:** yes

**Tests Written:** no

**Test Passing:** no

**Description**: For each depth frame, dome_semantic's discovery node
publishes a small topic with the pixel box, in the colour picture, of each
discovered object in view. A viewer draws the boxes over the picture without
doing any projection itself.

## Why the robot projects

- **Exact alignment.** The node already has the depth frame, its stamp, the
  camera constants and TF at that stamp. A viewer has only the pose as it last
  heard it, so its boxes would lag while the robot turns.
- **Small.** A few hundred bytes a frame, against about 300 KB/s for the
  picture. The decision is in F22 (the user, 2026-12-22).

## Proposed message (to settle in TF23.1)

`ObjectsInView`, in dome_semantic_msgs:

- `header`: the depth frame's stamp, and the colour camera's frame.
- `schema_version`.
- `image_width`, `image_height`: the colour picture the boxes are in.
- `objects[]`, one for each object in view:
  - `object_id` and `status`, as in `DiscoveredObject`.
  - `u_min`, `v_min`, `u_max`, `v_max`: the box in that picture's pixels,
    clipped to the picture.
  - `distance_m`: from the camera to the object's centre.
  - `is_hidden`: the depth frame sees something nearer across most of the
    box, so the object is behind it.

## Proposed behaviour

- **The box** is the rectangle around the projected corners of the object's
  upright box: `size_m` wide, `height_m` high, standing on the floor at its
  centre.
- **In view** means in front of the camera and at least partly inside the
  picture. Objects of every status are sent; the viewer chooses what to show.
- **Published only while something subscribes**, so it costs nothing when no
  page shows the camera.

## Questions to answer first (TF23.0)

- **The colour picture's geometry.** F13 measured a 512 by 512 picture
  stretched from the depth camera's 16:9 (scales 3.2 and 5.69), and checked
  it only by eye. Is that right for `/oak/image/compressed`, and does the
  colour camera have its own `camera_info` (`/oak/camera_info`)?
- **Stamps.** Does each colour picture have a depth frame with the same stamp
  (the OAK-D syncs them, unverified)? If not, the viewer matches to the
  nearest one.

## Not included

- Drawing the boxes (F22).
- Depth marks (F13); they could later use the same message shape.

## How to Demo

**Setup**: the robot running the discovery unit, and F22's camera overlay,
or `ros2 topic echo` before F22 exists.

**Steps**:
1. Point the robot at a discovered object and turn it slowly.
2. Walk behind a box so that it hides the object.

**Expected output**: the object's box stays on it while the robot turns,
leaves the message when it leaves the picture, and is marked hidden while it
is behind the box.

## Process Gate

After creating this feature file and the corresponding task file, **stop and present the plan to the user**. Do not write any code or content until the user gives explicit approval to proceed.
