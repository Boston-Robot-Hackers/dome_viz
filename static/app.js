// app.js — the live map's state: websocket in, pan and zoom, when to repaint.
//
// Repaints are coalesced into one animation frame, so a burst of messages
// costs a single redraw.
//
// This file owns the view transform, the websocket and the map controls. The
// painting belongs to map_draw.js; the DOM panels (objects list, camera,
// status line, run graphs) and the object markers to panels.js; the Drive
// panel to teleop.js; Nav2's route to nav.js; the function lights to
// lights.js. All reach this file through the `window.domeViz` seam below.
(() => {
  const stage = document.getElementById("stage");
  const canvas = document.getElementById("map");
  const ctx = canvas.getContext("2d");

  const state = {
    scale: 80, cx: 0, cy: 0,       // px per metre, view centre in map metres
    follow: false, showLaser: true, showWallLines: true, selected: null, isSquared: true,
    isSocketOpen: false, robotState: "not_connected", isTeleopOn: false, teleopSpeeds: undefined,
  };
  const world = {
    plan: null, robot: null, trail: [], trailMax: 2000, laser: null,
    targets: [], series: {}, runMax: 1800, status: null, nav: null, frontiers: [],
    localCostmap: null, discovered: [],
  };

  // The seam to the other scripts, which replace these hooks:
  // `drawMap` (map_draw.js) repaints the canvas; `onPanels` (something
  // changed, re-render), `onOpen` (the websocket has (re)connected) and
  // `onCameraFrame` are panels.js's, as is `onDraw`, run after every repaint
  // so markers follow pan and zoom; `onDrawRoute`
  // (nav.js) draws on the canvas between the trail and the robot;
  // `onDrawCostmap` (costmap.js) draws the blocked cells under the trail;
  // `onDrawFound` (found.js) draws the discovered objects over the trail.
  const api = {
    world, state, ctx, canvas, stage,
    drawMap: () => {},
    onPanels: () => {},
    onOpen: () => {},
    onDraw: () => {},
    onDrawRoute: () => {},
    onDrawCostmap: () => {},
    onDrawFound: () => {},
    onCameraFrame: () => {},
    send: (message) => socket?.readyState === WebSocket.OPEN
      && socket.send(JSON.stringify(message)),
  };
  window.domeViz = api;

  // ---- floor field --------------------------------------------------------
  // The message is in OccupancyGrid order, row 0 at the LOWEST y. Canvas rows
  // run downwards, so the rows are flipped here once and every drawing routine
  // below can then treat field row 0 as the top of the picture.
  function decodeFloor(plan) {
    const bytes = Uint8Array.from(atob(plan.floor), (ch) => ch.charCodeAt(0));
    const { width: w, height: h } = plan;
    const field = new Float32Array(w * h);
    for (let row = 0; row < h; row++) {
      for (let col = 0; col < w; col++) {
        field[(h - 1 - row) * w + col] = bytes[row * w + col] ? 1 : 0;
      }
    }
    return field;
  }

  // ---- view transform -----------------------------------------------------
  // The view turns by -angle_rad when squared up, so the room's walls run
  // across and down the screen; map coordinates themselves never change.
  const viewRot = () => (state.isSquared && world.plan ? -world.plan.angle_rad : 0);
  const toScreen = (x, y) => {
    const rot = viewRot(), c = Math.cos(rot), s = Math.sin(rot);
    const dx = x - state.cx, dy = y - state.cy;
    return [
      stage.clientWidth / 2 + (dx * c - dy * s) * state.scale,
      stage.clientHeight / 2 - (dx * s + dy * c) * state.scale,
    ];
  };
  const toWorld = (sx, sy) => {
    const rot = viewRot(), c = Math.cos(rot), s = Math.sin(rot);
    const rx = (sx - stage.clientWidth / 2) / state.scale;
    const ry = -(sy - stage.clientHeight / 2) / state.scale;
    return [state.cx + rx * c + ry * s, state.cy - rx * s + ry * c];
  };
  const clampScale = (s) => Math.min(600, Math.max(15, s));

  function fit() {
    const plan = world.plan;
    if (!plan) return;
    const { width: w, height: h, resolution_m: res, origin } = plan;
    const rot = viewRot(), c = Math.cos(rot), s = Math.sin(rot);
    // The bounds are taken in the turned frame, as the screen will show them.
    let minX = Infinity, maxX = -Infinity, minY = Infinity, maxY = -Infinity;
    for (let row = 0; row < h; row++) for (let col = 0; col < w; col++) {
      if (!plan.field[row * w + col]) continue;
      const x = origin[0] + col * res, y = origin[1] + (h - 1 - row) * res;
      const u = x * c - y * s, v = x * s + y * c;
      minX = Math.min(minX, u); maxX = Math.max(maxX, u);
      minY = Math.min(minY, v); maxY = Math.max(maxY, v);
    }
    if (minX > maxX) return;                  // a map with no known cells yet
    const sw = stage.clientWidth, sh = stage.clientHeight;
    state.scale = clampScale(Math.min(
      (sw - 80) / Math.max(maxX - minX, res),
      (sh - 120) / Math.max(maxY - minY, res),
    ));
    const midU = (minX + maxX) / 2, midV = (minY + maxY) / 2;
    state.cx = midU * c + midV * s;
    state.cy = -midU * s + midV * c;
    setFollow(false);
  }

  // ---- repaints -----------------------------------------------------------
  const draw = () => api.drawMap();
  let isDrawPending = false;
  function requestDraw() {
    if (isDrawPending) return;
    isDrawPending = true;
    requestAnimationFrame(() => { isDrawPending = false; draw(); });
  }

  // ---- messages -----------------------------------------------------------
  const handlers = {
    floor_plan(message) {
      const isFirst = world.plan === null;
      world.plan = { ...message, field: decodeFloor(message) };
      if (isFirst) fit();
    },
    robot(message) {
      // With no map to frame yet, keep the robot in view until one arrives.
      if (!world.plan && !world.robot) setFollow(true);
      world.robot = message;
    },
    trail(message) {
      world.trailMax = message.max_points;
      world.trail = message.is_full ? message.points : world.trail.concat(message.points);
      if (world.trail.length > world.trailMax) {
        world.trail = world.trail.slice(world.trail.length - world.trailMax);
      }
    },
    laser(message) { world.laser = message; },
    frontiers(message) { world.frontiers = message.points; },
    targets(message) { world.targets = message.targets; },
    run(message) {
      world.runMax = message.max_points;
      for (const [name, points] of Object.entries(message.series)) {
        const kept = message.is_full ? [] : world.series[name] ?? [];
        const joined = kept.concat(points);
        world.series[name] = joined.length > world.runMax
          ? joined.slice(joined.length - world.runMax)
          : joined;
      }
    },
    status(message) {
      world.status = message;
      state.robotState = message.state;
    },
    teleop(message) {
      state.isTeleopOn = message.is_on;
      state.teleopSpeeds = message.speeds;
    },
  };

  let socket = null;

  function connect() {
    socket = new WebSocket(`ws://${location.host}/ws`);
    socket.binaryType = "arraybuffer";
    socket.addEventListener("open", () => {
      state.isSocketOpen = true;
      api.onOpen();
      api.onPanels();
    });
    socket.addEventListener("message", (event) => {
      if (typeof event.data !== "string") {
        api.onCameraFrame(event.data);
        return;
      }
      const message = JSON.parse(event.data);
      const handler = handlers[message.type];
      if (!handler) return;
      handler(message);
      api.onPanels(message.type);
      requestDraw();
    });
    socket.addEventListener("close", () => {
      state.isSocketOpen = false;
      api.onPanels();
      setTimeout(connect, 1000);
    });
  }

  // ---- pan, zoom, pinch and the buttons -----------------------------------
  const pointers = new Map();
  let pinchStart = null;
  let hasDragged = false;   // a drag ends in a click the map must ignore

  stage.addEventListener("pointerdown", (event) => {
    if (event.target.closest(".controls")) return;
    stage.setPointerCapture(event.pointerId);
    if (!pointers.size) hasDragged = false;
    pointers.set(event.pointerId, [event.clientX, event.clientY]);
    stage.classList.add("dragging");
    if (pointers.size === 2) {
      const [a, b] = [...pointers.values()];
      pinchStart = { span: Math.hypot(a[0] - b[0], a[1] - b[1]), scale: state.scale };
    }
  });
  stage.addEventListener("pointermove", (event) => {
    if (!pointers.has(event.pointerId)) return;
    const previous = pointers.get(event.pointerId);
    pointers.set(event.pointerId, [event.clientX, event.clientY]);
    if (pointers.size === 2 && pinchStart) {
      const [a, b] = [...pointers.values()];
      const span = Math.hypot(a[0] - b[0], a[1] - b[1]);
      state.scale = clampScale(pinchStart.scale * span / pinchStart.span);
    } else {
      setFollow(false);
      hasDragged = true;
      const [ax, ay] = toWorld(previous[0], previous[1]);
      const [bx, by] = toWorld(event.clientX, event.clientY);
      state.cx -= bx - ax; state.cy -= by - ay;
    }
    requestDraw();
  });
  const endPointer = (event) => {
    pointers.delete(event.pointerId);
    if (pointers.size < 2) pinchStart = null;
    if (!pointers.size) stage.classList.remove("dragging");
  };
  stage.addEventListener("pointerup", endPointer);
  stage.addEventListener("pointercancel", endPointer);

  function zoomAt(factor, sx, sy) {
    const [wx, wy] = toWorld(sx, sy);
    state.scale = clampScale(state.scale * factor);
    if (!state.follow) {
      const [nx, ny] = toWorld(sx, sy);
      state.cx += wx - nx; state.cy += wy - ny;
    }
    requestDraw();
  }
  stage.addEventListener("wheel", (event) => {
    event.preventDefault();
    const box = stage.getBoundingClientRect();
    zoomAt(Math.exp(-event.deltaY * .0015), event.clientX - box.left, event.clientY - box.top);
  }, { passive: false });

  function setFollow(isOn) {
    state.follow = isOn;
    document.getElementById("follow").setAttribute("aria-pressed", isOn);
  }

  // Selecting an object never changes the zoom, and the map pans only when the
  // object is off-screen (layout.md).
  let panFrame = null;
  function bringIntoView(target) {
    const pad = 56, w = stage.clientWidth, h = stage.clientHeight;
    const [sx, sy] = toScreen(target.x, target.y);
    const dx = sx < pad ? sx - pad : sx > w - pad ? sx - (w - pad) : 0;
    const dy = sy < pad ? sy - pad : sy > h - pad ? sy - (h - pad) : 0;
    if (!dx && !dy) return;
    setFollow(false);
    const from = [state.cx, state.cy];
    const to = toWorld(w / 2 + dx, h / 2 + dy);
    if (window.matchMedia("(prefers-reduced-motion: reduce)").matches) {
      [state.cx, state.cy] = to;
      return;
    }
    const start = performance.now(), span = 350;
    cancelAnimationFrame(panFrame);
    const step = (now) => {
      const part = Math.min(1, (now - start) / span);
      const eased = 1 - (1 - part) ** 3;
      state.cx = from[0] + (to[0] - from[0]) * eased;
      state.cy = from[1] + (to[1] - from[1]) * eased;
      draw();
      if (part < 1) panFrame = requestAnimationFrame(step);
    };
    panFrame = requestAnimationFrame(step);
  }

  api.toScreen = toScreen;
  api.toWorld = toWorld;
  api.viewRot = viewRot;
  api.requestDraw = requestDraw;
  api.hasDragged = () => hasDragged;
  api.handlers = handlers;
  api.select = (id) => {
    state.selected = state.selected === id ? null : id;
    const target = world.targets.find((item) => item.id === state.selected);
    if (target) bringIntoView(target);
    api.onPanels("targets");
    requestDraw();
  };

  stage.addEventListener("click", (event) => {
    if (hasDragged) return;
    if (state.selected && !event.target.closest(".controls, .marker")) {
      api.select(state.selected);           // clicking empty map deselects
    }
  });

  const centre = () => [stage.clientWidth / 2, stage.clientHeight / 2];
  document.getElementById("zoomIn").onclick = () => zoomAt(1.3, ...centre());
  document.getElementById("zoomOut").onclick = () => zoomAt(1 / 1.3, ...centre());
  document.getElementById("fit").onclick = () => { fit(); requestDraw(); };
  document.getElementById("follow").onclick = () => { setFollow(!state.follow); requestDraw(); };
  document.getElementById("laser").onclick = (event) => {
    state.showLaser = !state.showLaser;
    event.currentTarget.setAttribute("aria-pressed", state.showLaser);
    requestDraw();
  };
  document.getElementById("wallLines").onclick = (event) => {
    state.showWallLines = !state.showWallLines;
    event.currentTarget.setAttribute("aria-pressed", state.showWallLines);
    requestDraw();
  };

  // A per-viewer preference, so browser storage; the view works without it.
  const squareButton = document.getElementById("square");
  try { state.isSquared = localStorage.getItem("domeViz.isSquared") !== "false"; } catch {}
  squareButton.setAttribute("aria-pressed", state.isSquared);
  squareButton.onclick = () => {
    state.isSquared = !state.isSquared;   // turns about the centre, so it stays put
    squareButton.setAttribute("aria-pressed", state.isSquared);
    try { localStorage.setItem("domeViz.isSquared", state.isSquared); } catch {}
    requestDraw();
  };

  window.addEventListener("resize", requestDraw);
  window.matchMedia("(prefers-color-scheme: dark)").addEventListener("change", requestDraw);

  connect();
})();
