// map_draw.js — paints the map canvas: floor, grid, walls, laser, frontiers, costmap, trail, robot.
//
// The expensive part of drawing is the floor raster, so it is built once per
// map into an offscreen canvas and only rebuilt when a new `floor_plan`
// arrives or the theme changes. Everything else is cheap vector work.
//
// Loaded after app.js, which owns the view transform and decides when to
// repaint; this file supplies its `drawMap` hook, then asks for a first paint.
(() => {
  const viz = window.domeViz;
  const { world, state, ctx, canvas, stage, toScreen, toWorld, viewRot } = viz;
  const css = (name) =>
    getComputedStyle(document.documentElement).getPropertyValue(name).trim();

  // ---- floor raster -------------------------------------------------------
  // Blur the known-space mask, resample it at `px` pixels per cell with bilinear
  // interpolation and a soft threshold: edges come out rounded and
  // anti-aliased, and single-cell holes close up.
  // `px` is chosen per map so a big room can't turn this into a long stall:
  // the raster never exceeds RASTER_SIDE_MAX on its longer side.
  const PX_MAX = 8, PX_MIN = 2, RASTER_SIDE_MAX = 2048;
  const SMOOTH = { passes: 3, threshold: 0.42, edge: 0.05 };
  let px = PX_MAX, raster = null, rasterPlan = null, rasterTheme = "";
  const themeKey = () => css("--floor") + css("--wall");

  function boxBlur(src, w, h, passes) {
    let a = Float32Array.from(src), b = new Float32Array(w * h);
    for (let p = 0; p < passes; p++) {
      for (let y = 0; y < h; y++) for (let x = 0; x < w; x++) {
        const i = y * w + x;
        b[i] = (a[i] + (x > 0 ? a[i - 1] : 0) + (x < w - 1 ? a[i + 1] : 0)) / 3;
      }
      for (let y = 0; y < h; y++) for (let x = 0; x < w; x++) {
        const i = y * w + x;
        a[i] = (b[i] + (y > 0 ? b[i - w] : 0) + (y < h - 1 ? b[i + w] : 0)) / 3;
      }
    }
    return a;
  }

  function maskLayer(field, w, h, color) {
    const W = w * px, H = h * px;
    const layer = document.createElement("canvas");
    layer.width = W; layer.height = H;
    const lc = layer.getContext("2d");
    const img = lc.createImageData(W, H), pixels = img.data;
    const lo = SMOOTH.threshold - SMOOTH.edge, span = 2 * SMOOTH.edge;
    for (let oy = 0; oy < H; oy++) {
      const fy = Math.min(h - 1, Math.max(0, (oy + .5) / px - .5));
      const y0 = Math.floor(fy), y1 = Math.min(h - 1, y0 + 1), ty = fy - y0;
      for (let ox = 0; ox < W; ox++) {
        const fx = Math.min(w - 1, Math.max(0, (ox + .5) / px - .5));
        const x0 = Math.floor(fx), x1 = Math.min(w - 1, x0 + 1), tx = fx - x0;
        const top = field[y0 * w + x0] * (1 - tx) + field[y0 * w + x1] * tx;
        const bot = field[y1 * w + x0] * (1 - tx) + field[y1 * w + x1] * tx;
        let t = ((top * (1 - ty) + bot * ty) - lo) / span;
        t = t <= 0 ? 0 : t >= 1 ? 1 : t * t * (3 - 2 * t);
        pixels[(oy * W + ox) * 4 + 3] = 255 * t;
      }
    }
    lc.putImageData(img, 0, 0);
    lc.globalCompositeOperation = "source-in";
    lc.fillStyle = color; lc.fillRect(0, 0, W, H);
    return layer;
  }

  function buildRaster() {
    const plan = world.plan;
    const { width: w, height: h } = plan;
    px = Math.max(PX_MIN, Math.min(PX_MAX, Math.floor(RASTER_SIDE_MAX / Math.max(w, h))));
    const off = document.createElement("canvas");
    off.width = w * px; off.height = h * px;
    const blurred = boxBlur(plan.field, w, h, SMOOTH.passes);
    off.getContext("2d").drawImage(maskLayer(blurred, w, h, css("--floor")), 0, 0);
    raster = off;
    rasterPlan = plan;
    rasterTheme = themeKey();
  }

  // ---- drawing ------------------------------------------------------------
  function draw() {
    const dpr = window.devicePixelRatio || 1;
    const w = stage.clientWidth, h = stage.clientHeight;
    if (canvas.width !== Math.round(w * dpr) || canvas.height !== Math.round(h * dpr)) {
      canvas.width = Math.round(w * dpr);
      canvas.height = Math.round(h * dpr);
    }
    if (world.plan && (rasterPlan !== world.plan || rasterTheme !== themeKey())) {
      buildRaster();
    }
    if (state.follow && world.robot) { state.cx = world.robot.x; state.cy = world.robot.y; }
    ctx.setTransform(dpr, 0, 0, dpr, 0, 0);
    ctx.clearRect(0, 0, w, h);
    // Before the first map only the floor and walls are missing: the robot,
    // trail and laser show from the first odometry (TF01.16).
    document.getElementById("empty").hidden = Boolean(world.plan || world.robot);
    if (world.plan) {
      const plan = world.plan;
      const [left, top] = toScreen(plan.origin[0], plan.origin[1] + plan.height * plan.resolution_m);
      const size = plan.resolution_m * state.scale;
      ctx.imageSmoothingEnabled = true;
      ctx.globalAlpha = isOffline() ? .55 : 1;
      ctx.save(); ctx.translate(left, top); ctx.rotate(-viewRot());
      ctx.drawImage(raster, 0, 0, plan.width * size, plan.height * size);
      ctx.restore();
      ctx.globalAlpha = 1;
    }
    if (world.plan || world.robot) {
      drawGrid();
      if (world.plan) drawWalls();
      drawOrigin(); drawLaser(); drawFrontiers(); viz.onDrawCostmap(); drawTrail(); viz.onDrawFound(); viz.onDrawRoute(); drawRobot();
    }
    drawScale();
    viz.onDraw();
  }

  const isOffline = () => state.robotState === "not_connected";

  function gridStep() {
    return [0.5, 1, 2, 5, 10].find((s) => s * state.scale >= 46) ?? 10;
  }

  // Grid lines are map x and y, so they turn with the view; labels sit where
  // each line crosses the top or left edge.
  function drawGrid() {
    const w = stage.clientWidth, h = stage.clientHeight, step = gridStep();
    const corners = [toWorld(0, 0), toWorld(w, 0), toWorld(0, h), toWorld(w, h)];
    const xs = corners.map((p) => p[0]), ys = corners.map((p) => p[1]);
    const [x0, x1] = [Math.min(...xs), Math.max(...xs)];
    const [y0, y1] = [Math.min(...ys), Math.max(...ys)];
    const ticks = (lo, hi) => {
      const values = [];
      for (let v = Math.ceil(lo / step) * step; v <= hi; v += step) values.push(v);
      return values;
    };
    const line = (a, b) => {
      const [ax, ay] = toScreen(...a), [bx, by] = toScreen(...b);
      ctx.moveTo(ax, ay); ctx.lineTo(bx, by);
    };
    ctx.lineWidth = 1; ctx.strokeStyle = css("--grid");
    ctx.beginPath();
    for (const x of ticks(x0, x1)) line([x, y0], [x, y1]);
    for (const y of ticks(y0, y1)) line([x0, y], [x1, y]);
    ctx.stroke();
    ctx.fillStyle = css("--muted");
    ctx.font = `500 10px ${css("--font-data")}`;
    const label = (v) => `${Number(v.toFixed(1))}`;
    const [topA, topB] = [toWorld(0, 10), toWorld(w, 10)];
    ctx.textAlign = "center"; ctx.textBaseline = "top";
    for (const x of ticks(x0, x1)) {
      const t = (x - topA[0]) / (topB[0] - topA[0]);
      if (Math.abs(x) > 1e-9 && t >= 0 && t <= 1) ctx.fillText(label(x), t * w, 4);
    }
    const [leftA, leftB] = [toWorld(4, 0), toWorld(4, h)];
    ctx.textAlign = "left"; ctx.textBaseline = "middle";
    for (const y of ticks(y0, y1)) {
      const t = (y - leftA[1]) / (leftB[1] - leftA[1]);
      if (Math.abs(y) > 1e-9 && t >= 0 && t <= 1) ctx.fillText(label(y), 4, t * h);
    }
    ctx.lineWidth = 1.5; ctx.strokeStyle = css("--axis"); ctx.globalAlpha = .55;
    ctx.beginPath(); line([x0, 0], [x1, 0]); line([0, y0], [0, y1]); ctx.stroke();
    ctx.globalAlpha = 1;
  }

  function drawOrigin() {
    const [ox, oy] = toScreen(0, 0), len = 34;
    const arrow = (dx, dy, text) => {
      ctx.strokeStyle = css("--axis"); ctx.fillStyle = css("--axis"); ctx.lineWidth = 2.5;
      ctx.beginPath(); ctx.moveTo(ox, oy); ctx.lineTo(ox + dx * len, oy + dy * len); ctx.stroke();
      const tx = ox + dx * (len + 2), ty = oy + dy * (len + 2);
      ctx.beginPath();
      ctx.moveTo(tx, ty);
      ctx.lineTo(tx - dx * 8 - dy * 4.5, ty - dy * 8 + dx * 4.5);
      ctx.lineTo(tx - dx * 8 + dy * 4.5, ty - dy * 8 - dx * 4.5);
      ctx.closePath(); ctx.fill();
      ctx.font = `600 11px ${css("--font-data")}`;
      ctx.textAlign = "center"; ctx.textBaseline = "middle";
      ctx.fillText(text, ox + dx * (len + 14), oy + dy * (len + 14));
    };
    const rot = viewRot(), c = Math.cos(rot), s = Math.sin(rot);
    arrow(c, -s, "x");
    arrow(-s, -c, "y");
    ctx.fillStyle = css("--surface"); ctx.strokeStyle = css("--fg"); ctx.lineWidth = 2;
    ctx.beginPath(); ctx.arc(ox, oy, 5, 0, Math.PI * 2); ctx.fill(); ctx.stroke();
    ctx.font = `600 11px ${css("--font-data")}`; ctx.fillStyle = css("--fg");
    ctx.textAlign = "right"; ctx.textBaseline = "top";
    ctx.fillText("0, 0", ox - 8, oy + 7);
  }

  function drawCells(points, color, side) {
    ctx.fillStyle = color;
    for (const [x, y] of points) {
      const [sx, sy] = toScreen(x, y);
      ctx.fillRect(sx - side / 2, sy - side / 2, side, side);
    }
  }

  // Clutter in grey, wall points in ink, then the fitted lines over the points
  // as a 4 cm see-through yellow marker (F18). In the light theme the marker multiplies, so
  // the points show through it.
  function drawWalls() {
    const plan = world.plan;
    const cell = plan.resolution_m * state.scale;
    ctx.globalAlpha = isOffline() ? .55 : 1;
    drawCells(plan.clutter, css("--clutter"), Math.max(1.5, cell * .5));
    drawCells(plan.wall_cells, css("--wall-point"), Math.max(2, cell * .75));
    if (!state.showWallLines) { ctx.globalAlpha = 1; return; }
    ctx.save();
    ctx.globalCompositeOperation = css("--wall-blend") === "multiply" ? "multiply" : "source-over";
    ctx.strokeStyle = css("--wall"); ctx.lineCap = "round";
    ctx.lineWidth = Math.max(2, .04 * state.scale);
    ctx.beginPath();
    for (const [x1, y1, x2, y2] of plan.walls) {
      const [a, b] = toScreen(x1, y1), [c, d] = toScreen(x2, y2);
      ctx.moveTo(a, b); ctx.lineTo(c, d);
    }
    ctx.stroke();
    ctx.restore();
    ctx.globalAlpha = 1;
  }

  function drawLaser() {
    const laser = world.laser;
    if (!state.showLaser || isOffline() || !laser?.hits.length) return;
    const color = css("--robot");
    const [lx, ly] = toScreen(laser.origin[0], laser.origin[1]);
    ctx.strokeStyle = color; ctx.lineWidth = 1; ctx.globalAlpha = .22;
    ctx.beginPath();
    for (const [x, y] of laser.hits) {
      const [sx, sy] = toScreen(x, y);
      ctx.moveTo(lx, ly); ctx.lineTo(sx, sy);
    }
    ctx.stroke();
    ctx.fillStyle = color; ctx.globalAlpha = .6;
    const r = Math.max(1.6, .02 * state.scale);
    ctx.beginPath();
    for (const [x, y] of laser.hits) {
      const [sx, sy] = toScreen(x, y);
      ctx.moveTo(sx + r, sy); ctx.arc(sx, sy, r, 0, Math.PI * 2);
    }
    ctx.fill(); ctx.globalAlpha = 1;
  }

  // The explorer's frontier cells, solid like RViz's, so they read at a glance (F08).
  function drawFrontiers() {
    const side = Math.max(2, .05 * state.scale);
    ctx.fillStyle = css("--frontier");
    for (const [x, y] of world.frontiers) {
      const [sx, sy] = toScreen(x, y);
      ctx.fillRect(sx - side / 2, sy - side / 2, side, side);
    }
  }

  function drawTrail() {
    const points = world.trail;
    const r = Math.max(1.5, .01 * state.scale);
    ctx.fillStyle = css("--trail");
    for (let i = 0; i < points.length; i++) {
      const [sx, sy] = toScreen(points[i][0], points[i][1]);
      ctx.globalAlpha = .35 + .55 * ((i + 1) / points.length);
      ctx.beginPath(); ctx.arc(sx, sy, r, 0, Math.PI * 2); ctx.fill();
    }
    ctx.globalAlpha = 1;
  }

  // Top view of DOME from dome2's URDF, in metres in base_footprint (x
  // forward, y left): 0.30 m round plate, drive wheels at x 0.10 y +-0.125,
  // caster at x -0.12, lidar at x -0.08, camera bar at the front. To scale,
  // but never smaller than ~30 px across.
  function drawRobot() {
    const robot = world.robot;
    if (!robot) return;
    const [sx, sy] = toScreen(robot.x, robot.y);
    const s = Math.max(state.scale, 30 / 0.30);
    const offline = isOffline();
    const accent = offline ? css("--muted") : css("--robot");
    const ink = css("--fg"), surface = css("--surface");
    const rrect = (cx, cy, len, wid, rad) => {
      ctx.beginPath();
      ctx.roundRect((cx - len / 2) * s, (-cy - wid / 2) * s, len * s, wid * s, rad * s);
    };
    ctx.save(); ctx.translate(sx, sy); ctx.rotate(-(robot.yaw + viewRot()));
    if (!offline) {
      ctx.fillStyle = accent; ctx.globalAlpha = .14;
      ctx.beginPath(); ctx.arc(0, 0, .25 * s, 0, Math.PI * 2); ctx.fill();
      ctx.globalAlpha = 1;
    }
    ctx.fillStyle = ink;                       // wheels, under the plate edge
    for (const side of [1, -1]) { rrect(.10, side * .128, .075, .028, .008); ctx.fill(); }
    ctx.fillStyle = surface; ctx.strokeStyle = accent;
    ctx.lineWidth = Math.max(2, .012 * s);
    ctx.beginPath(); ctx.arc(0, 0, .15 * s, 0, Math.PI * 2); ctx.fill(); ctx.stroke();
    ctx.strokeStyle = ink; ctx.lineWidth = Math.max(1, .006 * s);
    ctx.beginPath(); ctx.arc(-.12 * s, 0, .014 * s, 0, Math.PI * 2); ctx.stroke();
    ctx.fillStyle = ink;
    ctx.beginPath(); ctx.arc(-.08 * s, 0, .036 * s, 0, Math.PI * 2); ctx.fill();
    ctx.fillStyle = accent;
    ctx.beginPath(); ctx.arc(-.08 * s, 0, .013 * s, 0, Math.PI * 2); ctx.fill();
    ctx.fillStyle = ink; rrect(.125, 0, .022, .09, .004); ctx.fill();
    ctx.fillStyle = accent;
    ctx.beginPath(); ctx.arc(.137 * s, 0, .008 * s, 0, Math.PI * 2); ctx.fill();
    ctx.strokeStyle = accent; ctx.lineWidth = Math.max(2, .014 * s);
    ctx.lineCap = "round"; ctx.lineJoin = "round";
    ctx.beginPath();
    ctx.moveTo(0, -.035 * s); ctx.lineTo(.065 * s, 0); ctx.lineTo(0, .035 * s);
    ctx.stroke();
    ctx.restore();
  }

  function drawScale() {
    const metres = [0.25, 0.5, 1, 2, 5, 10].find((m) => m * state.scale >= 66) ?? 10;
    document.getElementById("scalebarBar").style.width = `${metres * state.scale}px`;
    document.getElementById("scalebarLabel").textContent =
      metres < 1 ? `${metres * 100} cm` : `${metres} m`;
  }

  viz.drawMap = draw;
  viz.requestDraw();
})();
