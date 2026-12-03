---
version: "1.0"
generated: "2026-12-03"
---

# robot_inputs: ROS messages in, plain data out

The counterpart of `nav_inputs` (chapter 11) for the map, the scan, the targets and TF. It needs no node, and it keeps ROS types from getting past the bridge.

## Conversions as free functions

The ROS-message-to-plain-data translations are module-level functions, not methods: `occupancy_of`, `targets_of`, `scan_of`, `pose2d_of`, `yaw_of`, `stamp_s`. They need no node, so they take none, and they can be read and reasoned about without the class.

`yaw_of` is the only one with real content — the standard quaternion-to-yaw reduction, which collapses to two terms once you only want rotation about *z*:

```python
along = 2.0 * (quaternion.w * quaternion.z + quaternion.x * quaternion.y)
across = 1.0 - 2.0 * (quaternion.y**2 + quaternion.z**2)
return math.atan2(along, across)
```

Using `atan2` rather than `asin` keeps all four quadrants, so a robot facing backwards reads as ±π rather than wrapping to zero.

## Observations

- **`pose2d_of` drops height, roll and pitch.** That is right for a flat floor, and it would hide a badly mounted frame.
- **These functions have no test file of their own.** `test_bridge_node` covers them through the callbacks.
- **`stamp_s` returns a float**, which at today's epoch resolves to under a microsecond. That is ample for ages in tenths of a second.
