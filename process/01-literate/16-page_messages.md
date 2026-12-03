---
version: "1.0"
generated: "2026-12-03"
---

# page_messages: robot data as JSON, with nothing remembered

`page_messages` holds the parts of `view_state` that need **no memory**. Each function takes plain data and returns a piece of a page message. The same arguments always give the same answer, so they are tested without building a `ViewState`.

```mermaid
flowchart LR
    R[robot_inputs] -- TargetData, ScanData --> V[ViewState]
    V --> T[target_entry]
    V --> H[laser_hits]
    V --> F[floor_plan_message]
    T --> J[JSON messages]
    H --> J
    F --> J
```

`TargetData` and `ScanData` live here as well. They are the *contract* between the ROS side, which fills them, and the pure side, which reads them.

## Targets: names and "lost"

The `SemanticTarget` message carries a class label and an ID but no display name and no lost flag. `target_entry` adds both.

- **Names** come from `dome_semantic`'s class profiles: "soda can · CN1". `name_and_id` copies `dome_semantic`'s `short_label` rule (abbrev plus ID, or the first two letters upper-cased), because the original lives in a module that imports `rclpy`.
- **The profiles must be keyed by the detector label**, and getting this wrong made the whole mechanism a no-op for a day. `load_class_profiles` keys by `canonical_class` — `"soda can"` — while `/semantic/targets` publishes the *detector* label — `"can"`. So `profiles.get(label)` missed every time and every target fell back to its raw label, with nothing to show that anything was wrong. The bridge now joins the two through each profile's `detector_labels`, exactly as `dome_semantic`'s own `build_label_map` does. The lesson is that a lookup whose miss is a *legitimate* fallback cannot report its own failure; only real data showed it.
- **The raw `label` goes out as well as the display name** (added TF01.8). The page chooses each object's icon and colour from the *class*, not from the words shown to the reader, and "soda can" cannot be mapped back to `can` reliably. Sending both costs a few bytes and keeps the decision where the knowledge is.
- **Lost** means `last_seen` is more than 5 s old, matching `dome_semantic`'s own `lost_timeout_s`. Lost targets are sent, not dropped; the page fades them.

## The laser

`ViewState.on_scan` limits the rate to 5 a second; this module does the geometry. `laser_hits` takes every third ray, drops ranges outside the lidar's valid band (including `inf`), and composes each hit through the lidar's pose in `map`. The page draws rays from `origin` to each hit.

## The floor plan on the wire

The floor grid goes out as **base64 bytes**, one byte per cell, row 0 at the lowest y. JSON arrays of numbers would be several times larger. Walls, wall cells and clutter go as plain coordinate lists, since there are few of them.

The message also carries `angle_rad`, the room's wall direction, but **wrapped by `view_angle_rad`**. The planner reports an angle from 0 to 90 degrees, because walls repeat every quarter turn. Taken as is, a room at 80 degrees would swing the view nearly a quarter turn; wrapped to plus or minus 45 degrees it turns by -10 instead, the smallest turn that squares the same walls. The wrap lives here, at the wire, because it is a display choice: the floor plan keeps the planner's own number.

## Observations

- **The lost flag depends on `now_s`**, so targets are sent again every second even when none has changed. Sending `last_seen` and letting the page decide would save that, but the page has no robot clock.
- **`laser_hits` loops in Python** over about a third of each scan's rays. At 5 Hz that is cheap; numpy would matter only at a much higher rate.
- **`LOST_TIMEOUT_S` copies `dome_semantic`'s default by hand.** If that package changes its timeout, the two will disagree without any error.
