#!/usr/bin/env python3
# view_state — robot data in, the page's JSON messages out
# Author: Pito Salas and Claude Code
# Version: 17
# Created: 2026-11-14
# Updated: 2026-12-29
# Open Source Under MIT license
"""Everything the page shows, kept as plain state and sent as JSON messages.

The bridge calls one `on_*` method per incoming message, with the current
time, and broadcasts what it returns. It calls `tick` about once a second:
the status, the targets and the discovered objects (their ages change with
time alone), and whatever `nav`, `frontiers`, `local_costmap` and the lights
then clear or change. It calls `snapshot` for a page that has just connected.
Not thread-safe: the bridge
holds a lock around every call.

**A base restart clears the trail.** Odometry starts again at zero, so a pose in
`odom` that jumps more than ODOM_JUMP_M between two poses *and* lands within
ODOM_ORIGIN_M of the odom origin means the base restarted, and the trail starts
afresh. The second condition is needed because a stalled EKF or a dropped
Wi-Fi link also makes the next pose far from the last, with no restart; ODOM_ORIGIN_M
is 0.5 m because the robot stands still while the base is down, so the first pose
heard is at the origin to within a moment's drift. It is judged in `odom`, never
in `map`: SLAM's `map -> odom` correction can jump on its own.
**Known limits:** a stall that ends within ODOM_ORIGIN_M of the origin clears the
trail wrongly, and a restart that is not noticed (robot within ODOM_JUMP_M of the
origin) leaves the trail alone. Odometry heading also restarts at zero, so after
such a restart new points can head in a wrong direction until SLAM corrects it.

**Run start is a quiet gap.** The first robot message ever, or the first one
after every source has been silent for over RUN_GAP_S, starts a new run: a
fresh floor planner, trail and graph series, and the run ticker restarts.
`has_run_map` is cleared too: until this run's first map, the bridge places
the robot with `odom` standing in for `map`.
**A clock that goes back starts one too.** When a replay restarts, node time
drops by more than CLOCK_BACK_S and everything heard lies in the future;
`forget_the_future` drops it, so the next message starts a new run.

Messages, by `type`:

- `floor_plan`: `floor` is the grid as base64 bytes (row-major, row 0 at the
  lowest y; 0 unknown, 1 free), plus wall segments, the wall cells under
  them and the leftover clutter cells, all in `map` metres, and `angle_rad`,
  the room's wall direction wrapped to plus or minus pi/4, which the page
  turns the view by to square the walls up.
- `targets`, `robot`, `laser`: positions in `map` metres. A target also
  carries its raw `label` — the detector's class, e.g. "can", *not* the
  profile's canonical "soda can" — which the page needs to choose that
  object's icon and colour.
- `trail`, `run`: see `run_history`.
- `nav`: see `nav_state`. **Nav2's topics are not among SOURCES**: they are
  silent whenever Nav2 is idle, so they have no age and never start a run.
  The bridge feeds `self.nav` directly; a new run replaces it.
- `frontiers`: see `frontiers` (F08). Fed directly by the bridge, like
  `nav`, so it never starts a run; a new run empties it.
- `local_costmap`: see `local_costmap` (F12). Fed directly by the bridge, like
  `frontiers`, so it never starts a run; a new run empties it.
- `discovered`: see `discovered` (F22). Fed directly by the bridge, like
  `frontiers`, so it never starts a run; a new run empties it.
- `status`: seconds since each source was heard (None if never) and since
  the last sign of life, the run's elapsed seconds, and one `state`: live,
  waiting_for_map or not_connected. **Any sign of life counts as connected**,
  a source or a light's evidence, so it never contradicts a working light.
- `lights`: see `function_lights`. Each light is working while its evidence
  is under QUIET_S old (LIGHT_EVIDENCE). Evidence the bridge has besides
  SOURCES — `map -> odom` found, a raw scan, the explorer's status, a
  publisher on the graph for Nav2, vision, detection or discovery, and the
  ESP32's node on the graph — is noted with `saw`, which never starts a run.
"""

import math

from dome_viz.discovered import Discovered
from dome_viz.floor_plan import FloorPlanner, OccupancyData
from dome_viz.frontiers import Frontiers
from dome_viz.function_lights import FunctionLights
from dome_viz.local_costmap import LocalCostmap
from dome_viz.nav_state import NavState
from dome_viz.page_messages import (
    ScanData,
    floor_plan_message,
    laser_hits,
    target_entry,
)
from dome_viz.run_history import Pose2D, RunSeries, Trail, compose

QUIET_S = 5.0  # no sign of life for longer than this: robot not connected
RUN_GAP_S = 30.0
CLOCK_BACK_S = 1.0  # further back than this is a restarted replay, not NTP
LASER_PERIOD_S = 0.2
ODOM_JUMP_M = 0.5  # odom pose moving further between poses, and
ODOM_ORIGIN_M = 0.5  # landing this close to the odom origin: base restarted
SOURCES = ("map", "targets", "pose", "laser", "camera", "battery", "odom")
LIGHT_EVIDENCE = {
    "esp32": "esp32",
    "base": "odom",
    "lidar": "scan",
    "localized": "localized",
    "nav2": "nav2",
    "explore": "explore",
    "vision": "vision",
    "detection": "detection",
    "discovery": "discovery",
    "objects": "targets",
    "battery": "battery",
}


def is_fresh(heard_s: dict, name: str, now_s: float) -> bool:
    return name in heard_s and now_s - heard_s[name] <= QUIET_S


class ViewState:
    """The page's state for one viewer process; see the module docstring."""

    def __init__(self, profiles: dict):
        self.profiles = profiles
        self.heard_s: dict = {}
        self.saw_s: dict = {}
        self.planner = FloorPlanner()
        self.trail = Trail()
        self.nav = NavState()
        self.frontiers = Frontiers()
        self.local_costmap = LocalCostmap()
        self.discovered = Discovered()
        self.lights = FunctionLights()
        self.run: RunSeries | None = None
        self.floor_plan: dict | None = None
        self.targets: list = []
        self.robot: dict | None = None
        self.laser_sent_s: float | None = None
        self.has_run_map = False  # until it is, the bridge uses odom as map
        self.last_odom: Pose2D | None = None

    def heard(self, source: str, now_s: float) -> list:
        """Note a message from `source`; start a new run after a quiet gap, or
        when the clock has gone back."""
        self.forget_the_future(now_s)
        last_s = max(self.heard_s.values(), default=None)
        self.heard_s[source] = now_s
        if last_s is not None and now_s - last_s <= RUN_GAP_S:
            return []
        self.planner, self.trail, self.run = FloorPlanner(), Trail(), RunSeries(now_s)
        self.nav = NavState()
        self.frontiers = Frontiers()
        self.local_costmap = LocalCostmap()
        self.discovered = Discovered()
        self.lights = FunctionLights()
        self.has_run_map = False
        self.last_odom = None
        return [
            self.trail.snapshot(),
            self.run.snapshot(),
            self.nav.message(),
            self.frontiers.message(),
            self.local_costmap.message(),
            self.discovered.message(now_s),
            self.lights.message(),
        ]

    def forget_the_future(self, now_s: float) -> None:
        """When a replay restarts, the clock goes back and all that was heard
        lies in the future. Drop it, so the next message starts a new run."""
        last_s = self.last_sign_of_life_s()
        if last_s is None or last_s - now_s <= CLOCK_BACK_S:
            return
        self.heard_s, self.saw_s = {}, {}
        self.targets, self.run, self.laser_sent_s = [], None, None

    def saw(self, evidence: str, now_s: float) -> list:
        """Note evidence for a light that is not one of SOURCES."""
        self.saw_s[evidence] = now_s
        return []

    def on_map(self, occupancy: OccupancyData, now_s: float) -> list:
        messages = self.heard("map", now_s)
        self.has_run_map = True
        self.floor_plan = floor_plan_message(self.planner.update(occupancy))
        return [*messages, self.floor_plan]

    def on_targets(self, targets: list, now_s: float) -> list:
        messages = self.heard("targets", now_s)
        self.targets = targets
        messages.append(self.targets_message(now_s))
        series = self.run.add({"objects": len(targets)}, now_s)
        return messages + ([series] if series else [])

    def on_pose(
        self, robot_in_odom: Pose2D, map_from_odom: Pose2D, now_s: float
    ) -> list:
        messages = self.heard("pose", now_s)
        if self.has_base_restarted(robot_in_odom):
            self.trail = Trail()
            messages.append(self.trail.snapshot())
        robot = compose(map_from_odom, robot_in_odom)
        self.robot = {
            "type": "robot",
            "x": round(robot.x_m, 3),
            "y": round(robot.y_m, 3),
            "yaw": round(math.remainder(robot.yaw_rad, math.tau), 3),
        }
        messages.append(self.robot)
        trail = self.trail.add(robot)
        return messages + ([trail] if trail else [])

    def has_base_restarted(self, robot_in_odom: Pose2D) -> bool:
        """True if odometry jumped since the last pose; remembers this one."""
        last, self.last_odom = self.last_odom, robot_in_odom
        if last is None:
            return False
        new_xy = (robot_in_odom.x_m, robot_in_odom.y_m)
        return (
            math.dist((last.x_m, last.y_m), new_xy) > ODOM_JUMP_M
            and math.hypot(*new_xy) <= ODOM_ORIGIN_M
        )

    def on_scan(self, lidar_in_map: Pose2D, scan: ScanData, now_s: float) -> list:
        messages = self.heard("laser", now_s)
        last_s = self.laser_sent_s
        if last_s is not None and now_s - last_s < LASER_PERIOD_S:
            return messages
        self.laser_sent_s = now_s
        origin = [round(lidar_in_map.x_m, 3), round(lidar_in_map.y_m, 3)]
        hits = laser_hits(lidar_in_map, scan)
        return [*messages, {"type": "laser", "origin": origin, "hits": hits}]

    def on_battery(self, percent: float, power_w: float, now_s: float) -> list:
        messages = self.heard("battery", now_s)
        series = self.run.add({"battery_pct": percent, "power_w": power_w}, now_s)
        return messages + ([series] if series else [])

    def on_speed(self, speed_mps: float, now_s: float) -> list:
        messages = self.heard("odom", now_s)
        series = self.run.add({"speed_mps": speed_mps}, now_s)
        return messages + ([series] if series else [])

    def on_camera(self, now_s: float) -> list:
        """Only noted for status; the bridge passes the JPEG through itself."""
        return self.heard("camera", now_s)

    def targets_message(self, now_s: float) -> dict:
        entries = [
            target_entry(target, self.profiles, now_s) for target in self.targets
        ]
        return {"type": "targets", "targets": entries}

    def status_message(self, now_s: float) -> dict:
        ages = {
            source: round(now_s - self.heard_s[source], 1)
            if source in self.heard_s
            else None
            for source in SOURCES
        }
        last_s = self.last_sign_of_life_s()
        if last_s is None or now_s - last_s > QUIET_S:
            state = "not_connected"
        elif "map" not in self.heard_s:
            state = "waiting_for_map"
        else:
            state = "live"
        run_s = None if self.run is None else round(now_s - self.run.start_s, 1)
        return {
            "type": "status",
            "state": state,
            "ages_s": ages,
            "last_heard_ago_s": None if last_s is None else round(now_s - last_s, 1),
            "run_s": run_s,
        }

    def last_sign_of_life_s(self) -> float | None:
        """The newest message or light evidence: what "connected" is judged by,
        so it cannot contradict a working light."""
        return max([*self.heard_s.values(), *self.saw_s.values()], default=None)

    def lights_evidence(self, now_s: float) -> dict:
        times_s = {**self.heard_s, **self.saw_s}
        return {
            light: is_fresh(times_s, name, now_s)
            for light, name in LIGHT_EVIDENCE.items()
        }

    def tick(self, now_s: float) -> list:
        self.forget_the_future(now_s)
        return [
            self.status_message(now_s),
            self.targets_message(now_s),
            *self.nav.tick(now_s),
            *self.frontiers.tick(now_s),
            *self.local_costmap.tick(now_s),
            *self.discovered.tick(now_s),
            *self.lights.update(self.lights_evidence(now_s)),
        ]

    def snapshot(self, now_s: float) -> list:
        """Everything a newly connected page needs, before the next deltas."""
        self.forget_the_future(now_s)
        known = [self.floor_plan, self.robot]
        messages = [message for message in known if message is not None]
        messages += [
            self.targets_message(now_s),
            self.trail.snapshot(),
            self.nav.message(),
            self.frontiers.message(),
            self.local_costmap.message(),
            self.discovered.message(now_s),
            self.lights.message(),
        ]
        if self.run is not None:
            messages.append(self.run.snapshot())
        return [*messages, self.status_message(now_s)]
