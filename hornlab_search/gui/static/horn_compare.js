// horn_compare.js — several horns side by side, from any search: `#/explorer?cmp=<key>&cmp=<key>`.
//
// Horns are columns, so one measure reads straight across, and each keeps one colour in every chart. Scores stand in the
// table with the brief and version they were given under; where those differ the page says they cannot be compared.
// Nothing is ranked here and no horn is called the best. A thing that was not stored says so in its own cell.
import { holdPlaneHtml } from "./beam.js";
import { tip } from "./glossary.js";
import { drawBeam, drawDi, drawLoad, drawMaps, drawOnAxis, drawWall, hornKeyHtml, hzLimits, mapToggleHtml, mapView } from "./horn_charts.js";
import { corridorEdges, corridorOf, diRange, hornLabel, loadsFrom, methodWords, sideBeams } from "./horn_page.js";
import { paramTipHtml } from "./paramtips.js";
import { shapeExtent, shapeSvg, swingText } from "./run_page.js";
import { TRAY_COLORS, slotsFor } from "./tray.js";

const esc = s => String(s ?? "").replace(/[&<>"']/g, c => ({"&": "&amp;", "<": "&lt;", ">": "&gt;", '"': "&quot;", "'": "&#39;"}[c]));
const num = v => typeof v === "number" && Number.isFinite(v);
const three = v => num(v) ? String(+v.toPrecision(4)) : v == null ? "–" : String(v);
const NONE = `<span class="muted">–</span>`;
const hasMaps = m => !!(m.r?.polar?.polar_h?.length || m.r?.polar?.polar_v?.length);
const list = names => names.length < 2 ? names.join("") : `${names.slice(0, -1).join(", ")} and ${names.at(-1)}`;
const beside = models => models.length <= 3 && matchMedia("(min-width:1700px)").matches;      // the table on the left, the beams on its right

/** One value when every horn agrees on it, else undefined. */
const shared = (models, pick) => { if (!models.length) return undefined; const all = models.map(m => JSON.stringify(pick(m) ?? null)); return all.every(x => x === all[0]) ? pick(models[0]) : undefined; };

/** Scores measure the same thing only for the same brief under the same score version. */
export const sameYardstick = models => models.length > 0 && models.every(m => m.label.brief) &&
  shared(models, m => [m.label.brief, m.label.objective_version ?? null, m.label.fitness || null]) !== undefined;

/** The horns as chart series: named, and coloured by their slot so that removing one never repaints the others. */
export function chartHorns(models) {
  const slots = slotsFor(models.map(m => m.o.key));
  return models.map(m => ({ ...m.horn, name: hornLabel(m.label.name || m.o.family, m.o.design_hash), color: TRAY_COLORS[slots.get(m.o.key)] }));
}

const address = (key, gen, tab) => "#/explorer?" + new URLSearchParams({ horn: key, ...(tab ? { tab } : {}), ...(gen ? { gen } : {}) });

export function compareTableHtml(models, { gen = "" } = {}) {
  const horns = chartHorns(models), same = sameYardstick(models), extent = shapeExtent(models.map(m => m.r?.profile));
  const score = m => m.run?.j ?? m.o.native_j, low = Math.min(...models.map(score).filter(num));
  const loads = m => { const x = loadsFrom(m.o, m.r); return `<span title="${esc(x.note)}">${x.value}</span>${x.value === "–" ? ` <span class="muted">${x.note}</span>` : ""}`; };
  const di = m => { const x = diRange(m.r), s = m.o.scalars?.di_slope_db_per_dec; return x ? `${x.lo.toFixed(1)} – ${x.hi.toFixed(1)} dB${x.sphere === false ? ` <span class="muted">estimate</span>` : ""}${num(s) ? `<br><span class="muted">${s >= 0 ? "+" : "−"}${Math.abs(s).toFixed(1)} dB/decade</span>` : ""}` : NONE; };
  const rows = [
    extent && ["Shape", "Cuts through the wall, horizontal then vertical, every horn at the same scale", (m, i) => shapeSvg(m.r?.profile, { W: 230, H: 76, extent, label: `Wall of ${horns[i].name}` })?.replace("<svg ", `<svg style="color:var(${horns[i].color})" `) || `<span class="muted">mesh not in this folder</span>`],
    [`Holds H <small>0.9–8 kHz</small>`, "Mean −6 dB width, and the rms wobble about it", m => holdPlaneHtml(m.hold, "h", { letter: false, bar: true, window: m.window })],
    [`Holds V <small>1.6–8 kHz</small>`, "Mean −6 dB width, and the rms wobble about it", m => holdPlaneHtml(m.hold, "v", { letter: false, bar: true, window: m.window })],
    ["Asked for", "The angle its own brief aimed at", m => m.t.coverage_h_deg || m.t.coverage_v_deg ? `${m.t.coverage_h_deg ?? "–"} × ${m.t.coverage_v_deg ?? "–"}°` : NONE],
    [tip("dims", "W × H × D"), "", m => { const d = m.o.dims_mm || m.run?.dims; return d ? `${d.map(v => Math.round(v)).join(" × ")} mm` : NONE; }],
    ["V at 900 Hz", "What a woofer has to meet if you cross near 900 Hz", m => { const v = m.hold.v_900_deg; return num(v) ? (v >= 180 ? "180°+" : `${v.toFixed(0)}°`) : NONE; }],
    ["Loads from", "From this frequency up the throat resistance stays above 0.7 of ρc", loads],
    [tip("load_swing", "Load swing"), "", m => { const x = swingText(m.swing); return `${x.value}${x.value === "none" ? "" : `<br><span class="muted">${esc(x.note)}</span>`}`; }],
    [tip("di_db", "Directivity"), "Lowest to highest over 0.9–8 kHz", di],
    ["Side beams", "Level outside the main beam, from the stored cuts", m => sideBeams(m.o, m.c)],
    [`${tip("J", "Score")}${same ? "" : ` <span class="cmp-warn">not comparable</span>`}`, same ? "Same brief and version: lower is better" : "These scores answer different briefs or score versions",
      m => { const j = score(m); return num(j) ? `<b>${j.toFixed(2)}</b> <span class="muted">${m.label.fitness ? `F ${esc(m.label.fitness)}` : num(m.label.objective_version) ? `v${m.label.objective_version}` : ""}${same && j > low ? `, +${(j - low).toFixed(2)}` : ""}</span>` : NONE; }],
    ["Brief", "", m => m.label.brief ? `<span class="cmp-long">${esc(m.label.brief)}</span>` : NONE],
    ["Place in its run", "By that run's own score", m => m.run?.rank ? `#${m.run.rank} of ${m.run.of}` : NONE],
    ["Typology", "", m => esc(m.o.family || "not recorded")],
    ["Solved", "", m => `${m.o.tier === "verify" ? "verified" : "screened"}${m.r ? `, ${m.r.freqs.length} frequencies` : ""}`],
    ["Origin", "", m => esc(methodWords(m.o.method).replace(/^found by (an? )?/, "").replace(/^./, s => s.toUpperCase()))],
    ["", "", m => `<a href="${esc(address(m.o.key, gen))}">Open</a> · <a href="${esc(address(m.o.key, gen, "improve"))}">Improve</a> · <a href="#/hw/quick?${esc(new URLSearchParams(gen ? { horn: m.o.key, gen } : { horn: m.o.key }))}">Try with a woofer</a>${
      m.d.links?.run_id ? ` · <a href="#/hw/new?design=${encodeURIComponent(m.o.design_hash)}&run=${encodeURIComponent(m.d.links.run_id)}">Use in system</a>` : ""}`],
  ].filter(Boolean);
  return `<div class="tbl-wrap"><table class="cmp-table"><thead><tr><td></td>${models.map((m, i) => `<th scope="col"><span class="cmp-name"><i style="background:var(${horns[i].color})"></i><a href="${esc(address(m.o.key, gen))}">${esc(m.name)}</a>
      <button type="button" data-cmp-drop="${esc(m.o.key)}" aria-label="Remove ${esc(horns[i].name)} from this comparison">×</button></span><span class="mono muted">${esc(m.o.design_hash)}</span></th>`).join("")}</tr></thead>
    <tbody>${rows.map(([name, title, cell]) => `<tr><th scope="row"${title ? ` title="${esc(title)}"` : ""}>${name}</th>${models.map((m, i) => `<td>${cell(m, i)}</td>`).join("")}</tr>`).join("")}</tbody></table></div>`;
}

/** Shape numbers that differ, widest difference first. Only for horns of one shape law: another law can use the same
 *  name for another thing. Null when they do not line up. */
export function shapeDifferences(models) {
  const law = m => m.run?.limits?.length ? [m.run.run?.generator, m.run.limits.map(p => p.key).sort()] : null;
  if (models.length < 2 || models.some(m => !law(m)) || shared(models, law) === undefined) return null;
  const own = models.map(m => ({ ...m.run.fixed, ...Object.fromEntries(m.run.limits.map(p => [p.key, p.value])) }));
  const limits = models.flatMap(m => m.run.limits), span = k => { const all = limits.filter(p => p.key === k); return all.length ? Math.max(...all.map(p => p.hi)) - Math.min(...all.map(p => p.lo)) : 0; };
  return [...new Set(own.flatMap(x => Object.keys(x)))].map(key => {
    const values = own.map(x => x[key] ?? null), n = values.filter(num);
    return { key, values, spread: n.length === values.length && span(key) > 0 ? (Math.max(...n) - Math.min(...n)) / span(key) : 0, same: values.every(v => JSON.stringify(v) === JSON.stringify(values[0])) };
  }).filter(r => !r.same && r.values.every(v => v == null || typeof v !== "object")).sort((a, b) => b.spread - a.spread);
}

export function compareHtml(models, { gen = "", lost = [] } = {}) {
  const horns = chartHorns(models), key = hornKeyHtml(horns), window = shared(models, m => m.window), diff = shapeDifferences(models);
  const bare = models.flatMap((m, i) => hasMaps(m) ? [] : [horns[i].name]), shapes = models.some(m => shapeExtent([m.r?.profile]));
  const missing = lost.map(x => `<p class="card" role="status"><b>Not shown:</b> <span class="mono">${esc(x.key)}</span>. ${esc(x.why)} <button type="button" class="btn-sm" data-cmp-drop="${esc(x.key)}">Remove</button></p>`).join("");
  const head = `<div class="run-head"><h2>${models.length ? `Compare ${models.length} horn${models.length === 1 ? "" : "s"}` : "Nothing to compare"}</h2>
    <div class="cmp-actions"><button type="button" class="btn-sm" data-cmp-more>Add another horn</button></div>
    <p class="run-head-meta">${models.length ? "Same frequencies and scales for all. A colour is one horn, in every chart." : "None of these horns is in this index."}</p></div>${missing}`;
  if (!models.length) return head;
  const beam = (p, word) => `<div class="fig"><h3>${tip("bw", "Beamwidth (−6 dB)")} — ${word}</h3>${key}<svg data-draw="beam-${p}"></svg></div>`;
  const small = (k, title, note) => `<div class="fig"><h3>${title}</h3><div class="cap">${note}</div><svg data-draw="${k}"></svg></div>`;
  return `${head}<div class="cmp-top${models.length <= 3 ? " cmp-few" : ""}">${compareTableHtml(models, { gen })}<div class="cmp-beams">${beam("h", "horizontal")}${beam("v", "vertical")}</div></div>
    <div class="cap horn-beam-key">Solid: solved samples.${models.length <= 3 ? " Dashed: the angle each horn averages." : ""}${window ? " Shaded: where their brief lets that one angle sit." : models.length > 1 ? " Their briefs do not share one range, so none is shaded." : ""}</div>
    <div class="run-curves">${shapes ? small("walls", "Walls at one scale", "Cuts through the solved meshes, throat at the bottom.") : ""}${small("di", tip("di_db", "Directivity index"), models.every(m => diRange(m.r)?.sphere !== false) ? "Over the full sphere." : "Some are estimated from the cuts: read their shape, not their level.")}
      ${small("load", tip("z_re", "Throat resistance"), "Near 1 ρc loads the driver well, below 0.7 poorly.")}${small("axis", `${tip("on_axis", "On-axis response")} (mean removed)`, "Relative level, not calibrated SPL.")}</div>
    <div class="fig"><div class="fig-head"><h3>${tip("polar", "Directivity (isobars)")}</h3>${bare.length < models.length ? `<div class="run-iso-opts">${mapToggleHtml()}</div>` : ""}</div>
      ${bare.length ? `<p class="muted">The polar response of ${esc(list(bare))} is not in this runs folder, so ${bare.length === 1 ? "its" : "their"} maps cannot be drawn.</p>` : ""}
      ${models.map((m, i) => !hasMaps(m) ? "" : `<div class="cmp-maps"><p class="cmp-name"><i style="background:var(${horns[i].color})"></i>${esc(horns[i].name)}</p><div class="maps iso-maps" data-maps="${i}"></div></div>`).join("")}</div>
    ${models.length > 1 ? `<div class="fig"><h3>What differs in the shape</h3>${diff == null ? `<p class="muted">These horns do not share one shape law, so their shape numbers do not line up.${shapes ? " Compare their walls above." : ""}</p>`
      : !diff.length ? `<p class="muted">No shape number differs: this is the same shape, solved more than once.</p>`
      : `<div class="tbl-wrap"><table class="cmp-table cmp-shape"><thead><tr><td></td>${horns.map(h => `<th scope="col"><span class="cmp-name"><i style="background:var(${h.color})"></i>${esc(h.name)}</span></th>`).join("")}</tr></thead><tbody>${
        diff.map(r => `<tr><th scope="row" class="mono">${paramTipHtml(models[0].run.run?.name, r.key, r.key)}</th>${r.values.map(v => `<td>${esc(three(v))}</td>`).join("")}</tr>`).join("")}</tbody></table></div>
        <div class="cap">Widest difference first, as a share of the range their searches could use. Everything not listed is the same.</div>`}</div>` : ""}`;
}

export function drawCompare(host, models) {
  const horns = chartHorns(models), xlim = hzLimits(horns), svg = k => host.querySelector(`[data-draw="${k}"]`);
  const profile = shared(models, m => m.window) ? models[0].profile : null, held = models.length <= 3 ? models.map(m => m.held) : [];
  for (const p of ["h", "v"]) drawBeam(svg("beam-" + p), horns, p, { xlim, H: beside(models) ? 330 : 480, corridor: corridorOf(profile, p), held });
  if (svg("walls")) drawWall(svg("walls"), horns, { H: 260 });
  drawDi(svg("di"), horns, { xlim });
  drawLoad(svg("load"), horns, { xlim });
  drawOnAxis(svg("axis"), horns, { xlim });
  const paint = view => {
    models.forEach((m, i) => hasMaps(m) && drawMaps(host.querySelector(`[data-maps="${i}"]`), horns[i], { view, H: models.length > 2 ? 250 : 320, planes: 2, xlim,
      edges: { h: corridorEdges(m.profile, "h"), v: corridorEdges(m.profile, "v") }, target: { h: m.t.coverage_h_deg, v: m.t.coverage_v_deg } }));
    for (const b of host.querySelectorAll("[data-isoview]")) b.setAttribute("aria-pressed", String(b.dataset.isoview === view));
  };
  paint(mapView());
  for (const b of host.querySelectorAll("[data-isoview]")) b.addEventListener("click", () => paint(mapView(b.dataset.isoview)));
}
