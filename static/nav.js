// nav.js — where Nav2 is taking the robot: its planned path and goal (F04).
//
// The bridge sends one `nav` message whenever something shown changes: the
// path (already thinned, in map metres), the goal (the path's last point),
// and progress. This file draws the route on the map and fills the
// Navigation panel at the top of the sidebar.
//
// On the map: a dashed line in the robot's colour, so it reads as the robot's
// own route, apart from the dotted fading trail of where it has been, and a
// small flag at the goal.
//
// In the panel, plain words: "Exploring", then "Heading to the goal · 2.3 m
// left", or "Arrived" / "Gave up" for a few seconds after a goal ends (the
// bridge clears it). No distance until the first plan. The panel is hidden
// while there is nothing to say.
//
// Drawn through `toScreen`, so pan, zoom and Square up apply. Hidden while
// the robot isn't connected: an old route is not where it is going now.
//
// Loaded after panels.js, whose `onPanels` hook it wraps, as teleop.js does;
// and after app.js, whose `handlers` and `onDrawRoute` it fills in.
(() => {
  const viz = window.domeViz;
  const { world, state, ctx, toScreen } = viz;
  const css = (name) =>
    getComputedStyle(document.documentElement).getPropertyValue(name).trim();
  const FLAG_POLE_PX = 22, FLAG_WIDTH_PX = 12, FLAG_HEIGHT_PX = 9;
  const OUTCOME_WORDING = { arrived: "Arrived", gave_up: "Gave up" };
  const panel = document.getElementById("navPanel");
  const body = document.getElementById("navBody");
  const isOffline = () => state.robotState === "not_connected";

  viz.handlers.nav = (message) => { world.nav = message; };

  function drawPath(path) {
    ctx.lineWidth = Math.max(1.5, .025 * state.scale);
    ctx.setLineDash([7, 6]);
    ctx.beginPath();
    path.forEach(([x, y], i) => {
      const [sx, sy] = toScreen(x, y);
      if (i === 0) ctx.moveTo(sx, sy); else ctx.lineTo(sx, sy);
    });
    ctx.stroke();
    ctx.setLineDash([]);
  }

  // Upright on screen whatever the view's rotation, like the object pins.
  function drawFlag([x, y]) {
    const [sx, sy] = toScreen(x, y);
    const top = sy - FLAG_POLE_PX;
    ctx.lineWidth = 2;
    ctx.beginPath(); ctx.moveTo(sx, sy); ctx.lineTo(sx, top); ctx.stroke();
    ctx.beginPath();
    ctx.moveTo(sx, top);
    ctx.lineTo(sx + FLAG_WIDTH_PX, top + FLAG_HEIGHT_PX / 2);
    ctx.lineTo(sx, top + FLAG_HEIGHT_PX);
    ctx.closePath(); ctx.fill();
    ctx.beginPath(); ctx.arc(sx, sy, 3, 0, 2 * Math.PI); ctx.fill();
  }

  viz.onDrawRoute = () => {
    const nav = world.nav;
    if (!nav?.is_active || !nav.goal || isOffline()) return;
    ctx.strokeStyle = ctx.fillStyle = css("--robot");
    ctx.lineCap = "round"; ctx.lineJoin = "round";
    drawPath(nav.path);
    drawFlag(nav.goal);
  };

  function goalLine(nav) {
    if (!nav.is_active) return OUTCOME_WORDING[nav.outcome] ?? null;
    const parts = ["Heading to the goal"];
    if (nav.distance_m !== null) parts.push(`${nav.distance_m.toFixed(1)} m left`);
    return parts.join(" · ");
  }

  function render() {
    const nav = world.nav;
    const lines = [];
    if (nav && !isOffline()) {
      if (nav.is_exploring) lines.push(["", "Exploring"]);
      const goal = goalLine(nav);
      if (goal) lines.push([nav.is_exploring ? "sub" : "", goal]);
    }
    panel.hidden = lines.length === 0;
    body.replaceChildren(...lines.map(([className, text]) => {
      const line = document.createElement("p");
      line.className = className;
      line.textContent = text;
      return line;
    }));
  }

  const onPanels = viz.onPanels;
  viz.onPanels = (what) => {
    onPanels(what);
    if (what === "nav" || what === "status" || what === undefined) render();
  };
  render();
})();
