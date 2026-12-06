# TF06 results

## TF06.3 — The bridge, on an isolated domain (2026-12-05)

The bridge ran with `ROS_DOMAIN_ID=87 ROS_AUTOMATIC_DISCOVERY_RANGE=LOCALHOST` on port 8099, so nothing reached the robot. A probe opened the websocket, pressed Stop at 1.0 s and Release at 4.5 s, and recorded `/stop`, `/cmd_vel_stop` and the page's `master_stop` messages.

**Page states:** `unknown` at connect, `on` at 1.03 s, `off` at 4.53 s.

| Time (s) | What |
|---|---|
| 1.00 | Stop pressed |
| 1.03 | `/stop` true, and the first zero |
| 1.13, 1.23, 1.33, 1.43 | the other four zeros |
| 2.08, 3.08, 4.13 | `/stop` true, republished |
| 4.51 | Release pressed |
| 4.53 | `/stop` false; nothing after it |

- **Five zeros, 0.1 s apart**, the first with the stop.
- **Republished once a second** while on, and not after Release.
- **The page heard each change**, and only after the bridge heard `/stop`.

## TF06.7 — Live check with the robot (2026-12-06)

F06's *How to Demo*. Steps 1, 3 and 7 were run on 2026-12-05 in dome2's F14 demo (`dome2/process/04-tasks/results/TF14-results.md`, TF14.7). The user ran the rest on 2026-12-06 and reported every step passed.

| Step | Check | Result |
|---|---|---|
| 1 | red STOP in the top bar, state released | pass (F14 demo) |
| 2 | `Esc` while holding forward halts the robot; STOPPED, red rule, banner | pass |
| 3 | arrows and pad move nothing while stopped | pass (F14 demo) |
| 4 | reload and a second page both show STOPPED | pass |
| 5 | `/stop` true about once a second on the Pi | pass |
| 6 | after `make base-restart`, the pad still can't drive | pass |
| 7 | Release: arrows and pad drive again, `/stop` falls silent | pass (F14 demo) |
| 8 | `remote.launch.py` alone, view-only: STOP shown and works | pass |

No timings were recorded for steps 5 and 6; the user reported pass/fail only.
