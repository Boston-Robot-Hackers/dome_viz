# F10 — Choose which picture the camera panel shows

**Priority**: not set (the user's call)

**Date Created:** 2026-12-13

**Done:** no

**Tasks File Created:** yes

**Tests Written:** yes

**Test Passing:** yes

**Description**: The camera panel gets a dropdown of the pictures available
now, and shows the one picked. Asked for by the user on 2026-12-13, while
checking the renamed camera topics.

## Today

The panel shows one fixed topic, `/oak/image_annotated/compressed`. Two other
compressed pictures were on the network at the time:

- `/oak/image/compressed`: the plain camera picture.
- `/dome_nav/clutter_overlay/compressed`: the camera with floor clutter in red.

## Behaviour

- **The list is whatever is being published,** found by message type
  (`sensor_msgs/CompressedImage`), not a fixed list. It follows topics that
  come and go while the page is open.
- **The labelled picture stays the default.**
- **Each open page has its own choice.** Two pages can show two pictures.
- **Nothing is fetched that nobody watches,** as now: a topic is subscribed
  only while some page with its panel on has picked it.
- **A picked topic that goes away stays picked,** shown as not available, and
  its picture returns when the topic does.
- **Except *Labelled*.** When the annotated image stops being published, also
  in mid-session, a *Labelled* choice is dropped and the panel goes back to
  the default picture (F25). **Corrected 2026-12-30 (D7):** the page already
  did this, and the rule above said otherwise.

## Not included

- **The depth pictures** (`/oak/depth`, `/oak/depth_small`). They are
  uncompressed distances, not colours. Showing them means converting and
  compressing them first.

## Settled on the mockup (user, 2026-12-13)

`~/mockups/camera_picture.html`, case 1.

- **The list sits above the picture,** across the panel, and only while the
  camera is on.
- **Short names:** *Labelled*, *Plain* and *Floor clutter*. Any other picture
  shows its topic.
- **The page remembers the choice** in the browser after a reload. This was in
  the mockup's text and the user raised no objection.

## How to Demo

**Setup**: base, `dome_vision` and the `floor_clutter` unit on the robot; the
map page open on the VM.

**Steps**:
1. Turn the camera panel on.
2. Pick each picture in turn.
3. Stop the clutter unit while its picture is picked, then start it again.

**Expected output**: the picture changes with each pick; the clutter picture is
shown as not available while its unit is stopped, then comes back.

## Process Gate

No code until the user approves the plan and the mockup is settled.
