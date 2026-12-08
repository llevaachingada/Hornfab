// Horn + woofer: quick two-way check (#/hw/quick). One solved horn, one woofer, one box.
// The server does all acoustics (system/quick_two_way.py); this page only displays them.
const esc = s => String(s ?? "").replace(/[&<>"']/g, c => ({"&": "&amp;", "<": "&lt;", ">": "&gt;", '"': "&quot;", "'": "&#39;"}[c]));
const link = u => /^https?:\/\//.test(u || "") ? u : "";
const num = (v, unit = "", d = 0) => v == null || !Number.isFinite(+v) ? "–" : `${(+v).toFixed(d)}${unit ? " " + unit : ""}`;
const FIELDS = ["horn", "woofer", "cd", "box", "volume", "tuning", "port", "xo", "load"];
const DEFAULTS = {woofer: "faitalpro_10pr320", cd: "HF1440-8", box: "vented", volume: "50", tuning: "42", port: "80", load: "0.7"};
const MATCH = {close: "close", fair: "fair", poor: "poor"};
const LIMIT = {xmax: "cone travel", p_aes: "power", port: "port air speed"};
let seq = 0;

async function getJson(url) {
  const r = await fetch(url);
  const body = await r.json().catch(() => ({}));
  if (!r.ok || body.error) throw new Error(body.error || `HTTP ${r.status}`);
  return body;
}

/** Log-frequency line chart. Nulls break the line, so a gap is never drawn as data. */
export function chartSvg(freqs, series, {label, unit, marks = [], lo, hi}) {
  const W = 640, H = 240, L = 44, R = 12, T = 12, B = 30;
  const x0 = Math.log(freqs[0]), x1 = Math.log(freqs[freqs.length - 1]);
  const sx = f => L + (Math.log(f) - x0) / (x1 - x0) * (W - L - R);
  const sy = v => H - B - (Math.min(hi, Math.max(lo, v)) - lo) / (hi - lo) * (H - B - T);
  const path = ys => {
    let out = "", pen = false;
    ys.forEach((y, i) => { if (y == null) { pen = false; return; } out += `${pen ? "L" : "M"}${sx(freqs[i]).toFixed(1)},${sy(y).toFixed(1)}`; pen = true; });
    return out;
  };
  const ticks = [20, 30, 50, 100, 200, 400, 600, 1000, 1500, 2000, 2500].filter(f => f >= freqs[0] - 1 && f <= freqs[freqs.length - 1] + 1);
  const rows = [0, .25, .5, .75, 1].map(t => lo + t * (hi - lo));
  return `<figure style="margin:0"><svg viewBox="0 0 ${W} ${H}" style="width:100%;height:auto" role="img" aria-label="${esc(label)}">
    ${rows.map(v => `<line x1="${L}" x2="${W - R}" y1="${sy(v)}" y2="${sy(v)}" stroke="var(--rule)" stroke-width=".7"/><text x="${L - 6}" y="${sy(v) + 4}" font-size="11" text-anchor="end" fill="var(--label)">${Math.round(v)}</text>`).join("")}
    ${ticks.map(f => `<text x="${sx(f)}" y="${H - 10}" font-size="11" text-anchor="middle" fill="var(--label)">${f >= 1000 ? f / 1000 + "k" : f}</text>`).join("")}
    ${marks.filter(m => m.hz >= freqs[0] && m.hz <= freqs[freqs.length - 1]).map(m => `<line x1="${sx(m.hz)}" x2="${sx(m.hz)}" y1="${T}" y2="${H - B}" stroke="var(--ink)" stroke-dasharray="4 3"/><text x="${sx(m.hz) + 4}" y="${T + 10}" font-size="11" fill="var(--ink)">${esc(m.text)}</text>`).join("")}
    ${series.map(s => `<path d="${path(s.y)}" fill="none" stroke="${s.color}" stroke-width="1.8"${s.dash ? ` stroke-dasharray="${s.dash}"` : ""}/>`).join("")}
  </svg><figcaption class="hint">${esc(label)} (${esc(unit)}, frequency in Hz): ${series.map(s => `<span style="color:${s.color}">━</span> ${esc(s.name)}${s.dash ? " (dashed)" : ""}`).join(" · ")}</figcaption></figure>`;
}

export function resultHtml(d) {
  const m = d.match, s = m.selected, b = d.bass, g = m.suggested, ms = d.measurements;
  const headline = !s ? "No crossover can be judged: this horn has no usable beam width between 400 and 2500 Hz."
    : g && s.hz === g.hz ? `Try a crossover near ${g.hz} Hz`
    : g ? `At ${s.hz} Hz. The suggested crossover is ${g.hz} Hz`
    : `At ${s.hz} Hz. No frequency passes all three checks for this pairing`;
  const c = m.curve, spl = [...b.curve.spl_2v83_db, ...b.curve.spl_max_db].filter(v => v != null);
  const facts = ms ? `<section class="card"><h3>Independent measurements: ${esc(d.woofer.name)}</h3>
      ${ms.upper_crossover ? `<p><b>Useful up to about ${num(ms.upper_crossover.hz, "Hz")}.</b> ${esc(ms.upper_crossover.reason)} <a href="${esc(link(ms.upper_crossover.source_url))}" target="_blank" rel="noopener">Source</a></p>` : ""}
      <ul>${(ms.facts || []).map(f => `<li>${esc(f.text)} <a href="${esc(link(f.source_url))}" target="_blank" rel="noopener">${esc(f.source_type || "source").replace(/_/g, " ")}</a></li>`).join("")}</ul></section>`
    : `<section class="card"><h3>Independent measurements</h3><p class="hint">None on file for this woofer. Only maker data is used.</p></section>`;
  return `<section class="card"><h3 data-quick-headline>${esc(headline)}</h3>
      ${s ? `<div class="kpis">
        <div class="kpi"><span>Beam match</span><b>${esc(MATCH[s.match] || "unknown")}</b><small>woofer ${s.edge_difference_h_db == null ? "not comparable" : `${num(Math.abs(s.edge_difference_h_db), "dB", 1)} ${s.edge_difference_h_db >= 0 ? "wider" : "narrower"}`} at the horn's edge</small></div>
        <div class="kpi"><span>Horn coverage here</span><b>${num(s.horn_h_deg)}° × ${num(s.horn_v_deg)}°</b><small>horizontal × vertical</small></div>
        <div class="kpi"><span>Throat loading</span><b>${num(s.horn_load, "", 2)}</b><small>your minimum: ${num(m.load_threshold, "", 2)}</small></div>
        <div class="kpi"><span>First vertical null</span><b>${s.vertical_null_deg == null ? "none" : `±${num(s.vertical_null_deg)}°`}</b><small>estimate, sources ${num(m.center_spacing_mm, "mm")} apart</small></div>
        <div class="kpi"><span>Bass reaches</span><b>${num(b.f3_hz, "Hz")}</b><small>−3 dB, half space</small></div>
      </div>${s.cautions.length ? `<ul class="alert warn">${s.cautions.map(x => `<li>${esc(x)}</li>`).join("")}</ul>` : ""}` : ""}
      ${m.good_hz.length ? `<p class="hint">Passes driver limit, loading and beam match: ${m.good_hz.map(r => `${r[0]}–${r[1]} Hz`).join(", ")}. Lower usually means a taller listening window.</p>` : ""}
    </section>
    <section class="card">${chartSvg(c.freqs_hz, [{name: "horn horizontal", y: c.horn_h_deg, color: "var(--accent)"}, {name: "horn vertical", y: c.horn_v_deg, color: "var(--accent)", dash: "5 3"}, {name: `woofer (${m.woofer_beam.basis})`, y: c.woofer_deg, color: "var(--cat-2)"}],
      {label: "Beam width at −6 dB", unit: "degrees", lo: 0, hi: 180, marks: s ? [{hz: s.hz, text: `${s.hz} Hz`}] : []})}</section>
    <section class="card"><h3>Bass: ${esc(d.woofer.name)} in ${num(b.volume_l, "L")} ${esc(b.kind)}</h3>
      ${chartSvg(b.curve.freqs_hz, [{name: "at 2.83 V", y: b.curve.spl_2v83_db, color: "var(--accent)"}, {name: "maximum", y: b.curve.spl_max_db, color: "var(--cat-2)"}],
        {label: "Bass level at 1 m, half space", unit: "dB SPL", lo: Math.floor(Math.min(...spl) / 10) * 10, hi: Math.ceil(Math.max(...spl) / 10) * 10})}
      <div class="tbl-wrap"><table><thead><tr><th></th><th>40 Hz</th><th>63 Hz</th><th>100 Hz</th></tr></thead><tbody>
        <tr><th scope="row">Maximum level</th>${["40", "63", "100"].map(f => `<td>${num(b.max_spl_db[f], "dB")}</td>`).join("")}</tr>
        <tr><th scope="row">Limited by</th>${["40", "63", "100"].map(f => `<td>${esc(LIMIT[b.limited_by[f]] || b.limited_by[f])}</td>`).join("")}</tr></tbody></table></div>
      <p class="hint">Cone travel limit used: ${num(d.woofer.excursion.used_mm, "mm", 1)} (${esc(d.woofer.excursion.basis)}${d.woofer.excursion.used_mm < d.woofer.excursion.published_mm ? `; datasheet says ${num(d.woofer.excursion.published_mm, "mm", 1)}` : ""}).</p>
      <p class="hint">${b.kind === "vented" ? `Port: ${num(b.port_diameter_mm, "mm")} round, ${num(b.port_length_mm, "mm")} long. ` : ""}Smallest-footprint cabinet: about ${b.cabinet_ext_mm.join(" × ")} mm (W × H × D). Other shapes with the same volume work too.</p>
      ${b.problems.map(p => `<p class="alert warn">${esc(p)}</p>`).join("")}</section>
    ${d.levels ? `<section class="card"><h3>Starting level</h3><p>Turn the horn ${d.levels.horn_gain_db <= 0 ? "down" : "up"} about <b>${num(Math.abs(d.levels.horn_gain_db), "dB")}</b>. ${esc(d.levels.note)}</p></section>` : ""}
    ${facts}
    ${d.alternatives ? `<section class="card"><h3>Every woofer on this horn, in this box</h3><div class="tbl-wrap"><table>
      <thead><tr><th>Woofer</th><th>Suggested crossover</th><th>Beam match</th><th>Bass reaches</th><th>Max at 40 Hz</th><th>Measured</th><th></th></tr></thead><tbody>
      ${d.alternatives.map(a => `<tr><td>${esc(a.name)}</td><td>${a.suggested ? num(a.suggested.hz, "Hz") : "none"}</td><td>${esc(a.suggested ? MATCH[a.suggested.match] : "–")}</td>
        <td>${a.box_error ? `<span title="${esc(a.box_error)}">box does not suit</span>` : num(a.f3_hz, "Hz")}</td><td>${num(a.max_40_db, "dB")}</td><td>${a.measured ? "yes" : "maker data"}</td>
        <td><button type="button" class="btn btn-sm" data-use-woofer="${esc(a.id)}">Use</button></td></tr>`).join("")}</tbody></table></div></section>` : ""}
    <section class="card"><h3>What this does not tell you</h3><ul>${d.limits.map(x => `<li>${esc(x)}</li>`).join("")}</ul>
      <p><a class="btn" href="#/explorer?${esc(new URLSearchParams({horn: d.horn.key, gen: d.horn.generation}))}">Open this horn</a>
        <button type="button" class="btn" data-quick-download>Download result (JSON)</button></p></section>`;
}

export async function viewHwQuick(root, query = "") {
  const mine = ++seq, q = new URLSearchParams(query);
  root.innerHTML = `<p class="hint" role="status">Loading horns and woofers…</p>`;
  let o;
  try { o = await getJson("/api/hw/quick-options"); }
  catch (e) { if (mine === seq) root.innerHTML = `<p class="alert error" role="alert">${esc(e.message)}</p>`; return; }
  if (mine !== seq) return;
  const val = k => q.get(k) ?? DEFAULTS[k] ?? "";
  const horn = q.get("horn") || o.default_horn || "", known = o.horns.some(h => h.id === horn);
  const opt = (v, t, cur) => `<option value="${esc(v)}"${v === cur ? " selected" : ""}>${esc(t)}</option>`;
  root.innerHTML = `<div class="stack" style="gap:16px" id="hw-quick">
    <div><div class="eyebrow">Horn + woofer</div><h2>Quick two-way check</h2>
      <p>Pick a solved horn, a woofer and a box. See whether the beams match, where to cross over and how low it plays. Nothing is solved or saved.</p></div>
    ${o.notes.map(n => `<p class="alert warn">${esc(n)}</p>`).join("")}
    <form class="card" data-quick-form><div style="display:flex;flex-wrap:wrap;gap:12px;align-items:end">
      <label>Horn <select name="horn">${known || !horn ? "" : opt(horn, `Selected horn ${horn.split("/").pop()}`, horn)}${o.horns.map(h => opt(h.id, h.name, horn)).join("")}</select></label>
      <label>Woofer <select name="woofer">${o.woofers.map(w => opt(w.id, w.name + (w.measured ? " (measured)" : ""), val("woofer"))).join("")}</select></label>
      <label>Compression driver <select name="cd">${opt("", "not chosen", val("cd"))}${o.compression_drivers.map(c => opt(c.id, `${c.name} ${c.ohm} Ω, ${c.exit}${c.min_hz ? `, from ${c.min_hz} Hz` : ""}`, val("cd"))).join("")}</select></label>
      <label>Box <select name="box">${opt("vented", "vented", val("box"))}${opt("sealed", "sealed", val("box"))}</select></label>
      <label>Net volume (L) <input name="volume" type="number" min="2" max="500" step="any" required value="${esc(val("volume"))}" style="width:6em"></label>
      <label data-vented>Tuning (Hz) <input name="tuning" type="number" min="15" max="120" step="any" value="${esc(val("tuning"))}" style="width:6em"></label>
      <label data-vented>Port area (cm²) <input name="port" type="number" min="5" max="800" step="any" value="${esc(val("port"))}" style="width:6em"></label>
      <label>Crossover (Hz) <input name="xo" type="number" min="400" max="2500" step="any" placeholder="suggest" value="${esc(val("xo"))}" style="width:7em"></label>
      <label title="Re(z) at the throat. 1 is full loading.">Minimum loading <input name="load" type="number" min="0.05" max="2" step="0.05" value="${esc(val("load"))}" style="width:5em"></label>
      <button class="btn primary" type="submit">Check</button></div>
      <p class="hint">For any other horn, open it in <a href="#/explorer">Explorer</a> and choose "Try with a woofer". Check that the driver's exit fits the horn's throat.</p></form>
    <div data-quick-result class="stack" style="gap:16px" aria-live="polite"></div></div>`;
  const form = root.querySelector("[data-quick-form]"), out = root.querySelector("[data-quick-result]");
  const sync = () => form.querySelectorAll("[data-vented]").forEach(l => { l.hidden = form.elements.box.value !== "vented"; });
  let last = null, run = 0;
  const check = async () => {
    const p = new URLSearchParams();
    for (const k of FIELDS) { const v = String(form.elements[k].value).trim(); if (v) p.set(k, v); else if (k === "cd") p.set(k, ""); }
    if (!p.get("horn")) { out.innerHTML = `<p class="alert warn">No horn data yet. Load the Explorer data bundle first.</p>`; return; }
    history.replaceState(null, "", "#/hw/quick?" + p);
    const n = ++run; last = null;
    out.innerHTML = `<p class="hint">Checking…</p>`;
    try {
      const d = await getJson("/api/hw/quick?all=1&" + p);
      if (mine !== seq || n !== run) return;
      last = d; out.innerHTML = resultHtml(d);
    } catch (e) { if (mine === seq && n === run) out.innerHTML = `<p class="alert error" role="alert">${esc(e.message)}</p>`; }
  };
  form.addEventListener("change", sync);
  form.addEventListener("submit", e => { e.preventDefault(); check(); });
  out.addEventListener("click", e => {
    const use = e.target.closest("[data-use-woofer]");
    if (use) { form.elements.woofer.value = use.dataset.useWoofer; check(); form.scrollIntoView({block: "start"}); return; }
    if (e.target.closest("[data-quick-download]") && last) {
      const url = URL.createObjectURL(new Blob([JSON.stringify(last, null, 1)], {type: "application/json"}));
      const a = document.createElement("a"); a.href = url; a.download = `two-way-${last.horn.design_hash}-${last.woofer.id}.json`; a.click(); URL.revokeObjectURL(url);
    }
  });
  sync(); await check();
}
