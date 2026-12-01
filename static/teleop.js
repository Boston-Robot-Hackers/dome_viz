// teleop.js — the Drive panel: hold an arrow and the robot moves.
//
// The panel exists only when the bridge was launched with teleop on; the
// bridge says so in a `teleop` message as the page connects.
//
// While an arrow is held the page sends its direction ten times a second, and
// a zero direction the moment it is let go. The page sends only which way:
// the bridge decides how fast, and it stops the robot by itself if these
// messages stop arriving, so nothing here is what keeps the robot safe.
//
// Loaded after panels.js, because it wraps the `onPanels` hook that panels.js
// installs on `window.domeViz`.
(() => {
  const viz = window.domeViz;
  const { state } = viz;
  const panel = document.getElementById("drive");
  const SEND_PERIOD_MS = 100;
  let held = null;
  let timer = null;

  const send = (linear, angular) => viz.send({ type: "drive", linear, angular });

  function release() {
    if (!held) return;
    clearInterval(timer);
    held.dataset.held = "false";
    held = null;
    send(0, 0);
  }

  function hold(button) {
    release();
    const linear = Number(button.dataset.linear);
    const angular = Number(button.dataset.angular);
    held = button;
    button.dataset.held = "true";
    send(linear, angular);
    timer = setInterval(() => send(linear, angular), SEND_PERIOD_MS);
  }

  for (const button of panel.querySelectorAll("[data-linear]")) {
    button.addEventListener("pointerdown", (event) => {
      event.preventDefault();
      hold(button);
    });
    // Leaving the button counts as letting go: a pointer released elsewhere
    // never reports back here, and the robot would drive on.
    for (const type of ["pointerup", "pointerleave", "pointercancel"]) {
      button.addEventListener(type, release);
    }
    // A long press on a touch screen would otherwise open a menu mid-drive.
    button.addEventListener("contextmenu", (event) => event.preventDefault());
  }

  document.getElementById("driveStop").addEventListener("pointerdown", () => {
    release();
    send(0, 0);
  });

  // A page that can no longer see the pointer must not keep the robot moving.
  window.addEventListener("blur", release);
  document.addEventListener("visibilitychange", () => {
    if (document.hidden) release();
  });

  function render() {
    const isShown = state.isTeleopOn && state.isSocketOpen;
    if (!isShown) release();
    panel.hidden = !isShown;
  }

  const onPanels = viz.onPanels;
  viz.onPanels = (what) => {
    onPanels(what);
    if (what === "teleop" || what === undefined) render();
  };
  render();
})();
