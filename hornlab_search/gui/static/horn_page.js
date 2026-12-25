// horn_page.js — one horn: what it does, what it could be improved on, and where it came from.
//
// explorer.js loads the horn and owns its address, its follow-up searches and its design checks; this module turns the
// server's answers into the page. The layout and the wording are the run page's, so a horn reads the same wherever it
// is opened. Every number is stored or read off stored samples. A thing that was not stored is named, never filled in.
import { beamDomain, beamLegendHtml, beamSvg, holdPlaneHtml } from "./beam.js";
import { isobarLegendHtml } from "./charts.js";
import { TERMS as GLOSSARY, tip } from "./glossary.js";
import { drawBeam, drawDi, drawLoad, drawMaps, drawOffAxis, drawOnAxis, drawStray, drawWall, hzLimits, mapToggleHtml, mapView, response, strayPoints } from "./horn_charts.js";
import { paramTipHtml } from "./paramtips.js";
import { costSentence, heldBy, heldSentence, holdTilesHtml, hornKey, midCutHtml, paramTableHtml, runWindow, loadFigHtml, scoreTableHtml, swingTileHtml } from "./run_page.js";
import { compareHref, trayButtonHtml } from "./tray.js";
import { init3d } from "./view3d.js";

const esc = s => String(s ?? "").replace(/[&<>"']/g, c => ({"&": "&amp;", "<": "&lt;", ">": "&gt;", '"': "&quot;", "'": "&#39;"}[c]));
const num = v => typeof v === "number" && Number.isFinite(v);
const hz = f => f >= 1000 ? `${+(f / 1000).toFixed(f < 9950 ? 1 : 0)} kHz` : `${Math.round(f)} Hz`;
const three = v => num(v) ? String(+v.toPrecision(4)) : "–";
const day = iso => { const t = new Date(iso || ""); return Number.isFinite(+t) ? t.toLocaleDateString(undefined, { year: "numeric", month: "short", day: "numeric" }) : ""; };
const ordinal = n => `${n}${n % 100 > 10 && n % 100 < 14 ? "th" : ["th", "st", "nd", "rd"][n % 10] || "th"}`;
const fidelity = tier => tier === "verify" ? "verified" : "screened";

/** How a horn was found, in words. */
export const methodWords = m => {
  if (!m) return "origin not recorded";
  if (m.startsWith("bo_study:")) return `found by Bayesian optimisation (${m.slice(9)} policy)`;
  if (m.startsWith("study:")) return "found in an optimisation study (policy not recorded)";
  return ({ search_cma: "found by a CMA search", search_cma_strict: "found by a CMA search (strict protocol)",
            cma_me: "found by a diversity search (CMA-ME)", cma_mae: "found by a diversity search (CMA-MAE)",
            verification: "a higher-fidelity re-check of an earlier horn", "run_algorithm:fixed_candidate": "a hand-picked candidate",
            "run_algorithm:matched_screen": "a matched re-screen", unknown: "origin not recorded" })[m] || m;
};

/** Everything the page shows, worked out once. `d` is the Explorer's record of the horn; `run` is what its own run says
 *  (place, terms, limits) and `dp` its stored solve. Either may be null, and `missing` says why the solve is. */
export function hornModel(d, run = null, dp = null, missing = "") {
  const o = d.observation, c = d.curves, r = response(dp, c), sv = run?.scoring_view || null, t = run?.target || {}, profile = sv?.profile || null;
  const hold = num(d.home?.h_deg) ? d.home : run?.hold || d.home || { reason: "no stored beamwidth samples" };
  const band = num(t.band_lo_hz) && num(t.band_hi_hz) ? [t.band_lo_hz, t.band_hi_hz] : null, label = d.run || run?.run || {};
  const lo = Object.fromEntries(["h", "v"].map(p => [p, dp?.score_window?.[p + "_lo_hz"] ?? sv?.coverage?.[p + "_lo_hz"] ?? null]));
  const horn = { name: "this horn", color: "--best", r }, swing = num(dp?.load_swing?.db) ? dp.load_swing : d.load_swing || dp?.load_swing || null;
  return { d, o, c, r, run, dp, missing, t, sv, profile, hold, swing, band, label, horn,
           held: r ? heldBy(r, { hold, profile, lo, bandLo: t.band_lo_hz, bandHi: t.band_hi_hz }) : {},
           window: runWindow(profile), xlim: r ? hzLimits([horn], band) : null, name: label.name || `${o.family || "Unnamed"} horn`,
           best: run?.rank === 1, hasShape: !!(o.has_mesh || dp?.profile?.h?.length) };
}

/** Name used on the compare chips: a run finds many horns, so the hash goes with it. */
export const hornLabel = (name, hash) => `${name || "horn"} · ${String(hash).slice(0, 6)}`;

/** Side beams: anything above −6 dB outside the main lobe, as far as the stored cuts can tell. */
export function sideBeams(o, c) {
  const peaks = ["h", "v"].map(p => (c?.[`outside_peak_${p}_db`] || []).filter(num)), worst = Math.max(...peaks.flat());
  const unread = !peaks[0].length ? "; H not measured" : !peaks[1].length ? "; V not measured" : "";
  if (peaks.flat().length) return (worst > -6 ? `up to ${worst.toFixed(1).replace("-", "−")} dB` : "none above −6 dB") + unread;
  const [h, v] = ["h", "v"].map(p => o.scalars?.[`n_multilobe_${p}`]);
  if (!num(h) || !num(v)) return "not measured";
  return h || v ? `at ${[h && `${h} H`, v && `${v} V`].filter(Boolean).join(" and ")} solved points` : "none above −6 dB";
}

/** Lowest and highest directivity over the band a horn is judged on. `sphere` is false only when the solve says it was
 *  estimated from the cuts, and null when nothing says how it was worked out. */
export function diRange(r) {
  const at = (r?.freqs || []).map((f, i) => [f, r.di?.[i]]).filter(([f, v]) => f >= 880 && f <= 8100 && num(v)).map(x => x[1]);
  return at.length ? { lo: Math.min(...at), hi: Math.max(...at), sphere: r.di_source ? r.di_source === "balloon" : null } : null;
}

/** Where the throat starts to load the driver, in words. A horn already loaded at its lowest solved point only gives a
 *  bound, and one that never gets there says so. */
export function loadsFrom(o, r = null) {
  const at = o.features?.loading_onset_hz ?? o.scalars?.f_load_hz ?? null, status = o.features?.loading_status;
  if (!num(at)) return { value: "–", note: status === "not_reached" ? "never reaches 0.7 ρc" : "not measured" };
  const bound = status ? status === "censored_low" : at <= (r?.freqs[0] ?? 0) * 1.001;
  return bound ? { value: `≤ ${hz(at)}`, note: "already loaded at the lowest point solved" } : { value: hz(at), note: "above 0.7 ρc from there" };
}

// ---------------------------------------------------------------- the top of the page, on all three tabs

export function headHtml(m, { gen = "" } = {}) {
  const { o, label, run, d } = m, L = d.links || {};
  const tags = [`<span class="pill ${o.tier === "verify" ? "good" : ""}" title="${o.tier === "verify" ? "Solved at verification fidelity" : "Solved once at screening fidelity: quick and coarser"}">${fidelity(o.tier)}</span>`,
    m.best ? `<span class="pill" title="Lowest score among the ${run.of} solved designs of its run">best score of its run</span>` : "",
    o.exclusion ? `<span class="pill warn">${esc(o.exclusion)}</span>` : "",
    o.physical_id_conflict ? `<span class="pill warn" title="Another solve of this same design with a different solver version gave different curves; both are kept">two different solves</span>` : ""];
  const made = day(run?.solve?.created_utc), meta = [`<span class="mono">${esc(o.design_hash)}</span>`, esc(o.family || "typology not recorded"), esc(methodWords(o.method)) + (made ? ` on ${esc(made)}` : ""),
    label.brief || o.brief_name ? `brief ${esc(label.brief || o.brief_name)}` : "", L.run ? `<a href="${esc(L.run)}">its run →</a>` : "",
    ...(L.studies || []).map(s => `<a href="${esc(s.href)}">its study →</a>`)].filter(Boolean).join(" · ");
  return `<div class="run-head"><h2>${esc(m.name)}</h2><span class="run-head-tags">${tags.join("")}</span>
    ${trayButtonHtml(o.key, hornLabel(label.name || o.family, o.design_hash))}<div class="fav-slot" data-fav></div><p class="run-head-meta">${meta}</p></div>
    <div class="kpis run-kpis">${tilesHtml(m, gen)}</div><div class="run-facts">${factsHtml(m)}</div>`;
}

export function tilesHtml(m, gen = "") {
  const { o, run, label } = m, dims = o.dims_mm || run?.dims, j = run?.j ?? o.native_j, top = run?.best, load = loadsFrom(o, m.r), v900 = m.hold.v_900_deg;
  const tile = (head, value, note, cls = "") => `<div class="kpi ${cls}"><span>${head}</span><b>${value}</b><em>${note}</em></div>`;
  const version = label.fitness ? `F ${esc(label.fitness)}` : num(label.objective_version) ? `J v${label.objective_version}` : "";
  const gap = top && !m.best && num(j) && num(top.j) ? ` · <a href="${esc(compareHref([o.key.replace(/[^/]+$/, top.hash), o.key], gen))}" title="Put it beside the best score of its run">+${(j - top.j).toFixed(2)} vs best</a>` : "";
  return holdTilesHtml(m.hold, m.held, m.window)
    + tile(tip("dims", "Size"), dims ? dims.map(v => Math.round(v)).join(" × ") : "–", dims ? "mm, W × H × D" : "not recorded")
    + tile(`${tip("J", "Score")} <small>${version}</small>`, num(j) ? j.toFixed(2) : "–", !num(j) ? "not stored" : run?.rank ? `#${run.rank} of ${run.of}${gap}` : "lower is better", "kpi-key")
    + tile(`<span title="From this frequency up the throat resistance stays above 0.7 of ρc, so the driver has a load to push on">Loads from</span>`, load.value, load.note) + swingTileHtml(m.swing)
    + tile(`<span title="What a woofer has to meet if you cross near 900 Hz">V at 900 Hz</span>`, num(v900) ? (v900 >= 180 ? "180°+" : `${v900.toFixed(0)}°`) : "–", num(v900) ? "vertical opening" : "not measured");
}

export function factsHtml(m) {
  const { r, t, run, o, c, d } = m, di = diRange(r), slope = o.scalars?.di_slope_db_per_dec, fact = (k, v) => `<div class="kpi"><span>${k}</span><b>${v}</b></div>`;
  const pinned = atLimits(run?.limits), asked = t.coverage_h_deg || t.coverage_v_deg, others = d.same_geometry?.length;
  return [asked ? fact(tip("bw", "Asked for"), `${t.coverage_h_deg ?? "–"} × ${t.coverage_v_deg ?? "–"}°`) : "",
    m.band ? fact(tip("band", "Band"), `${hz(m.band[0])} – ${hz(m.band[1])}`) : "",
    di ? fact(tip("di_db", "Directivity"), `${di.lo.toFixed(1)} – ${di.hi.toFixed(1)} dB${num(slope) ? `, ${slope >= 0 ? "+" : "−"}${Math.abs(slope).toFixed(1)} dB/decade` : ""}${di.sphere === false ? " (estimated from the cuts)" : ""}`) : "",
    fact(`<span title="Level outside the main beam, from the stored cuts">Side beams</span>`, sideBeams(o, c)),
    r ? fact("Solve", `${r.freqs.length} frequencies, ${hz(r.freqs[0])} – ${hz(r.freqs[r.freqs.length - 1])}`) : fact("Solve", "no stored curves"),
    run?.limits?.length ? fact(tip("pinned", "At a search limit"), pinned.length ? `${pinned.length} of ${run.limits.length} shape numbers` : "none") : "",
    others ? fact("Same shape", `solved ${others} other time${others === 1 ? "" : "s"}`) : ""].filter(Boolean).join("");
}

/** Shape numbers that sit at an end of the range their search could use: within 2 % of it, as the run page counts. */
export function atLimits(limits) {
  return (limits || []).flatMap(p => {
    const edge = 0.02 * (p.hi - p.lo);
    return !num(p.value) || !(edge > 0) ? [] : p.value <= p.lo + edge ? [{ ...p, side: "low", at: p.lo }] : p.value >= p.hi - edge ? [{ ...p, side: "high", at: p.hi }] : [];
  });
}

/** Score terms of this horn beside its run's best. The same sum, the same run, so the columns can be compared. */
export function scoreRows(run) {
  const b = run?.breakdown;
  if (!b?.available) return [];
  const paid = b.rows.map(x => ({ key: x.key, label: GLOSSARY[x.key]?.label || (x.key === "unattributed" ? "Penalty / other" : x.key), best: x.best,
    wLabel: x.weight == null ? "not a term" : x.weight ? `×${x.weight}` : "(w=0)", seed: run.rank === 1 ? null : x.seed }));
  return paid.sort((a, z) => (a.key === "unattributed") - (z.key === "unattributed") || (z.best || 0) - (a.best || 0));
}

const NO_RUN = "The run pages cannot address the folder this horn is stored in, so its score terms and search limits are not shown.";
const scoreHtml = m => {
  const rows = scoreRows(m.run);
  if (!rows.length) return `<p class="muted">${esc(m.run ? m.run.breakdown?.reason || "No score terms are stored for this horn." : NO_RUN)}</p>`;
  const sum = m.run.breakdown.best;
  return `<p class="fig-lead">${costSentence(rows, "this horn")}</p>${scoreTableHtml(rows, { main: "This", other: "Run's best", swing: m.swing })}
    <div class="cap">Lower is better, and only against horns of this brief and score version.${sum?.total != null ? ` The terms add up to ${sum.sum.toFixed(3)}; the stored score is ${sum.total.toFixed(3)}.` : ""}${m.run.regenerated ? ` Scored again from its stored response; the search stored ${num(m.run.regenerated.stored_j) ? m.run.regenerated.stored_j.toFixed(3) : "no score"}.` : ""}</div>`;
};

function shapeNumbersHtml(m) {
  const { run, dp } = m, name = run?.run?.name, label = k => paramTipHtml(name, k, k);
  const flat = Object.entries(run?.fixed || {}).filter(([, v]) => v != null && typeof v !== "object");
  const listed = flat.length || run ? flat : Object.entries(dp?.params || {}).filter(([, v]) => v != null && typeof v !== "object");
  const list = listed.length ? `<div class="horn-fixed">${listed.map(([k, v]) => `<div>${label(k)} <b>${esc(num(v) ? three(v) : v)}</b></div>`).join("")}</div>` : "";
  if (!run?.limits?.length) return list || `<p class="muted">${esc(run ? "No shape numbers are stored for this horn." : NO_RUN)}</p>`;
  return `<div class="cap">Most influential first. The dot is this horn, the bar where the six best designs of its run sit.</div>${paramTableHtml(run.limits, label, { main: "This" })}
    ${list ? `<details class="cap-more"><summary>${listed.length} more that its search held fixed</summary>${list}</details>` : ""}`;
}

// ---------------------------------------------------------------- Overview

export function overviewHtml(m) {
  const { o, r, d, dp } = m, L = d.links || {}, beam = (p, word) => `<div class="fig"><h3>${tip("bw", "Beamwidth (−6 dB)")} — ${word}</h3>
      <p class="fig-lead">${heldSentence(m.held[p], p, m.window)}</p><svg data-draw="beam-${p}"></svg></div>`;
  const small = (key, title, note) => `<div class="fig"><h3>${title}</h3><div class="${key === "off" ? `legend" data-off-key` : `cap"`}>${note}</div><svg data-draw="${key}"></svg></div>`;
  const maps = !!(r?.polar?.polar_h?.length || r?.polar?.polar_v?.length), lacks = [!m.hasShape && "mesh", dp && !maps && "polar response"].filter(Boolean);
  const notes = [lacks.length ? `The ${lacks.join(" and ")} of this horn ${lacks.length > 1 ? "are" : "is"} not in this runs folder, so its ${[!m.hasShape && "shape", dp && !maps && "directivity maps"].filter(Boolean).join(" and ")} cannot be drawn.` : "",
    dp ? "" : `Its full solve could not be read here: ${esc(m.missing || L.note || "the run pages cannot address this folder")}. The curves below come from the index, which keeps no polar maps, on-axis level or reactance.`].filter(Boolean);
  return `${notes.map(n => `<p class="run-noshape muted" role="note">${n}</p>`).join("")}
    <div class="run-top${m.hasShape ? "" : " no-shape"}${maps ? "" : " no-maps"}"${m.hasShape || maps ? "" : " hidden"}>
      <div class="fig run-shape"><div class="fig-head"><h3>Shape</h3><span class="cap" data-3d-note role="status"></span></div>
        <div data-v3d class="run-3d-box" title="Drag to orbit, scroll to zoom, right-drag to pan"><div class="view3d-fallback">Loading 3D…</div></div>
        <svg data-draw="wall"></svg><div class="legend" title="Cuts through the solved mesh, same mm scale, throat at the bottom"><span><i style="color:var(--best)"></i>cut through the wall, H and V</span></div></div>
      <div class="fig run-iso"><div class="fig-head"><h3>${tip("polar", "Directivity (isobars)")}</h3><div class="run-iso-opts">${L.balloon ? `<a href="${esc(L.balloon)}">3D balloon →</a>` : ""}${mapToggleHtml()}</div></div>
        <div class="maps iso-maps" data-maps></div>
        <details class="cap-more"><summary>How to read these maps</summary>${isobarLegendHtml({ target: !!(m.t.coverage_h_deg || m.t.coverage_v_deg), corridor: !!m.profile, preferred: !!m.profile, over: false })}
          <div class="cap">Level relative to on-axis, in 3 dB steps; the heavier line is the −6 dB edge. Colour is interpolated between the ${r?.freqs.length ?? 0} solved frequencies, ticked under the axis. A lobe narrower than the angle spacing cannot show.</div></details></div>
    </div>
    ${r ? `<div class="grid2">${beam("h", "horizontal")}${beam("v", "vertical")}</div>
    <div class="cap horn-beam-key">Solid: solved samples. Dashed: the angle this horn averages, so the distance between the two is its wobble.${m.window ? " Shaded: where its brief lets that one angle sit." : m.profile ? " Shaded: the corridor its brief scored." : ""}${r.main_h || r.main_v ? " Grey: the main beam alone, where a side beam widens the −6 dB width." : ""}</div>
    <div class="run-curves">${small("di", tip("di_db", "Directivity index"), { true: "Over the full sphere at each solved frequency.", false: "Estimated from the stored cuts: read its shape, not its level." }[diRange(r)?.sphere] || "How far the beam concentrates the sound.")}
      ${small("axis", `${tip("on_axis", "On-axis response")} (mean removed)`, "Relative level, not calibrated SPL.")}
      <div class="fig"><h3>${tip("z_re", "Throat impedance")}</h3>${loadFigHtml(m.swing, `<svg data-draw="load"></svg>`, { reactance: !!dp })}</div>
      ${maps ? small("off", "Off-axis levels, horizontal, relative to on-axis", "") : ""}</div>` : `<p class="card muted">No response curves are stored for this horn, so nothing about its beam can be shown.</p>`}
    <div class="run-search"><div class="fig"><h3>${tip("J", "Score")}: what costs points</h3>${scoreHtml(m)}</div>
      <div class="fig"><h3>${tip("knob", "Shape parameters")}</h3>${shapeNumbersHtml(m)}</div></div>
    <details class="fig run-more"><summary><b>Record</b> <span class="muted">where it is stored, size basis, identity</span></summary>${recordHtml(m)}</details>`;
}

function recordHtml(m) {
  const { o, run, d } = m, can = o.ledger?.canonical || {}, sz = o.size || {}, s = run?.solve || {}, row = (k, v) => v ? `<dt>${k}</dt><dd>${v}</dd>` : "";
  const copies = (o.dup_of ? [o.dup_of] : o.dup_keys || []);
  return `<dl class="ex-kv">${row("Stored at", esc(o.key))}${row("Index", esc(d.generation))}
    ${row("Size basis", `${esc(o.dims_source || "unknown")}, ${esc(sz.scope || "scope unknown")}; the solved surface, a printed shell adds its wall`)}
    ${row("Solver", [s.backend && esc(s.backend), num(s.n_dof ?? o.n_dof) && `${s.n_dof ?? o.n_dof} unknowns`, num(s.n) && `design ${s.n} of its search`, o.solver_sha && `beat_bem ${esc(String(o.solver_sha).slice(0, 10))}`].filter(Boolean).join(" · "))}
    ${row("Listening distance", num(o.features?.distance_m ?? o.distance_m) ? `${o.features?.distance_m ?? o.distance_m} m` : "")}
    ${can.status === "exact_complete" ? row("Home700 V11 score", `${can.j_acoustic.toFixed(3)} (one common yardstick for the V11 cohort)`) : ""}
    ${row("Identity", `response ${esc(o.physical_id || "unknown")} · metrics ${esc(String(o.metrics_sha256 || "").slice(0, 12))}`)}
    ${row(o.dup_of ? "Same response, first stored at" : "Same response also at", copies.map(esc).join("<br>"))}
    ${row("Different response, same design", (o.response_variants || []).map(esc).join("<br>"))}</dl>`;
}

const half = arr => arr.map(([f, v]) => [f, v / 2]);
/** The brief's scored corridor for one plane as chart edges; null when this brief has none. */
export function corridorOf(profile, plane) {
  const side = k => (profile?.freqs_hz || []).map((f, i) => [f, profile[`${plane}_${k}`]?.[i]]).filter(x => num(x[1]));
  const bottom = side("min"), top = side("max");
  return bottom.length > 1 && top.length > 1 ? { bottom, top } : null;
}
export function corridorEdges(profile, plane) {
  const c = corridorOf(profile, plane), pref = (profile?.freqs_hz || []).map((f, i) => [f, profile[plane + "_pref"]?.[i]]).filter(x => num(x[1]));
  return c && { min_plus: half(c.bottom), max_plus: half(c.top), pref_plus: pref.length > 1 ? half(pref) : null, pref_minus: pref.length > 1 ? half(pref) : null };
}

/** Draw the Overview's figures. Everything is drawn at once: a page scrolled quickly must not show empty boxes. */
export function drawOverview(host, m, meshUrl) {
  const { r, xlim, horn, held, profile, t, dp } = m, svg = k => host.querySelector(`[data-draw="${k}"]`);
  if (m.hasShape) { shape3d(host, meshUrl, dp?.profile); drawWall(svg("wall"), [horn]); }
  const maps = host.querySelector("[data-maps]"), edges = { h: corridorEdges(profile, "h"), v: corridorEdges(profile, "v") };
  const paint = view => {
    drawMaps(maps, horn, { view, H: maps.clientWidth > 1250 ? 480 : 320, xlim, edges, target: { h: t.coverage_h_deg, v: t.coverage_v_deg } });
    for (const b of host.querySelectorAll("[data-isoview]")) b.setAttribute("aria-pressed", String(b.dataset.isoview === view));
  };
  if (!maps.closest("[hidden], .no-maps")) paint(mapView());
  for (const b of host.querySelectorAll("[data-isoview]")) b.addEventListener("click", () => paint(mapView(b.dataset.isoview)));
  if (!r) return;
  for (const p of ["h", "v"]) drawBeam(svg("beam-" + p), [horn], p, { xlim, corridor: corridorOf(profile, p), target: t[`coverage_${p}_deg`], held: [held] });
  drawDi(svg("di"), [horn], { xlim });
  drawOnAxis(svg("axis"), [horn], { xlim });
  drawLoad(svg("load"), [horn], { xlim, swing: m.swing });
  drawOffAxis(svg("off"), horn, { xlim, key: host.querySelector("[data-off-key]") });
}

async function shape3d(host, url, profile) {
  const el = host.querySelector("[data-v3d]"), note = host.querySelector("[data-3d-note]");
  if (!el) return;
  try {
    const r = await fetch(url), mesh = await r.json().catch(() => ({}));
    if (!r.ok) throw new Error(mesh.error || String(r.status));
    if (!el.isConnected) return;
    let shadows = true;
    try { shadows = localStorage.getItem("hl-v3d-shadows") !== "0"; } catch { /* storage blocked */ }
    await init3d(el, mesh, profile || null, null, shadows, { fill: true, controls: false });
    if (note) note.textContent = `stored solve mesh, ${mesh.n_tris ?? "?"} triangles${mesh.decimated ? ", thinned for display" : ""}`;
  } catch (e) { if (el.isConnected) el.innerHTML = `<div class="view3d-fallback">No 3D view: ${esc(e.message)}</div>`; }
}

// ---------------------------------------------------------------- Improve

/** Where one plane strays most from the angle it holds, in words. Read off solved samples. */
export function straySentence(m, plane) {
  const x = m.held[plane], P = plane.toUpperCase();
  if (!x) return `<b>${P}</b>: too few solved points in its band to say what it holds.`;
  const at = strayPoints(m.r.freqs, m.r["bw_" + plane], x).filter(p => num(p[1])).sort((a, b) => Math.abs(b[1]) - Math.abs(a[1]))[0];
  return `<b>${P}</b>: ${heldSentence(x, plane, m.window).replace(/^Averages/, "averages").replace(/\.$/, "")}. ${at && Math.abs(at[1]) >= 1 ? `It strays most at ${hz(at[0])}: ${Math.abs(at[1]).toFixed(0)}° ${at[1] < 0 ? "narrower" : "wider"}.` : ""}`;
}

export function improveHtml(m, nextHtml) {
  const pinned = atLimits(m.run?.limits), limits = pinned.length ? `<div class="tbl-wrap"><table class="param-table"><thead><tr><th>Shape number</th><th class="r">This horn</th><th class="r">Its search allowed</th><th></th></tr></thead><tbody>${
      pinned.map(p => `<tr><td class="mono">${paramTipHtml(m.run.run?.name, p.key, p.key)}</td><td class="r"><b>${three(p.value)}</b></td><td class="r muted">${three(p.lo)} to ${three(p.hi)}</td><td>at its ${p.side} end</td></tr>`).join("")}</tbody></table></div>
      <div class="cap">The search could not try anything past these ends. Whether that would help is untested; a follow-up search can open them.</div>`
    : `<p class="muted">${m.run?.limits?.length ? "None. Every shape number sits inside the range its search could use." : "The limits of its search are not stored."}</p>`;
  return `<div class="run-search horn-improve">
      <div class="fig"><h3>How far it strays from the angle it holds</h3>${m.r ? `<p class="fig-lead">${straySentence(m, "h")}</p><p class="fig-lead">${straySentence(m, "v")}</p>
        <div class="legend"><span><i style="color:var(--cat-1)"></i>H</span><span><i style="color:var(--cat-2)"></i>V</span></div><svg data-draw="stray"></svg>
        <div class="cap">Beam width minus this horn's own average, at each solved frequency. A horn that holds one constant angle stays on the zero line.</div>` : `<p class="muted">No beam width is stored for this horn.</p>`}</div>
      <div class="fig"><h3>${tip("J", "Score")}: what costs points</h3>${scoreHtml(m)}</div>
      <div class="fig"><h3>Shape numbers at the end of their range</h3>${limits}</div></div>
    ${nextHtml}
    <div class="fig horn-checks"><div class="fig-head"><h3>Design checks</h3><span class="cap" data-di-source></span></div><div data-di-content aria-live="polite"><p class="muted">Looking for this horn in the published archive…</p></div></div>`;
}

export const drawImprove = (host, m) => { if (m.r) drawStray(host.querySelector('[data-draw="stray"]'), m.r, m.held, { H: 300 }); };

// ---------------------------------------------------------------- History

const link = (key, gen, text) => `<a href="#/explorer?${esc(String(new URLSearchParams({ horn: key, ...(gen ? { gen } : {}) })))}">${text}</a>`;
const scoreCell = (j, label) => num(j) ? `<b>${j.toFixed(2)}</b> <span class="muted">${label?.fitness ? `F ${esc(label.fitness)}` : num(label?.objective_version) ? `v${label.objective_version}` : ""}</span>` : "–";
const GOALS = { refine: "refine", explore: "explore", bayes: "model study", same_route_control: "control", treatment: "one change" };

/** `siblings`: the same design solved elsewhere, as Explorer records. `follow`: setups saved from this horn's page. */
export function historyHtml(m, { siblings = [], follow = null, gen = "" } = {}) {
  const { o, d, run, window } = m, lin = d.lineage, name = m.label.name;
  const all = [{ ...d, mine: true }, ...siblings], domain = beamDomain(all.map(x => x.curves), { window });
  const solves = `<div class="tbl-wrap"><table class="run-designs horn-solves"><thead><tr><th>Solve</th><th>Fidelity</th><th class="rd-beam">Beam width</th><th>Holds H</th><th>Holds V</th><th class="r">Score</th><th>Response</th></tr></thead><tbody>${
    all.map(x => { const y = x.observation; return `<tr${x.mine ? ` class="is-best"` : ""}><td>${x.mine ? `<b>${esc(x.run?.name || y.run)}</b> <span class="muted">this page</span>` : link(y.key, gen, esc(x.run?.name || y.run))}</td><td>${fidelity(y.tier)}${x.curves ? `, ${x.curves.freqs_hz.length} frequencies` : ""}</td>
      <td class="rd-beam">${beamSvg(x.curves, { W: 300, H: 44, domain, hold: x.home, window, spark: true, label: `Beam width of ${y.key}` }) || "–"}</td>${["h", "v"].map(p => `<td>${holdPlaneHtml(x.home, p, { letter: false, bar: true, window })}</td>`).join("")}
      <td class="r">${scoreCell(y.native_j, x.run)}</td><td>${x.mine ? "" : y.physical_id && y.physical_id === o.physical_id ? "identical" : "its own solve"}</td></tr>`; }).join("")}</tbody></table></div>
    <div class="cap">${beamLegendHtml({ window })}</div>`;
  const ran = (follow || []).flatMap(f => f.runs.map(r => ({ f, r }))), waiting = (follow || []).filter(f => !f.runs.length);
  const comparable = r => r.brief === m.label.brief && r.objective_version === m.label.objective_version && (r.fitness || null) === (m.label.fitness || null);
  const later = follow == null ? `<p class="muted">The saved setups could not be read.</p>` : !follow.length ? `<p class="muted">None yet. The Improve tab prepares one.</p>`
    : `${ran.length ? `<div class="tbl-wrap"><table class="run-designs horn-later"><thead><tr><th>Search</th><th>Kind</th><th>Best horn holds H</th><th>Holds V</th><th class="r">W × H × D mm</th><th class="r">Best score</th><th class="r">vs this horn</th><th></th></tr></thead><tbody>${
      ran.map(({ f, r }) => `<tr><td><a href="#/run/${esc(r.id)}" title="${esc(r.name)}">${midCutHtml(r.name)}</a></td><td>${esc(GOALS[f.goal || f.arm] || f.goal || f.arm || "–")}</td>${["h", "v"].map(p => `<td>${holdPlaneHtml(r.hold, p, { letter: false, bar: true, window })}</td>`).join("")}
        <td class="r">${r.dims ? [r.dims.mouth_w_mm, r.dims.mouth_h_mm, r.dims.depth_mm].map(Math.round).join(" × ") : "–"}</td><td class="r">${scoreCell(r.best_j, r)}</td>
        <td class="r muted">${comparable(r) && num(r.best_j) && num(o.native_j) ? `${r.best_j <= o.native_j ? "−" : "+"}${Math.abs(r.best_j - o.native_j).toFixed(2)}` : `<span title="Scored for another brief or score version">other brief</span>`}</td>
        <td class="r">${r.best_hash ? `<a href="${esc(compareHref([o.key, hornKey(r.id, r.best_hash)], gen))}">Compare</a>` : ""}</td></tr>`).join("")}</tbody></table></div>` : ""}
      ${waiting.length ? `<details class="cap-more"${ran.length ? "" : " open"}><summary>${waiting.length} saved setup${waiting.length === 1 ? "" : "s"} not launched here</summary><ul class="horn-list">${waiting.map(f => `<li><span class="mono">${esc(f.setup)}</span> <span class="muted">${esc([GOALS[f.goal || f.arm] || f.arm || "", day(f.created_utc)].filter(Boolean).join(", "))}</span></li>`).join("")}</ul></details>` : ""}`;
  const from = lin ? `<p>A search started from ${lin.parent_key ? link(lin.parent_key, gen, `horn ${esc(lin.design_hash || lin.parent_key)}`) : "another horn"} <span class="muted">(setup ${esc(lin.setup)}${lin.parent_in_snapshot ? "" : "; that horn is not in this index"}${lin.setup_changed ? "; the setup file was edited after saving" : ""})</span>.</p>`
    : `<p>${esc(methodWords(o.method).replace(/^./, s => s.toUpperCase()))}${name && d.links?.run ? ` in <a href="${esc(d.links.run)}">${esc(name)}</a>` : ""}${run?.solve?.n != null ? `, the ${run.solve.n === 0 ? "design it started from" : `${ordinal(run.solve.n)} design it tried`}` : ""}. No earlier horn is recorded as its parent.</p>`;
  return `<div class="fig"><h3>Where it came from</h3>${from}</div>
    <div class="fig"><h3>Other solves of this exact shape</h3>${siblings.length ? solves : `<p class="muted">None. This is its only solve.</p>`}</div>
    <div class="fig"><h3>Searches started from this horn</h3>${later}</div>
    <div class="fig horn-checks"><div class="fig-head"><h3>Experiments and warm starts</h3><span class="cap" data-di-source></span></div><div data-di-content aria-live="polite"><p class="muted">Looking for the companion index…</p></div></div>`;
}
