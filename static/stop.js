// stop.js — the master stop in the top bar (F06): Stop, Release, and Esc.
//
// The bridge says in a `master_stop` message whether the control exists
// (never on a replay) and what was last heard on `/stop`: "unknown", "on" or
// "off". The page draws only that. A click sends `stop` or `release` and waits
// to hear the result, so every page always shows the robot's real state.
//
// STOP is pressable in every state, unknown included. Esc stops from anywhere
// on the page; nothing on the keyboard releases.
//
// Loaded after panels.js, because it wraps the `onPanels` hook that panels.js
// installs on `window.domeViz`.
(() => {
  const viz = window.domeViz;
  const { state } = viz;
  const box = document.getElementById("mstopBox");
  const button = document.getElementById("mstop");
  const label = document.getElementById("mstopState");
  const topbar = document.querySelector(".topbar");
  const banner = document.getElementById("stopBanner");

  state.stop = { isOn: false, state: "unknown" };
  viz.handlers.master_stop = (message) => {
    state.stop = { isOn: message.is_on, state: message.state };
  };

  const isStopped = () => state.stop.state === "on";

  button.addEventListener("click", () => {
    viz.send({ type: isStopped() ? "release" : "stop" });
  });
  document.addEventListener("keydown", (event) => {
    if (event.key === "Escape" && state.stop.isOn) viz.send({ type: "stop" });
  });

  function render() {
    // Until the socket is open the page cannot know the state.
    const shown = state.stop.isOn && state.isSocketOpen;
    const stopState = shown ? state.stop.state : "unknown";
    const isOn = shown && stopState === "on";
    box.hidden = !state.stop.isOn;
    button.dataset.stop = stopState;
    button.innerHTML = isOn ? "Release" : '<span class="sq"></span>STOP';
    label.textContent = isOn ? "STOPPED" : stopState === "unknown" ? "stop state unknown" : "";
    label.classList.toggle("on", isOn);
    topbar.classList.toggle("stopped", isOn);
    viz.stage.classList.toggle("stopped", isOn);
    banner.hidden = !isOn;
  }

  const onPanels = viz.onPanels;
  viz.onPanels = (what) => {
    onPanels(what);
    if (what === "master_stop" || what === undefined) render();
  };
  render();
})();
