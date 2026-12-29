# F26 — The vision status light reports label-free discovery

**Status: DRAFT, not approved.**

**Priority**: not set (the user's call)

**Date Created:** 2026-12-29

**Done:** no

**Tasks File Created:** yes

**Tests Written:** no

**Test Passing:** no

**Description**: The *Vision* status light (F05) must report whether
label-free discovery is running, in place of the fixed-class can/cup
detector.

Asked for by the user on 2026-12-29 (decision D8: b).

## Terms

- **Status lights:** the row in the page's top bar (F05). Each is green
  (working), red (worked earlier in this run, not now) or grey (not seen in
  this run).
- **Can/cup detector:** `dome_vision`'s fixed-class detector on the OAK-D
  Lite. Deprecated (user, 2026-12-28).
- **Label-free discovery:** dome_semantic F39. It finds objects from depth
  images, with no list of classes, and publishes them in the SLAM `map`
  frame.

## Today

- The light is green when `/oak/detections`
  (`vision_msgs/Detection2DArray`) has a publisher on the ROS graph:
  `dome_viz/bridge_node.py:126` (`VISION_TOPIC`) and
  `bridge_node.py:380-382`. The messages are never received.
- With the detector off, `dome_vision` creates no such publisher
  (`dome_vision_ros/node.py:286`), so the light stays grey.
- Its label is *Vision* (`static/lights.js:16`).

## What discovery publishes

From `dome_semantic/discovery_node.py`:

- `/semantic/discovered` (`dome_semantic_msgs/DiscoveredObjectArray`), depth
  1, volatile.
- `/semantic/discovered/markers` (`visualization_msgs/MarkerArray`).
- **It publishes no liveness signal.** It publishes only after placing what it
  has seen on the map, on a new `/map`, and when a name arrives. A still robot
  can be silent for a long time while discovery works.
- Its publishers exist from node start, before the first key scan and even
  if depth images stop.

The bridge already subscribes to `/semantic/discovered` (F22).

## Behaviour

- The light is green while `/semantic/discovered` has a publisher on the ROS
  graph. Grey and red follow F05's rules.
- No subscription is added and the Pi does no extra work.
- Discovery runs only in `dm discover`. In other activities the light is grey,
  which F05 defines as normal for a function not launched.

## Decisions for the user

**D1. What green means.**

- **a. Discovery is running: `/semantic/discovered` has a publisher
  (recommended).** The same kind of evidence as today, changes this repo only,
  and costs the Pi nothing. It does not show that depth images are being used.
- b. A message arrived recently. Without a new signal the light would turn red
  whenever the robot stands still.
- c. Discovery is using depth images. **dome_semantic** must first publish a
  periodic signal that says so, for example a status message every 10 s from
  `DiscoveryNode.report` (`discovery_node.py:239`). More truthful, and work in
  dome_semantic and dome_semantic_msgs.

**D2. The label.**

- **a. *Discovery* (recommended).** The light no longer says anything about
  the detector or the camera as a whole.
- b. Keep *Vision*.

**D3. Recordings made with the detector.**

- **a. Use discovery only (recommended).** A replay of a detector recording
  shows the light grey.
- b. Green if either topic has a publisher. It keeps a dependency on the
  deprecated detector.

## Not included

- The *Objects* light, which is judged from `/semantic/targets`, the old
  semantic map fed by the detector. It is also not informative with the
  detector off, and is **not** covered by decision D8; raise it with the user.
- The camera view (F25).

## How to Demo

**Setup**: on the robot, `dm discover`. On the viewer VM, `make view`.

**Steps**:
1. Open the page and read the light.
2. Stop discovery on the robot, leaving the page open.
3. Start it again.
4. Run `dm slam` instead, with a fresh page run.

**Expected output**: green, then red within a few seconds, then green. In
`dm slam` the light is grey.

## Process Gate

After creating this feature file and the corresponding task file, **stop and present the plan to the user**. Do not write any code or content until the user gives explicit approval to proceed.
