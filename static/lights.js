// lights.js — the top bar's row of function lights (F05).
//
// The bridge sends a `lights` message whenever a light changes, and one in
// every snapshot: each light's state, `working`, `stopped` (worked earlier
// this run, not now) or `not_seen` (not this run, normal for a function not
// launched). This file draws one dot per light, green, red or grey, with a
// short name and a plain-words tooltip ("Lidar · stopped"). Below 760 px
// only the dots show (app.css). Hidden until the first message.
//
// Loaded after app.js, whose `handlers` it fills in, and after panels.js,
// whose `onPanels` hook it wraps, as nav.js does.
(() => {
  const viz = window.domeViz;
  const NAMES = {
    esp32: "ESP32", base: "Base", lidar: "Lidar", localized: "Localized",
    nav2: "Nav2", explore: "Explore", vision: "Vision",
    detection: "Detection", discovery: "Discovery", objects: "Objects", battery: "Battery",
  };
  const WORDING = {
    working: "working", stopped: "stopped", not_seen: "not seen this run",
  };
  const row = document.getElementById("lights");
  let states = null;

  viz.handlers.lights = (message) => { states = message.states; };

  function light([key, lightState]) {
    const item = document.createElement("span");
    item.className = "light";
    item.dataset.state = lightState;
    item.title = `${NAMES[key] ?? key} · ${WORDING[lightState] ?? lightState}`;
    const dot = document.createElement("span");
    dot.className = "dot";
    const name = document.createElement("span");
    name.className = "name";
    name.textContent = NAMES[key] ?? key;
    item.append(dot, name);
    return item;
  }

  function render() {
    row.hidden = states === null;
    if (states !== null) row.replaceChildren(...Object.entries(states).map(light));
  }

  const onPanels = viz.onPanels;
  viz.onPanels = (what) => {
    onPanels(what);
    if (what === "lights" || what === undefined) render();
  };
  render();
})();
