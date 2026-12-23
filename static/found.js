// found.js — the objects dome_semantic's discovery found, on the map and in the
// Objects tab (F22).
//
// The bridge sends the whole list in one `discovered` message, each second.
// On the map:
// - found (promoted): a solid square, its largest dimension on a side, never
//   under MIN_SIDE_PX, with its number in a chip; or its name, once named;
// - maybe (candidate): a dashed outline, no chip;
// - ruled out (dropped, wall, unknown): grey, dashed, crossed.
// The Found, Maybe and Rejected view buttons show or hide each kind; found and
// maybe start shown, rejected hidden.
// Squares stay level on the screen whatever Square up does: the message has
// no orientation, so turning them would claim one (F24 adds it).
//
// Chips that would overlap one already drawn are left out, as the targets'
// are, except the selected one's. Selection is this file's own, apart from
// the targets': a click on an object selects it, a click elsewhere clears it.
//
// Loaded after app.js, whose `handlers` and `onDrawFound` hook it fills in.
(() => {
  const viz = window.domeViz;
  const { world, state, ctx, stage, toScreen } = viz;
  const css = (name) =>
    getComputedStyle(document.documentElement).getPropertyValue(name).trim();
  const buttons = ["showFound", "showMaybe", "showRejected"].map((id) => document.getElementById(id));
  const head = document.getElementById("foundHead");
  const body = document.getElementById("foundBody");
  const MIN_SIDE_PX = 10;
  const PICK_PX = 14;
  const REJECTED = new Set(["dropped", "wall", "unknown"]);
  const LAYER = { dropped: 0, wall: 0, unknown: 0, candidate: 1, promoted: 2 };
  const STATUS_WORD = {
    promoted: "found", candidate: "maybe", dropped: "dropped",
    wall: "on a wall", unknown: "unseen place",
  };
  const REASON = {
    promoted: "Seen enough times, from enough places.",
    candidate: "Seen, but not yet from enough places to count.",
    dropped: "Its place was seen through more often than it was seen.",
    wall: "It lies on a long piece of the laser map: a wall, not an object.",
    unknown: "Its centre is where the laser has never seen.",
  };
  const isKindShown = { found: true, maybe: true, rejected: false };
  let selected = null;

  const cm = (metres) => `${Math.round(metres * 100)} cm`;
  const ago = (seconds) =>
    seconds < 60 ? `${seconds} s ago` : `${Math.round(seconds / 60)} min ago`;
  const escaped = (text) => text.replace(/[&<>"]/g, (ch) => `&#${ch.charCodeAt(0)};`);
  const kindOf = (found) =>
    found.status === "promoted" ? "found" : found.status === "candidate" ? "maybe" : "rejected";
  const isShown = (found) => isKindShown[kindOf(found)];
  const halfSide = (found) => Math.max(MIN_SIDE_PX / 2, found.size_m * state.scale / 2);
  const chipText = (found) => {
    const label = found.name || String(found.id);
    return found.id === selected ? `${label} · ${cm(found.height_m)} tall` : label;
  };

  viz.handlers.discovered = (message) => {
    world.discovered = message.objects;
    if (!world.discovered.some((found) => found.id === selected)) selected = null;
  };

  // ---- map ------------------------------------------------------------------
  function square(sx, sy, half) {
    ctx.beginPath();
    ctx.roundRect(sx - half, sy - half, half * 2, half * 2, Math.min(3, half / 3));
  }

  function drawSymbol(found, sx, sy, half) {
    const colour = css(REJECTED.has(found.status) ? "--rejected" : "--found");
    ctx.lineWidth = 1.6;
    square(sx, sy, half);
    if (found.status === "promoted") {
      ctx.fillStyle = colour;
      ctx.globalAlpha = .85; ctx.fill(); ctx.globalAlpha = 1;
      ctx.strokeStyle = css("--surface"); ctx.stroke();
      return;
    }
    ctx.setLineDash([3, 3]);
    ctx.strokeStyle = colour;
    ctx.stroke();
    ctx.setLineDash([]);
    if (!REJECTED.has(found.status)) return;
    const arm = Math.min(half, 4);
    ctx.lineWidth = 1.2;
    ctx.beginPath();
    ctx.moveTo(sx - arm, sy - arm); ctx.lineTo(sx + arm, sy + arm);
    ctx.moveTo(sx + arm, sy - arm); ctx.lineTo(sx - arm, sy + arm);
    ctx.stroke();
  }

  function drawChips(chips) {
    ctx.font = `500 11px ${css("--font-data")}`;
    ctx.textBaseline = "middle";
    ctx.textAlign = "left";
    const placed = [];
    for (const { found, left, sy } of chips) {
      const text = chipText(found);
      const box = { x: left, y: sy - 9, w: ctx.measureText(text).width + 10, h: 18 };
      const overlaps = placed.some((other) =>
        box.x < other.x + other.w && box.x + box.w > other.x &&
        box.y < other.y + other.h && box.y + box.h > other.y);
      if (overlaps && found.id !== selected) continue;
      placed.push(box);
      ctx.fillStyle = css("--surface"); ctx.strokeStyle = css("--line"); ctx.lineWidth = 1;
      ctx.beginPath(); ctx.roundRect(box.x, box.y, box.w, box.h, 5); ctx.fill(); ctx.stroke();
      ctx.fillStyle = css("--fg");
      ctx.fillText(text, box.x + 5, sy + .5);
    }
  }

  viz.onDrawFound = () => {
    if (state.robotState === "not_connected") return;
    const shown = world.discovered.filter(isShown)
      .sort((a, b) => LAYER[a.status] - LAYER[b.status]);
    const chips = [];
    for (const found of shown) {
      const [sx, sy] = toScreen(found.x, found.y);
      const half = halfSide(found);
      drawSymbol(found, sx, sy, half);
      if (found.id === selected) {
        ctx.strokeStyle = css("--fg"); ctx.lineWidth = 1.5;
        square(sx, sy, half + 4); ctx.stroke();
      }
      if (found.status === "promoted" || found.id === selected) {
        chips.push({ found, left: sx + half + 4, sy });
      }
    }
    // The selected chip goes first, so it is never the one left out.
    chips.sort((a, b) => (b.found.id === selected) - (a.found.id === selected));
    drawChips(chips);
  };

  function select(id) {
    selected = selected === id ? null : id;
    renderList();
    viz.requestDraw();
  }

  stage.addEventListener("click", (event) => {
    if (viz.hasDragged() || event.target.closest(".controls, .marker, .banner")) return;
    const box = stage.getBoundingClientRect();
    const mx = event.clientX - box.left;
    const my = event.clientY - box.top;
    let nearest = null;
    let nearestPx = PICK_PX;
    for (const found of world.discovered.filter(isShown)) {
      const [sx, sy] = toScreen(found.x, found.y);
      const distancePx = Math.hypot(sx - mx, sy - my);
      if (distancePx < Math.max(nearestPx, halfSide(found))) {
        nearest = found; nearestPx = distancePx;
      }
    }
    if (nearest) select(nearest.id);
    else if (selected !== null) select(selected);
  });

  // ---- objects tab ------------------------------------------------------------
  function swatch(status) {
    const colour = REJECTED.has(status) ? "var(--rejected)" : "var(--found)";
    if (status === "promoted") {
      return `<svg class="swatch" viewBox="0 0 16 16"><rect x="1.5" y="1.5" width="13"
        height="13" rx="3" fill="${colour}"/></svg>`;
    }
    const cross = REJECTED.has(status)
      ? `<path d="M5 5l6 6M11 5l-6 6" stroke="${colour}" stroke-width="1.3"/>` : "";
    return `<svg class="swatch" viewBox="0 0 16 16"><rect x="1.5" y="1.5" width="13"
      height="13" rx="3" fill="none" stroke="${colour}" stroke-width="1.5"
      stroke-dasharray="3 2"/>${cross}</svg>`;
  }

  function row(found) {
    const what = found.name || `${cm(found.size_m)} × ${cm(found.height_m)}`;
    const views = `${found.viewpoints} ${found.viewpoints === 1 ? "view" : "views"}`;
    return `<button class="obj found" data-found="${found.id}"
      aria-pressed="${found.id === selected}">${swatch(found.status)}<span
      class="id">${found.id}</span><span class="name">${escaped(what)}</span><span
      class="when">${views}</span></button>`;
  }

  function detail(found) {
    const about = found.description
      ? `<div class="why">${escaped(found.description)}</div>` : "";
    return `<div class="detail found">
      <div class="title">${escaped(found.name || "Object")}<span
        class="id">${found.id} · ${STATUS_WORD[found.status]}</span></div>
      ${about}<div class="why">${REASON[found.status]}</div>
      <dl><dt>Across</dt><dd>${cm(found.size_m)}</dd>
      <dt>Height</dt><dd>${cm(found.height_m)}</dd>
      <dt>Position</dt><dd>${found.x.toFixed(2)}, ${found.y.toFixed(2)} m</dd>
      <dt>Sightings</dt><dd>${found.sightings}, from ${found.viewpoints} places</dd>
      <dt>Seen / seen through</dt><dd>${found.hits} / ${found.misses} frames</dd>
      <dt>First seen</dt><dd>${ago(found.first_ago_s)}</dd>
      <dt>Last seen</dt><dd>${ago(found.seen_ago_s)}</dd></dl></div>`;
  }

  function renderList() {
    const bySightings = (list) => list.sort((a, b) => b.sightings - a.sightings);
    const ofStatus = (status) =>
      bySightings(world.discovered.filter((found) => found.status === status));
    const found = ofStatus("promoted");
    const maybe = ofStatus("candidate");
    const ruledOut = bySightings(world.discovered.filter((item) => REJECTED.has(item.status)));
    const current = world.discovered.find((item) => item.id === selected);
    const group = (label, count) =>
      `<div class="group-label">${label} · <span class="count">${count}</span></div>`;
    head.textContent = `Objects · ${found.length} found`;
    // A hidden kind keeps its heading and count, so the list says what is off.
    const listed = (kind, label, button, items) => isKindShown[kind]
      ? group(label, items.length) + items.map(row).join("")
      : group(`${label} (press ${button})`, items.length);
    body.innerHTML = [
      current ? detail(current) : "",
      listed("found", "Found", "Found", found),
      listed("maybe", "Maybe: not yet seen enough", "Maybe", maybe),
      listed("rejected", "Ruled out", "Rejected", ruledOut),
    ].join("");
  }

  body.addEventListener("click", (event) => {
    const element = event.target.closest("[data-found]");
    if (element) select(Number(element.dataset.found));
  });

  for (const button of buttons) {
    button.onclick = () => {
      const kind = button.dataset.kind;
      isKindShown[kind] = !isKindShown[kind];
      button.setAttribute("aria-pressed", isKindShown[kind]);
      const current = world.discovered.find((item) => item.id === selected);
      if (current && !isShown(current)) selected = null;
      renderList();
      viz.requestDraw();
    };
  }

  const onPanels = viz.onPanels;
  viz.onPanels = (what) => {
    onPanels(what);
    if (what === "discovered" || what === undefined) renderList();
  };
  renderList();
})();
