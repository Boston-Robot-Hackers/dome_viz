// tabs.js — the right-hand sidebar's tabs: Run and Objects (F20).
//
// The live panel (Commands, the camera, Drive) sits left of the map, untabbed,
// so it is always in view. Each panel in the sidebar names its tab in
// `data-tab`; one tab's panels show at a time, so the sidebar fits without
// scrolling.
//
// The chosen tab is remembered across reloads. A saved tab that no longer
// exists (Camera or Drive, before the live panel) falls back to Run.
//
// Loaded last, because it wraps the `onPanels` hook after every other script.
(() => {
  const viz = window.domeViz;
  const sidebar = document.getElementById("sidebar");
  const buttons = [...document.querySelectorAll("#tabs [data-tab]")];
  const panels = [...sidebar.querySelectorAll(":scope > [data-tab]")];
  const STORAGE_KEY = "domeViz.tab";
  const FIRST_TAB = "run";
  const known = new Set(buttons.map((button) => button.dataset.tab));

  let chosen = FIRST_TAB;
  try {
    const saved = localStorage.getItem(STORAGE_KEY);
    if (known.has(saved)) chosen = saved;
  } catch {}

  const onPanels = viz.onPanels;
  let showing = null;

  function render() {
    for (const button of buttons) {
      button.setAttribute("aria-selected", String(button.dataset.tab === chosen));
    }
    for (const panel of panels) panel.classList.toggle("off-tab", panel.dataset.tab !== chosen);
    // Graphs on a hidden tab have no width to draw at, so draw them on showing.
    if (chosen === "run" && showing !== null && showing !== "run") onPanels("run");
    showing = chosen;
  }

  for (const button of buttons) {
    button.onclick = () => {
      chosen = button.dataset.tab;
      try { localStorage.setItem(STORAGE_KEY, chosen); } catch {}
      render();
    };
  }

  viz.onPanels = (what) => {
    onPanels(what);
    render();
  };
  render();
})();
