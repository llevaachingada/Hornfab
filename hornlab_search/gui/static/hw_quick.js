// Horn + woofer: quick two-way check (#/hw/quick). One solved horn, one woofer, one box.
// The server does all acoustics (system/quick_two_way.py); this page only displays them.
import { AXES, chart, css } from "./charts.js";
import { hornHref, hornParts, mountHornPicker } from "./horn_picker.js";
import { howSureHtml } from "./how_sure.js";

const esc = s => String(s ?? "").replace(/[&<>"']/g, c => ({"&": "&amp;", "<": "&lt;", ">": "&gt;", '"': "&quot;", "'": "&#39;"}[c]));
const link = u => /^https?:\/\//.test(u || "") ? u : "";
const num = (v, unit = "", d = 0) => v == null || !Number.isFinite(+v) ? "–" : `${(+v).toFixed(d)}${unit ? " " + unit : ""}`;
const deg = v => v == null || !Number.isFinite(+v) ? "–" : `${Math.round(v)}°`;
const FIELDS = ["woofer", "cd", "box", "volume", "tuning", "port", "xo", "load"];
const DEFAULTS = {woofer: "faitalpro_10pr320", cd: "HF1440-8", box: "vented", volume: "50", tuning: "42", port: "80", load: "0.7"};
const LIMIT = {xmax: "cone travel", p_aes: "power", port: "port air speed"};
/** The boxes the joint model has are for 10 and 12 inch woofers; any other size has none to offer. */
const boxFor = sd => sd > 260 && sd < 430 ? "10in_28L" : sd >= 430 && sd < 640 ? "12in" : "";
let seq = 0;

async function getJson(url) {
  const r = await fetch(url);
  const body = await r.json().catch(() => ({}));
  if (!r.ok || body.error) throw new Error(body.error || `HTTP ${r.status}`);
  return body;
}

export function tilesHtml(d) {
  const m = d.match, s = m.selected, b = d.bass, g = m.suggested, key = f => d.levels && num(Math.abs(d.levels.horn_gain_db), f);
  const tile = (head, value, note, cls = "", why = "") => `<div class="kpi ${cls}"${why ? ` title="${esc(why)}"` : ""}><span>${head}</span><b>${value}</b><em>${note}</em></div>`;
  const cross = !s ? tile("Crossover", "–", "no usable beam width between 400 and 2500 Hz", "kpi-key")
    : g && s.hz === g.hz ? tile("Cross over near", `${g.hz} Hz`, "the lowest that passes all three checks", "kpi-key", "Compression driver's limit, throat load and beam match")
    : g ? tile("Crossover", `${s.hz} Hz`, `suggested: ${g.hz} Hz`, "kpi-key") : tile("Crossover", `${s.hz} Hz`, "no frequency passes all three checks", "kpi-key");
  const here = !s ? "" : tile("Beam match", esc(s.match || "unknown"), s.edge_difference_h_db == null ? "not comparable" : `woofer ${num(Math.abs(s.edge_difference_h_db), "dB", 1)} ${s.edge_difference_h_db >= 0 ? "wider" : "narrower"} at the horn's edge`, "",
      "Woofer level at the angle where the horn is 6 dB down. Within 2 dB is called close, within 4 dB fair")
    + tile("Horn beam", `${deg(s.horn_h_deg)} × ${deg(s.horn_v_deg)}`, "H × V at the crossover")
    + tile("Throat load", num(s.horn_load, "", 2), `your minimum: ${num(m.load_threshold, "", 2)}`)
    + tile("Vertical null", s.vertical_null_deg == null ? "none" : `±${deg(s.vertical_null_deg)}`, m.center_spacing_mm ? `first one; sources ${num(m.center_spacing_mm, "mm")} apart` : "spacing not known");
  return `<div class="kpis run-kpis" data-quick-tiles>${cross}${here}${tile("Bass reaches", num(b.f3_hz, "Hz"), "−3 dB, half space")}
    ${tile("Max at 40 Hz", num(b.max_spl_db["40"], "dB"), `limit: ${esc(LIMIT[b.limited_by["40"]] || b.limited_by["40"] || "–")}`)}${d.levels ? tile("Horn level", `${d.levels.horn_gain_db <= 0 ? "−" : "+"}${key("dB")}`, "to start from", "", d.levels.note) : ""}</div>
    ${s?.cautions?.length ? `<p class="alert warn" role="status">${s.cautions.map(esc).join(". ")}.</p>` : ""}`;
}

/** What to do with the pairing next. Nothing here starts a solve. */
export function nextHtml(d, gen = "") {
  const {run, design} = hornParts(d.horn.key), box = boxFor(d.woofer.sd_cm2);
  const place = new URLSearchParams({mode: "build", run, design, ...(box ? {box} : {})});
  return `<div class="card run-next"><b>Next</b>
    <a href="#/hw/installed?${esc(place)}" title="Set the spacing, then check clearance and whether this speaker is already solved">Place it on a box →</a>
    <a href="#/hw/new?${esc(new URLSearchParams({design, run, drivers: d.woofer.id}))}" title="A CPU screen over box sizes and drivers">Try many boxes and drivers →</a>
    <a href="${esc(hornHref(d.horn.key, gen))}">Open this horn →</a><button type="button" class="btn btn-sm" data-quick-download>Download result</button></div>`;
}

export function resultHtml(d, gen = "") {
  const m = d.match, b = d.bass, ms = d.measurements, at = d.woofer.id;
  const rows = ["40", "63", "100"].map(f => `<tr><th scope="row">${f} Hz</th><td class="r">${num(b.max_spl_db[f], "dB")}</td><td>${esc(LIMIT[b.limited_by[f]] || b.limited_by[f])}</td></tr>`).join("");
  return `${tilesHtml(d)}
    <div class="grid2">
      <div class="fig"><div class="fig-head"><h3>Beam width at −6 dB</h3><div class="legend"><span><i style="color:var(--cat-1)"></i>horn, horizontal</span><span><i style="color:var(--cat-2)"></i>horn, vertical</span><span><i class="dash" style="color:var(--ink)"></i>woofer (${esc(m.woofer_beam.basis)})</span></div></div>
        <svg data-quick-beam></svg><p class="cap">${m.good_hz.length ? `Shaded: passes the driver's limit, your minimum load and the beam match (${m.good_hz.map(r => `${r[0]} – ${r[1]} Hz`).join(", ")}). Lower usually means a taller listening window.` : "No crossover between 400 and 2500 Hz passes the driver's limit, your minimum load and the beam match together."}</p></div>
      <div class="fig"><div class="fig-head"><h3>Bass: ${esc(d.woofer.name)}, ${num(b.volume_l, "L")} ${esc(b.kind)}</h3><div class="legend"><span><i style="color:var(--cat-3)"></i>at 2.83 V</span><span><i style="color:var(--ink)"></i>loudest it can go</span></div></div>
        <svg data-quick-bass></svg><p class="cap">At 1 m in half space, before baffle step and room.</p></div></div>
    ${b.problems.map(p => `<p class="alert warn">${esc(p)}</p>`).join("")}
    ${nextHtml(d, gen)}
    <div class="grid2 quick-more">
      ${d.alternatives ? `<div class="fig"><h3>Every woofer on this horn, in this box</h3><p class="cap">In name order, not a ranking. Click one to use it.</p><div class="tbl-wrap"><table class="run-designs quick-woofers">
        <thead><tr><th>Woofer</th><th class="r">Cross at</th><th>Beam</th><th class="r">Bass to</th><th class="r">At 40 Hz</th></tr></thead><tbody>
        ${d.alternatives.map(a => `<tr data-use-woofer="${esc(a.id)}"${a.id === at ? ` class="is-best" aria-current="true"` : ""}><td><button type="button" class="linkish">${esc(a.name)}</button>${a.measured ? ` <small class="muted" title="An independent measurement is on file">measured</small>` : ""}</td><td class="r">${a.suggested ? num(a.suggested.hz, "Hz") : "none"}</td><td>${esc(a.suggested ? a.suggested.match : "–")}</td>
          ${a.box_error ? `<td colspan="2" class="muted" title="${esc(a.box_error)}">box does not suit</td>` : `<td class="r">${num(a.f3_hz, "Hz")}</td><td class="r">${num(a.max_40_db, "dB")}</td>`}</tr>`).join("")}</tbody></table></div></div>` : ""}
      <div class="stack">
        <div class="fig"><h3>Loudest it can go, and why</h3><div class="tbl-wrap"><table class="run-designs"><thead><tr><th></th><th class="r">Level</th><th>Limited by</th></tr></thead><tbody>${rows}</tbody></table></div>
          <p class="cap">Cone travel used: ${num(d.woofer.excursion.used_mm, "mm", 1)} (${esc(d.woofer.excursion.basis)}${d.woofer.excursion.used_mm < d.woofer.excursion.published_mm ? `; datasheet says ${num(d.woofer.excursion.published_mm, "mm", 1)}` : ""}).
          ${b.kind === "vented" ? `Port: ${num(b.port_diameter_mm, "mm")} round, ${num(b.port_length_mm, "mm")} long. ` : ""}Smallest-footprint cabinet: about ${b.cabinet_ext_mm.join(" × ")} mm (W × H × D). Other shapes of the same volume work too.</p></div>
        <div class="fig"><h3>Independent measurements of this woofer</h3>${ms ? `${ms.upper_crossover ? `<p class="fig-lead"><b>Useful up to about ${num(ms.upper_crossover.hz, "Hz")}.</b> ${esc(ms.upper_crossover.reason)} <a href="${esc(link(ms.upper_crossover.source_url))}" target="_blank" rel="noopener">Source</a></p>` : ""}
          <ul class="quick-facts">${(ms.facts || []).map(f => `<li>${esc(f.text)} <a href="${esc(link(f.source_url))}" target="_blank" rel="noopener">${esc(f.source_type || "source").replace(/_/g, " ")}</a></li>`).join("")}</ul>` : `<p class="cap">None on file. Only maker data is used.</p>`}</div>
        <div class="fig"><h3>What this does not tell you</h3><ul class="quick-facts">${d.limits.map(x => `<li>${esc(x)}</li>`).join("")}</ul></div></div></div>`;
}

export function drawCharts(root, d) {
  const m = d.match, s = m.selected, c = m.curve, b = d.bass.curve, pts = (f, y) => f.map((x, i) => [x, y[i] ?? null]);
  const good = s && m.good_hz.find(r => s.hz >= r[0] && s.hz <= r[1]) || m.good_hz[0], A = AXES.beamwidth;
  chart(root.querySelector("[data-quick-beam]"), {
    xlog: true, xlim: [c.freqs_hz[0], c.freqs_hz[c.freqs_hz.length - 1]], ylim: [A.lo, A.hi], yticks: [0, 30, 60, 90, 120, 150, 180], xticks: [400, 600, 800, 1000, 1500, 2000, 2500],
    xlabel: "Hz", ylabel: "deg", H: 290, breakGaps: true, band: good, vlines: s ? [{x: s.hz, color: css("--label"), dash: true, label: `${s.hz} Hz`}] : [],
    ariaLabel: "Beam width of the horn and the woofer against frequency",
    series: [{pts: pts(c.freqs_hz, c.horn_h_deg), color: css("--cat-1"), w: 2, name: "horn, horizontal"}, {pts: pts(c.freqs_hz, c.horn_v_deg), color: css("--cat-2"), w: 2, name: "horn, vertical"},
      {pts: pts(c.freqs_hz, c.woofer_deg), color: css("--ink"), w: 2, dash: true, name: "woofer"}]});
  const all = [...b.spl_2v83_db, ...b.spl_max_db].filter(v => v != null), lo = Math.floor(Math.min(...all) / 10) * 10, hi = Math.ceil(Math.max(...all) / 10) * 10, ticks = [];
  for (let v = lo; v <= hi; v += 10) ticks.push(v);
  chart(root.querySelector("[data-quick-bass]"), {
    xlog: true, xlim: [b.freqs_hz[0], b.freqs_hz[b.freqs_hz.length - 1]], ylim: [lo, hi], yticks: ticks, xlabel: "Hz", ylabel: "dB SPL", H: 290, breakGaps: true,
    vlines: d.bass.f3_hz ? [{x: d.bass.f3_hz, color: css("--label"), dash: true, label: `−3 dB at ${num(d.bass.f3_hz)} Hz`}] : [], ariaLabel: "Bass level against frequency",
    series: [{pts: pts(b.freqs_hz, b.spl_2v83_db), color: css("--cat-3"), w: 2, name: "at 2.83 V"}, {pts: pts(b.freqs_hz, b.spl_max_db), color: css("--ink"), w: 2, name: "loudest"}]});
}

export async function viewHwQuick(root, query = "") {
  const mine = ++seq, q = new URLSearchParams(query), gen = q.get("gen") || "", pin = gen ? {gen} : {};
  root.innerHTML = `<p class="hint" role="status">Loading horns and woofers…</p>`;
  let o;
  try { o = await getJson(`/api/hw/quick-options?${new URLSearchParams(pin)}`); }
  catch (e) {
    if (mine !== seq) return;
    const now = new URLSearchParams(q); now.delete("gen");
    root.innerHTML = `<div class="stack"><h2>Quick two-way check</h2><p class="alert error" role="alert">${esc(e.message)}</p>${gen
      ? `<p>This link asks for an older copy of the horn index. <a href="#/hw/quick?${esc(now)}">Open the same horn in today's index</a>; its numbers may differ.</p>` : ""}</div>`;
    return;
  }
  if (mine !== seq) return;
  const val = k => q.get(k) ?? DEFAULTS[k] ?? "";
  let horn = q.get("horn") || o.default_horn || "";
  const opt = (v, t, cur) => `<option value="${esc(v)}"${v === cur ? " selected" : ""}>${esc(t)}</option>`;
  const field = (label, body, attrs = "") => `<label${attrs}><span>${label}</span>${body}</label>`;
  const number = (name, lo, hi, step, extra = "") => `<input name="${name}" type="number" min="${lo}" max="${hi}" step="${step}" value="${esc(val(name))}" ${extra}>`;
  root.innerHTML = `<div class="stack run-page" id="hw-quick">
    <div class="run-head"><h2>Quick two-way check</h2>${howSureHtml("estimate")}
      <p class="run-head-meta">Do the beams match, where to cross over, and how low does it play? Every change updates the page. Nothing is solved or saved.</p></div>
    ${o.notes.map(n => `<p class="alert warn">${esc(n)}</p>`).join("")}
    <div data-quick-horn></div>
    <form class="field-row" data-quick-form>
      ${field("Woofer", `<select name="woofer">${o.woofers.map(w => opt(w.id, w.name + (w.measured ? " (measured)" : ""), val("woofer"))).join("")}</select>`, ` class="wide"`)}
      ${field("Compression driver", `<select name="cd">${opt("", "not chosen", val("cd"))}${o.compression_drivers.map(c => opt(c.id, `${c.name} ${c.ohm} Ω, ${c.exit}${c.min_hz ? `, from ${c.min_hz} Hz` : ""}`, val("cd"))).join("")}</select>`, ` class="wide" title="Check that its exit fits the horn's throat"`)}
      ${field("Box", `<select name="box">${opt("vented", "vented", val("box"))}${opt("sealed", "sealed", val("box"))}</select>`)}
      ${field("Net volume, L", number("volume", 2, 500, "any", "required"))}${field("Tuning, Hz", number("tuning", 15, 120, "any"), " data-vented")}${field("Port, cm²", number("port", 5, 800, "any"), " data-vented")}
      ${field("Crossover, Hz", number("xo", 400, 2500, "any", `placeholder="suggest"`), ` title="Empty: the page suggests one"`)}${field("Least load", number("load", 0.05, 2, 0.05), ` title="Least throat resistance you accept at the crossover. 1 is full loading"`)}</form>
    <div data-quick-result class="stack run-page" aria-live="polite"></div></div>`;
  const form = root.querySelector("[data-quick-form]"), out = root.querySelector("[data-quick-result]");
  const sync = () => form.querySelectorAll("[data-vented]").forEach(l => { l.hidden = form.elements.box.value !== "vented"; });
  let last = null, run = 0, timer = null;
  const check = async () => {
    clearTimeout(timer);
    const n = ++run;
    if (!horn) { out.innerHTML = `<p class="muted">${o.notes.length ? "" : "Pick a horn to start."}</p>`; return; }
    if (!form.reportValidity()) return;
    const p = new URLSearchParams({horn});
    for (const k of FIELDS) { const v = String(form.elements[k].value).trim(); if (v || k === "cd") p.set(k, v); }
    if (gen) p.set("gen", gen);
    history.replaceState(null, "", "#/hw/quick?" + p);
    out.setAttribute("aria-busy", "true");                    // the last answer stays on screen until the next one is in
    try {
      const d = await getJson("/api/hw/quick?all=1&" + p);
      if (mine !== seq || n !== run || !root.isConnected) return;
      last = d; out.innerHTML = resultHtml(d, gen); drawCharts(out, d);
    } catch (e) { if (mine === seq && n === run) { last = null; out.innerHTML = `<p class="alert error" role="alert">${esc(e.message)}</p>`; } }
    if (n === run) out.removeAttribute("aria-busy");
  };
  form.addEventListener("input", e => { sync(); clearTimeout(timer); timer = setTimeout(check, e.target.type === "number" ? 450 : 0); });
  form.addEventListener("submit", e => { e.preventDefault(); check(); });
  out.addEventListener("click", e => {
    const use = e.target.closest("[data-use-woofer]");
    if (use) { form.elements.woofer.value = use.dataset.useWoofer; check(); root.querySelector("#hw-quick").scrollIntoView({block: "start"}); return; }
    if (e.target.closest("[data-quick-download]") && last) {
      const url = URL.createObjectURL(new Blob([JSON.stringify(last, null, 1)], {type: "application/json"}));
      const a = document.createElement("a"); a.href = url; a.download = `two-way-${last.horn.design_hash}-${last.woofer.id}.json`; a.click(); URL.revokeObjectURL(url);
    }
  });
  sync();
  await Promise.all([check(), mountHornPicker(root.querySelector("[data-quick-horn]"), {horn, gen, why: r => r.has_curves ? "" : "no beam-width curves stored",
    onPick: r => { horn = r.key; check(); }})]);
}
