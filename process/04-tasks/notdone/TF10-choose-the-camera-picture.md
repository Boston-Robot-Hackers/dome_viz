# TF10 Choose which picture the camera panel shows, for Feature F10

**Date Created:** 2026-12-13

## Status

| Step | Title | Status |
|---|---|---|
| TF10.0 | Settle the dropdown on a mockup | done (2026-12-13) |
| TF10.1 | Find the pictures and tell the pages | not done |
| TF10.2 | One subscription per picked topic | not done |
| TF10.3 | The dropdown on the page | not done |
| TF10.4 | Write the tests | not done |
| TF10.5 | Check with the robot | not done |

## TF10.0 — Settle the dropdown on a mockup

**Description**: a small hand-made page in `mockup/` showing the panel: three
pictures offered, only one, none, and a picked one that is gone. Change it with
the user until it is settled. No test: it is looked at.

**Settled:** case 1 of `mockup/camera_picture.html` (list above the picture).

## TF10.1 — Find the pictures and tell the pages

**Description**: `bridge_node.py` looks up the topics of type `CompressedImage`
that have a publisher, on a slow timer, and sends the list to the pages when it
changes and when a page connects.

**Test**: the list from a given set of topics, types and publisher counts; a
message only on change.

## TF10.2 — One subscription per picked topic

**Description**: the page's camera message carries the topic. `web_server.py`
keeps it per page and reports the set of topics wanted; `bridge_node.py`
matches its subscriptions to that set; a frame goes only to the pages that
picked its topic. A message without a topic means the default.

**Test**: two pages on two topics get only their own frames; a topic is dropped
when its last page leaves; a topic that is not in the list is refused.

## TF10.3 — The dropdown on the page

**Description**: as settled in TF10.0. Changing the pick clears the old picture.

**Test**: none automatic unless the page already has a harness; by hand in
TF10.5.

## TF10.4 — Write the tests

**Description**: the tests named above, once the behaviour has settled.

## TF10.5 — Check with the robot

**Description**: the feature's demo. No test: it needs the robot and the VM.
