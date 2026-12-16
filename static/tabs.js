// tabs.js — the sidebar's tabs: Run, Drive, Camera, Objects (F20).
//
// Commands sits above the tabs and shows on every one; each other panel names
// its tab in `data-tab`. One tab's panels show at a time, so the sidebar fits
// without scrolling. A tab whose panels are all hidden (Drive without teleop)
// loses its button, and the page falls back to Run while it is gone.
//
// The chosen tab is remembered across reloads. Switching tabs only changes
// what is shown: the camera keeps the state of its own switch.
//
// Loaded last, because it wraps the `onPanels` hook after every other script,
// and so sees each panel's `hidden` after they have set it.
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

  const hasPanels = (tab) =>
    panels.some((panel) => panel.dataset.tab === tab && !panel.hidden);

  const onPanels = viz.onPanels;
  let showing = null;

  function render() {
    const shown = hasPanels(chosen) ? chosen : FIRST_TAB;
    for (const button of buttons) {
      button.hidden = !hasPanels(button.dataset.tab);
      button.setAttribute("aria-selected", String(button.dataset.tab === shown));
    }
    for (const panel of panels) panel.classList.toggle("off-tab", panel.dataset.tab !== shown);
    // Graphs on a hidden tab have no width to draw at, so draw them on showing.
    if (shown === "run" && showing !== null && showing !== "run") onPanels("run");
    showing = shown;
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
