// costmap.js — the cells Nav2 treats as blocked near the robot (F12).
//
// The bridge sends one `local_costmap` message when the blocked cells change:
// their centres in map metres, the cell size, and the yaw the costmap's frame
// has in the map, so each cell is drawn as a square turned that way. Only
// blocked cells, no margins. An empty list (Nav2 stopped, or a new run) clears
// them.
//
// Off until the "Costmap" button is pressed, like the Laser button but the
// other way round. Drawn through `toScreen`, so pan, zoom and Square up apply,
// and hidden while the robot isn't connected.
//
// Loaded after app.js, whose `handlers` and `onDrawCostmap` hook it fills in.
(() => {
  const viz = window.domeViz;
  const { world, state, ctx, toScreen, viewRot } = viz;
  const css = (name) =>
    getComputedStyle(document.documentElement).getPropertyValue(name).trim();
  const button = document.getElementById("costmap");
  const CELL_OPACITY = .6;
  let isShown = false;

  viz.handlers.local_costmap = (message) => { world.localCostmap = message; };

  viz.onDrawCostmap = () => {
    const costmap = world.localCostmap;
    if (!isShown || state.robotState === "not_connected" || !costmap?.cells.length) return;
    const side = Math.max(2, costmap.resolution_m * state.scale);
    ctx.fillStyle = css("--bad");
    ctx.globalAlpha = CELL_OPACITY;
    for (const [x, y] of costmap.cells) {
      const [sx, sy] = toScreen(x, y);
      ctx.save();
      ctx.translate(sx, sy);
      ctx.rotate(-(costmap.yaw + viewRot()));
      ctx.fillRect(-side / 2, -side / 2, side, side);
      ctx.restore();
    }
    ctx.globalAlpha = 1;
  };

  button.onclick = () => {
    isShown = !isShown;
    button.setAttribute("aria-pressed", isShown);
    viz.requestDraw();
  };
})();
