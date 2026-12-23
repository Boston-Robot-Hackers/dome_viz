#!/usr/bin/env python3
# remote.launch.py — dome_viz's bridge and web page, on the remote computer
# Author: Pito Salas and Claude Code
# Version: 11
# Created: 2026-11-15
# Updated: 2026-12-23
# Open Source Under MIT license
#
# Usage:
#   bl dome_viz remote.launch.py                   # live robot, wall time
#   bl dome_viz remote.launch.py --sim_time True   # bag replay (make replay)
#   bl dome_viz remote.launch.py --teleop True     # live robot, page can drive it
#   bl dome2 station.launch.py                     # via dome2, page can drive it
"""Starts `bridge_node` and logs the addresses the page can be opened at.

A `better_launch` launchfile, like the rest of the DOME packages: run it with
`bl dome_viz remote.launch.py`, or `make view`.

**For bag replay add `--sim_time True`.** The argument is deliberately *not*
called `use_sim_time`: that name collides with `better_launch`'s own
`--use-sim-time` switch, and the declared argument is then silently never
populated — which leaves every TF lookup stale and the robot undrawn with
nothing in the log. Relying on their switch alone does not work either; it
sets nothing on the node. So this file declares `sim_time` and passes it
through `params`, which are the two mechanisms observed to work.

**`--teleop True` lets the page drive the robot**, by publishing `/cmd_vel_page`.
It is off by default because the page has no login: with it on, anyone who
can open the page can move the robot. dome2's `station.launch.py` turns it on,
when run with its `viz` switch.
The bridge ignores it with `--replay True`, which `make replay` passes.

**The Drive panel's speeds are in `config/bridge.yaml`**, passed as a
parameter file. The launch arguments below go in `params` and are not in the
yaml.

`host` defaults to 0.0.0.0 so the page is reachable from the Mac as well as
from the VM's own browser.
"""

from better_launch import BetterLaunch, launch_this

from dome_viz.page_urls import page_urls


@launch_this
def remote_launch(
    sim_time: bool = False,
    host: str = "0.0.0.0",
    port: int = 8080,
    teleop: bool = False,
    replay: bool = False,
):
    """Serve the live map view.

    Parameters
    ----------
    sim_time : bool, optional
        Follow /clock: for bag replay, and for dome2's Gazebo sim. Only the
        clock; whether the page may drive is `replay`'s job.
    replay : bool, optional
        A bag replay: no robot, so teleop and the master stop stay off
        whatever `teleop` says. `make replay` sets it with --sim_time.
    host : str, optional
        Address to serve on; 0.0.0.0 is every interface.
    port : int, optional
        Port to serve the page on.
    teleop : bool, optional
        Show the page's Drive panel and publish its commands on /cmd_vel_page.
    """
    bl = BetterLaunch()
    config = bl.find("dome_viz", "bridge.yaml")
    bl.node(
        "dome_viz",
        "bridge_node",
        "dome_viz_bridge",
        param_files=[config],
        params={
            "host": host,
            "port": port,
            "use_sim_time": sim_time,
            "teleop": teleop,
            "replay": replay,
        },
    )
    for url in page_urls(port):
        bl.logger.info(f"dome_viz: open {url}")
