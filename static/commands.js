// commands.js — the command bank: Start survey and Stop survey (F19).
//
// The Commands panel exists only with teleop on, like Go to, whose button sits
// in it too (goto.js). A survey is the explorer's run, as `dm explore-start`
// starts it; the robot moves.
//
// The bridge decides and the page words: a `survey` message says why Start
// can't be pressed (`start_refusal`), whether Stop can, the running survey's
// progress, and how the last one ended. The page only sends
// `{type: "command", name}`.
//
// Loaded after stop.js, whose `state.stop` it reads, and before goto.js, which
// reads `state.survey`; it wraps `onPanels` likewise.
(() => {
  const viz = window.domeViz;
  const { state } = viz;
  const panel = document.getElementById("commands");
  const start = document.getElementById("startSurvey");
  const stop = document.getElementById("stopSurvey");
  const line = document.getElementById("surveyLine");

  const REFUSALS = {
    stopped: "Stopped: press Release first",
    no_server: "The explorer isn't answering",
    running: "A survey is already running",
  };

  viz.handlers.survey = (message) => { state.survey = message; };

  start.onclick = () => viz.send({ type: "command", name: "start_survey" });
  stop.onclick = () => viz.send({ type: "command", name: "stop_survey" });

  const num = (value) => `<span class="num">${value}</span>`;
  const clock = (seconds) => {
    const whole = Math.round(seconds);
    return `${Math.floor(whole / 60)}:${String(whole % 60).padStart(2, "0")}`;
  };
  const area = (m2) => (m2 === null ? "" : ` · ${num(`${m2.toFixed(1)} m²`)} explored`);

  // The run line's class ("", "ok" or "bad") and its words.
  function wording(survey) {
    const { run, ending, start_refusal: refusal } = survey;
    if (run) {
      const who = run.is_ours ? "" : ", started outside this page";
      const frontiers = run.frontiers ? `${num(run.frontiers)} frontiers left` : "looking for frontiers";
      return ["", `<b>Surveying</b>${who} · ${frontiers}${area(run.area_m2)} · ${num(clock(run.elapsed_s))}`];
    }
    if (refusal === "no_server") {
      return ["bad", "<b>The explorer isn't answering.</b> Start the stack with <code>dm explore</code>."];
    }
    if (ending?.outcome === "stopped" && refusal === "stopped") {
      return ["bad", "<b>Survey cancelled by STOP.</b> Release, then start again."];
    }
    if (ending) {
      const after = num(clock(ending.after_s));
      const ended = {
        done: ["ok", `<b>Survey done:</b> no frontiers left${area(ending.area_m2)} in ${after}`],
        stopped: ["", `<b>Survey stopped</b> after ${after}${area(ending.area_m2)}`],
        blocked: ["bad", `<b>Survey ended:</b> ${num(ending.frontiers ?? "?")} frontiers left, none reachable`],
        failed: ["bad", `<b>Survey failed</b> after ${after}`],
        lost: ["bad", `<b>Survey lost</b> after ${after}: the explorer stopped answering`],
      };
      return ended[ending.outcome];
    }
    return ["", refusal === "stopped" ? "<b>Stopped.</b> Release to start a survey." : "<b>Ready.</b>"];
  }

  function render() {
    const survey = state.survey;
    panel.hidden = !(state.isTeleopOn && state.isSocketOpen && survey?.is_on);
    if (panel.hidden) return;
    start.disabled = survey.start_refusal !== null;
    start.title = REFUSALS[survey.start_refusal] ?? "Start exploring this map. The robot moves.";
    stop.disabled = !survey.can_stop;
    stop.title = survey.can_stop ? "End the survey; the robot halts where it is" : "No survey is running";
    const [kind, words] = wording(survey);
    line.className = `run-line ${kind}`;
    line.innerHTML = words;
  }

  const onPanels = viz.onPanels;
  viz.onPanels = (what) => {
    onPanels(what);
    render();
  };
  render();
})();
