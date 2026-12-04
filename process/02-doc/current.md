# Current status

## Open

### Pick up here (2026-12-04)

- **No feature is open.** The three robot checks from 2026-12-03 passed
  (drive arrows by both new routes, shutdown stop, "last heard" text).
  225 tests pass as of 2026-12-03. I02 is closed: face 3 accepted, no code
  change.
- **Next**: the user picks.

### For other repos (no issues filed yet)

- `dome_nav`: slam_manager never saves the map at run end; a manual
  `/slam_toolbox/save_map` failed ("Failed to spin map subscription").
- `dome_semantic`: confirmed 10 false cups on `viz01`, one the can; confirms
  and later withdraws targets early in a run.
- OAK-D crashed on shutdown during the `viz01` drive.
- Pi: `~/.bashrc` exports `ROBOFLOW_API_KEY` in plaintext; move it to an
  untracked sourced file.

### Watch for

- **Camera images arriving while the page says "not connected"** (seen once,
  2026-11-19, unexplained; `chores.md`). If it recurs, note the exact wording
  and the ages in the status panel.
