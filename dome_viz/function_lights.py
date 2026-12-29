#!/usr/bin/env python3
# function_lights — which robot functions work, as the page's `lights` message
# Author: Pito Salas and Claude Code
# Version: 3
# Created: 2026-12-03
# Updated: 2026-12-29
# Open Source Under MIT license
"""One light per key robot function, in three states (F05).

The caller judges each function from its evidence (a fresh topic, or a
publisher on the ROS graph) and passes a plain yes/no per light to `update`.
This class only keeps the three-state rule, which needs the run's history:

- **working**: the evidence says it works now;
- **stopped**: it worked earlier this run and does not now;
- **not_seen**: it has not worked this run, the normal state of a function
  that was never launched.

A new run starts with a new instance, so every light starts `not_seen`.
Like `NavState`, `update` returns the messages to broadcast: the whole
`lights` message when any light changed, else nothing.

**The ESP32's light (F09)** is judged by its node being listed on the ROS
graph, `is_esp32_listed`. *Base* cannot stand for it: `/odom` is the EKF's,
which can go on publishing with the ESP32 gone. A publisher's node name or a
publisher count would not do either: both have been seen wrong.
"""

ESP32_NODE = ("gendrv", "/")  # the firmware's node name, and its namespace
LIGHTS = (
    "esp32",
    "base",
    "lidar",
    "localized",
    "nav2",
    "explore",
    "vision",
    "detection",
    "discovery",
    "objects",
    "battery",
)
WORKING = "working"
STOPPED = "stopped"
NOT_SEEN = "not_seen"


def is_esp32_listed(names_and_namespaces: list) -> bool:
    """Whether the graph's node list, as (name, namespace) pairs, has it."""
    return ESP32_NODE in names_and_namespaces


class FunctionLights:
    """The page's row of function lights; see the module docstring."""

    def __init__(self):
        self.states = dict.fromkeys(LIGHTS, NOT_SEEN)

    def update(self, is_working_by_light: dict) -> list:
        """Apply one round of evidence; it must name every light, no others."""
        if set(is_working_by_light) != set(LIGHTS):
            raise ValueError(
                f"evidence must cover exactly {LIGHTS}, got "
                f"{sorted(is_working_by_light)}"
            )
        changed = False
        for light, is_working in is_working_by_light.items():
            state = self.next_state(self.states[light], is_working)
            changed = changed or state != self.states[light]
            self.states[light] = state
        return [self.message()] if changed else []

    @staticmethod
    def next_state(state: str, is_working: bool) -> str:
        if is_working:
            return WORKING
        return NOT_SEEN if state == NOT_SEEN else STOPPED

    def message(self) -> dict:
        return {"type": "lights", "states": dict(self.states)}
