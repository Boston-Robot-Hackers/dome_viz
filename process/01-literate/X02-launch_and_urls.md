---
version: "1.4"
generated: "2026-12-06"
---

# Appendix: starting the viewer

Three small files start the viewer:

- **`launch/remote.launch.py`** starts the bridge node.
- **`dome_viz/page_urls.py`** works out the addresses to print.
- **`Makefile`** wraps the launch in commands that are hard to get wrong.

The split between the first two is forced by how `better_launch` works. The
Makefile exists because the viewer has two clocks and two levels of trust, and
picking the wrong one should not be silent.

```mermaid
flowchart LR
    V[make view] -->|teleop off| L[dome_viz remote.launch.py]
    D[make drive] -->|teleop True| L
    R[make replay] -->|sim_time True| L
    S["dome2 station.launch.py, viz"] -->|teleop True| L
    L --> B[bridge_node]
    L --> U[page_urls: print addresses]
```

## A launchfile is a function

Every DOME package launches through **`better_launch`** rather than ROS 2's own
launch system, so `remote.launch.py` is a decorated function whose *typed
parameters are the launch arguments*:

```python
@launch_this
def remote_launch(sim_time: bool = False, host: str = "0.0.0.0",
                  port: int = 8080, teleop: bool = False):
    bl = BetterLaunch()
    config = bl.find("dome_viz", "bridge.yaml")
    bl.node("dome_viz", "bridge_node", "dome_viz_bridge",
            param_files=[config],
            params={"host": host, "port": port, "use_sim_time": sim_time,
                    "teleop": teleop})
```

**`teleop` is off by default** because the page has no login: with it on, anyone who can open the page can move the robot, by publishing `/cmd_vel_page` (`09-teleop.md`). The master STOP needs no switch: it is on whenever the clock is live, because it can only make the robot stop (`18-master_stop.md`).

**dome2 turns it on.** Its `station.launch.py` (dome2 F13) has a `viz` argument, `True` by default, that includes this launchfile with `teleop: True`, so `bl dome2 station.launch.py` gives a page that can drive. The default stays off *here*, which keeps a view-only way to run the same file. On sim time the bridge ignores `teleop` altogether.

**Tuning goes in `config/bridge.yaml`; launch arguments go in `params`.** The yaml holds the Drive panel's speeds, normal (`teleop_linear_mps`, `teleop_angular_radps`) and fast (`teleop_fast_linear_mps`, `teleop_fast_angular_radps`, F07), the same way dome_pad loads its `pad.yaml`. ROS ignores a misspelt key without any warning, so `test_bridge_node` checks that every key in the yaml is a parameter the node declares, with the same default value.

### Why the name `remote.launch.py`

The stack-wide convention (`dome2/stack/launch_conventions.md`, F05) allows a
package exactly two launch file names: **`robot.launch.py`** for what runs on
the robot and **`remote.launch.py`** for what runs on the remote computer. The
viewer runs on the VM, so it is `remote`. It was called `view.launch.py` until
2026-11-19.

The entry function is named after the file, `remote_launch`, and dome2's
`station.launch.py` includes it when its `viz` argument is on.

### Why `sim_time`, not `use_sim_time`

The argument **cannot** be called `use_sim_time`. That collides with
better_launch's own `--use-sim-time` switch, and the declared argument is then
silently never populated: TF lookups go stale and the robot is never drawn,
with nothing in the log. So the file declares `sim_time` and passes it to the
node as the `use_sim_time` *parameter*.

Compare this with the ROS 2 equivalent it replaced: a `LaunchDescription`
holding a list of `DeclareLaunchArgument` objects, a `Node` whose parameters
are `LaunchConfiguration` substitutions, and a `LogInfo` whose message had to
be assembled from alternating strings and substitutions because the port was
not a number until launch time. **Here `port` is simply an `int`**, so the
URLs are an f-string.

The docstring is not decoration either: `better_launch` parses its
`Parameters` section into the help text for `bl dome_viz remote.launch.py -h`.

## The catch: it runs at import

`@launch_this` does not register the function for later. It calls
`_exec_launch_func` **at decoration time**, which means *importing* the module
launches the node. That single fact shapes everything else:

- **Nothing in a launchfile can be unit tested**, because a test that imports
  it starts a bridge and never returns.
- So anything worth testing has to live outside it. That is why
  `page_urls.py` exists as a module in the package rather than as two
  functions in the launchfile — it is the part with actual behaviour, and it
  is covered by real tests.
- What remains in the launchfile is checked by *reading* it. `test_launch.py`
  parses the file with `ast` and asserts on the decorated function's
  arguments and defaults, and on the `bl.node` call. That catches the realistic
  failure — an argument renamed, removed, or silently re-defaulted — without
  ever executing the module.

## Finding the machine's own address

The viewer runs on the VM, but the page is usually opened on the Mac as well,
so the launcher prints both URLs. Getting the LAN address without a
dependency is a nice small trick:

```python
with socket.socket(socket.AF_INET, socket.SOCK_DGRAM) as probe:
    probe.connect(OFF_SUBNET)
    return probe.getsockname()[0]
```

`connect` on a **UDP** socket sends nothing. It only asks the kernel to pick a
route, and picking a route assigns the local address the kernel *would* use to
reach that destination — which is exactly the interface address other machines
on the LAN can reach. So this works on an isolated network with no internet,
which matters: the whole page is built to work on a LAN with no route out.

Parsing `ip addr` would have needed a guess about which interface is the real
one; `hostname -I` returns several on a machine with Docker, as this VM has.
Asking the routing table dodges both problems.

The `OSError` branch returns `None` rather than inventing an address, and
`page_urls` then prints only the localhost URL. A machine with no route out is
a real case — it is what you get on a laptop with the wifi off.

## The Makefile

| Target | Clock | Arrows |
|---|---|---|
| `make view` | wall | off |
| `make drive` | wall | on |
| `make replay BAG=...` | sim | never |
| `make stop` | stops the viewer and any replay | |

### It sources the workspace itself

`bl` is installed *in the workspace*, so a terminal that has not sourced it has no such command. Each launching target therefore begins with the same step:

```make
WORKSPACE := $(abspath $(dir $(lastword $(MAKEFILE_LIST)))/../..)
SETUP := $(WORKSPACE)/install/setup.bash
```

- **The path comes from the Makefile's own location**, two levels up, not from the current directory. So `make -C ~/ros2_ws/src/dome_viz view` works from anywhere.
- **`SHELL := /bin/bash`** is needed because `setup.bash` is a bash script and make's default shell is `sh`.
- **The recipe is one shell command**, joined with `\` and `;`. Make runs each recipe line in a *new* shell, so an environment sourced on one line would be gone by the next.
- **An unbuilt workspace is an error** that prints the build command.

### It refuses the wrong clock

A wall-time viewer reading a bag rejects every transform as stale, and draws no robot. So `view` and `drive` look for a published `/clock` first and refuse to start if there is one. `replay` refuses if a viewer or a bag is already running.

### Testing it without launching anything

`test_makefile.py` copies the real Makefile into a throwaway workspace whose `setup.bash` puts stub `bl` and `ros2` commands on the `PATH`. The test's own environment is bare, so **the stubs are reachable only if the recipe sources the file**, which is the behaviour under test. The stub `bl` records its arguments, and the test compares them.

## Observations

- **`OFF_SUBNET` is a public DNS address** (`8.8.8.8`) used purely as a
  routing hint. Nothing is sent to it, but it reads like an internet
  dependency at a glance, and a reader has to be told it is not. A documented
  constant is the cheapest mitigation; a reserved address such as
  `192.0.2.1` would read better but relies on a default route existing.
- **The `ast` tests are a workaround, not a win.** They cannot check that the
  node actually receives the parameters, only that the source says so. The
  end-to-end check is that `bl dome_viz remote.launch.py --port N` really
  serves on N, which was done by hand.
- **`make replay` backgrounds the launcher and kills it with `kill %1`**,
  which is fine interactively and poor in a script. If it ever needs to be
  reliable, the two processes want a proper supervisor. It is also the one
  launching target `test_makefile.py` does not cover.
- **The Makefile assumes the package sits at `<workspace>/src/dome_viz`.** A
  checkout nested deeper would look for `install/` in the wrong place, and say
  so, rather than find it.
