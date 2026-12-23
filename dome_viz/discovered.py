#!/usr/bin/env python3
# discovered — the objects dome_semantic's label-free discovery holds (F22)
# Author: Pito Salas and Claude Code
# Version: 1
# Created: 2026-12-22
# Updated: 2026-12-22
# Open Source Under MIT license
"""The latest `/semantic/discovered` list, kept for the page.

dome_semantic's discovery node (its F39) sends every object it holds, with
its status, after each placement and each new map: the whole list each time,
so the newest message replaces the last. The objects are the run's findings,
so they stay when the node goes quiet; a new run empties them.

**Ages, not stamps.** The page cannot read node time, so each object goes
with how long ago it was first and last seen, and `tick` sends the list
again each second so those ages move on, as the targets' do.

Message: `{"type": "discovered", "objects": [entry, ...]}`. An entry holds
`id`, `status` (candidate, promoted, dropped, wall, unknown), `name` and
`description` ("" until named), `x`, `y` (`map` metres), `size_m` (its
largest dimension), `height_m`, `sightings`, `viewpoints`, `hits` and
`misses` (depth frames that saw it, and that saw through its place), and
`first_ago_s`, `seen_ago_s`.
"""

from dataclasses import dataclass


@dataclass(frozen=True)
class DiscoveredData:
    """One `DiscoveredObject`, with its status as a word; times in node seconds."""

    object_id: int
    status: str
    name: str
    description: str
    x_m: float
    y_m: float
    size_m: float
    height_m: float
    sighting_count: int
    viewpoint_count: int
    hit_frames: int
    miss_frames: int
    first_seen_s: float
    last_seen_s: float


def discovered_entry(found: DiscoveredData, now_s: float) -> dict:
    return {
        "id": found.object_id,
        "status": found.status,
        "name": found.name,
        "description": found.description,
        "x": round(found.x_m, 2),
        "y": round(found.y_m, 2),
        "size_m": round(found.size_m, 2),
        "height_m": round(found.height_m, 2),
        "sightings": found.sighting_count,
        "viewpoints": found.viewpoint_count,
        "hits": found.hit_frames,
        "misses": found.miss_frames,
        "first_ago_s": round(now_s - found.first_seen_s),
        "seen_ago_s": round(now_s - found.last_seen_s),
    }


class Discovered:
    """The objects of the last message; see the module docstring."""

    def __init__(self):
        self.objects: list = []

    def on_objects(self, objects: list, now_s: float) -> list:
        self.objects = objects
        return [self.message(now_s)]

    def tick(self, now_s: float) -> list:
        return [self.message(now_s)] if self.objects else []

    def message(self, now_s: float) -> dict:
        entries = [discovered_entry(found, now_s) for found in self.objects]
        return {"type": "discovered", "objects": entries}
