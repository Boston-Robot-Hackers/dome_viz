# TF19 results

## TF19.1 — The explorer's action in the simulator (2026-12-16)

**Setup:** `dm sim WORLD=house MAP=tf19probe` on ROS domain 42 (the robot is on 0).
A probe with two action clients, A and B, on separate nodes, also subscribed
to `/explore/status` and `/explore_area/_action/status`. Probe and log were kept
in the session's scratchpad, not in the repo.

### Timings

- **The server answers** `wait_for_server` in **0.25 s** with the stack up.
- **A goal is accepted** in **0.05 s**.
- **A cancel is answered** in **0.10 s**; the result (`CANCELED`, outcome `1`,
  `STOPPED`) follows within **0.05 s**.

### Feedback

- **2 Hz** (79 messages in 40 s, mean gap 0.51 s), for as long as the goal runs.
- `frontiers_remaining` is **0 for the first second** (before the first frontier
  search), then 3, 6, 13, 11 as the map grows.
- `explored_area_m2` grew 0 → 4.3 → 11.6 → 24.8 m² in 22 s.
- `current_goal` is **(0, 0) between goals**, for about half a second each time
  a goal is reached.

### `/explore/status`

- `state` is `EXPL` while a goal runs, and **`IDLE` within 0.05 s of a cancel**.
- While driving it carries `goal_num`, `goal_xy`, `dist_m` and `elapsed_s`, at
  about 1 Hz.

### Two clients

- **Cancel-all works across clients.** B's `cancel_goal` with an empty request
  (zero goal ID, zero stamp) cancelled A's running goal: answer `ERROR_NONE`,
  one goal cancelling, A's result `CANCELED`.
- **A second goal is rejected** while one runs: B's goal was refused at once,
  and A's run went on. **The explorer itself allows one survey at a time.**
- **Any client sees every goal** on `/explore_area/_action/status` (`ACCEPTED`,
  `EXECUTING`, `CANCELING`, `CANCELED`), whoever sent it. So the page can tell a
  survey is running even if it didn't start it.

### What it means for F19

- **Decision 2 is feasible.** The page can see a run started elsewhere (the
  action's status topic, or `/explore/status`) and end it with cancel-all.
- **"Already running" needs no rule of the page's own**: the explorer rejects
  the goal. The page still greys Start, so the user isn't refused.
- **"Not answering"** can be judged with `wait_for_server` (0.25 s when up).
- **The run line** can show frontiers left and area from feedback; show
  "looking for frontiers" while `frontiers_remaining` is 0 at the start.

## TF19.8 — The simulator half (2026-12-16)

**Setup:** `dm sim WORLD=house MAP=tf19probe` (domain 42), whose station runs
this viewer with teleop on. The page's websocket was driven by a script, then
the page itself was screenshotted with a survey running.

- **Start survey**: the run showed about 2 s later, ours, with 23 frontiers and
  52.7 m²; Start refused as "running".
- **A second Start while running**: ignored; one run went on.
- **Stop survey**: the run ended 0.8 s later, "stopped" after 22.5 s.
- **Start, then the master STOP**: the survey was cancelled within 0.3 s; Start
  refused as "stopped".
- **Release**: no run came back in the next 6 s.
- **The live page**: Commands first in the sidebar; Start and Go to greyed and
  Stop live during the survey; the progress line updating; Go to gone from the
  map's view buttons. F18's blue frontiers seen for the first time on a run,
  apart from the yellow walls.

**Left:** the robot half, with `dm explore` on the robot.
