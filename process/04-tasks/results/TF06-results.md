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
