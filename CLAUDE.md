# CLAUDE.md

This file provides guidance to Claude Code when working with code in this repository.

Read and follow all rules in the `.claude/` folder:
- @.claude/process.md — development workflow, feature/task tracking rules, and
  agent model selection
- `process/02-doc/current.md` — session handoff; only the `## Open` section
  matters for new work, see `process/02-doc/history.md` for the completed-work
  log
- `process/02-doc/notes.md` — semi-permanent project notes

Before writing or reviewing code, read and follow `.claude/style_guide.md`
(coding standards, style rules, and review checklist) — apply it yourself
before committing; do not substitute a generic/plugin review for it.

We are developing an app called dome_viz: a friendly view of the DOME
robot's map as it is built (read-only apart from an optional teleop control, F03, the master stop, F06, and the Go to button, F17), running on a viewer VM (Ubuntu in VMware on the Mac mini) connected to the robot. All process files live under
`process/`: literate docs in `process/01-literate/`, project docs in
`process/02-doc/`, features in `process/03-features/`, tasks in
`process/04-tasks/`, issues in `process/05-issues/`, and the spec at
`process/02-doc/spec.md`.

## Larger project

This repo is part of the DOME larger project; **dome2 is the lead repo**.
The rank file is the only ranking of open work across the DOME packages.
Only the user changes it: propose a change and wait.

- **Rank file:** `~/ros2_ws/src/dome2/stack/backlog-rank.md`
- **Backlog command:** `make -C ~/ros2_ws/src/dome2 backlog`

## Commands

`dome_viz` is a ROS 2 package (`ament_python`) in the `~/ros2_ws` workspace,
not a `uv` project. From `~/ros2_ws`:

- `rosdep install --from-paths src/dome_viz src/dome_semantic_msgs
  src/dome_telemetry_msgs src/dome_nav_msgs src/dome_semantic --ignore-src -y`
  once per machine (installs `python3-aiohttp`). All five paths and
  `--ignore-src` are required: the four sibling packages are built from source,
  so rosdep fails to resolve them as apt keys if they are not in the given paths.
- `colcon build --packages-select dome_viz` (setup)
- `source install/setup.bash`, then `python3 -m pytest src/dome_viz/test`
  (tests)
- `ruff format` / `ruff check` on changed files only, never the whole repo

The `Makefile` holds only user-facing tool targets (`make help` lists them).

**It runs on the viewer VM, not the robot's Pi.** It may be developed in the
robot's workspace, but nothing in it should be launched on the Pi; see
`process/02-doc/spec.md`.

## Session Start

At session start, read `process/02-doc/current.md`'s `## Open` section for status and
next steps. If it is unreadable, fall back to `git log --oneline -15` and say
so. (The `/start` skill already does this in more depth — use it when
available; this is the fallback.)

## Workflow & Approval Gates

Do not run tests, commits, or multi-file changes until the user has explicitly
approved the plan. Present the plan, wait for "go", then execute. Never jump ahead
of a process gate.

- **Stuck-loop rule**: if the same tool call fails or returns unchanged output
  twice, stop retrying. Report the failure, what was tried, and a proposed
  workaround (e.g. `cat` via Bash instead of Read), then wait for direction.

## Accuracy Rules

Never state a fact about the environment (model backend, Docker availability,
schema semantics, file existence) from naming conventions or inference. Read the
config/file first, then state the finding and cite the source. If you cannot
verify, say "unverified" explicitly.

## Environment & Data Access

This checkout may not include required credentials or data files. Before any
live external-system or data-extract work, check for these and stop with a
short list of what's missing instead of improvising.

## Hazards before any edit

- Nothing in this package is launched on the robot's Pi — it runs on the viewer VM.
- Never modify `better_launch`; fix launch problems in `dome_viz`.
- Never name a launch argument `use_sim_time` — it collides with
  `better_launch`'s switch; use `sim_time` (`notes.md`).
- Edits under `static/` reach the browser only after `colcon build` and a hard
  reload.
- Tests can publish `/cmd_vel_page`, `/cmd_vel_stop`, `/stop` and `/goal_pose`. `test/conftest.py` puts them on their own ROS
  domain so they cannot move the real robot; never remove or bypass it.
- Never `git add` the replay bags in `~/.dome/bags/` — over GitHub's limit.

Everything else durable goes in `process/02-doc/notes.md`.

## Write Safety

Treat any live external system (database, API, SaaS platform) as read-only by
default. Do not write, update, or delete data through a live integration
unless the user has explicitly approved it. If the project has a dedicated
read-only client/wrapper, use it exclusively — do not construct or reach
through to the raw client elsewhere. If a task seems to need a write, stop
and ask; it is rarely the right default.

## Tone

No flattery, no praise openers ("Great question!", "You're absolutely right").
Lead with the answer or the finding. Be direct and terse.
