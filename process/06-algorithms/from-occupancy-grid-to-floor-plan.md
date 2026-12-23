---
system: "One Occupancy Grid after another from the mapper goes in; for each, a Floor Plan comes out: straight Lines along the walls, the Wall Cells under them, the Clutter, and the room's Direction"
version: 2
last_update: 2026-12-23
---

# From Occupancy Grid to Floor Plan

*Version 2. Last updated 2026-12-23.*

## Abstract

The mapper sends an *Occupancy Grid*: the floor cut into square cells,
each with the chance, in percent, that something stands in it. Drawn as
it is, a wall is a ragged band of cells one to three cells thick, with
stray cells around it, and it changes a little each time the mapper
refines the map. The Mechanism turns each grid into a *Floor Plan*: a
few straight *Lines* where the walls are, and what is left over marked
as *Clutter*. Fitting each grid on its own is not enough, because two
fits of nearly the same grid differ by a few centimeters and the
drawing would flicker.

**Approach.** Cells are sorted into wall, free and unknown, and groups
of wall cells too small to be a wall are removed. The centers of the
remaining wall cells are *Wall Points*. One *Direction* is found for the
whole room, the rotation at which the Wall Points line up best with the
two axes, and the points are turned into that *Rotated Frame*. There,
Lines are taken greedily: the fullest row of points, split at gaps as
wide as a doorway, then the next, first along one axis and then along
the other. A Line from the previous grid replaces a new one that matches
it, unless a wall cell changed under it. Ends that nearly meet a
crossing Line are moved onto it. The Direction is held once enough wall
has been seen, and picked again only when the map has turned.

**Inputs and outputs.** The input is a sequence of Occupancy Grids from
the mapper, one every few seconds while the map changes. The output,
one per grid, is a Floor Plan: the free-or-unknown grid, the Lines as
segments in map coordinates, the Wall Cells the Lines use, the Clutter,
and the angle by which a drawing is turned to square the room up. The
map display consumes it.

## The stages

```mermaid
flowchart LR
  G[Occupancy Grid] --> A[Cleaning]
  A -->|Wall Points| B[Direction Finding]
  B -->|Direction| C[Line Fitting]
  A -->|Wall Points| C
  C -->|Lines, used mask| D[Holding]
  D -->|Lines| E[Corner Closing]
  E -->|Lines| F[Packing]
  A -->|Class Grid| F
  F --> P[Floor Plan]
  E -.->|Lines, Cell Keys of this grid| D
```

The dotted arrow is the memory from one grid to the next.

| Stage | Inputs | Outputs | Assumes about its inputs |
|---|---|---|---|
| Cleaning | one Occupancy Grid | the Class Grid; the Wall Points | the grid's own axes are those of the map (no rotation of the grid); a wall is at least 4 touching cells |
| Direction Finding | the Wall Points; the Direction held so far | the Direction | the walls run in one direction and square to it; early grids hold too little wall to trust |
| Line Fitting | the Wall Points; the Direction | Lines in the Rotated Frame; a mask of the Wall Points they use | a wall is straight, at most 24 cm thick, and at least 0.30 m long between doorways |
| Holding | the new Lines; the previous Lines and Cell Keys | Lines, some replaced by their previous version | the grid's origin moves only by whole cells from one grid to the next; the Direction is unchanged |
| Corner Closing | the Lines | the same Lines with ends moved | two Lines that end within 0.30 m of crossing belong to one corner |
| Packing | the Lines; the Class Grid; the mask | the Floor Plan and its message | none |

The assumption that carries the most weight is the single Direction.
Every later stage works in the Rotated Frame and finds only what runs
along its two axes.

## Stage: Cleaning

### The idea

Sort each cell by its occupancy into wall, free or unknown. Remove
*Specks*, groups of touching wall cells too small to be a wall, and fill
unknown cells that free cells surround. The centers of the wall cells
that remain are the Wall Points every later stage works on.

### The data structures

The input, one Occupancy Grid (`OccupancyData`):

| Field | Kind | Unit | Holds |
|---|---|---|---|
| `width`, `height` | two scalars | cells | the size of the grid |
| `resolution_m` | scalar | m | the side of a cell |
| `origin_xy_m` | pair | m | the map coordinates of the outer corner of the cell at row 0, column 0 |
| `cells` | list of `width` · `height` integers | percent | the occupancy of each cell, row by row, row 0 at the lowest y. −1 means the cell has never been seen |

The intermediates:

| Field | Kind | Unit | Holds |
|---|---|---|---|
| `grid` | array (`height`, `width`) | none | the *Class Grid*: each cell `UNKNOWN` (0), `FREE` (1) or `WALL` (2) |
| `points` | array (N, 2) | m | the Wall Points: the center (x, y) of each `WALL` cell, in map coordinates. Empty when the grid has no wall |

Real values, the last grid of `viz01`: 140 by 252 cells of 0.05 m, origin
(−5.029, −9.220). Its `cells` hold only three values: −1 (24,081 cells),
0 (10,228) and 100 (971). Cleaning removes 56 wall cells as Specks,
leaving 915 Wall Points, and fills 185 unknown cells.

### The algorithms

**CLASSIFY.** Sort the cells into three classes (`floor_plan.py:102`).

- **In:** *occupancy*, one Occupancy Grid
- **Out:** *grid*, the Class Grid

1. **if** the length of *occupancy.cells* ≠ *width* · *height* **then**
   fail
2. *values* ← *occupancy.cells* as (*height*, *width*) rows
3. *grid* ← `UNKNOWN` everywhere
4. set *grid* to `FREE` where 0 ≤ *values* < 25
5. set *grid* to `WALL` where *values* > 65

A cell from 25 to 65 percent stays `UNKNOWN`, like one never seen.

**REMOVE-WALL-SPECKS.** Turn small groups of wall cells into free
(`floor_plan.py:134`).

- **In, out:** *grid*, the Class Grid, changed in place

1. **for each** group of `WALL` cells that touch, corners included
   (connected-component labeling, 8 neighbors), as *blob*, **do**
   1. **if** *blob* has fewer than 4 cells **then** set its cells to
      `FREE`

**FILL-SINGLE-HOLES.** Free the unknown cells that free cells surround
(`floor_plan.py:145`).

- **In, out:** *grid*, the Class Grid, changed in place

1. *free_neighbours* ← for each cell, the number of `FREE` cells among
   the four that share a side with it; a cell beyond the edge counts as
   `UNKNOWN`
2. set *grid* to `FREE` where it is `UNKNOWN` and *free_neighbours* ≥ 3

All cells are judged on the grid as it was before any was filled, so
filling one hole cannot fill the next.

**WALL-POINTS.** The centers of the wall cells (`floor_plan.py:157`).

- **In:** *grid*; *occupancy*, for its origin and resolution
- **Out:** *points*, (N, 2) m, map coordinates

1. **for each** `WALL` cell of *grid*, at row *row* and column *col*,
   **do**
   1. append (*origin_x* + (*col* + 0.5) · *resolution*,
      *origin_y* + (*row* + 0.5) · *resolution*) to *points*

### Tunable constants

| Tunable constant | Value | How it was chosen |
|---|---|---|
| `FREE_BELOW_PCT` | 25 percent | not recorded |
| `WALL_ABOVE_PCT` | 65 percent | not recorded |
| `MIN_WALL_BLOB_CELLS` | 4 cells | not recorded |
| free neighbors to fill a hole | 3 of 4 | not recorded; it has no name in the code |

On `viz01` and `f22a` the two percent thresholds decide nothing: the
grids hold only −1, 0 and 100 (measured on those two recordings).

### What it gets wrong on its own

- **A thin physical object is removed as a Speck.** Anything that fills
  fewer than 4 touching cells, such as a narrow chair or table leg,
  becomes `FREE`, so it shows neither as wall nor as Clutter (read from
  the code).
- **A Speck becomes free even where nothing was seen to be free.** The
  cells are set to `FREE`, not `UNKNOWN`.
- **A wall seen only briefly is a Speck too.** The first grid of `viz01`
  has 109 wall cells, of which 42 are removed (measured).

## Stage: Direction Finding

### The idea

Rooms are mostly built square, so one angle from 0 to 90 degrees says
how the room lies on the map. Two estimates of it are used. The
*Pile-Up Score* of an angle turns the Wall Points back by that angle
and measures how sharply they collect into rows and columns. The edge
estimate reads the direction of the walls' edges instead.

The Pile-Up Score is tried at every whole degree while the room is
young. Once there is enough wall the Direction is *locked*: held from
grid to grid, so that the Lines stay where they are. A locked Direction
is checked against the edge estimate on every grid and replaced only
when the two disagree several grids in a row, which is what happens
when the mapper turns the whole map.

The Pile-Up Score alone is not used for that check. On a ragged map its
peak is not reliable: on the recording `low7` it chose 45 degrees
against the true 37 (recorded in the design notes; that recording is
not on the viewer machine and was not rechecked here).

### The data structures

The input is `points`, the Wall Points, and `resolution_m`. The stage
keeps this state from one grid to the next:

| Field | Kind | Unit | Holds |
|---|---|---|---|
| `angle_rad` | scalar | rad | the Direction, 0 to π/2: the counter-clockwise rotation of the room's axes from the map's. Missing until a grid has had 6 Wall Points |
| `is_direction_locked` | boolean | none | whether the Direction is held |
| `turned_map_count` | scalar | grids | how many grids in a row the edge estimate has disagreed with a locked Direction |

The *Rotated Frame* is the map turned clockwise by `angle_rad` about the
map's origin. In it the room's walls run along x and y.

Real values, the Pile-Up Score of the 915 Wall Points of `viz01`'s last
grid:

![Pile-Up Score against rotation for viz01](img/floor-plan-direction-viz01.png)

*The Pile-Up Score at each whole degree, for the last grid of `viz01`.
Blue: the score, 25,580 at its peak at 70 degrees and 14,536 at its
lowest, near 22 degrees. Orange: the Direction held since the ninth
grid, 71 degrees, where the score is 24,210. The edge estimate on this
grid is 69.9 degrees.*

### The algorithms

**PILE-UP-SCORE.** How sharply the points collect into rows and columns
when turned back by an angle (`wall_fit.py:68`).

- **In:** *points*, (N, 2) m; *angle_rad*, rad; *resolution_m*, m
- **Out:** *score*, a count; larger is sharper

1. *turned* ← *points* rotated clockwise by *angle_rad*
2. *score* ← 0
3. **for each** *axis* of x, y **do**
   1. *counts* ← the number of *turned* points in each strip
      *resolution_m* wide across that axis
   2. *score* ← *score* + the sum of *counts*²

Squaring is what rewards concentration: 10 points in one strip score
100, the same 10 spread over two strips score 50.

**MAIN-DIRECTION.** The whole degree with the highest score
(`wall_fit.py:79`).

- **In:** *points*, (N, 2) m; *resolution_m*, m
- **Out:** the best angle, rad, 0 to π/2

1. **for each** *degrees* of 0, 1, …, 89 **do**
   1. *score* ← PILE-UP-SCORE(*points*, *degrees* as rad, *resolution_m*)
2. **return** the angle with the largest *score*, the smallest such
   angle on a tie

**EDGE-DIRECTION.** The Direction from the walls' edges, then refined
(`wall_fit.py:90`).

- **In:** *points*, (N, 2) m; *resolution_m*, m
- **Out:** an angle, rad, 0 to π/2

1. *mask* ← a grid of *resolution_m* cells covering *points*, with a
   margin of 0.5 m on the low side of each axis and about 2 cells on the
   high side, 1 in each cell that holds a point and 0 elsewhere
2. blur *mask* 3 times, each time averaging every cell with its two
   neighbors along the rows and then along the columns; at an edge the
   neighbor is the cell at the opposite edge
3. *grad_x*, *grad_y* ← the slope of *mask* along x and along y at each
   cell
4. *weight* ← √(*grad_x*² + *grad_y*²)
5. *fourfold* ← the sum over all cells of *weight* · e^(4i·θ), where θ
   is the direction of (*grad_x*, *grad_y*)
6. *coarse_rad* ← (the angle of *fourfold*) / 4, taken modulo π/2
7. *candidates* ← *coarse_rad* − 3°, *coarse_rad* − 2.75°, …,
   *coarse_rad* + 3°
8. **return** the candidate with the largest PILE-UP-SCORE, modulo π/2

Multiplying θ by 4 makes all four sides of a square room agree. For a
room at 70 degrees the slopes point at 160 and 340 degrees on the two
faces of one wall, and at 70 and 250 degrees on the walls square to it;
four times each is 280 degrees modulo 360, and 280 / 4 = 70.

**TURN-DEG.** The angle between two Directions, a quarter turn counting
as none (`floor_plan.py:244`).

- **In:** *angle_a_rad*, *angle_b_rad*, rad
- **Out:** degrees, 0 to 45

1. **return** | ((*angle_a_rad* − *angle_b_rad* in degrees + 45)
   modulo 90) − 45 |

**PICK-DIRECTION.** Estimate the Direction until it is locked, then
replace it only if the map has turned (`floor_plan.py:210`). It runs
once per grid, only when the grid has 6 or more Wall Points.

- **In:** *points*, (N, 2) m, N ≥ 6; *resolution_m*, m
- **Out:** none; it updates *angle_rad*, *turned_map_count* and the
  previous *lines*

1. **if** not *is_direction_locked* **then**
   1. *angle_rad* ← MAIN-DIRECTION(*points*, *resolution_m*)
   2. **if** it differs from the *angle_rad* before **then** forget the
      previous *lines*
   3. **return**
2. *edge_rad* ← EDGE-DIRECTION(*points*, *resolution_m*)
3. **if** TURN-DEG(*edge_rad*, *angle_rad*) ≤ 5° **then**
   *turned_map_count* ← 0 and **return**
4. *turned_map_count* ← *turned_map_count* + 1
5. **if** *turned_map_count* ≥ 3 **then** *angle_rad* ← *edge_rad*,
   forget the previous *lines*, *turned_map_count* ← 0

The lock itself is set after Line Fitting, in UPDATE below: when the
grid has 200 or more Wall Points, or its new Lines add up to 3.0 m or
more. It is never released.

### Tunable constants

| Tunable constant | Value | How it was chosen |
|---|---|---|
| `ANGLE_STEP_DEG` | 1 degree | not recorded |
| `MIN_LOCK_WALL_CELLS` | 200 Wall Points | added after the Direction locked on a first grid of 6 wall cells and tilted every wall of the run; how the value was picked is not recorded |
| `MIN_LOCK_WALL_M` | 3.0 m of Lines | as above |
| `EDGE_BLUR_PASSES` | 3 | not recorded |
| `REFINE_SPAN_DEG`, `REFINE_STEP_DEG` | 3 degrees either way, in steps of 0.25 | not recorded |
| `TURN_DEG` | 5 degrees | fitted to two recordings: with 5 degrees and 3 grids, `low6` changes Direction once, where its map turned by about 8 degrees, and `low7` never (design notes) |
| `TURN_MAPS` | 3 grids in a row | as above |

### What it gets wrong on its own

- **One Direction for the whole map.** A wall at another angle is fitted
  as short stair-step Lines or left as Clutter (seen on `low6`, design
  notes).
- **A turn of up to 5 degrees is never followed.** On `viz01` the
  Direction locked at 71 degrees and stayed there, while the score peaks
  at 70 and the edge estimate reads 69.9 (measured). Over a 3 m wall, 1
  degree is 5 cm from end to end.
- **The lock is made on the Pile-Up Score**, the estimate that is not
  reliable on ragged maps. A wrong lock is corrected only after 3 more
  grids, and all Lines are refitted then, so the drawing jumps once.
- **A map that turns is drawn at the old Direction for 2 grids** before
  the third replaces it (read from the code).

## Stage: Line Fitting

### The idea

In the Rotated Frame a wall is a row or a column of points. Take the
fullest row, gather the points within a *Band* around it, and cut them
into *Runs* at every gap wider than a doorway. Each Run long enough to
be a wall becomes a Line, and its points are marked used. Repeat until
no row is full enough, then do the same for columns with the points
still unused.

### The data structures

The input is the Wall Points in the Rotated Frame. A **Line** (`Line`)
is the output:

| Field | Kind | Unit | Holds |
|---|---|---|---|
| `axis` | scalar, 0 or 1 | none | the coordinate the Line holds constant: 1 (`HORIZONTAL`) for a Line along x at one y, 0 (`VERTICAL`) for a Line along y at one x |
| `level` | scalar | m | the value of that coordinate, in the Rotated Frame |
| `start`, `end` | two scalars | m | where the Line begins and ends along the other coordinate, `start` ≤ `end` |

The other output:

| Field | Kind | Unit | Holds |
|---|---|---|---|
| `used` | array (N,) of booleans | none | for each Wall Point, whether some Line took it |

Real values, the last grid of `viz01` at 71 degrees: 33 Lines, 20
horizontal and 13 vertical, 25.5 m in all; 781 of the 915 Wall Points
used. The first row taken: 42 points fall in the fullest strip, at
y = 4.55 m; the median of the points within 0.12 m of it gives `level`
4.553 m, and 87 points lie in the Band around that. They split into four
Runs:

| Run along x | Points | Length | Kept |
|---|---|---|---|
| −2.16 to −0.29 m | 53 | 1.87 m | yes |
| 0.02 to 0.34 m | 10 | 0.32 m | yes |
| 0.88 to 1.03 m | 5 | 0.15 m | no: too short, too few |
| 1.35 to 1.89 m | 19 | 0.54 m | yes |

### The algorithms

**FIT-LINES.** All the Lines of one grid (`wall_fit.py:160`).

- **In:** *points*, (N, 2) m, the Wall Points in the Rotated Frame;
  *resolution_m*, m
- **Out:** *lines*, a list of Line, horizontal ones first; *used*, (N,)

1. *used* ← false for every point
2. **if** N < 6 **then return** no Lines and *used*
3. *lines* ← TAKE-LINES(*points*, *used*, `HORIZONTAL`, *resolution_m*)
4. append TAKE-LINES(*points*, *used*, `VERTICAL`, *resolution_m*) to
   *lines*

**TAKE-LINES.** Greedy Lines that hold one coordinate constant
(`wall_fit.py:129`).

- **In:** *points*, (N, 2) m; *used*, (N,), updated in place; *axis*, 0
  or 1; *resolution_m*, m
- **Out:** *lines*, a list of Line with that *axis*

1. *along* ← the other coordinate, 1 − *axis*
2. *tried* ← false for every point
3. **repeat**
   1. *free* ← the points neither *used* nor *tried*
   2. **if** *free* has fewer than 6 points **then return** *lines*
   3. count the *free* points by their *axis* coordinate rounded to the
      nearest multiple of *resolution_m*
   4. **if** the largest count is under 6 **then return** *lines*
   5. *centre* ← the coordinate with the largest count
   6. *level* ← the median *axis* coordinate of the *free* points within
      0.12 m of *centre*
   7. *band* ← the *free* points within 0.12 m of *level*
   8. mark *band* as *tried*
   9. **for each** (*start*, *end*, *members*) of
      RUNS-ALONG(the *along* coordinates of *band*) **do**
      1. **if** *end* − *start* ≥ 0.30 m and *members* has 6 or more
         points **then** append Line(*axis*, *level*, *start*, *end*) to
         *lines* and mark *members* as *used*

A Band whose Runs are too short is only *tried*, not *used*: its points
are skipped for the rest of this pass and remain for the other axis.

**RUNS-ALONG.** Cut positions along a line into Runs at wide gaps
(`wall_fit.py:116`).

- **In:** *values*, (M,) m, positions along the Line
- **Out:** a list of (*start*, *end*, the points in the Run), in order
  along the Line

1. sort *values*
2. cut the sorted list between two neighbors more than 0.30 m apart
3. **return** each piece with its first and last value

### Tunable constants

| Tunable constant | Value | How it was chosen |
|---|---|---|
| `LINE_BAND_M` | 0.12 m either side of a Line | not recorded; carried over from the prototype |
| `MIN_LINE_POINTS` | 6 points | not recorded; carried over from the prototype |
| `MIN_SEGMENT_M` | 0.30 m | not recorded; carried over from the prototype |
| `MAX_GAP_M` | 0.30 m | from the design: a gap over 0.3 m is a doorway and stays open |

### What it gets wrong on its own

- **The first pass takes the corners.** Horizontal Lines are taken
  first, and a Band 0.24 m wide reaches into the ends of the vertical
  walls that meet it. Those points are then missing from the vertical
  Lines, which start up to 0.12 m late; Corner Closing is what joins
  them (inferred from the method).
- **Two parallel walls within 0.12 m of each other become one Line** at
  the median of both (read from the code).
- **A wall in short sections is fitted badly.** In a made-up zigzag,
  sections of 0.5 m give 3 Lines of 4, and sections of 0.3 m or less
  give a diagonal across the corners (design notes).
- **A row of furniture is a wall.** Anything that fills a row for 0.30 m
  with 6 cells becomes a Line; the method has no notion of what a wall
  is.

## Stage: Holding

### The idea

A fresh fit of a slightly different grid moves every Line by a little.
So each new Line is compared with the previous grid's Lines. If one
matches it and no wall cell has changed under that previous Line, the
previous Line is used again, ends and all. A wall that the mapper did
not touch therefore stays exactly where it was drawn.

### The data structures

The inputs are the new `lines` from Line Fitting and the state kept from
the previous grid:

| Field | Kind | Unit | Holds |
|---|---|---|---|
| `lines` (previous) | list of Line | m | the Lines of the previous grid, as they left Corner Closing. Empty on the first grid and after the Direction changes |
| `wall_keys` | set of integer pairs | cells | the *Cell Keys* of the previous grid's Wall Points |

A **Cell Key** is a Wall Point's coordinates divided by the resolution
and rounded down: the cell it falls in on a grid anchored at the map's
origin, not at the Occupancy Grid's own.

The intermediate:

| Field | Kind | Unit | Holds |
|---|---|---|---|
| `changed` | array (K, 2) | m | the centers, in the Rotated Frame, of the cells that are wall in exactly one of the two grids. Empty when nothing changed |

Real values from `viz01`: from the twelfth grid to the thirteenth, 62
Cell Keys changed out of 641 and 9 of 27 Lines were held. Between two
identical grids all Lines are held.

### The algorithms

**KEEP-STEADY.** Replace each new Line by its previous match where the
cells under it held (`floor_plan.py:226`).

- **In:** *lines*, the new Lines; *keys*, the Cell Keys of this grid;
  *resolution_m*, m
- **Out:** *steady*, a list of Line of the same length and order

1. **if** there are no previous *lines* **then return** *lines*
2. *changed* ← the Cell Keys in exactly one of *wall_keys* and *keys*,
   each turned into its cell center and into the Rotated Frame
3. *unused* ← the previous *lines*
4. **for each** *line* of *lines* **do**
   1. *previous* ← the first of *unused* for which
      IS-MATCH(*previous*, *line*)
   2. **if** there is none, or IS-DISTURBED(*previous*, *changed*),
      **then** append *line* to *steady*
   3. **otherwise** remove *previous* from *unused* and append a copy of
      it to *steady*

**IS-MATCH.** Whether an old and a new Line are the same wall
(`floor_plan.py:249`).

- **In:** *old*, *new*, two Lines
- **Out:** true or false

1. **return** *old.axis* = *new.axis*, and |*old.level* − *new.level*|
   ≤ 0.12 m, and the two spans overlap: *old.start* ≤ *new.end* and
   *new.start* ≤ *old.end*

**IS-DISTURBED.** Whether a changed cell lies in a Line's footprint
(`floor_plan.py:258`).

- **In:** *line*, a Line; *changed*, (K, 2) m, Rotated Frame
- **Out:** true or false

1. **return** whether any of *changed* is within 0.12 m of *line.level*
   across the Line and between *line.start* − 0.30 m and
   *line.end* + 0.30 m along it

A previous Line that no new Line matches is dropped; a new Line with no
match is taken as fitted.

### Tunable constants

This stage has none of its own. It uses `LINE_BAND_M` (0.12 m) for the
match and for the footprint's width, and `MAX_GAP_M` (0.30 m) for the
footprint's extra length.

### What it gets wrong on its own

- **Nothing is held when the grid's origin moves by part of a cell.**
  Every Wall Point then shifts by that amount, most Cell Keys change,
  and every Line counts as disturbed. On `viz01` the origin moved by
  13 mm between the ninth and tenth grids: 397 Cell Keys changed out of
  444, and no Line was held. Of the 17 grids of `viz01` and `f22a` that
  differ from the one before and have previous Lines, the origin moved
  on 8, and on 7 of those no Line was held; one of the 7 also changed
  Direction (measured).
- **A held Line can lie beside its wall.** It keeps its old `level` and
  ends while new cells up to 0.12 m beyond its footprint have appeared
  (read from the code).
- **Nothing is held across a change of Direction**: the previous Lines
  are in another Rotated Frame and are dropped.

## Stage: Corner Closing

### The idea

Two walls that meet rarely have Lines that meet: one stops a cell or
two short, or runs a little past. Wherever a horizontal and a vertical
Line come within reach of crossing, the end of each that is near the
other is moved onto it.

### The data structures

The input and output are the Lines, in the Rotated Frame; `start` and
`end` are changed in place. A Line's *span* is from `start` to `end`.

Real values, `viz01`'s last grid: the row Line of the previous stage,
fitted from −2.16 m, starts at −2.184 m after closing, the `level` of
the vertical Line it meets.

### The algorithms

**SNAP-CORNERS.** Move nearby ends onto crossing Lines
(`wall_fit.py:170`).

- **In, out:** *lines*, a list of Line, changed in place

1. **for each** horizontal Line *across* **do**
   1. **for each** vertical Line *upright* **do**
      1. **if** *across.level* lies in the span of *upright* widened by
         0.30 m at each end, and *upright.level* lies in the span of
         *across* widened by 0.30 m at each end, **then**
         1. SNAP-END(*across*, *upright.level*)
         2. SNAP-END(*upright*, *across.level*)

**SNAP-END.** Move the ends of one Line that are near a value onto it
(`wall_fit.py:52`).

- **In:** a Line, changed in place; *value*, m, a position along it

1. **if** |*start* − *value*| ≤ 0.30 m **then** *start* ← *value*
2. **if** |*end* − *value*| ≤ 0.30 m **then** *end* ← *value*

### Tunable constants

| Tunable constant | Value | How it was chosen |
|---|---|---|
| `CORNER_SNAP_M` | 0.30 m | not recorded; carried over from the prototype |

### What it gets wrong on its own

- **An opening up to 0.30 m wide next to a corner is closed** (read
  from the code).
- **A Line is moved every time the stage runs.** A held Line passes
  through this stage again on each grid, so its ends can move even when
  Holding kept it (read from the code).

## Stage: Packing

### The idea

Turn the Lines back into map coordinates, split the Wall Points into
those a Line used and the rest, and reduce the Class Grid to free or
unknown. The angle sent for drawing is the smallest turn that squares
the room, not the Direction itself.

### The data structures

A **Floor Plan** (`FloorPlan`) is the output:

| Field | Kind | Unit | Holds |
|---|---|---|---|
| `floor` | array (`height`, `width`) of bytes | none | 1 where the Class Grid is `FREE` or `WALL`, 0 where it is `UNKNOWN` |
| `walls` | list of [x1, y1, x2, y2] | m | one segment per Line, in map coordinates, rounded to 1 mm. Empty when there is no Direction yet |
| `wall_cells_xy_m` | array (M, 2) | m | the *Wall Cells*: the Wall Points that the new fit's Lines used |
| `clutter_xy_m` | array (N − M, 2) | m | the *Clutter*: every other Wall Point |
| `origin_xy_m`, `resolution_m` | pair and scalar | m | those of the Occupancy Grid |
| `angle_rad` | scalar | rad | the Direction, 0 to π/2; 0.0 while there is none |

The message made from it carries the same fields, with `floor` as
base64 text of its bytes, row by row, the points rounded to 1 mm, and
`angle_rad` replaced by the view angle below.

Real values, `viz01`'s last grid: `floor` has 11,384 cells at 1 and
23,896 at 0; 33 segments; 781 Wall Cells; 134 Clutter points; Direction
71 degrees, sent as −0.3316 rad (−19 degrees). The longest Line,
`axis` 0, `level` 2.132, `start` −0.930, `end` 1.904, becomes the
segment [1.573, 1.713, −1.107, 2.636], 2.83 m long.

![The Floor Plan of viz01's last grid](img/floor-plan-viz01.png)

*The Floor Plan of the last grid of `viz01`, upper part, in map
coordinates with x to the right and y up. White: `floor` cells at 1;
gray: cells at 0. Dark squares: Wall Cells. Orange squares: Clutter.
Blue: the 33 Lines. Red ring: the map's origin. The room lies at 71
degrees, so its long walls run 19 degrees clockwise from the map's x
axis; a display turns the picture by +19 degrees to square it.*

### The algorithms

**UPDATE.** One Occupancy Grid in, one Floor Plan out
(`floor_plan.py:182`).

- **In:** *occupancy*, one Occupancy Grid
- **Out:** a Floor Plan

1. *grid* ← CLASSIFY(*occupancy*); REMOVE-WALL-SPECKS(*grid*);
   FILL-SINGLE-HOLES(*grid*)
2. *points* ← WALL-POINTS(*grid*, *occupancy*)
3. **if** *points* has 6 or more **then** PICK-DIRECTION(*points*,
   *resolution*)
4. *lines* ← none; *used* ← false for every point
5. **if** there is an *angle_rad* **then**
   1. *lines*, *used* ← FIT-LINES(*points* turned clockwise by
      *angle_rad*, *resolution*)
   2. *fitted_m* ← the sum of *end* − *start* over *lines*
   3. **if** *points* has 200 or more, or *fitted_m* ≥ 3.0 m, **then**
      *is_direction_locked* ← true
6. *keys* ← the Cell Keys of *points*
7. *lines* ← KEEP-STEADY(*lines*, *keys*, *resolution*)
8. SNAP-CORNERS(*lines*)
9. remember *lines* and *keys* for the next grid
10. **return** a Floor Plan with *floor* from *grid*, *walls* ←
    TO-SEGMENT of each of *lines*, *wall_cells_xy_m* ← the *used*
    points, *clutter_xy_m* ← the others

**TO-SEGMENT.** A Line as a segment in map coordinates
(`wall_fit.py:183`).

- **In:** *line*, a Line; *angle_rad*, the Direction
- **Out:** [x1, y1, x2, y2], m, rounded to 1 mm

1. *ends* ← the two end points of *line* in the Rotated Frame:
   (*start*, *level*) and (*end*, *level*) if it is horizontal,
   (*level*, *start*) and (*level*, *end*) if vertical
2. **return** *ends* rotated counter-clockwise by *angle_rad*

**VIEW-ANGLE-RAD.** The smallest turn that squares the room
(`page_messages.py:105`).

- **In:** *wall_angle_rad*, the Direction, 0 to π/2
- **Out:** an angle from −π/4 to π/4

1. **if** *wall_angle_rad* > π/4 **then return** *wall_angle_rad* − π/2
2. **return** *wall_angle_rad*

A room at 71 degrees is squared as well by turning the drawing 19
degrees one way as 71 the other; the smaller turn keeps the picture
close to how the map lies.

### Tunable constants

None.

### What it gets wrong on its own

- **Wall Cells follow the new fit, Lines may be held ones.** `used`
  comes from Line Fitting, before Holding, so a Wall Cell can lie under
  a Line that was replaced by its previous version at a slightly
  different `level` (read from the code).
- **A wall cell is free in `floor`.** The grid alone no longer says
  where the walls are; the Wall Cells and Clutter do.

## Where it lives

| Stage | File | Function or class |
|---|---|---|
| Cleaning | `dome_viz/floor_plan.py` | `OccupancyData`, `classify`, `wall_blob`, `remove_wall_specks`, `fill_single_holes`, `wall_points` |
| Direction Finding | `dome_viz/wall_fit.py` | `rotate`, `pile_up_score`, `main_direction`, `edge_direction` |
| Direction Finding | `dome_viz/floor_plan.py` | `FloorPlanner.pick_direction`, `turn_deg` |
| Line Fitting | `dome_viz/wall_fit.py` | `Line`, `fit_lines`, `take_lines`, `runs_along` |
| Holding | `dome_viz/floor_plan.py` | `cell_keys`, `FloorPlanner.keep_steady`, `is_match`, `is_disturbed` |
| Corner Closing | `dome_viz/wall_fit.py` | `snap_corners`, `Line.snap_end`, `Line.spans` |
| Packing | `dome_viz/floor_plan.py` | `FloorPlan`, `FloorPlanner.update` |
| Packing | `dome_viz/wall_fit.py` | `to_segment` |
| Packing | `dome_viz/page_messages.py` | `view_angle_rad`, `floor_plan_message` |

Checked against commit `45631d4`.
