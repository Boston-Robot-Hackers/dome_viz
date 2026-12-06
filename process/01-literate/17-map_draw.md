---
version: "1.1"
generated: "2026-12-06"
---

# map_draw.js: painting the map

`app.js` (chapter 07) knows what the robot has said and where the viewer is looking. This file turns that into pixels: the floor, grid, walls, laser, trail and robot, all on one `<canvas>`.

It holds no robot state. Every repaint reads `world` and `state` afresh, so a drawing can't drift from the data. The one thing it keeps is the floor raster, a *cache*.

## The floor raster: the one expensive thing

The free space comes as one byte per cell, at 5 cm per cell. Drawing it as squares would look like a spreadsheet. Instead the page builds a **smooth, anti-aliased shape** once per map into an offscreen canvas, then just scales that image on every repaint.

```mermaid
flowchart LR
    B[base64 bytes] --> F[decodeFloor<br/>flip rows]
    F --> BL[boxBlur<br/>3 passes]
    BL --> M[maskLayer<br/>bilinear + smoothstep]
    M --> C[source-in fill<br/>--floor colour]
    C --> R[(raster)]
    R -->|drawImage, every frame| CV[canvas]
```

### Blur, then threshold

This is a classic way to *round corners and close pinholes* in a binary mask:

1. **`boxBlur`** averages each cell with its neighbours, first horizontally and then vertically. Three passes of a box blur come close to a Gaussian blur (the central limit theorem at work), and each pass is linear in the number of cells.
2. **`maskLayer`** resamples the blurred field at `px` pixels per cell, with *bilinear interpolation* between the four nearest cells.
3. It then applies a **soft threshold**: values below `threshold - edge` are transparent, values above `threshold + edge` are opaque, and the band between uses *smoothstep*, `t² (3 − 2t)`, which gives an anti-aliased edge with no visible ramp.

A single unknown cell inside free space blurs to roughly 0.6, still above the 0.42 threshold, so it disappears. A real doorway is several cells wide and survives.

The alpha mask is then coloured in one step with `globalCompositeOperation = "source-in"`, which paints the floor colour only where the mask is opaque. Separating the mask from the colour is what makes a theme change cheap.

### Bounding the cost

```javascript
px = Math.max(PX_MIN, Math.min(PX_MAX, Math.floor(RASTER_SIDE_MAX / Math.max(w, h))));
```

`maskLayer` costs about `w·h·px²` operations. At 8 px per cell, a 600-cell map would make a 4800 px raster, which is a visible stall in the browser. **`px` is therefore chosen per map so the longer side never exceeds 2048 px**, dropping to as little as 2 px per cell for very large maps. The image is scaled to the zoom with `drawImage` anyway, so a smaller raster only costs sharpness at extreme zoom.

### When it is rebuilt

```javascript
if (world.plan && (rasterPlan !== world.plan || rasterTheme !== themeKey())) {
  buildRaster();
}
```

Two triggers only: a new `floor_plan`, or a change of theme. Each `floor_plan` makes a new `world.plan` object, so comparing identity is enough, and `app.js` needs to know nothing about the raster. `themeKey` concatenates the current `--floor` and `--wall` colours. **Comparing the colours themselves**, rather than listening for a "theme changed" event, also catches a change made in the browser's dev tools, and avoids the bug in checklist step 8, where the floor kept the old theme's colour.

## Drawing: back to front

`draw` itself follows the *painter's algorithm*, back to front:

1. Size the canvas for `devicePixelRatio`, so lines stay sharp on a Retina screen, then set the transform so the code can work in CSS pixels.
2. Draw the floor raster, if a map has arrived.
3. Draw the grid, walls and clutter (map only), the origin, the laser and the trail.
4. Call `viz.onDrawRoute()`, so nav.js can draw Nav2's path and goal over the trail and under the robot.
5. Draw the robot.
6. Draw the scale bar, which is a DOM element and not canvas.
7. Call `viz.onDraw()`, so panels.js can move its markers to match.

**The canvas draws as soon as there is a robot or a map.** Before the first map only the floor and walls are missing: the robot, trail and laser show from the first odometry, placed in `odom`. The first robot pose with no map turns Follow on, so the robot is not off-screen; the first map still frames the view once.

### Things that adapt to the zoom

Several pieces choose a "nice" value from a fixed list, based on the current scale:

- **Grid step**: the first of 0.5, 1, 2, 5 or 10 m that makes cells at least 46 px apart.
- **Scale bar**: the first of 25 cm up to 10 m that is at least 66 px wide. Its width and label are always set together, which was checklist step 5.
- **Line widths** take a floor in pixels and otherwise follow the scale, so walls stay visible zoomed out but don't turn into slabs zoomed in. Walls are `max(1 px, 2 cm)` in light steel blue (`--wall`), set by eye after the first, near-black 7 cm version read as too heavy.

### What the rotation touched

Most drawing goes through `toScreen` and turns for free. Four things here had their own idea of "up" and needed the turn added:

- **The floor raster** is an axis-aligned image, so it is drawn under `ctx.rotate(-viewRot())` about its top-left corner.
- **The grid** draws map-x and map-y lines across the bounds of all four screen corners, and labels each where it crosses the top or left edge, found by walking along that edge in map coordinates.
- **The origin arrows** point along the turned x and y axes.
- **The robot** rotates by its yaw plus the view's turn.

Clutter and wall-cell squares are left screen-aligned: at a few pixels across, turning them would cost a `ctx.rotate` per square for no visible gain.

### The robot, to scale

`drawRobot` draws DOME seen from above, using measurements from dome2's URDF: the 0.30 m plate, the drive wheels, the caster, the lidar and the camera bar, plus a chevron for the heading.

- `ctx.translate` and `ctx.rotate(-robot.yaw)` put the drawing in the robot's own frame. The yaw is negated because canvas angles turn clockwise.
- **`s = Math.max(state.scale, 30 / 0.30)`** keeps it to scale when zoomed in, but never smaller than about 30 px, so it never shrinks to a dot.
- **When offline**, the accent colour turns grey and the glow is dropped, so a stale robot is obviously stale.

### The trail and laser

- **The trail** fades from 12 % opacity at its oldest point to 57 % at its newest, which shows the direction of travel without arrows. It has **its own colour, `--trail`** (magenta: `#c0267a` light, `#f06aa8` dark), not the robot's teal. Teal is shared by the robot, the planned route, the laser and the graphs, and a teal trail ran into the dashed route wherever the robot was retracing its path. The Key's trail swatch uses the same token, so the two cannot disagree.
- **The laser** draws all its rays as one path at 22 % opacity, then the hit points at 60 %. The rays were made a little darker during TF01.7. It is not drawn when offline, because an old scan would claim walls the robot can no longer see.

## Observations

1. **`css()` is called dozens of times per frame.** Each call runs `getComputedStyle`; `drawRobot` alone makes several. Caching the colours until `themeKey` changes would remove that from every frame.
2. **The trail is stroked one segment at a time**, up to 2000 `stroke()` calls per repaint, because every segment has its own opacity. About ten opacity bands, one path each, would look the same and cost far less on long runs.
3. **The raster is built on the main thread**, so a large new map can delay a frame. A worker would avoid that, at the cost of more moving parts.
4. **Follow moves the view centre inside `draw`**, the one place where painting changes state. It belongs in `app.js`'s `robot` handler.
