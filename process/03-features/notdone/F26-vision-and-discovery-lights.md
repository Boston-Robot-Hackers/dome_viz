# F26 — Separate Vision, Detection and Discovery lights

**Status: approved by the user, 2026-12-29 (D17). Built; the robot demo is
owed (TF26.5).**

**Priority**: not set (the user's call)

**Date Created:** 2026-12-29

**Done:** no

**Tasks File Created:** yes

**Tests Written:** yes

**Test Passing:** yes

**Description**: The *Vision* status light (F05) reports whether the camera
package, `dome_vision`, is running. The can/cup detector gets a light of its
own, *Detection*, and label-free discovery another, *Discovery*.

Asked for by the user on 2026-12-29 (decision D8: b). The first draft made
the one *Vision* light report discovery. The user changed that the same day:
"vision light should be on if vision package is running not discovery or
label-free discovery. Those would be separate lights."

The user added the *Detection* light the same day (D35): "there should be a
light when vision is running, a separate light when object detection is
running and another when label free discovery is running. We will trim these
later. And nothing should add any burden to the pi."

## Terms

- **Status lights:** the row in the page's top bar (F05). Each is green
  (working), red (worked earlier in this run, not now) or grey (not seen in
  this run).
- **`dome_vision`:** the package whose node, named `dome_vision`, runs the
  OAK-D Lite camera and publishes its colour image, depth image and camera
  calibration.
- **Can/cup detector:** `dome_vision`'s fixed-class detector, an option of
  that node. Deprecated (user, 2026-12-28). `dm slam`, `dm discover`,
  `dm explore` and `dm nav2` start the camera with it off.
- **Label-free discovery:** dome_semantic F39. It finds objects from depth
  images, with no list of classes, and publishes them in the SLAM `map`
  frame. It runs only in `dm discover`.

## Before this feature

- The *Vision* light is green when `/oak/detections`
  (`vision_msgs/Detection2DArray`) has a publisher on the ROS graph:
  `dome_viz/bridge_node.py:126` (`VISION_TOPIC`) and
  `bridge_node.py:380-382`. The messages are never received.
- That topic belongs to the detector. With the detector off, `dome_vision`
  creates no such publisher (`dome_vision_ros/node.py`, `create_publishers`),
  so the light stays grey although the camera is running.
- There is no light for discovery.

## Behaviour

- **Vision:** green while `/oak/image/compressed`
  (`sensor_msgs/CompressedImage`) has a publisher on the ROS graph.
  `dome_vision` creates that publisher whenever it is configured, with the
  detector on or off (`create_publishers`). So the light is green in every
  activity that starts the camera.
- **Detection** (new, after *Vision*): green while `/oak/detections`
  (`vision_msgs/Detection2DArray`) has a publisher on the ROS graph.
  `dome_vision` creates that publisher only with the detector on
  (`create_detection_publishers`).
- **Discovery** (new, after *Detection*): green while `/semantic/discovered`
  (`dome_semantic_msgs/DiscoveredObjectArray`) has a publisher on the ROS
  graph. dome_semantic's `discovery_node` creates it at start. Grey in every
  activity but `dm discover`, which F05 defines as normal for a function not
  launched.
- All three follow F05's rules for red and grey.

## No work added on the Pi

All three lights are judged from the ROS graph (the list of nodes, topics,
publishers and subscriptions that every ROS process learns through discovery).

- The bridge node runs on the viewer VM, not the Pi (`spec.md`, *Where it
  runs*; `Makefile` `view`). This is a project rule, not enforced by the code.
- The lights call `count_publishers` (`bridge_node.py`, `push_tick`), which
  reads the VM process's own copy of the graph. It sends no request to a
  robot node, and receives no message.
- The lights add no subscription. The bridge's subscription to
  `/semantic/discovered` is F22's and existed before.
- Not measured: network traffic with and without the lights.

## What the lights do not show

- A publisher on the graph shows that the node is up, not that images are
  arriving. A camera that has stopped sending frames leaves *Vision* green.
  F05's other lights judged from publishers have the same limit.
- `discovery_node` publishes no periodic signal, and its publisher exists
  from node start even if depth images stop. A *Discovery* light that showed
  "discovery is processing depth images" would need a new periodic status
  message from dome_semantic (see D36).

## Decisions

D36 was settled by the user, 2026-12-29 (D17), as recommended (a). D35 was
settled the same way, then replaced.

**D35. A light for the can/cup detector.** Superseded by the user the same
day, 2026-12-29: **a *Detection* light is added**. Their words: "there should
be a light when vision is running, a separate light when object detection is
running and another when label free discovery is running. We will trim these
later. And nothing should add any burden to the pi." (The first choice was no
light, the detector being deprecated.)

**D36. What *Discovery* green means.**

- **a. The discovery node is running (recommended).** This repo only; no
  extra work for the Pi.
- b. Discovery is processing depth images. dome_semantic must first publish
  a status message at a fixed period, for example every 10 s.

## Not included

- The *Objects* light, judged from `/semantic/targets`, the earlier semantic
  map fed by the can/cup detector. It is grey with the detector off. Left as
  it is (D41): the user will trim the lights later.
- The camera view (F25).

## How to Demo

**Setup**: on the viewer VM, `make view`.

**Steps**:
1. On the robot, `dm slam MAP=demo`. Open the page and read the lights.
2. Stop it; run `dm discover MAP=demo NAMES=0`, with a fresh page run.
3. Stop discovery's node alone, leaving the page open.

**Expected output**: in `dm slam`, *Vision* green, *Detection* and
*Discovery* grey. In `dm discover`, *Vision* and *Discovery* green,
*Detection* grey. After step 3, *Discovery* red within a few seconds and
*Vision* still green. With the camera started with the detector on,
*Detection* green.

## Process Gate

After creating this feature file and the corresponding task file, **stop and present the plan to the user**. Do not write any code or content until the user gives explicit approval to proceed.
