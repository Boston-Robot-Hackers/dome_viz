// save_map.js — the Save map button and its line, in the Commands panel (F21).
//
// It does what `dm save-map` does; nothing moves. The bridge decides and the page
// words: a `map_save` message says why the button can't be pressed (`refusal`) and
// how the last save ended, whoever asked for it.
//
// Loaded after commands.js, which shows and hides the panel; it wraps `onPanels`
// likewise. Names and reasons come from the robot, so they go in as text, not HTML.
(() => {
  const viz = window.domeViz;
  const { state } = viz;
  const button = document.getElementById("saveMap");
  const line = document.getElementById("saveLine");

  const REFUSALS = {
    no_server: "Nothing to save: no map is being made",
    saving: "The map is being saved",
  };

  viz.handlers.map_save = (message) => { state.mapSave = message; };

  button.onclick = () => viz.send({ type: "command", name: "save_map" });

  // The line's class ("", "ok" or "bad"), its bold start and the rest.
  function wording({ refusal, ending }) {
    if (refusal === "saving") return ["", "Saving the map…", ""];
    if (!ending) return ["", "", ""];
    const clock = new Date(ending.ended_at_s * 1000).toLocaleTimeString([], { timeStyle: "short" });
    const ended = {
      saved: ["ok", "Map saved:", ` ${ending.map_name ?? "name not given"}, ${clock}`],
      failed: ["bad", "Map not saved:", ` ${ending.reason ?? "no reason given"}, ${clock}`],
      no_result: ["bad", "Save not confirmed:", ` no answer from the robot, ${clock}`],
    };
    return ended[ending.outcome];
  }

  function render() {
    const save = state.mapSave;
    if (!save?.is_on) return;
    button.disabled = save.refusal !== null;
    button.title = REFUSALS[save.refusal] ?? "Save this map, over the saved one of the same name. Nothing moves.";
    const [kind, start, rest] = wording(save);
    line.hidden = !start;
    line.className = `run-line ${kind}`;
    const bold = document.createElement("b");
    bold.textContent = start;
    line.replaceChildren(bold, rest);
  }

  const onPanels = viz.onPanels;
  viz.onPanels = (what) => {
    onPanels(what);
    if (what === undefined || what === "map_save") render();
  };
  render();
})();
