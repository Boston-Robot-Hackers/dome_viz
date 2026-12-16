// goto.js — the Go to button: press it, click the map, the robot drives there (F17).
//
// The button sits in the Commands panel (F19) and exists only with teleop on,
// like the Drive panel. Pressed, it
// turns the next click on the map into one goal and switches itself off;
// pressed again instead, it just switches off. A drag still pans the map.
//
// The page sends only the point, in map metres. The bridge picks the heading,
// and refuses a goal while the robot is stopped; a stop also cancels the goal
// there, not here. The route, the flag and "Arrived" are nav.js's, as for any goal.
//
// The click is taken before the map's and the pins' own click handlers, so
// aiming at an object's pin sends the robot there instead of selecting it.
//
// Loaded after stop.js and commands.js, whose `state.stop` and `state.survey` it
// reads; it wraps `onPanels` likewise.
(() => {
  const viz = window.domeViz;
  const { state, stage, world } = viz;
  const button = document.getElementById("goto");
  const hint = document.getElementById("gotoHint");
  let isAiming = false;

  function aim(isOn) {
    isAiming = isOn;
    button.setAttribute("aria-pressed", isOn);
    stage.classList.toggle("aiming", isOn);
    hint.hidden = !isOn;
  }

  button.onclick = () => aim(!isAiming);

  stage.addEventListener("click", (event) => {
    if (!isAiming || viz.hasDragged() || event.target.closest(".controls, .banner")) return;
    event.stopImmediatePropagation();
    const box = stage.getBoundingClientRect();
    const [x, y] = viz.toWorld(event.clientX - box.left, event.clientY - box.top);
    viz.send({ type: "goto", x, y });
    aim(false);
  }, { capture: true });

  const AIM_TITLE = button.title;

  // Greyed while stopped, before there is a map, and during a survey, whose
  // goals a Go to would override (F19).
  function render() {
    button.hidden = !(state.isTeleopOn && state.isSocketOpen);
    const isSurveying = Boolean(state.survey?.run);
    button.disabled = state.stop.state === "on" || !world.plan || isSurveying;
    button.title = isSurveying ? "A survey is running: its goals would be overridden" : AIM_TITLE;
    if (isAiming && (button.hidden || button.disabled)) aim(false);
  }

  const onPanels = viz.onPanels;
  viz.onPanels = (what) => {
    onPanels(what);
    render();
  };
  render();
})();
