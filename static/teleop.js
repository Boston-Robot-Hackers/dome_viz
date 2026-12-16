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
// Each arrow is a pair (F07): the single arrow at the normal speed, the double
// one marked `fast`. The legend shows the speeds the bridge reported.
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

  const send = (linear, angular, fast = false) =>
    viz.send({ type: "drive", linear, angular, fast });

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
    const fast = button.dataset.fast === "true";
    held = button;
    button.dataset.held = "true";
    send(linear, angular, fast);
    timer = setInterval(() => send(linear, angular, fast), SEND_PERIOD_MS);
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

  // The master stop, the same as the top bar's STOP (F15). It never releases,
  // so a second press in a hurry cannot free the robot.
  document.getElementById("driveStop").addEventListener("pointerdown", () => {
    release();
    viz.send({ type: "stop" });
  });

  // A page that can no longer see the pointer must not keep the robot moving.
  window.addEventListener("blur", release);
  document.addEventListener("visibilitychange", () => {
    if (document.hidden) release();
  });

  const speedText = (speed) =>
    `${speed.linear_mps.toFixed(2)} m/s · ${speed.angular_radps.toFixed(2)} rad/s`;

  function render() {
    const isShown = state.isTeleopOn && state.isSocketOpen;
    if (!isShown) release();
    panel.hidden = !isShown;
    if (!isShown) return;
    document.getElementById("speedNormal").textContent = speedText(state.teleopSpeeds.normal);
    document.getElementById("speedFast").textContent = speedText(state.teleopSpeeds.fast);
  }

  const onPanels = viz.onPanels;
  viz.onPanels = (what) => {
    onPanels(what);
    if (what === "teleop" || what === undefined) render();
  };
  render();
})();
