# F25 — The camera panel shows a live image with the can/cup detector off

**Status: approved by the user, 2026-12-29 (D17). Built; the robot demo is
owed (TF25.5).**

**Priority**: not set (the user's call)

**Date Created:** 2026-12-29

**Done:** no

**Tasks File Created:** yes

**Tests Written:** yes

**Test Passing:** yes

**Description**: The camera panel's default view must show an image when the
fixed-class can/cup detector is off, and the objects drawn over it must come
from label-free discovery.

Asked for by the user on 2026-12-29 (decision D8: b).

## Terms

- **Can/cup detector:** `dome_vision`'s fixed-class detector on the OAK-D
  Lite. Deprecated (user, 2026-12-28).
- **Annotated image:** `/oak/image_annotated/compressed`, the camera image
  with that detector's boxes drawn on it.
- **Plain image:** `/oak/image/compressed`, the camera image with nothing
  drawn on it.
- **Label-free discovery:** dome_semantic F39. It finds objects from depth
  images, with no list of classes, and publishes them in the SLAM `map`
  frame.

## Before this feature

- The default view is the annotated image: `dome_viz/pictures.py:28` and
  `static/panels.js:179` (`DEFAULT_PICTURE`), type
  `sensor_msgs/CompressedImage`.
- `dome_viz/pictures.py:65` uses it when a page names no topic.
- With the detector off, `dome_vision` creates no publisher for it
  (`dome_vision_ros/node.py:286`). The panel then says "Nothing is sending
  this picture now" until the person picks another view.
- The plain image is still published, while something subscribes.

## What discovery publishes

From `dome_semantic/discovery_node.py`:

| Topic | Type | Content |
|---|---|---|
| `/semantic/discovered` | `dome_semantic_msgs/DiscoveredObjectArray` | every object it holds, in `map` |
| `/semantic/discovered/markers` | `visualization_msgs/MarkerArray` | the same, as RViz markers |

- **It publishes no image**, annotated or otherwise.
- **It publishes no pixel boxes.** A `DiscoveredObject` has a map position,
  `size_m` and `height_m`, not a place in the camera image.
- The pixel-box topic is **F23**, a draft that is not built.

## Behaviour

- With no stored pick, a page's camera panel shows the plain image.
- A detector run or an old recording still offers the annotated image in the
  list, as *Labelled*.
- **Boxes from discovery** are drawn over the plain image by F22 (TF22.5,
  TF22.6), from F23's topic. This feature does not build them a second time.

## Relation to F22

F22 is approved and already says that the default view becomes
`/oak/image/compressed`. That change is made in TF22.6, which waits on F23.
This feature makes the default change now, so the panel does not wait.

## Decisions

All three settled by the user, 2026-12-29 (D17), each as recommended (a).

**D32. What the default view shows until discovery's boxes exist.**

- **a. The plain image (recommended).** A small change in this repo only.
  F22 and F23 add the boxes later.
- b. An annotated image drawn on the robot by dome_semantic. It costs Pi CPU,
  and it reverses F22's decision of 2026-12-22 that the robot projects and the
  browser draws.
- c. Nothing until F22's boxes are built. The panel stays empty by default.

**D33. Where the boxes are built.**

- **a. In F22 and F23, as filed (recommended).** One place for one piece of
  work. F25 closes on the default view alone.
- b. Move TF22.5, TF22.6 and F23 under F25. F25 is then not done until the
  boxes work.

**D34. A browser that stored *Labelled* as its pick** (`static/panels.js:187`).

- **a. Forget that one stored pick when the annotated image is not being
  published, and show the plain image (recommended).** Otherwise that browser
  still opens on an empty panel.
- b. Keep F10's rule unchanged: the pick stays, shown as not available, and
  the person picks *Plain* by hand.

## Not included

- Drawing boxes (F22) and publishing them (F23).
- The vision status light (F26).
- Removing the *Labelled* entry from the list.

## How to Demo

**Setup**: on the robot, `dm discover` (camera with the detector off). On the
viewer VM, `make view`.

**Steps**:
1. In a private browser window, open the page and turn the camera panel on.
2. In a browser that had picked *Labelled* before, open the page and turn the
   camera panel on.
3. Open the view list.

**Expected output**: step 1 shows the live plain image with no pick made.
Step 2 does the same (D34). The list has no *Labelled* entry while the
detector is off.

## Process Gate

After creating this feature file and the corresponding task file, **stop and present the plan to the user**. Do not write any code or content until the user gives explicit approval to proceed.
