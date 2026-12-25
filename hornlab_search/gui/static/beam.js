// beam.js — one way to show how a horn holds its beam, on every page that lists or compares horns.
//
// Owner rule (AGENTS.md): report each plane's own angle AND its wobble, H and V equally. Wobble is the
// rms variation of the full −6 dB width about that plane's own mean. The numbers are computed once, on
// the server (explorer/query.py `plane_hold`, `home_hold`); this module only draws them. It never
// interpolates, never fills a gap and never turns a wobble into a pass or a fail.

/** The band each plane is held over, matching HOME_PLANES / HOME_TOP_HZ in explorer/query.py. */
export const HOLD_FROM_HZ = { h: 880, v: 1568 };
export const HOLD_TO_HZ = 8100;
/** Where the owner's 80×50 home horn may place each angle. Drawn only when that goal is the one in use.
 *  A search with its own range passes the same shape, plus `from` and `to` for the band it was asked over. */
export const HOME_WINDOW = Object.freeze({ h: [75, 85], v: [45, 55], name: "home window" });
/** Owner amendment 2026-12-14: about 5° rms per plane is a soft reference. A tick on the bar, not a verdict. */
export const SOFT_WOBBLE_DEG = 5;
const WOBBLE_BAR_MAX = 15;

const esc = s => String(s ?? "").replace(/[&<>"']/g, c => ({"&": "&amp;", "<": "&lt;", ">": "&gt;", '"': "&quot;", "'": "&#39;"}[c]));
const ok = v => typeof v === "number" && Number.isFinite(v);
const PLANES = [["h", "H", "horizontal", "0.9–8 kHz"], ["v", "V", "vertical", "1.6–8 kHz"]];

/** How far a held angle sits outside its window, in words. "" when inside, or when no window applies. */
export function windowMiss(plane, deg, window) {
  const w = window && window[plane];
  if (!w || !ok(deg)) return "";
  const under = w[0] - deg, over = deg - w[1];
  return under >= 0.5 ? `${under.toFixed(0)}° under` : over >= 0.5 ? `${over.toFixed(0)}° over` : "";
}

/** One plane as text: "H 75° ±5.3". Used for titles, labels and the plain-text copies of a row. */
export function holdText(hold) {
  if (!hold || hold.reason || !ok(hold.h_deg)) return hold?.reason ? `beam not measurable: ${hold.reason}` : "beam not measured";
  return PLANES.map(([p, L]) => `${L} ${hold[p + "_deg"].toFixed(0)}° ±${hold[p + "_wobble"].toFixed(1)}`).join(", ");
}

/** Held angle ± wobble for one plane. `bar` adds the length cue the dense tables use for scanning;
 *  `letter: false` drops the key where a column header already names the plane. */
export function holdPlaneHtml(hold, plane, { window = null, bar = false, letter = true } = {}) {
  const [, L, word, band] = PLANES.find(x => x[0] === plane);
  const deg = hold?.[plane + "_deg"], wob = hold?.[plane + "_wobble"];
  if (!ok(deg) || !ok(wob)) return `<span class="hold hold-none" title="${esc(hold?.reason || "not measured")}">${letter ? L + " " : ""}–</span>`;
  const miss = windowMiss(plane, deg, window);
  const title = `${word}: holds ${deg.toFixed(1)}°, wobbling ±${wob.toFixed(1)}° rms about it over ${band}`
    + (miss ? `; ${miss} the ${window[plane][0]}–${window[plane][1]}° ${window.name || "target"}` : "");
  return `<span class="hold" title="${esc(title)}">${letter ? `<i class="hold-key hold-${plane}" aria-hidden="true"></i>${L} ` : ""}<b>${deg.toFixed(0)}°</b> <span class="hold-wob">±${wob.toFixed(1)}</span>${
    bar ? wobbleBarHtml(wob, plane) : ""}${miss ? ` <span class="hold-miss">${esc(miss)}</span>` : ""}</span>`;
}

export function wobbleBarHtml(wobble, plane) {
  if (!ok(wobble)) return "";
  const pct = Math.min(100, wobble / WOBBLE_BAR_MAX * 100);
  return `<span class="hold-bar" aria-hidden="true"><i class="hold-${plane}" style="width:${pct.toFixed(0)}%"></i></span>`;
}

/** Both planes. A horn whose solve cannot support the reading shows the reason, never a number. */
export function holdHtml(hold, opts = {}) {
  if (!hold || hold.reason || !ok(hold.h_deg))
    return `<span class="hold hold-none">Beam not measurable${hold?.reason ? `: ${esc(hold.reason)}` : ""}</span>`;
  return `<span class="holds">${holdPlaneHtml(hold, "h", opts)}${holdPlaneHtml(hold, "v", opts)}</span>`;
}

/** Shared axes for a set of curves, so every small chart on a page can be compared by eye. Frequencies span
 *  the band that matters for holding an angle; widths cover what the horns do inside it, snapped to 10°. */
export function beamDomain(curves, { window = null } = {}) {
  const inBand = [];
  let lo = Infinity, hi = -Infinity;
  for (const c of curves) {
    if (!c?.freqs_hz?.length) continue;
    c.freqs_hz.forEach((f, i) => {
      lo = Math.min(lo, f); hi = Math.max(hi, f);
      if (f < HOLD_FROM_HZ.h || f > HOLD_TO_HZ) return;
      if (ok(c.bw_h_deg?.[i])) inBand.push(c.bw_h_deg[i]);
      if (f >= HOLD_FROM_HZ.v && ok(c.bw_v_deg?.[i])) inBand.push(c.bw_v_deg[i]);
    });
  }
  if (!ok(lo) || !inBand.length) return { x: [500, 10000], y: [20, 120] };
  inBand.sort((a, b) => a - b);
  // One wild horn must not flatten the rest; its line simply leaves the plot.
  const at = q => inBand[Math.min(inBand.length - 1, Math.floor(q * (inBand.length - 1)))];
  const marks = window ? [...(window.h || []), ...(window.v || [])] : [];
  const y0 = Math.min(at(0.02), ...marks), y1 = Math.max(at(0.97), ...marks);
  return { x: [Math.max(lo, 500), Math.min(Math.max(hi, 8000), 20000)],
           y: [Math.max(0, Math.floor((y0 - 6) / 10) * 10), Math.min(360, Math.ceil((y1 + 12) / 10) * 10)] };
}

const TICKS_HZ = [500, 1000, 2000, 4000, 8000, 16000];
const hzLabel = f => f >= 1000 ? `${f / 1000}k` : String(f);
let _seq = 0;
const _live = new Map();            // chart id -> what its hover readout needs

/** Small H/V beamwidth chart as an SVG string. `spark` drops the axis text for table rows. */
export function beamSvg(curve, { W = 230, H = 116, domain, hold = null, window = null, spark = false, label = "" } = {}) {
  if (!curve?.freqs_hz?.length) return "";
  const d = domain || beamDomain([curve], { window });
  const m = spark ? { l: 1, r: 1, t: 2, b: 2 } : { l: 26, r: 6, t: 6, b: 15 };
  const lx = Math.log(d.x[0]), rx = Math.log(d.x[1]);
  const X = f => m.l + (Math.log(f) - lx) / (rx - lx) * (W - m.l - m.r);
  const Y = v => H - m.b - (v - d.y[0]) / (d.y[1] - d.y[0]) * (H - m.t - m.b);
  const id = `beam-${++_seq}`;
  _live.set(id, { curve, d, W, m });
  if (_live.size > 600) _live.delete(_live.keys().next().value);
  const line = (ys, cls) => {
    let path = "", pen = false, dots = "";
    curve.freqs_hz.forEach((f, i) => {
      const v = ys?.[i];
      if (!ok(v)) { pen = false; return; }        // a missing sample breaks the line; nothing is drawn across it
      path += `${pen ? "L" : "M"}${X(f).toFixed(1)},${Y(v).toFixed(1)}`; pen = true;
      if (!spark) dots += `<circle cx="${X(f).toFixed(1)}" cy="${Y(v).toFixed(1)}" r="1.5"/>`;
    });
    return `<g class="${cls}"><path d="${path}"/>${dots}</g>`;
  };
  const span = (p, y0, y1) => {
    const x0 = X(Math.max(window.from?.[p] || HOLD_FROM_HZ[p], d.x[0])), x1 = X(Math.min(window.to || HOLD_TO_HZ, d.x[1]));
    return `x="${x0.toFixed(1)}" width="${Math.max(0, x1 - x0).toFixed(1)}" y="${Y(y1).toFixed(1)}" height="${Math.max(0, Y(y0) - Y(y1)).toFixed(1)}"`;
  };
  const windows = window ? PLANES.map(([p]) => window[p] ? `<rect class="beam-win beam-${p}" ${span(p, window[p][0], window[p][1])}/>` : "").join("") : "";
  const held = hold && ok(hold.h_deg) ? PLANES.map(([p]) => {
    const y = Y(hold[p + "_deg"]).toFixed(1);
    return `<line class="beam-held beam-${p}" x1="${X(Math.max(HOLD_FROM_HZ[p], d.x[0])).toFixed(1)}" x2="${X(Math.min(HOLD_TO_HZ, d.x[1])).toFixed(1)}" y1="${y}" y2="${y}"/>`;
  }).join("") : "";
  const step = (d.y[1] - d.y[0]) > 100 ? 40 : (d.y[1] - d.y[0]) > 50 ? 20 : 10;
  const yt = [];
  for (let v = Math.ceil(d.y[0] / step) * step; v <= d.y[1]; v += step) yt.push(v);
  const axes = spark ? "" : yt.map(v => `<line class="beam-grid" x1="${m.l}" x2="${W - m.r}" y1="${Y(v).toFixed(1)}" y2="${Y(v).toFixed(1)}"/><text x="${m.l - 4}" y="${(Y(v) + 3).toFixed(1)}" text-anchor="end">${v}°</text>`).join("")
    + TICKS_HZ.filter(f => f >= d.x[0] * 0.99 && f <= d.x[1] * 1.01).map(f => `<text x="${X(f).toFixed(1)}" y="${H - 3}" text-anchor="middle">${hzLabel(f)}</text>`).join("");
  return `<svg class="beam${spark ? " beam-spark" : ""}" data-beam="${id}" viewBox="0 0 ${W} ${H}" role="img" aria-label="${esc(label || `Beam width against frequency. ${holdText(hold)}`)}">
    <clipPath id="${id}-c"><rect x="${m.l}" y="${m.t}" width="${W - m.l - m.r}" height="${H - m.t - m.b}"/></clipPath>
    ${axes}<g clip-path="url(#${id}-c)">${windows}${held}${line(curve.bw_h_deg, "beam-line beam-h")}${line(curve.bw_v_deg, "beam-line beam-v")}</g></svg>`;
}

/** One key for a page of small charts. Name only what is drawn: the window, and the held angle. */
export function beamLegendHtml({ window = null, held = true } = {}) {
  return `<span class="beam-legend"><span><i class="hold-key hold-h"></i>H beam width</span><span><i class="hold-key hold-v"></i>V beam width</span>`
    + (held ? `<span title="Each horn's own mean width over the band it is judged on">thin line: angle held</span>` : "")
    + `${window ? `<span title="${esc([window.h ? `H ${window.h.join("–")}°` : "", window.v ? `V ${window.v.join("–")}°` : ""].filter(Boolean).join(", "))}"><i class="beam-legend-win"></i>${esc(window.name || "target")}</span>` : ""}</span>`;
}

/** The nearest solved sample to a pointer position, as text. Exported for the test harness. */
export function beamReadout(curve, hz) {
  let best = 0;
  curve.freqs_hz.forEach((f, i) => { if (Math.abs(Math.log(f / hz)) < Math.abs(Math.log(curve.freqs_hz[best] / hz))) best = i; });
  const f = curve.freqs_hz[best], v = (a, L) => `${L} ${ok(a?.[best]) ? a[best].toFixed(0) + "°" : "not measured"}`;
  return { index: best, hz: f, text: `${f >= 1000 ? (f / 1000).toFixed(f < 9950 ? 1 : 0) + " kHz" : Math.round(f) + " Hz"}  ${v(curve.bw_h_deg, "H")}  ${v(curve.bw_v_deg, "V")}` };
}

/** One delegated listener reads out any small chart inside `host`: solved samples only. */
export function wireBeamHover(host) {
  if (!host || host._beamHover) return;
  host._beamHover = true;
  let tipEl = null;
  const hide = () => { if (tipEl) tipEl.hidden = true; host.querySelectorAll(".beam-cursor").forEach(n => n.remove()); };
  host.addEventListener("pointermove", ev => {
    const svg = ev.target.closest?.("svg[data-beam]"), info = svg && _live.get(svg.dataset.beam);
    if (!info) { hide(); return; }
    const box = svg.getBoundingClientRect();
    const x = (ev.clientX - box.left) / box.width * info.W;
    const frac = Math.min(1, Math.max(0, (x - info.m.l) / (info.W - info.m.l - info.m.r)));
    const r = beamReadout(info.curve, Math.exp(Math.log(info.d.x[0]) + frac * Math.log(info.d.x[1] / info.d.x[0])));
    host.querySelectorAll(".beam-cursor").forEach(n => n.remove());
    const cx = info.m.l + Math.log(r.hz / info.d.x[0]) / Math.log(info.d.x[1] / info.d.x[0]) * (info.W - info.m.l - info.m.r);
    const cur = document.createElementNS("http://www.w3.org/2000/svg", "line");
    for (const [k, v] of Object.entries({ class: "beam-cursor", x1: cx, x2: cx, y1: info.m.t, y2: svg.viewBox.baseVal.height - info.m.b })) cur.setAttribute(k, v);
    svg.appendChild(cur);
    if (!tipEl) { tipEl = document.createElement("div"); tipEl.className = "beam-tip"; tipEl.setAttribute("aria-hidden", "true"); document.body.appendChild(tipEl); }
    tipEl.hidden = false; tipEl.textContent = r.text;
    const w = tipEl.offsetWidth;
    tipEl.style.left = `${Math.min(window.innerWidth - w - 8, Math.max(8, ev.clientX - w / 2))}px`;
    tipEl.style.top = `${Math.max(8, box.top - tipEl.offsetHeight - 6)}px`;
  });
  host.addEventListener("pointerleave", hide);
  window.addEventListener("hashchange", () => { tipEl?.remove(); tipEl = null; }, { once: true });
}
