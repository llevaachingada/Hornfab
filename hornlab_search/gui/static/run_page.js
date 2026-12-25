// run_page.js — what a run's page says about its horns: the angle the best one holds, what that horn pays points
// for, which shape numbers mattered, and which other horns the search found. Every function takes the server's
// answer and returns HTML or plain values; app.js places them on the page. Nothing here ranks across runs.
import { beamDomain, beamLegendHtml, beamSvg, holdPlaneHtml, windowMiss, wobbleBarHtml, HOLD_FROM_HZ, HOLD_TO_HZ } from "./beam.js";
import { tip } from "./glossary.js";
import { trayButtonHtml } from "./tray.js";

const esc = s => String(s ?? "").replace(/[&<>"']/g, c => ({"&": "&amp;", "<": "&lt;", ">": "&gt;", '"': "&quot;", "'": "&#39;"}[c]));
const num = v => typeof v === "number" && Number.isFinite(v);
const khz = f => f >= 1000 ? `${+(f / 1000).toFixed(f < 9950 ? 1 : 0)} kHz` : `${Math.round(f)} Hz`;
const PLANES = [["h", "H", "horizontal", "0.9–8 kHz"], ["v", "V", "vertical", "1.6–8 kHz"]];

/** A long name cut in its middle, because the names here differ at the end as often as at the start. */
export function midCutHtml(text, tail = 14) {
  const s = String(text ?? ""), at = s.length - tail;
  return at < 4 ? esc(s) : `<span class="mid-cut"><span>${esc(s.slice(0, at))}</span><span>${esc(s.slice(at))}</span></span>`;
}

/** The key one horn of a run has everywhere. Run ids write a nested folder as `a~b`; the key uses the real path. */
export const hornKey = (runId, hash) => `runs/${String(runId).replaceAll("~", "/")}/designs/${hash}`;
export function hornLink(runId, hash, tab = "") {
  return `#/explorer?horn=${encodeURIComponent(hornKey(runId, hash))}${tab ? `&tab=${tab}` : ""}`;
}

/** Where this brief lets each plane's ONE angle sit. Only when its range is the same at every scored frequency:
 *  a range that moves with frequency is no place for one constant angle, so that plane gets none. */
export function runWindow(profile) {
  const f = profile?.freqs_hz, out = { name: "range of this brief", from: {}, to: 0 };
  if (!Array.isArray(f)) return null;
  for (const [p] of PLANES) {
    const at = f.map((hz, i) => [hz, profile[`${p}_min`]?.[i], profile[`${p}_max`]?.[i]]).filter(x => num(x[1]) && num(x[2]));
    const moves = k => Math.max(...at.map(x => x[k])) - Math.min(...at.map(x => x[k]));
    if (at.length < 2 || moves(1) > 1 || moves(2) > 1) continue;
    out[p] = [Math.round(at[0][1]), Math.round(at[0][2])];
    out.from[p] = at[0][0];
    out.to = Math.max(out.to, at[at.length - 1][0]);
  }
  return out.h || out.v ? out : null;
}

/** One plane's angle and wobble over the band this brief scores, by the server's own rule (`plane_hold` in
 *  explorer/query.py): log-frequency mean width and the rms about it. Null below four measured points; `gaps`
 *  counts solved points in the band that have no width, so a reading over a hole says so. */
export function scoredHold(freqs, widths, from, to) {
  const band = (freqs || []).map((f, i) => [f, widths?.[i]]).filter(([f]) => f >= (from || 0) * 0.98 && f <= (to || Infinity) * 1.01);
  const pts = band.filter(([, v]) => num(v));
  if (pts.length < 4) return null;
  const x = pts.map(p => Math.log2(p[0])), w = x.map((v, i) => ((x[i + 1] ?? v) - (x[i - 1] ?? v)) / 2), W = w.reduce((a, b) => a + b, 0);
  const deg = pts.reduce((a, p, i) => a + w[i] * p[1], 0) / W;
  return { deg, wobble: Math.sqrt(pts.reduce((a, p, i) => a + w[i] * (p[1] - deg) ** 2, 0) / W),
           from: pts[0][0], to: pts[pts.length - 1][0], gaps: band.length - pts.length };
}

/** Each plane's angle and wobble over the band its own brief scores: from the corridor's first scored frequency, else
 *  that plane's scored onset (`lo`), else the brief's band. Without a stored brief there is only the reading every
 *  page shares, so it is that number and not a second one. */
export function heldBy({ freqs, bw_h, bw_v }, { hold = null, profile = null, lo = {}, bandLo = null, bandHi = null } = {}) {
  const read = (p, widths) => {
    const pref = profile?.[p + "_pref"], first = Array.isArray(pref) ? pref.findIndex(v => v != null) : -1;
    const from = first >= 0 ? profile.freqs_hz[first] : lo[p] ?? bandLo ?? null;
    return from == null && hold?.[p + "_deg"] != null
      ? { deg: hold[p + "_deg"], wobble: hold[p + "_wobble"], from: p === "h" ? 900 : 1600, to: 8000, gaps: 0 }
      : scoredHold(freqs, widths, from ?? HOLD_FROM_HZ[p], bandHi || HOLD_TO_HZ);      // a verify solve runs past the scored band
  };
  return { h: read("h", bw_h), v: read("v", bw_v) };
}

/** The sentence above a beamwidth chart: what this plane holds, how far it wanders, and where the brief lets it sit. */
export function heldSentence(x, plane, window = null) {
  if (!x) return "Too few solved points in the scored band to say what angle it holds.";
  const w = window?.[plane], miss = windowMiss(plane, x.deg, window);
  return `Averages <b>${x.deg.toFixed(0)}°</b> and wobbles <b>±${x.wobble.toFixed(1)}°</b> from ${khz(x.from)} to ${khz(x.to)}`
    + (w ? `; this brief allows ${w[0]}–${w[1]}°${miss ? `, so it sits <b>${miss}</b>` : ""}` : "")
    + (x.gaps ? ` (${x.gaps} solved point${x.gaps === 1 ? "" : "s"} there had no measurable width)` : "") + ".";
}

/** The two headline tiles. `hold` is the reading every page uses (same band in Explorer, Runs and here). Where the
 *  brief scores a plane over a clearly different band, that reading is shown too, each with its own band. */
export function holdTilesHtml(hold, scored = {}, window = null) {
  return PLANES.map(([p, L, word, band]) => {
    const s = scored[p], own = num(hold?.[p + "_deg"]) && num(hold?.[p + "_wobble"]);
    const deg = own ? hold[p + "_deg"] : s?.deg, wob = own ? hold[p + "_wobble"] : s?.wobble;
    const head = over => `<span><i class="hold-key hold-${p}" aria-hidden="true"></i>Holds ${L} <small>${esc(over)}</small></span>`;
    if (!num(deg)) return `<div class="kpi kpi-hold" title="${esc(hold?.reason || "no stored beamwidth")}">${head("")}<b>–</b><em>${esc(hold?.reason || "not measured")}</em></div>`;
    const range = window?.[p], miss = windowMiss(p, deg, window), notes = [];
    if (range) notes.push(miss ? `${miss} ${range[0]}–${range[1]}°` : `inside ${range[0]}–${range[1]}°`);
    if (own && s && Math.abs(Math.log2(s.from / HOLD_FROM_HZ[p])) > 0.25 && (Math.abs(s.deg - deg) >= 2 || Math.abs(s.wobble - wob) >= 1.5))
      notes.push(`<b>${s.deg.toFixed(0)}° ±${s.wobble.toFixed(1)}</b> from ${khz(s.from)}`);
    const title = `${word}: averages ${deg.toFixed(1)}° and wobbles ±${wob.toFixed(1)}° rms about it over ${own ? band : `${khz(s.from)}–${khz(s.to)}`}`
      + (notes.length > 1 || (own && s && notes.some(n => n.startsWith("<b>"))) ? `. This brief scores ${L} from ${khz(s.from)}: ${s.deg.toFixed(1)}° ±${s.wobble.toFixed(1)}° there` : "");
    return `<div class="kpi kpi-hold" title="${esc(title)}">${head(own ? band : `${khz(s.from)}–${khz(s.to)}`)}
      <b>${deg.toFixed(0)}° <span class="hold-wob">±${wob.toFixed(1)}</span>${wobbleBarHtml(wob, p)}</b>${notes.length ? `<em>${notes.join(" · ")}</em>` : ""}</div>`;
  }).join("");
}

/** The wall of one horn as two small cuts (horizontal, vertical), throat down. `extent` = {r, z0, z1} in mm is shared
 *  by a set of horns so their sizes compare. "" when there is no ordered wall outline to draw. */
export function shapeSvg(profile, { W = 150, H = 44, extent = shapeExtent([profile]), label = "" } = {}) {
  if (profile?.kind !== "section" || !extent) return "";
  const half = (W - 8) / 2, k = Math.min(half / (2 * extent.r), (H - 2) / (extent.z1 - extent.z0));
  const cut = (pts, cx) => pts?.length > 2 ? [1, -1].map(s =>
    `<path d="M${pts.map(([z, r]) => `${(cx + s * r * k).toFixed(1)},${(H - 1 - (z - extent.z0) * k).toFixed(1)}`).join("L")}Z"/>`).join("") : "";
  return `<svg class="shape-cuts" viewBox="0 0 ${W} ${H}" width="${W}" height="${H}" role="img" aria-label="${esc(label)}">${
    cut(profile.h, half / 2)}${cut(profile.v, W - half / 2)}</svg>`;
}

/** One mm scale for a set of wall outlines; null when none has any. */
export function shapeExtent(profiles) {
  const pts = profiles.flatMap(p => p?.kind === "section" ? [...(p.h || []), ...(p.v || [])] : []);
  if (!pts.length) return null;
  const z = pts.map(p => p[0]);
  return { r: Math.max(1, ...pts.map(p => Math.abs(p[1]))), z0: Math.min(...z), z1: Math.max(...z) };
}

// ---------------------------------------------------------------- load swing: the server reads it, these words show it

const octaves = gap => gap < 0.75 ? `1/${Math.round(1 / gap)} octave` : `${gap.toFixed(1)} octaves`;

/** How far a horn's throat load falls back after its peak: the number, and where. Without a reading, the reason. */
export function swingText(s) {
  if (!num(s?.db)) return { value: "–", note: s?.reason || "not measured" };
  return s.db < 0.05 ? { value: "none", note: "never falls back above 700 Hz" }
    : { value: `${s.db.toFixed(1)} dB`, note: `${s.peak.toFixed(2)} ρc at ${khz(s.peak_hz)}, ${s.dip.toFixed(2)} at ${khz(s.dip_hz)}` };
}
export const swingTileHtml = s => { const x = swingText(s); return `<div class="kpi"><span>${tip("load_swing", "Load swing")}</span><b>${x.value}</b><em>${esc(x.note)}</em></div>`; };

/** The same reading as a sentence. A peak under 700 Hz is named but not counted: the crossover turns the horn down there. */
export function swingSentence(s) {
  if (!num(s?.db)) return `Load swing not read: ${esc(s?.reason || "not measured")}.`;
  if (s.db < 0.05) return "Never falls back above 700 Hz, at the solved points.";
  const from = `<b>${s.peak.toFixed(2)}</b>`, to = `<b>${s.dip.toFixed(2)}</b> by ${khz(s.dip_hz)}: a swing of <b>${s.db.toFixed(1)} dB</b>.`;
  return s.peak_hz > 700 ? `Peaks at ${from} near ${khz(s.peak_hz)}, then falls back to ${to}`
    : `Falls from ${from} at 700 Hz to ${to}${s.below ? ` Its peak, ${s.below.r.toFixed(2)} at ${khz(s.below.hz)}, is below the range counted.` : ""}`;
}

/** The words around a throat-load chart: the reading above the plot, what the solved points can hide under it. */
export const loadFigHtml = (s, svg, { reactance = true } = {}) => `<div><p class="fig-lead">${swingSentence(s)}</p>
    <div class="cap">${reactance ? "Solid: resistance, best near 1 ρc. Dashed: reactance, + is mass-like." : "Resistance, best near 1 ρc."}</div></div>
  <div>${svg}${num(s?.gap_oct) ? `<div class="cap">Solved points are up to ${octaves(s.gap_oct)} apart; a narrower resonance could hide between them.</div>` : ""}</div>`;

const WHY = { steadiest: ["steadiest", "Its worse plane wobbles less than any other horn of this run. That is one fact, not a verdict: check its angle and its score"],
              smallest: ["smallest", "Smallest outer box among the better-scoring half of this run"],
              even_load: ["evenest load", "Its throat load falls back least among the better-scoring half of this run, and at least 1 dB less than the best score's. The home scores do not count this"] };

/** The different horns one run found, by its own score. `rep` is /api/run/<id>/designs. */
export function runDesignsHtml(rep, { runId, runName = "", bestHash = "", starred = {}, window = null } = {}) {
  const rows = rep?.designs || [];
  if (!rows.length) return `<p class="muted">${rep?.solved ? `${rep.solved} designs solved, but none kept its stored response, so they cannot be drawn or compared here.` : "No design of this run has solved yet."}</p>`;
  const domain = beamDomain(rows.map(r => r.curve), { window }), best = Math.min(...rows.map(r => r.j));
  const twin = new Map(rows.map(r => [r.hash, r.rank])), extent = shapeExtent(rows.map(r => r.profile));
  const holds = rows.some(r => num(r.hold?.h_deg) || num(r.hold?.v_deg));      // a run solved over a short band has none
  const loads = rows.some(r => num(r.load_swing?.db));
  return `<div class="tbl-wrap"><table class="run-designs"><thead><tr><th class="r rd-rank">#</th><th class="rd-beam">Beam width</th>${extent ? `<th class="rd-shape" title="Cut through the wall, all horns at the same scale">Shape, H and V cut</th>` : ""}${holds ? `<th class="rd-hold">Holds H</th><th class="rd-hold">Holds V</th>` : ""}${loads ? `<th class="r rd-num">${tip("load_swing", "Load swing")}</th>` : ""}
      <th class="r rd-dims">W × H × D mm</th><th class="r rd-num">Score</th><th class="r rd-num">vs best</th><th>Horn</th><th></th></tr></thead><tbody>${rows.map(r => {
    const star = starred[r.hash], copy = r.near_copy_of, main = r.hash === bestHash;
    const tags = [main ? `<span class="pill good">best score, shown above</span>` : "", ...(r.why || []).filter(w => WHY[w]).map(w => `<span class="pill" title="${esc(WHY[w][1])}">${WHY[w][0]}</span>`),
      copy ? `<span class="muted">near copy of #${twin.get(copy) ?? copy}</span>` : "",
      r.similar ? `<span class="muted" title="Within 15 mm and 3° of this one">+${r.similar} like it</span>` : ""].join(" ");
    return `<tr data-href="${esc(hornLink(runId, r.hash))}"${main ? ` class="is-best"` : ""}><td class="r muted">${r.rank ?? ""}</td>
      <td class="rd-beam">${beamSvg(r.curve, { W: 300, H: 44, domain, hold: r.hold, window, spark: true, label: `Beam width of ${r.hash}` })}</td>
      ${extent ? `<td class="rd-shape">${shapeSvg(r.profile, { extent, label: `Wall of ${r.hash}, horizontal and vertical cut` }) || `<span class="muted" title="This horn's mesh is not in this runs folder">–</span>`}</td>` : ""}
      ${holds ? ["h", "v"].map(p => `<td>${holdPlaneHtml(r.hold, p, { letter: false, bar: true, window })}</td>`).join("") : ""}
      ${loads ? `<td class="r" title="${esc(swingText(r.load_swing).note)}">${swingText(r.load_swing).value}</td>` : ""}
      <td class="r">${r.dims ? r.dims.map(v => Math.round(v)).join(" × ") : "–"}</td><td class="r"><b>${r.j.toFixed(2)}</b></td>
      <td class="r muted">${r.j > best ? `+${(r.j - best).toFixed(2)}` : "best"}</td>
      <td><span class="rd-horn"><a class="mono" href="${esc(hornLink(runId, r.hash))}">${esc(r.hash)}</a>${star ? `<span class="fav-mark" title="${esc(star)}, owner favorite">★</span>` : ""}${tags}</span></td>
      <td class="r rd-do">${trayButtonHtml(hornKey(runId, r.hash), `${runName || r.hash} · ${String(r.hash).slice(0, 6)}`, { small: true })} <a href="${esc(hornLink(runId, r.hash, "improve"))}" title="Prepare a follow-up search that starts from this horn">Improve</a></td></tr>`;
  }).join("")}</tbody></table></div>`;
}

/** One line on how the list was made, so a folded or partly read run never looks complete. */
export function runDesignsNote(rep, window) {
  if (!rep?.designs?.length) return "";
  const n = v => Number(v).toLocaleString("en-US"), alike = `within 15 mm${rep.folded_by === "size" ? "" : " and 3°"}`;
  const reason = rep.designs.every(r => r.hold?.reason) && rep.designs[0].hold.reason;
  return [...(rep.kinds === 1 ? [`One horn: all ${n(rep.solved - (rep.no_response || 0))} solved designs are ${alike} of each other`]
      : [`${n(rep.kinds)} different horns among ${n(rep.solved)} solved designs, best score first`, `designs ${alike} count as one`]),
    reason ? `no held angle, because these were ${reason}` : "",
    rep.read < rep.solved ? `only the best ${n(rep.read)} were read` : "",
    rep.no_response ? `${n(rep.no_response)} left out: no stored response` : ""].filter(Boolean).join("; ") + `. ${beamLegendHtml({ window, held: !reason })}`;
}

/** Which terms cost a horn the most, in one sentence. The score is a sum of costs, so a big share is a weakness. */
export function costSentence(rows, who = "the best horn") {
  const paid = rows.filter(r => num(r.best) && r.best > 0).sort((a, b) => b.best - a.best), total = paid.reduce((a, r) => a + r.best, 0);
  if (!paid.length) return "";
  const pct = r => `${Math.round(r.best / total * 100)}%`;
  return `${paid[0].label} costs ${who} most: ${paid[0].best.toFixed(2)} of its ${total.toFixed(2)} points (${pct(paid[0])})`
    + (paid.length > 1 ? `, then ${paid.slice(1, 3).map(r => `${r.label} (${pct(r)})`).join(" and ")}` : "") + ".";
}

/** Score breakdown as a table: every weighted term, its cost for the horn shown (`best`) and the one it is set against
 *  (`seed`), and its share. The run page compares its best with its start; a horn's page compares it with its run's best. */
export function scoreTableHtml(rows, { main = "Best", other = "Start", swing = null } = {}) {
  const val = v => num(v) ? v : 0, off = rows.filter(r => r.wLabel === "(w=0)" && !val(r.best) && !val(r.seed)), used = rows.filter(r => !off.includes(r));
  const top = Math.max(...used.flatMap(r => [val(r.best), val(r.seed)]), 1e-9), total = used.reduce((a, r) => a + val(r.best), 0);
  const start = used.some(r => num(r.seed)), bar = (v, cls) => `<i class="${cls}" style="width:${(Math.max(0, val(v)) / top * 100).toFixed(1)}%"></i>`;
  return `<div class="tbl-wrap"><table class="score-table"><thead><tr><th>Term</th><th class="r">Weight</th><th aria-label="cost bars"></th><th class="r">${main}</th>${start ? `<th class="r">${other}</th>` : ""}<th class="r">Share</th></tr></thead><tbody>${
    used.map(r => `<tr><td>${tip(r.key, esc(r.label))}</td><td class="r muted">${esc(r.wLabel.replace(/^×/, ""))}</td>
      <td class="score-bars">${bar(r.best, "is-best")}${num(r.seed) ? bar(r.seed, "is-start") : ""}</td><td class="r"><b>${num(r.best) ? r.best.toFixed(2) : "–"}</b></td>
      ${start ? `<td class="r muted">${num(r.seed) ? r.seed.toFixed(2) : "–"}</td>` : ""}<td class="r">${total > 0 && num(r.best) ? `${Math.round(r.best / total * 100)}%` : "–"}</td></tr>`).join("")
  }</tbody></table></div>${off.length ? `<p class="cap">Not scored by this brief: ${off.map(r => esc(r.label)).join(", ")}.</p>` : ""}${
    num(swing?.db) && swing.db >= 1 && !rows.some(r => r.key === "z_smooth") ? `<p class="cap">No term measures the throat load's swing, ${swing.db.toFixed(1)} dB here.</p>` : ""}`;
}

/** The shape numbers the search varied: where one design sits inside each limit, and what moved the score. The run page
 *  marks its best design; a horn's page names itself (`main`) and passes its own numbers as `value`. */
export function paramTableHtml(sens, label = esc, { main = "Best" } = {}) {
  if (!sens?.length) return `<p class="muted">Not stored for this run: too few solved designs, or no search limits in its config.</p>`;
  const three = v => num(v) ? String(+v.toPrecision(4)) : "–";
  return `<div class="tbl-wrap"><table class="param-table"><thead><tr><th>${tip("knob", "Parameter")}</th><th class="r">Low</th><th>${main} ● and best six ▬</th><th class="r">High</th>
      <th class="r">${main}</th><th colspan="2">${tip("rho", "Influence")}</th><th>${tip("pinned", "At limit")}</th></tr></thead><tbody>${sens.map(p => {
    const at = v => num(v) && p.hi > p.lo ? Math.max(0, Math.min(100, (v - p.lo) / (p.hi - p.lo) * 100)) : null;
    const own = "value" in p ? p.value : p.best, b = at(own), l = at(p.top_lo), h = at(p.top_hi), rho = num(p.rho) ? p.rho : null;
    const pin = [[p.at_lo, "low"], [p.at_hi, "high"]].filter(([n]) => n >= 2).map(([n, w]) => `<span class="${n >= 4 ? "pill bad" : "muted"}" title="${n} of the 6 best designs sit at the ${w} limit${n >= 4 ? ": the search wants to go past it" : ""}">${n}/6 ${w}</span>`).join(" ");
    return `<tr><td class="mono">${label(p.key)}</td><td class="r muted">${three(p.lo)}</td>
      <td class="pbar" title="${esc(`${main.toLowerCase()} ${three(own)} between ${three(p.lo)} and ${three(p.hi)}${l != null && h != null ? `; the 6 best designs use ${three(p.top_lo)} to ${three(p.top_hi)}` : ""}`)}"><span>${
        l != null && h != null ? `<i style="left:${l.toFixed(1)}%;width:${Math.max(1, h - l).toFixed(1)}%"></i>` : ""}${b != null ? `<b style="left:${b.toFixed(1)}%"></b>` : ""}</span></td>
      <td class="r muted">${three(p.hi)}</td><td class="r"><b>${three(own)}</b></td>
      <td class="r">${rho == null ? "–" : (rho > 0 ? "+" : "") + rho.toFixed(2)}</td>
      <td class="rho" title="${rho == null ? "" : rho > 0 ? "a larger value scored worse" : "a larger value scored better"}"><span><i style="${rho == null ? "" : rho < 0 ? `right:50%;width:${(-rho * 50).toFixed(1)}%` : `left:50%;width:${(rho * 50).toFixed(1)}%`}"></i></span></td>
      <td>${pin}</td></tr>`;
  }).join("")}</tbody></table></div>`;
}
