# Decisions

**Every question asked of the user that applies to dome_viz, in one list.** Each has an id, `D` and a number. To answer, name it: "D9: yes".

- **Open** questions come first, oldest first. *Blocks* says what cannot go ahead until the answer comes, or "Nothing".
- **Answered** ones follow, in number order, each with the answer and its date.
- A question moves from the first table to the second when it is answered. Nothing is deleted.
- **Ids are this repo's own, from D1** (user, 2026-12-30). An id is never reused. **The next id is D11.** A decision in another repo's list is written with the repo: "dome2 D5".

**The rule** is in `.claude/process.md`, under *decisions for the user* (user, 2026-12-30).

***Asked as* is the id a question had before 2026-12-30,** in the one sequence dome_semantic kept for all of DOME. Feature and task files written before then use those ids. The definitions, measurements and options behind them are in `~/ros2_ws/src/dome_semantic/process/07-runs/decisions-2026-12-29.md` (local to the Pi, gitignored).

Not yet gathered here: questions that sit as prose in this repo's `current.md` or feature files without an id.

## Open (0)

| Id | Asked as | Asked | Question | Repo | Recommended | Blocks |
|---|---|---|---|---|---|---|

## Answered (7 rows)

| Id | Asked as | Question | Repo | Recommended | Answer |
|---|---|---|---|---|---|
| D1 to D3 | D32 to D34 | dome_viz F25's three choices (plain image until boxes exist; boxes stay in F22 and F23; a stored "Labelled" choice is dropped) | dome_viz | as the draft | **Settled by dome2 D10** (29 Dec) |
| D4, D5 | D35, D36 | dome_viz F26's two choices (no light for the detector; *Discovery* green means the node is running) | dome_viz | as the draft | **Settled by dome2 D10** (29 Dec) |
| D6 | D41 | dome_viz's *Objects* light, which is grey whenever the can/cup detector is off | dome_viz | a. Leave it | **"A light when vision is running, a separate light when object detection is running and another when label-free discovery is running. We will trim these later. And nothing should add any burden to the Pi."** (29 Dec). So: *Objects* stays; a third light, *Detection*, is added (this replaces D4); in hand |
| D7 | D51 | dome_viz: the camera panel drops a "Labelled" choice whenever the annotated image stops being published, also in mid-session; F10's rule was that a picked image that goes away stays picked | dome_viz | a. Accept it and correct F10 | **"agree"** (30 Dec): accepted; F10 and TF10 corrected |
| D8 | D52 | dome_viz F22 (discovered objects on the map and in a list): move its two steps that wait on pixel boxes (TF22.5, TF22.6) under F23, so F22 can close after its tests and demo | dome_viz | Yes | **"yes"** (30 Dec): now TF23.7 to TF23.10; F22, TF22, F23 and TF23 changed |
| D9 | D53 | dome_viz: a test that checks the page's JavaScript (a text check that `lights.js` names every light the bridge sends, runnable on the Pi; and a syntax check in the VM's headless Firefox, skipped where absent) | dome_viz | Yes | **"yes"** (30 Dec): written, `test/test_page_scripts.py` (`chores.md`) |
| D10 | | Start the D9 chore (the test of the page's JavaScript) now | dome_viz | Yes: approved, small, nothing else in this repo ready to build | **"yes"** (30 Dec): done |
