---
system: "Stamped Transforms between the robot's frames, lidar Scans and the navigation Costmap Window go in; the robot's Pose, its Trail, the lidar's Hits and the Blocked Cells, all in map coordinates, come out"
version: 2
last_update: 2026-12-23
---

# Placing What the Robot Senses on the Map

*Version 2. Last updated 2026-12-23.*

## Abstract

A viewer of a map under construction has to draw the robot, the path it has
driven, what its lidar sees and what its planner treats as blocked, each at
the right place on that map. None of these arrives in map coordinates. Each
is given in a *Frame* (a coordinate system: of the map, of the wheel
odometry, of the robot, of the lidar), and the *Transforms* (the stamped
position and heading of one Frame in another) arrive separately, at their
own rates, later than the sensor data they place, and keep their last value
for ever after their source stops. Applying "the newest Transform" to
everything draws a robot that is no longer there, a path that swings off the
walls, and a scan that lags the robot.

**Approach.** Every Transform is judged by its own stamp: one older than
2 s counts as absent. Until the first map of a Run (one session of the
robot, delimited by another Mechanism) the odometry Frame stands in for the
map Frame, so the robot shows before mapping starts; after it, a missing
map correction hides the robot. The robot's *Pose* is the composition of
two Transforms, ten times a second. Each *Trail* point is fixed in map
coordinates when it is recorded and never moved again. A lidar *Scan* and a
*Costmap Window* are each placed by the Transform at their own stamp, and
wait for it if it has not arrived.

**Inputs and outputs.** The inputs are the Transforms the robot's mapping
and odometry produce, the lidar's Scans, and the navigation planner's
Costmap Window. The outputs are four records, which the map drawing
consumes: the robot's Pose, the Trail, the lidar's *Hits* and the *Blocked
Cells*, all in meters in the map Frame.

## The stages

```mermaid
flowchart LR
  T[Transforms] --> A[1 Fresh Transform]
  A --> B[2 Map Stand-In]
  B --> C[3 Robot Pose]
  C --> D[4 Trail]
  S[Scan] --> E[5 Scan placement]
  W[Costmap Window] --> F[6 Blocked Cells]
  B --> E
  B --> F
  C --> R((Pose))
  D --> TR((Trail))
  E --> H((Hits))
  F --> BC((Blocked Cells))
```

| Stage | Inputs | Outputs | Assumes about its inputs |
|---|---|---|---|
| 1 Fresh Transform | the Transform Store; two Frame names; a time | a Pose, or none | the reader's clock and the stamps come from the same clock; the robot moves on a flat floor |
| 2 Map Stand-In | stage 1; whether this Run has a map | a Pose in the map Frame, or none | the robot starts a Run at the map's origin, facing along its x axis |
| 3 Robot Pose | stage 1 and 2, every 0.1 s | the robot's Pose in the map Frame | the two Transforms it composes, read separately, are of nearly the same moment |
| 4 Trail | the robot's Pose in the odometry Frame and in the map Frame | the Trail, sent as a full copy and then as additions | odometry restarts at zero only when the robot's base restarts, and the robot stands still while it does |
| 5 Scan placement | one Scan; the lidar's Pose at the Scan's stamp | Hits in the map Frame | the lidar is mounted level; the Transform for the Scan's stamp arrives before the next Scan |
| 6 Blocked Cells | one Costmap Window; its Frame's Pose at its stamp | Blocked Cells in the map Frame | the Window's rows and columns run along the axes of its Frame |

The clock assumption of stage 1 carries the most weight: with a reader on
a different clock every Transform is stale, and nothing at all is placed.

## Stage 1: a Fresh Transform, or none

### The idea

The *Transform Store* keeps every Transform received and answers "where is
Frame *child* in Frame *parent* at time *when*", chaining and interpolating
as needed. It has no notion of "too old": it discards old entries only as
new ones arrive, so once a source stops, its last Transform is returned for
ever. This stage adds the missing rule. The answer's own stamp is compared
with the present, and an answer older than 2 s is treated as no answer.

A rejected design explains the rule. Without it, a robot that had been
switched off was drawn motionless at its last Pose and reported as live,
because each successful lookup counted as a sign of life.

### The data structures

A **Transform**, the input:

| Field | Kind | Unit | Holds |
|---|---|---|---|
| parent, child | two Frame names | none | the Frame the pose is given in, and the Frame it places |
| stamp | scalar | s | the moment the Transform describes, on the source's clock |
| translation | triple | m | the child's origin in the parent |
| rotation | quaternion | none | the child's orientation in the parent |

The Frames this Mechanism uses: `map` (fixed to the floor plan), `odom`
(where wheel odometry started; it drifts against `map`), `base_footprint`
(the *Robot Frame*: on the floor under the robot's center, x ahead), and
the Frames a Scan and a Costmap Window name themselves.

A **Pose** (`Pose2D`), the output of every lookup:

| Field | Kind | Unit | Holds |
|---|---|---|---|
| `x_m`, `y_m` | two scalars | m | the child's origin in the parent, on the floor |
| `yaw_rad` | scalar | rad | the child's heading in the parent, counterclockwise from the parent's x axis |

Real values from `viz01`, near its end: the correction `map` ← `odom` is
(0.637, −0.329, 0.181); the robot in `odom` is (−3.933, 1.885, 1.241).

### The algorithms

**LOOKUP.** The Pose of one Frame in another, or none when the Transform
Store has no fresh answer (`tf_poses.py:47`).

- **In:** *parent*, *child*, two Frame names
- **In:** *when*, a time, s; zero means "the newest moment at which every
  link between the two Frames is known"
- **Out:** a Pose, or none

1. *transform* ← the Transform Store's answer for *child* in *parent* at
   *when*
2. **if** the Store has no answer (a Frame unknown, or *when* later than
   its newest Transform) **then return** none
3. *age_s* ← the present time − the stamp of *transform*
4. **if** *age_s* > 2.0 s **then**
   1. **if** *age_s* > 3600 s and no warning has been given **then** warn
      once that the reader is probably on the wrong clock
   2. **return** none
5. **return** POSE2D-OF(*transform*)

**POSE2D-OF.** A Transform flattened to the floor (`robot_inputs.py:43`).

- **In:** *transform*, a translation and a rotation quaternion
  (*x*, *y*, *z*, *w*)
- **Out:** a Pose

1. *along* ← 2 · (*w* · *z* + *x* · *y*)
2. *across* ← 1 − 2 · (*y*² + *z*²)
3. **return** a Pose with *x_m*, *y_m* ← the translation's x and y, and
   *yaw_rad* ← the angle of the vector (*across*, *along*)

The height, roll and pitch are dropped: everything downstream is drawn on
a plan.

### Tunable constants

| Tunable constant | Value | How it was chosen |
|---|---|---|
| `TF_STALE_S`, the oldest Transform accepted | 2.0 s | read from the robot's configuration: the mapper publishes `map` ← `odom` every 0.05 s, so the limit is 40 periods and cannot reject a live Transform |
| `WRONG_CLOCK_S`, the age that earns the warning | 3600 s | a guess: far beyond any robot that merely stopped; it changes only what is logged |

### What it gets wrong on its own

- **A reader on the wrong clock places nothing.** A recording replayed to
  a reader on wall time carries stamps days old; every lookup is refused.
  The warning names the cause, but the result is an empty map (seen on a
  replay of `wed03`).
- **A stamp in the future is never stale.** *age_s* is then negative. In
  `viz01` the `map` ← `odom` Transforms carry stamps about 0.4 s ahead of
  their arrival (read from the recording for this explainer), so that link
  stays "fresh" about 0.4 s longer than the limit says.
- **A tilted Frame is flattened wrongly.** The yaw formula is exact only
  for a level Frame; a Frame mounted upside down would be mirrored
  (inferred from the method).

## Stage 2: the Map Stand-In

### The idea

Before mapping has started, nothing places `odom` in `map`, and a viewer
that waited for it would show nothing. Until the Run's first map arrives,
`odom` is therefore taken to coincide with `map`: the *Stand-In*. The
robot starts a Run at the map's origin, so the two Frames do coincide at
first; in `viz01` the first `map` ← `odom` Transform is exactly
(0, 0, 0).

Once a map of this Run has arrived, the Stand-In stops. A missing
`map` ← `odom` then means that mapping has died, and the robot is not
drawn at all, since an uncorrected position would be the wrong place.

### The data structures

| Field | Kind | Unit | Holds |
|---|---|---|---|
| `has_run_map` | boolean | none | whether a map has arrived in this Run; cleared when a new Run starts |

### The algorithms

**LOOKUP-IN-MAP.** The Pose of a Frame in `map`, with `odom` standing in
until a map exists (`bridge_node.py:259`).

- **In:** *child*, a Frame name; *when*, a time, as in LOOKUP
- **Out:** a Pose in `map`, or none

1. *pose* ← LOOKUP(`map`, *child*, *when*)
2. **if** *pose* is not none **then return** *pose*
3. **if** *has_run_map* **then return** none
4. **if** *child* is `odom` **then return** the Pose (0, 0, 0)
5. **return** LOOKUP(`odom`, *child*, *when*)

### Tunable constants

None.

### What it gets wrong on its own

- **A Run that does not start at the map's origin is drawn in the wrong
  place until its first map.** This happens when the robot's base keeps
  its odometry across Runs, or when the robot localizes on a saved map
  (inferred from the method).
- **Positions jump when the first map arrives**, if `map` ← `odom` is by
  then no longer the identity. Trail points recorded under the Stand-In
  stay where they were put.

## Stage 3: the robot's Pose

### The idea

The robot's Pose in `map` is not carried by any one Transform. Wheel
odometry gives the robot in `odom`, smoothly and often; mapping gives
`odom` in `map`, a correction that moves in steps as the map is refined.
Ten times a second both are read at their newest and composed.

### The data structures

The inputs are two Poses, `robot_in_odom` and `map_from_odom`. The output
is the **robot record**:

| Field | Kind | Unit | Holds |
|---|---|---|---|
| `x`, `y` | two scalars | m | the robot's position in `map`, rounded to the millimeter |
| `yaw` | scalar | rad | its heading in `map`, wrapped to between −π and π, rounded to 0.001 |

From the two `viz01` Poses above: `x` −3.572, `y` 0.815, `yaw` 1.422.

### The algorithms

**COMPOSE.** A Pose given in one Frame, expressed in the Frame above it
(`run_history.py:44`).

- **In:** *parent*, the Pose of Frame B in Frame A
- **In:** *child*, a Pose in Frame B
- **Out:** *child* as a Pose in Frame A

1. *cos*, *sin* ← the cosine and sine of *parent.yaw_rad*
2. **return** a Pose with
   - *x_m* ← *parent.x_m* + *cos* · *child.x_m* − *sin* · *child.y_m*
   - *y_m* ← *parent.y_m* + *sin* · *child.x_m* + *cos* · *child.y_m*
   - *yaw_rad* ← *parent.yaw_rad* + *child.yaw_rad*

**PUSH-POSE.** Every 0.1 s: place what is waiting, then the robot
(`bridge_node.py:364`). Only this Mechanism's steps are listed.

- **In:** nothing; it reads the Transform Store
- **Out:** the calls below

1. RESOLVE-SCAN() and RESOLVE-COSTMAP(), stages 5 and 6
2. *latest* ← the time zero
3. *robot_in_odom* ← LOOKUP(`odom`, `base_footprint`, *latest*)
4. *map_from_odom* ← LOOKUP(`map`, `odom`, *latest*)
5. **if** *map_from_odom* is none **then** *map_from_odom* ←
   LOOKUP-IN-MAP(`odom`, *latest*), the Stand-In
6. **if** *robot_in_odom* or *map_from_odom* is none **then** stop: no
   Pose this time
7. ON-POSE(*robot_in_odom*, *map_from_odom*)

**ON-POSE.** Record one Pose of the robot (`view_state.py:187`). Only this
Mechanism's steps are listed: the arrival is first recorded as a sign of
life, which belongs to another Mechanism.

- **In:** *robot_in_odom*, *map_from_odom*, two Poses
- **Out:** the robot record, and any Trail records

1. **if** HAS-BASE-RESTARTED(*robot_in_odom*) **then** replace the Trail
   with an empty one, and send its empty full copy
2. *robot* ← COMPOSE(*map_from_odom*, *robot_in_odom*)
3. send the robot record: *robot.x_m*, *robot.y_m*, and *robot.yaw_rad*
   wrapped to between −π and π
4. TRAIL.ADD(*robot*), stage 4

### Tunable constants

| Tunable constant | Value | How it was chosen |
|---|---|---|
| `POSE_PERIOD_S`, the time between Poses | 0.1 s | not recorded |

### What it gets wrong on its own

- **The two Transforms are of different moments.** Each is read at its
  own newest stamp. While the robot turns quickly, or in the instant the
  map correction steps, the composed Pose mixes an old correction with a
  new odometry Pose (inferred from the method; the largest single step of
  the correction in `viz01` is 0.35 m).
- **No Pose, no robot.** A refused lookup gives no record at all; the
  consumer keeps drawing the last Pose until another Mechanism declares
  the robot disconnected.

## Stage 4: the Trail

### The idea

The Trail is the path the robot has driven in this Run. Three rules shape
it.

**Thinned and capped.** A point is kept only when the robot has moved
5 cm from the last kept point, and only the newest 2,000 are held: about
100 m of path.

**Fixed in the map when recorded.** Each point is stored in `map`, placed
with the `map` ← `odom` of its own moment. The alternative, storing
odometry points and converting them all through the current correction,
is wrong: the correction is the mapper's running estimate of odometry
drift, valid for the present only. In `viz01` the correction goes from
(0, 0, 0) to (0.64, −0.33, 10.4°). Putting the Trail's 238 odometry points
through that last correction moves them by a median of 0.52 m and up to
0.78 m from where they were recorded: off the route, as the gray line in
the figure shows.

**Cleared when the base restarts.** When the robot's base restarts, its
odometry starts again from zero while mapping carries on. New points
would then be placed from wherever the correction puts the odometry
origin, joined to the old path by a false line (8.3 m long in the offline
test that led to the rule). A restart is recognized in `odom`, never in
`map`, because the map correction jumps on its own. Two conditions must
hold: the Pose moved more than 0.5 m between two consecutive Poses, and
it landed within 0.5 m of the odometry origin. The second is needed
because a stalled odometry filter or a dropped network link also makes the
next Pose far from the last, without a restart.

**A Viewer that joins late** (a consumer that starts receiving in the
middle of a Run) gets one full copy of the Trail, and from then on the
same additions as every other Viewer.

### The data structures

A **History** (`History`), the store behind the Trail:

| Field | Kind | Unit | Holds |
|---|---|---|---|
| `points` | list of pairs (x, y), at most 2,000 | m | the kept points in `map`, oldest first, rounded to the millimeter; adding to a full list drops the oldest |
| `min_step` | scalar | m | the least distance from the last kept point for a new one to be kept: 0.05 |
| `unsent_count` | scalar | count | how many of the newest points have not yet been sent as an addition |

`last_odom`, a Pose or none: the robot's previous Pose in `odom`, kept for
the restart test; none before the first Pose of a Run.

The output is the **Trail record**:

| Field | Kind | Unit | Holds |
|---|---|---|---|
| `is_full` | boolean | none | true: `points` replaces the consumer's Trail; false: `points` is appended to it |
| `max_points` | scalar | count | 2,000; the consumer drops its own oldest points past this |
| `points` | list of pairs (x, y) | m | points in `map`; empty in the full copy sent after a restart |

The first kept points of `viz01`: (0.0, 0.0), (−0.054, −0.001),
(−0.106, −0.002), (−0.156, −0.003). The whole Trail is 238 points along
14.8 m.

### The algorithms

**HAS-BASE-RESTARTED.** Whether odometry jumped back to its origin since
the last Pose (`view_state.py:205`).

- **In:** *robot_in_odom*, the robot's Pose in `odom`
- **Out:** true or false; *last_odom* is updated in every case

1. *last* ← *last_odom*; *last_odom* ← *robot_in_odom*
2. **if** *last* is none **then return** false
3. *new_xy* ← (*robot_in_odom.x_m*, *robot_in_odom.y_m*)
4. **return** true **if** both
   - the distance from (*last.x_m*, *last.y_m*) to *new_xy* > 0.5 m, a
     jump, and
   - the distance from the origin to *new_xy* ≤ 0.5 m, to the origin

**HISTORY.ADD.** Keep a point unless it is too close to the last
(`run_history.py:71`).

- **In:** *point*, a pair (x, y), m
- **Out:** nothing; *points* and *unsent_count* may change

1. **if** *points* is not empty and the distance from its last entry to
   *point* < 0.05 m **then** stop
2. append *point* to *points*, dropping the oldest entry if there are
   already 2,000
3. *unsent_count* ← the smaller of *unsent_count* + 1 and the length of
   *points*

**TRAIL.ADD.** Record a Pose; return the addition to send, if any
(`run_history.py:93`).

- **In:** *robot_in_map*, the robot's Pose in `map`
- **Out:** a Trail record with *is_full* false, or nothing

1. HISTORY.ADD((*robot_in_map.x_m*, *robot_in_map.y_m*), each rounded to
   0.001 m)
2. *new* ← the newest *unsent_count* entries of *points*;
   *unsent_count* ← 0
3. **if** *new* is not empty **then return** a Trail record holding *new*

**SNAPSHOT.** The full copy for a Viewer that has just joined
(`run_history.py:99`).

- **In:** nothing
- **Out:** a Trail record with *is_full* true

1. **return** a Trail record holding every entry of *points* except the
   newest *unsent_count*

The full copy is taken under the same mutual exclusion as ON-POSE, and
the Viewer receives every addition computed after it, so no point is
missing from both the copy and the additions.

![The Trail and one Scan on the map of viz01](img/placing-trail-and-scan-viz01.png)

*The last map of `viz01`, a 7.4-minute drive: dark cells are occupied,
white is free floor, gray-green is unknown. Pink: the Trail as recorded,
238 points, each fixed in the map at its own moment. Gray: the same 238
odometry points placed through the final map correction instead; they
leave the route by up to 0.78 m. Teal circle with a tick: the robot and
its heading, 441.5 s into the drive; the black dot is the lidar. Teal
dots: the 143 Hits of the Scan stamped at that moment, placed by the
lidar's Pose at the Scan's stamp; they fall on the walls. Drawn offline
from the recording with the package's own functions; the Transform
nearest each stamp is used, without interpolation.*

### Tunable constants

| Tunable constant | Value | How it was chosen |
|---|---|---|
| `TRAIL_STEP_M`, the spacing of kept points | 0.05 m | not recorded; it equals the map's cell size |
| `TRAIL_MAX_POINTS`, the most points held | 2,000 | not recorded; at 5 cm it is 100 m of path |
| `ODOM_JUMP_M`, the jump that suggests a restart | 0.5 m | chosen with the rule, not fitted to a run; a test holds that a 0.3 m step does not clear the Trail |
| `ODOM_ORIGIN_M`, how near the origin the jump must land | 0.5 m | reasoned: the robot stands still while its base is down, so the first Pose after a restart is at the origin to within a moment's drift |

### What it gets wrong on its own

- **A stall that ends near the origin clears the Trail wrongly**: a
  dropped link while the robot drives back to within 0.5 m of where its
  odometry started looks like a restart.
- **A restart within 0.5 m of the origin goes unnoticed**: there is no
  jump, and the Trail is kept. The new points are correct in that case
  only as far as the correction still fits.
- **Heading restarts at zero too.** After a restart, new points can run
  in a wrong direction until mapping corrects `map` ← `odom`.
- **Old points are never corrected.** When the mapper closes a loop and
  shifts the walls, the Trail recorded before it stays where it was and
  can lie off the redrawn walls. This is the price of the fixed-in-map
  rule.
- **A long Run forgets its start**: past 2,000 points the oldest are
  dropped.

## Stage 5: a Scan placed at its own stamp

### The idea

A Scan is a fan of distances measured from the lidar at one moment. Its
Hits belong where the lidar was at that moment, so the lidar's Pose is
looked up at the Scan's stamp, not at the newest time.

That stamp is usually ahead of the Transform Store. On `viz01` a Scan's
stamp is about 45 ms newer than the newest odometry Transform at the
moment the Scan arrives; a lookup made at once fails, and with that
design 24 of 647 Scans were placed. Waiting inside the lookup cannot
work, because Transforms are received by the same single thread of
control that would be waiting. The newest Scan is therefore held as
*pending* and tried again every 0.1 s; a newer Scan replaces it.

Placed Scans are then thinned twice: at most one every 0.2 s, and every
third ray of each.

### The data structures

A **Scan** (`ScanData`), the input, in the lidar's own Frame:

| Field | Kind | Unit | Holds |
|---|---|---|---|
| stamp | scalar | s | the moment of the Scan |
| Frame | Frame name | none | the lidar's Frame |
| `angle_min_rad` | scalar | rad | the direction of the first ray, from the lidar's x axis |
| `angle_increment_rad` | scalar | rad | the angle between consecutive rays |
| `range_min_m`, `range_max_m` | two scalars | m | the band of distances the lidar can report |
| `ranges_m` | list of scalars | m | one distance per ray; a ray with no return holds a value outside the band, or not a number |

In `viz01`: 455 rays from 0 rad in steps of 0.0138 rad, a band of 0.03 to
25 m, about 9 Scans a second. The Scan in the figure begins 5.005, no
return, 5.034, 3.460, 3.380 m, and has 418 rays in the band.

`pending_scan`, a Scan or none: the newest Scan not yet placed.
`laser_sent_s`, a scalar or none: when the last laser record was sent.

The output is the **laser record**:

| Field | Kind | Unit | Holds |
|---|---|---|---|
| `origin` | pair (x, y) | m | the lidar's position in `map`, rounded to the millimeter |
| `hits` | list of pairs (x, y) | m | one Hit per kept ray: where the ray ended, in `map` |

For the Scan in the figure: `origin` (−3.583, 0.736), 143 Hits, the first
at (1.367, −0.004).

### The algorithms

**RESOLVE-SCAN.** Send the pending Scan once its Transform exists
(`bridge_node.py:332`). It runs when a Scan arrives, which first replaces
*pending_scan*, and every 0.1 s.

- **In:** *pending_scan*
- **Out:** a call of ON-SCAN, or nothing

1. *scan* ← *pending_scan*; **if** none **then** stop
2. *lidar_in_map* ← LOOKUP-IN-MAP(the Frame of *scan*, the stamp of
   *scan*)
3. **if** *lidar_in_map* is none **then** stop; *scan* stays pending
4. *pending_scan* ← none
5. ON-SCAN(*lidar_in_map*, *scan*)

**ON-SCAN.** Turn a placed Scan into a laser record, at most five a
second (`view_state.py:216`). Only this
Mechanism's steps are listed: the arrival is first recorded as a sign of
life, which belongs to another Mechanism.

- **In:** *lidar_in_map*, a Pose; *scan*; *now_s*, the present time
- **Out:** a laser record, or nothing

1. *last_s* ← *laser_sent_s*
2. **if** *last_s* is not none and *now_s* − *last_s* < 0.2 s **then**
   stop; the Scan is discarded
3. *laser_sent_s* ← *now_s*
4. *origin* ← (*lidar_in_map.x_m*, *lidar_in_map.y_m*), rounded to 0.001 m
5. *hits* ← LASER-HITS(*lidar_in_map*, *scan*)
6. **return** a laser record of *origin* and *hits*

**LASER-HITS.** Every third valid ray as a point in `map`
(`page_messages.py:91`).

- **In:** *lidar_in_map*, a Pose; *scan*
- **Out:** *hits*, a list of pairs (x, y), m

1. **for each** *index* from 0 in steps of 3 over *scan.ranges_m* **do**
   1. *range_m* ← *scan.ranges_m*[*index*]
   2. **unless** *scan.range_min_m* ≤ *range_m* ≤ *scan.range_max_m*,
      skip the ray: no return
   3. *angle* ← *scan.angle_min_rad* + *index* · *scan.angle_increment_rad*
   4. *ray_end* ← the Pose (*range_m* · cos *angle*,
      *range_m* · sin *angle*, 0)
   5. *hit* ← COMPOSE(*lidar_in_map*, *ray_end*)
   6. append (*hit.x_m*, *hit.y_m*), rounded to 0.001 m, to *hits*

A worked ray, the first of the figure's Scan: *range_m* 5.005 at *angle*
0, from a lidar at (−3.583, 0.736) heading −0.148 rad, gives
−3.583 + 5.005 · cos(−0.148) = 1.367 and 0.736 + 5.005 · sin(−0.148) =
−0.004.

### Tunable constants

| Tunable constant | Value | How it was chosen |
|---|---|---|
| `LASER_PERIOD_S`, the least time between laser records | 0.2 s | from the design: at most about five a second |
| `LASER_RAY_STRIDE`, one ray kept in this many | 3 | not recorded |
| the retry period, `POSE_PERIOD_S` | 0.1 s | not recorded; with the wait in place the rays were confirmed by eye to keep up with the robot on `viz01` |

### What it gets wrong on its own

- **Hits lag by up to the retry period and the send period.** A Scan
  waits up to 0.1 s for its Transform, and a Scan arriving within 0.2 s
  of the last record is discarded, not held.
- **A Scan whose Transform never comes blocks nothing but is lost**: the
  next Scan replaces it. If no Scan can be placed (mapping dead after a
  first map), no laser record is sent and the consumer keeps the last.
- **All rays are placed at one Pose.** The lidar turns during a Scan
  while the robot moves; Hits taken early in the sweep are placed as
  though taken at the stamp (inferred from the method).
- **Thin objects fall between kept rays**: at 0.0138 rad a ray, every
  third ray is 4 cm apart at 1 m and 21 cm apart at 5 m.

## Stage 6: the Blocked Cells

### The idea

The navigation planner keeps a small grid around the robot, the *Costmap
Window* (3 m by 3 m in 5 cm cells), which follows the robot and is given
in `odom`. Only its *lethal* cells, those the planner will not enter, are
shown: the margins around them cover most of the Window. Each such cell's
center is placed in `map` by the Pose of the Window's Frame at the
Window's own stamp, waiting for that Transform as a Scan does. Placed so,
the cells stay put on the map while the robot moves and when the map
correction steps.

Nothing old stays: when no Window has been placed for 5 s, the cells are
cleared.

### The data structures

A **Costmap Window** (`OccupancyData`), the input:

| Field | Kind | Unit | Holds |
|---|---|---|---|
| stamp, Frame | scalar, Frame name | s, none | the moment and the Frame of the Window |
| `width`, `height` | two scalars | cells | the Window's size: 60 by 60 |
| `resolution_m` | scalar | m | the side of a cell: 0.05 |
| `origin_xy_m` | pair (x, y) | m | the corner of cell (row 0, column 0) in the Window's Frame |
| `cells` | list of `width` · `height` integers, row by row, row 0 at the lowest y | cost | 100 for a lethal cell; lower values for margins and free space; −1 for unknown |

The state (`LocalCostmap`):

| Field | Kind | Unit | Holds |
|---|---|---|---|
| `cells` | list of pairs (x, y) | m | the Blocked Cells' centers in `map`, rounded to the centimeter; empty when none or cleared |
| `yaw_rad` | scalar | rad | the heading of the Window's Frame in `map`, rounded to 0.001: the turn at which each cell is drawn as a square |
| `resolution_m` | scalar | m | the cell side of the last Window |
| `received_s` | scalar or none | s | when a Window was last placed |

The output, the **Blocked Cells record**, holds `cells`, `yaw` and
`resolution_m` as above. No recording at hand carries a Costmap Window,
so no real values are shown.

### The algorithms

**RESOLVE-COSTMAP.** Send the pending Window once its Transform exists
(`bridge_node.py:349`). It runs when a Window arrives, which first
replaces *pending_costmap*, and every 0.1 s.

- **In:** *pending_costmap*
- **Out:** a call of ON-COSTMAP, or nothing

1. *grid* ← *pending_costmap*; **if** none **then** stop
2. *map_from_costmap* ← LOOKUP-IN-MAP(the Frame of *grid*, the stamp of
   *grid*)
3. **if** *map_from_costmap* is none **then** stop; *grid* stays pending
4. *pending_costmap* ← none
5. ON-COSTMAP(*grid*, *map_from_costmap*)

**BLOCKED-CELLS-IN-MAP.** The centers of the lethal cells, in `map`
(`local_costmap.py:37`).

- **In:** *costmap*, a Costmap Window
- **In:** *map_from_costmap*, the Pose of its Frame in `map`
- **Out:** a list of pairs (x, y), m, rounded to 0.01 m

1. *rows*, *cols* ← the row and column of every cell of *costmap* whose
   cost = 100
2. *origin_x*, *origin_y* ← *costmap.origin_xy_m*
3. *local_x* ← *origin_x* + (*cols* + 0.5) · *costmap.resolution_m*
4. *local_y* ← *origin_y* + (*rows* + 0.5) · *costmap.resolution_m*
5. *cos*, *sin* ← the cosine and sine of *map_from_costmap.yaw_rad*
6. *map_x* ← *map_from_costmap.x_m* + *cos* · *local_x* − *sin* · *local_y*
7. *map_y* ← *map_from_costmap.y_m* + *sin* · *local_x* + *cos* · *local_y*
8. **return** the pairs (*map_x*, *map_y*)

**ON-COSTMAP.** Keep the latest Blocked Cells; report them only when they
changed (`local_costmap.py:59`).

- **In:** *costmap*; *map_from_costmap*; *now_s*, the present time
- **Out:** a Blocked Cells record, or nothing

1. *received_s* ← *now_s*
2. *cells* ← BLOCKED-CELLS-IN-MAP(*costmap*, *map_from_costmap*)
3. *yaw_rad* ← *map_from_costmap.yaw_rad*, rounded to 0.001
4. **if** *cells* and *yaw_rad* equal those held **then** stop
5. hold *cells*, *yaw_rad* and *costmap.resolution_m*; **return** the
   record

**TICK.** Once a second: clear cells that have gone stale
(`local_costmap.py:71`).

- **In:** *now_s*, the present time
- **Out:** an empty Blocked Cells record, or nothing

1. **if** *cells* is empty or *now_s* − *received_s* ≤ 5.0 s **then** stop
2. *cells* ← empty; **return** the record

### Tunable constants

| Tunable constant | Value | How it was chosen |
|---|---|---|
| `LETHAL_COST`, the cost shown | 100 | from the design: the look was settled as blocked cells only, without the margins |
| `STALE_S`, the time after which cells are cleared | 5.0 s | not recorded; the Window was measured arriving at 1.67 a second, so the limit is about 8 missed Windows |

### What it gets wrong on its own

- **A Window that cannot be placed counts as no Window.** `received_s`
  moves only when a Window is placed, so with the Transform missing the
  cells are cleared after 5 s even though Windows still arrive.
- **The Window's own rotation is ignored.** Only the position of its
  corner is read; a Window given turned within its Frame would be placed
  unturned (inferred from the method; the planner's Window is not
  turned).
- **Cells shift by up to half a centimeter** from rounding, and the same
  physical obstacle is reported anew each time the Window slides by a
  cell.

## Where it lives

| Stage | File | Function or class |
|---|---|---|
| 1 Fresh Transform | `dome_viz/tf_poses.py` | `TfPoses.lookup`, `TfPoses.warn_of_wrong_clock`, `TF_STALE_S`, `WRONG_CLOCK_S` |
| 1 Fresh Transform | `dome_viz/robot_inputs.py` | `pose2d_of`, `yaw_of`, `stamp_s` |
| 2 Map Stand-In | `dome_viz/bridge_node.py` | `BridgeNode.lookup_in_map` |
| 2 Map Stand-In | `dome_viz/view_state.py` | `ViewState.has_run_map` |
| 3 Robot Pose | `dome_viz/bridge_node.py` | `BridgeNode.push_pose`, `POSE_PERIOD_S` |
| 3 Robot Pose | `dome_viz/run_history.py` | `Pose2D`, `compose` |
| 3 Robot Pose | `dome_viz/view_state.py` | `ViewState.on_pose` |
| 4 Trail | `dome_viz/view_state.py` | `ViewState.has_base_restarted`, `ODOM_JUMP_M`, `ODOM_ORIGIN_M` |
| 4 Trail | `dome_viz/run_history.py` | `History`, `Trail`, `distance_step`, `TRAIL_STEP_M`, `TRAIL_MAX_POINTS` |
| 5 Scan placement | `dome_viz/bridge_node.py` | `BridgeNode.take_scan`, `BridgeNode.resolve_scan` |
| 5 Scan placement | `dome_viz/robot_inputs.py` | `scan_of` |
| 5 Scan placement | `dome_viz/view_state.py` | `ViewState.on_scan`, `LASER_PERIOD_S` |
| 5 Scan placement | `dome_viz/page_messages.py` | `ScanData`, `laser_hits`, `LASER_RAY_STRIDE` |
| 6 Blocked Cells | `dome_viz/bridge_node.py` | `BridgeNode.take_costmap`, `BridgeNode.resolve_costmap` |
| 6 Blocked Cells | `dome_viz/robot_inputs.py` | `occupancy_of` |
| 6 Blocked Cells | `dome_viz/floor_plan.py` | `OccupancyData` |
| 6 Blocked Cells | `dome_viz/local_costmap.py` | `blocked_cells_in_map`, `LocalCostmap`, `LETHAL_COST`, `STALE_S` |

Checked against commit `45631d4`.
