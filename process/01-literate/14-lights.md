---
version: "1.0"
generated: "2026-12-03"
---

# lights.js: the row of function lights

`static/lights.js` draws the function lights in the top bar, just left of the status line. Each is a coloured dot with a short name. The states come ready-made from the bridge (chapter 13), so this file only translates them into words and elements.

## The message

```json
{ "type": "lights", "states": { "base": "working", "lidar": "stopped", "nav2": "not_seen" } }
```

The real message always names all eight lights. Their order in the object is the order on the page, so Python's `LIGHTS` tuple decides the layout.

## Plugging in

The file uses the same two hooks as `nav.js` (chapter 12):

- **`viz.handlers.lights`** stores the states.
- **`viz.onPanels` is wrapped**, with the old function called first, and redraws the row only for a `lights` message or the initial call.

The states live in a local variable, not in `world`, because nothing else on the page reads them.

## Meaning in the script, colour in the stylesheet

Each light carries its state as a data attribute:

```javascript
item.dataset.state = lightState;
item.title = `${NAMES[key] ?? key} · ${WORDING[lightState] ?? lightState}`;
```

`app.css` maps `data-state` to the theme's own colours, so light and dark themes need no JavaScript:

```css
.light[data-state="stopped"] .dot { background: var(--bad); }
.light[data-state="stopped"] .name { color: var(--bad); }
```

A stopped light's **name** turns red as well as its dot, because an 8-pixel dot is easy to miss. The tooltip says the state in words, so colour isn't the only signal.

## Layout details

- **Hidden until the first message**, so the page never shows a row of made-up grey lights.
- **Who pushes right?** The status line used `margin-left: auto` to sit at the right edge. When the row is visible it takes over that job, and `.lights:not([hidden]) + .state` resets the status line's margin.
- **Below 760 px only the dots show.**

## Observations

- **Tooltips need a mouse.** On a phone the names are hidden and there is no hover, so the dots can't be told apart. A tap could open a list, as the status line does.
- **An unknown light shows its raw key**, through `?? key`. A light added only in Python still appears, unpolished.
- **The lights don't dim when the page loses the bridge.** They keep their last states until it reconnects; the status line reports the loss.
- **There is no automated test**, as for the rest of the page. The user checked it in a browser.
