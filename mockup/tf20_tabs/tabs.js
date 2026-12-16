// TF20.0 mockup only: groups the real sidebar's panels into tabs.
(() => {
  const sidebar = document.getElementById("sidebar");
  const pick = (sel) => sidebar.querySelector(sel);
  const PANELS = {
        nav: [pick("#navPanel"), ["run"]],
    camera: [pick('[aria-label="Camera"]'), ["camera"]],
    run: [pick('[aria-label="This run"]'), ["run"]],
    objects: [pick('[aria-label="Objects found"]'), ["objects"]],
    key: [pick("details.key"), ["objects"]],
    drive: [pick("#drive"), ["drive"]],
  };
  const TABS = [["run", "Run"], ["drive", "Drive"], ["camera", "Camera"], ["objects", "Objects"]];
  const bar = document.createElement("div");
  bar.className = "mock-tabs";
  bar.innerHTML = TABS.map(([key, label]) => `<button data-tab="${key}">${label}${key === "run" ? '<span class="dot" title="A survey is running"></span>' : ""}</button>`).join("");
  const commands = pick("#commands");
  commands.after(bar);  // Commands stays above the tabs, on every tab
  function show(tab) {
    for (const [panel, tabs] of Object.values(PANELS)) panel.style.display = tabs.includes(tab) ? "" : "none";
    bar.querySelectorAll("button").forEach((b) => b.setAttribute("aria-selected", String(b.dataset.tab === tab)));
    if (tab === "objects") PANELS.key[0].open = true;
  }
  bar.onclick = (e) => { const b = e.target.closest("button"); if (b) show(b.dataset.tab); };
  if (window.MOCK_CAM) {
    const body = document.getElementById("cameraBody");
    body.innerHTML = '<div class="mock-cam">Camera picture, 512 × 512, drawn to the tab\'s width.<br>Placeholder: the simulator has no camera.</div>';
  }
  show(window.MOCK_TAB || "run");
})();
