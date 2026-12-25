// horn_charts.js — the response charts of one horn or of several, drawn the same way on the horn page and in Compare.
//
// A horn here is { name, color, r }, where `r` is its stored response (see `response`). H and V never share a chart, so
// colour is free to say WHICH HORN a line belongs to. Only solved samples are drawn: a missing value breaks the line or
// drops the chart with a sentence; nothing is filled in.
import { AXES, NS, chart, css, fixedRange, globePlot, isobarMap, niceTicks, wallSection } from "./charts.js";

const num = v => typeof v === "number" && Number.isFinite(v);
const some = a => Array.isArray(a) && a.some(num);
const pts = (f, v) => f.map((x, i) => [x, v?.[i] ?? null]);

/** One horn's stored response in one shape. `dp` is /api/design (everything); without it, `c` is the Explorer's curve
 *  arrays, which hold no polar cuts, on-axis level or reactance: those stay null and their charts say so. */
export function response(dp, c) {
  const beam = { main_h: mainBeam(c, "h"), main_v: mainBeam(c, "v") };
  if (dp?.freqs?.length) {
    const { freqs, bw_h, bw_v, di, di_source, on_axis, z_re, profile } = dp;
    return { ...beam, freqs, bw_h, bw_v, di, di_source, on_axis, z_re, z_im: some(dp.z_im) ? dp.z_im : null, profile, polar: dp };
  }
  if (!c?.freqs_hz?.length) return null;
  const sphere = some(c.di_fullsphere_db);
  return { ...beam, freqs: c.freqs_hz, bw_h: c.bw_h_deg, bw_v: c.bw_v_deg, di: sphere ? c.di_fullsphere_db : c.di_db,
           di_source: sphere ? "balloon" : "", on_axis: null, z_re: c.re_z_throat, z_im: null, profile: null, polar: null };
}

/** The main beam alone, as [Hz, degrees], where a side beam makes the full −6 dB width clearly wider; null when none does. */
function mainBeam(c, plane) {
  const main = c?.[`main_lobe_${plane}_deg`], full = c?.[`bw_${plane}_deg`];
  return some(main) && main.some((v, i) => num(v) && num(full?.[i]) && full[i] - v > 3) ? pts(c.freqs_hz, main) : null;
}

/** Shared frequency axis: every solved grid shown, and the brief's band when there is one. */
export function hzLimits(horns, band = null) {
  const f = horns.flatMap(h => h.r?.freqs?.length ? [h.r.freqs[0], h.r.freqs[h.r.freqs.length - 1]] : []).concat(band || []).filter(v => num(v) && v > 0);
  return f.length ? [Math.min(...f), Math.max(...f)] : [250, 16000];
}

function refuse(svg, text) {
  const p = document.createElement("p");
  p.className = "muted chart-none";
  p.textContent = text;
  svg.replaceWith(p);
  return false;
}

/** Draw one measure for every horn that has it. False (and a sentence in place of the chart) when none does. */
function lines(svg, horns, key, { spec, H, xlim, ylabel, none, floor = 0, extra = [], values = [], ...opts }) {
  if (!svg) return false;
  const have = horns.filter(h => h.r && some(h.r[key]) && h.r.freqs.length > 1);
  if (!have.length) return refuse(svg, none);
  const all = [...have.flatMap(h => h.r[key]), ...extra.flatMap(s => s.pts.map(p => p[1])), ...values].filter(num);
  let { lo, hi } = fixedRange(spec, all);
  lo = Math.min(lo, floor ?? lo);
  const step = (hi - lo) / spec.major, ticks = [];
  if (step <= 8.01) for (let v = lo; v <= hi + 1e-9; v += spec.major) ticks.push(+v.toFixed(4));
  const minor = [];
  if (spec.minor) for (let v = lo; v <= hi + 1e-9; v += spec.minor) minor.push(+v.toFixed(4));
  chart(svg, {
    xlog: true, xlim, ylim: [lo, hi], yticks: ticks.length ? ticks : niceTicks(lo, hi, 6), yMinor: minor, xlabel: "Hz", ylabel, H,
    markers: true, breakGaps: true, ...opts,
    series: [...have.map(h => ({ pts: pts(h.r.freqs, h.r[key]), color: css(h.color), w: 2, name: horns.length > 1 ? h.name : opts.unit || "" })), ...extra],
  });
  return true;
}

/** −6 dB beam width of one plane. `corridor` = {top, bottom} is where the brief allows the angle to sit; `held` gives each
 *  horn's own average as a level line, so its wobble shows as the distance from it. */
export function drawBeam(svg, horns, plane, { xlim, H = 600, corridor = null, target = null, held = [] } = {}) {
  const own = horns.map((h, i) => held[i]?.[plane] && { pts: [[held[i][plane].from, held[i][plane].deg], [held[i][plane].to, held[i][plane].deg]],
    color: css(h.color), w: 1, dash: true, markers: false, hover: false }).filter(Boolean);
  if (horns.length === 1 && horns[0].r?.["main_" + plane]) own.push({ pts: horns[0].r["main_" + plane], color: css("--label"), w: 1.2, name: "main beam alone" });
  const refLines = !corridor ? (num(target) ? [{ y: target, label: `asked for ${target}°` }] : [])
    : [{ pts: corridor.top, dash: "4 3" }, { pts: corridor.bottom, dash: "4 3" }];      // named under the chart: a label here would cover the curve
  return lines(svg, horns, "bw_" + plane, {
    spec: AXES.beamwidth, H, xlim, ylabel: "deg", refLines, extra: own, none: "No beam width is stored for this plane.",
    corridorBand: corridor && { ...corridor, color: css("--label"), opacity: 0.12 }, values: [target, ...(corridor ? corridor.top.map(p => p[1]) : [])],
    ariaLabel: `Beam width, ${plane === "h" ? "horizontal" : "vertical"}, between the −6 dB points, against frequency` });
}

export const drawDi = (svg, horns, { xlim, H = 260 } = {}) => lines(svg, horns, "di", {
  spec: AXES.di, H, xlim, ylabel: "dB", none: "No directivity index is stored.", ariaLabel: "Directivity index against frequency" });

export const drawOnAxis = (svg, horns, { xlim, H = 260 } = {}) => lines(svg, horns, "on_axis", {
  spec: AXES.onAxis, H, xlim, ylabel: "dB", floor: null, refLines: [{ y: 0, label: "0 dB" }], none: "No on-axis level is stored.",
  ariaLabel: "On-axis response with its mean removed, against frequency" });

/** The load swing drawn on its curve: down to the dip, and level with the peak it is measured from. Nothing below half a
 *  dB, where the mark would hide the line it explains. */
export const swingMark = s => num(s?.db) && s.db >= 0.5
  ? [{ pts: [[s.dip_hz, s.dip], [s.dip_hz, s.peak]] }, { pts: [[s.peak_hz, s.peak], [s.dip_hz, s.peak]], label: `falls ${s.db.toFixed(1)} dB` }] : [];

/** Throat load. One horn shows resistance and reactance, with its load swing marked; several show resistance only, or the
 *  lines could not be told apart. */
export function drawLoad(svg, horns, { xlim, H = 260, swing = null } = {}) {
  const one = horns.length === 1 ? horns[0] : null, react = one?.r?.z_im?.map(v => v == null ? null : -v);
  return lines(svg, horns, "z_re", {
    spec: AXES.zrho, H, xlim, ylabel: "×ρc", none: "No throat impedance is stored.", unit: one ? "resistance" : "",
    refLines: [{ y: 1, label: "1 ρc" }, { y: 0.7, label: "0.7 ρc" }, ...swingMark(one && swing)], hlines: [{ y: 0, color: css("--label") }],
    extra: react ? [{ pts: pts(one.r.freqs, react), color: css(one.color), w: 1.6, dash: true, name: "reactance" }] : [],
    ariaLabel: "Throat impedance as a share of rho c, against frequency" });
}

const OFF_AXIS = [0, 15, 30, 45, 60, 75, 90];
/** Level at fixed angles off axis, horizontal plane, relative to on axis. `key` receives the legend. */
export function drawOffAxis(svg, horn, { xlim, H = 260, key = null } = {}) {
  if (!svg) return false;
  const rows = horn.r?.polar?.polar_h, angles = horn.r?.polar?.angles;
  if (!rows?.length || !angles?.length) return refuse(svg, "The polar response is not in this runs folder.");
  const near = a => angles.reduce((b, x, i) => Math.abs(x - a) < Math.abs(angles[b] - a) ? i : b, 0), axis = near(0);
  const series = OFF_AXIS.map((a, i) => ({ name: `${angles[near(a)]}°`, color: css(`--ramp-${i}`), w: i ? 1.5 : 2,
    pts: horn.r.freqs.map((f, k) => [f, num(rows[k]?.[near(a)]) && num(rows[k]?.[axis]) ? rows[k][near(a)] - rows[k][axis] : null]) }));
  if (key) key.innerHTML = series.map(s => `<span><i style="color:${s.color};border-top-color:${s.color}"></i>${s.name}</span>`).join("");
  const { lo, hi } = fixedRange({ lo: -30, hi: 0, major: 6 }, series.flatMap(s => s.pts.map(p => p[1]))), ticks = [];
  for (let v = lo; v <= hi; v += 6) ticks.push(v);
  chart(svg, { xlog: true, xlim, ylim: [lo, hi], yticks: ticks, xlabel: "Hz", ylabel: "dB", H, series, markers: true,
    refLines: [{ y: 0, label: "0 dB (on-axis)" }], ariaLabel: "Level at 0 to 90 degrees off axis, horizontal, relative to on axis" });
  return true;
}

/** How far each plane's width departs from the angle that plane holds, over the band it is judged on. H and V share this
 *  one chart because it is one horn and one measure: degrees from its own angle. */
export function drawStray(svg, r, held, { H = 260 } = {}) {
  if (!svg) return false;
  const strays = ["h", "v"].filter(p => held?.[p]).map(p => ({ p, pts: strayPoints(r.freqs, r["bw_" + p], held[p]) }));
  const all = strays.flatMap(s => s.pts.map(x => x[1])).filter(num);
  if (!all.length) return refuse(svg, "Too few solved points to say how the angle moves.");
  const top = Math.max(15, Math.ceil(Math.max(...all.map(Math.abs)) / 5) * 5), from = Math.min(...strays.map(s => s.pts[0][0]));
  chart(svg, { xlog: true, xlim: [from, Math.max(...strays.map(s => s.pts[s.pts.length - 1][0]))], ylim: [-top, top],
    yticks: niceTicks(-top, top, 6), xlabel: "Hz", ylabel: "deg", H, refLines: [{ y: 0, label: "the angle it holds" }], markers: true,
    series: strays.map(s => ({ pts: s.pts, color: css(s.p === "h" ? "--cat-1" : "--cat-2"), w: 2, name: s.p.toUpperCase() })),
    ariaLabel: "Degrees each plane strays from the angle it holds, against frequency" });
  return true;
}

/** [frequency, degrees from the held angle] over that reading's own band. */
export function strayPoints(freqs, widths, reading) {
  return freqs.map((f, i) => [f, num(widths?.[i]) ? widths[i] - reading.deg : null]).filter(([f]) => f >= reading.from && f <= reading.to);
}

/** The map view the owner chose last, shared with the run page. */
export function mapView(set) {
  try {
    if (set) localStorage.setItem("hl.isoView", set);
    const v = localStorage.getItem("hl.isoView");
    return v === "globe" || v === "globe360" ? v : "rect";
  } catch { return set || "rect"; }
}

export const mapToggleHtml = () => `<div class="seg-toggle" role="group" aria-label="Directivity view">
  <button type="button" data-isoview="rect" aria-pressed="true">Rectangular</button><button type="button" data-isoview="globe" aria-pressed="false">Globe</button>
  <button type="button" data-isoview="globe360" aria-pressed="false">Full globe</button></div>`;

const PLANES = [["horizontal", "polar_h", "angles", "polar_h360", "h"], ["vertical", "polar_v", "angles", "polar_v360", "v"],
                ["45° diagonal", "polar_d45", "angles_d45", "polar_d45_360", null]];

/** One horn's directivity maps into `host`, in the chosen view, all the same size: every map is placed before the first is
 *  drawn, because each one measures the space its neighbours leave it. */
export function drawMaps(host, horn, { view = mapView(), H = 320, xlim, edges = {}, target = {}, planes = 3, name = "" } = {}) {
  const p = horn.r?.polar, title = t => name ? `${name} · ${t}` : t[0].toUpperCase() + t.slice(1);
  host.replaceChildren();
  host.classList.toggle("iso-globes", view !== "rect");
  const say = text => { const n = document.createElement("div"); n.className = "cap"; n.textContent = text; host.appendChild(n); };
  if (!p || (!p.polar_h && !p.polar_v)) return say("Its polar response is not in this runs folder, so its maps cannot be drawn."), false;
  const jobs = [];
  for (const [word, cut, angles, ring, plane] of PLANES.slice(0, planes)) {
    const full = view === "globe360", rows = full ? p[ring] : p[cut], at = full ? p.angles360 : p[angles];
    if (!rows?.length || !at?.length) { if (plane || full) say(`${title(word)}: ${full ? "no stored full sphere" : "not stored"}.`); continue; }
    const svg = document.createElementNS(NS, "svg");
    svg.setAttribute("class", "polar"); svg.setAttribute("role", "img"); svg.setAttribute("aria-label", `${title(word)} directivity map`);
    host.appendChild(svg);
    const opts = { title: title(word), H, xlim, target: plane ? target[plane] : undefined, corridorEdgeCurves: (plane && edges[plane]) || null };
    jobs.push(() => view === "rect" ? isobarMap(svg, rows, at, p.freqs, opts) : globePlot(svg, rows, at, p.freqs, { ...opts, H: full ? H + 40 : H }));
  }
  requestAnimationFrame(() => { if (host.isConnected) for (const draw of jobs) draw(); });
  return true;
}

/** Wall cut through the horn, H and V, on one mm scale. */
export function drawWall(svg, horns, { H = 230, extent = null } = {}) {
  if (!svg) return false;
  const have = horns.filter(h => h.r?.profile?.h?.length || h.r?.profile?.v?.length);
  if (!have.length) return refuse(svg, "Its mesh is not in this runs folder, so its wall cannot be drawn.");
  wallSection(svg, have.map(h => ({ profile: h.r.profile, color: css(h.color), filled: have.length === 1 })), { H, split: true, extent });
  return true;
}

const esc = s => String(s ?? "").replace(/[&<>"']/g, c => ({"&": "&amp;", "<": "&lt;", ">": "&gt;", '"': "&quot;", "'": "&#39;"}[c]));
/** Which colour is which horn. */
export const hornKeyHtml = horns => `<div class="legend horn-key">${horns.map(h => `<span><i style="color:var(${h.color})"></i>${esc(h.name)}</span>`).join("")}</div>`;
