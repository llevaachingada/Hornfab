// speakers.js — hornlab-search GUI   AGPL-3.0-or-later
// Complete speakers (horn + woofer + box solved together): a ranked list (#/speakers) and one page per
// speaker (#/speaker/<name>) laid out like a run page. Every number is the API's own; nothing is solved here.
import { chart, css, fmt, isobarLegendHtml, isobarMap } from "./charts.js";
import { initBalloon3d } from "./balloon.js";
import { sectionSvg } from "./hw_installed_visuals.js";
import { init3d } from "./view3d.js";
import { settingLabel } from "./hw_installed_directivity.js";
import { hornHref } from "./horn_picker.js";
import { howSureHtml } from "./how_sure.js";

const esc = s => String(s ?? "").replace(/[&<>"']/g, c => ({ "&": "&amp;", "<": "&lt;", ">": "&gt;", '"': "&quot;", "'": "&#39;" }[c]));
const n0 = v => v == null || !isFinite(v) ? "–" : String(Math.round(v));
const fmtHz = v => v == null || !isFinite(v) ? "–" : v >= 1000 ? `${Number((v / 1000).toFixed(2))} kHz` : `${Math.round(v)} Hz`;
const size = s => s.horn_w_mm ? `${n0(s.horn_w_mm)} × ${n0(s.horn_h_mm)} × ${n0(s.horn_d_mm)}` : "–";
const href = name => `#/speaker/${encodeURIComponent(name)}`;
const COL_H = "var(--cat-1)", COL_V = "var(--cat-2)";

const RESTART = "This page is newer than the running GUI. Close the GUI window and start it again.";
async function getJson(path) {
  const r = await fetch(path);
  if (r.status === 404 && path === "/api/hw/speakers") throw new Error(RESTART);
  if (!r.ok) throw new Error(`${r.status} ${(await r.text().catch(() => "")).slice(0, 200)}`);
  return r.json();
}
async function postJson(path, body, signal) {
  const r = await fetch(path, { method: "POST", headers: { "Content-Type": "application/json" }, body: JSON.stringify(body), signal });
  if (!r.ok) throw new Error(`${r.status} ${(await r.text().catch(() => "")).slice(0, 200)}`);
  return r.json();
}
/** This speaker's solves that came back from Boundary Lab, in words. Two solves with different physics are set side by side, never ranked. */
export function speakerLineHtml(rows, name) {
  const mine = rows.filter(r => r.speaker === name).slice(-3).reverse();
  return mine.length ? `<b>Boundary Lab</b><ul>${mine.map(r => `<li>Speaker score <b>${r.score.toFixed(2)}</b> ${r.box_air ? "with the real woofer and the air in the box" : "without box air"}, ${
    r.own_score.toFixed(2)} in HornFab's own solve. <a href="${href(r.filed)}">Open it →</a><small>${r.notes.map(esc).join(" ")}</small></li>`).join("")}</ul>` : "";
}
/** Hand a whole speaker to Boundary Lab. The server's own sentence comes back, also when it refuses. */
export async function sendSpeaker(name, setting) {
  const r = await fetch("/api/boundary-lab/speaker", { method: "POST", headers: { "Content-Type": "application/json" }, body: JSON.stringify({ name, setting }) });
  const j = await r.json().catch(() => ({}));
  if (!r.ok || j.error) throw new Error(j.error || `error ${r.status}`);
  return j;
}
const errorHtml = e => `<div class="alert error" role="alert"><b>Error:</b> ${esc(e.message || e)}</div>`;

// ── list ─────────────────────────────────────────────────────────
const SORTS = {
  score: ["Lowest score", s => s.score ?? Infinity], loss: ["Closest crossover match", s => s.loss_near_900 ?? Infinity],
  width: ["Narrowest horn", s => s.horn_w_mm ?? Infinity], h: ["Steadiest horizontal", s => s.h_rms_deg ?? Infinity],
  v: ["Steadiest vertical", s => s.v_rms_deg ?? Infinity], date: ["Newest", s => -Date.parse(s.date || 0)],
};

export function filterSpeakers(list, { q = "", woofer = "", show = "ranked", sort = "score" } = {}) {
  const needle = q.trim().toLowerCase();
  const key = (SORTS[sort] || SORTS.score)[1];
  return list.filter(s => (!needle || `${s.name} ${s.horn_design} ${s.box} ${s.series || ""}`.toLowerCase().includes(needle))
      && (!woofer || String(s.woofer_in) === woofer)
      && (show === "all" || (show === "full" ? s.solves.some(x => x.full_range) : s.score != null)))
    .sort((a, b) => key(a) - key(b) || a.name.localeCompare(b.name));
}

/** What the list was set to, as an address, so Back returns to the same list. Defaults stay out of it. */
const LIST_KEYS = { q: "", show: "ranked", woofer: "", sort: "score" };
export function listQuery(state) {
  const p = new URLSearchParams();
  for (const [k, d] of Object.entries(LIST_KEYS)) if ((state[k] ?? d) !== d) p.set(k, state[k]);
  return String(p);
}

export async function viewSpeakers(root, query = "") {
  const asked = new URLSearchParams(query);
  root.innerHTML = `<p class="muted">Loading speakers…</p>`;
  let d;
  try { d = await getJson("/api/hw/speakers"); } catch (e) { if (root.isConnected) root.innerHTML = errorHtml(e); return; }
  if (!root.isConnected) return;
  const full = d.speakers.filter(s => s.solves.some(x => x.full_range)).length;
  root.innerHTML = `<div class="stack" style="gap:20px">
    <div><div class="eyebrow">Horn + woofer</div><h2>Solved speakers</h2>
      <p class="muted" style="font-size:0.85rem">Horn, woofer and box solved together. Click one to see it in 3D with its directivity. Lower scores are better. Angles here are the horn alone.</p>${howSureHtml("together")}</div>
    <div class="filter-bar">
      <input id="spk-q" type="search" placeholder="Find by name…" aria-label="Find a speaker by name">
      <select id="spk-show" aria-label="Which speakers"><option value="ranked">Scored (${d.ranked})</option><option value="full">Solved to 8 kHz (${full})</option><option value="all">All (${d.count})</option></select>
      <select id="spk-woofer" aria-label="Woofer size"><option value="">Any woofer</option>${[...new Set(d.speakers.map(s => s.woofer_in).filter(Boolean))].sort((a, b) => a - b).map(w => `<option value="${w}">${w}-inch</option>`).join("")}</select>
      <select id="spk-sort" aria-label="Sort by">${Object.entries(SORTS).map(([k, v]) => `<option value="${k}">${v[0]}</option>`).join("")}</select>
    </div>
    <div class="tbl-wrap"><table id="spk-table"><thead><tr>
      <th class="r">Rank</th><th>Speaker</th><th class="r">Score</th><th class="r" title="Response error at the solved crossover nearest 900 Hz. Lower is better.">Crossover loss</th>
      <th class="r" title="Average −6 dB width of the horn alone, and how far it wanders (rms)">Horizontal</th><th class="r" title="Average −6 dB width of the horn alone, and how far it wanders (rms)">Vertical</th>
      <th class="r">Horn W × H × D, mm</th><th>Woofer</th><th>Solved</th></tr></thead><tbody id="spk-rows"></tbody></table></div>
    <p class="muted" id="spk-count" role="status" style="font-size:0.82rem"></p></div>`;
  const $ = id => root.querySelector(id);
  const deg = (m, r) => m == null ? "–" : `${n0(m)}° <span class="muted">± ${fmt(r, 1)}</span>`;
  for (const k of Object.keys(LIST_KEYS)) {
    const el = $(`#spk-${k}`), v = asked.get(k);
    if (v != null && (k === "q" || [...el.options].some(o => o.value === v))) el.value = v;      // an unknown choice keeps the default
  }
  const paint = () => {
    const state = Object.fromEntries(Object.keys(LIST_KEYS).map(k => [k, $(`#spk-${k}`).value])), rows = filterSpeakers(d.speakers, state), at = listQuery(state);
    if (location.hash.split("?")[0] === "#/speakers") history.replaceState(history.state, "", "#/speakers" + (at ? `?${at}` : ""));
    $("#spk-rows").innerHTML = rows.map(s => {
      const top = Math.max(...s.solves.map(x => x.hi_hz || 0)), low = Math.min(...s.solves.map(x => x.lo_hz || Infinity));
      return `<tr data-name="${esc(s.name)}" style="cursor:pointer"><td class="r">${s.rank ?? "–"}</td>
        <td><a href="${href(s.name)}"><b>${esc(s.name)}</b></a></td><td class="r"><b>${fmt(s.score, 2)}</b></td><td class="r">${fmt(s.loss_near_900, 2)}</td>
        <td class="r">${deg(s.h_deg, s.h_rms_deg)}</td><td class="r">${deg(s.v_deg, s.v_rms_deg)}</td><td class="r">${size(s)}</td>
        <td>${s.woofer_in ? `${s.woofer_in}-inch` : "–"}</td><td>${top ? `${fmtHz(low)} – ${fmtHz(top)}` : "–"}${s.solves.some(x => x.full_range) ? ` <span class="muted" title="Solved up to 7 kHz or higher">full</span>` : ""}</td></tr>`;
    }).join("") || `<tr><td colspan="9" class="muted">${d.count ? "No speakers match. Try “All” or clear the search." : "No complete speaker has been solved on this computer yet. Start with <a href=\"#/hw/quick\">Quick two-way</a>."}</td></tr>`;
    $("#spk-count").textContent = `${rows.length} of ${d.count} speakers`;
  };
  ["#spk-q", "#spk-show", "#spk-woofer", "#spk-sort"].forEach(k => $(k).addEventListener("input", paint));
  $("#spk-rows").addEventListener("click", e => { const tr = e.target.closest("tr[data-name]"); if (tr && !e.target.closest("a")) location.hash = href(tr.dataset.name); });
  paint();
}

// ── one speaker ──────────────────────────────────────────────────
/** mean and rms of the −6 dB width between two frequencies, even in log frequency; null when a point is open */
export function widthStats(f, w, lo, hi) {
  const k = f.map((x, i) => i).filter(i => f[i] >= lo && f[i] <= hi && w[i] != null);
  if (k.length < 2) return null;
  const a = Math.log(f[k[0]]), b = Math.log(f[k[k.length - 1]]), N = 60, v = [];
  for (let i = 0, j = 0; i < N; i++) {
    const x = a + (b - a) * i / (N - 1);
    while (j < k.length - 2 && Math.log(f[k[j + 1]]) < x) j++;
    const x0 = Math.log(f[k[j]]), x1 = Math.log(f[k[j + 1]]), t = (x - x0) / (x1 - x0);
    v.push(w[k[j]] + t * (w[k[j + 1]] - w[k[j]]));
  }
  const mean = v.reduce((s, x) => s + x, 0) / N;
  return { mean, rms: Math.sqrt(v.reduce((s, x) => s + (x - mean) ** 2, 0) / N) };
}

export async function viewSpeaker(root, name, query = "") {
  root.innerHTML = `<p class="muted">Loading ${esc(name)}…</p>`;
  const params = new URLSearchParams(query || "");
  let all;
  try { all = (await getJson("/api/hw/speakers")).speakers; } catch (e) { if (root.isConnected) root.innerHTML = errorHtml(e); return; }
  if (!root.isConnected) return;
  const s = all.find(x => x.name === name);
  if (!s) { root.innerHTML = `<div class="stack"><h2>${esc(name)}</h2><p>This speaker was not found.</p><p><a href="#/speakers">All speakers</a></p></div>`; return; }
  const peers = all.filter(x => x.rank != null && x.series === s.series).sort((a, b) => a.rank - b.rank);
  const at = peers.indexOf(s), prev = at > 0 ? peers[at - 1] : null, next = at >= 0 ? peers[at + 1] : null;
  const solveName = x => `${fmtHz(x.lo_hz)} – ${fmtHz(x.hi_hz)}, ${x.n_frequencies} points`;
  const lossText = Object.entries(s.losses).map(([k, v]) => `${esc(k)}: ${fmt(v, 2)}`).join(" · ");
  root.innerHTML = `<div class="stack" style="gap:24px">
    <div><div class="eyebrow"><a href="#/speakers">Speakers</a> · ${s.woofer_in ? `${s.woofer_in}-inch woofer` : "complete speaker"} · horn, woofer and box solved together</div>
      <h2>${esc(s.name)}</h2><p class="mono muted" style="font-size:0.78rem">${esc(s.series || s.box || "")} · horn ${s.horn_run && s.horn_design ? `<a href="${hornHref(`runs/${s.horn_run}/designs/${s.horn_design}`)}">${esc(s.horn_design)}</a>` : esc(s.horn_design || "")}</p>${howSureHtml("together")}</div>
    <div class="kpis run-kpis spk-kpis">
      <div class="kpi kpi-key"><span>Score${s.rank ? ` · #${s.rank} of ${s.ranked_of}` : ""}</span><b>${fmt(s.score, 2)}</b></div>
      <div class="kpi"><span title="The whole speaker, box and woofer included. The list shows the horn alone.">H on the box</span><b data-k="h">…</b></div>
      <div class="kpi"><span title="The whole speaker, box and woofer included. The list shows the horn alone.">V on the box</span><b data-k="v">…</b></div>
      <div class="kpi" title="${lossText}"><span>Crossover loss</span><b data-k="loss">${fmt(s.loss_near_900, 2)}</b></div>
      <div class="kpi"><span>Horn W×H×D, mm</span><b>${size(s)}</b></div>
      <div class="kpi"><span>Box W×H×D, mm</span><b>${s.cabinet_mm ? s.cabinet_mm.map(n0).join(" × ") : "–"}</b></div>
      <div class="kpi"><span>Horn to woofer</span><b>${n0(s.spacing_mm)} mm</b></div>
    </div>
    <div class="run-toolbar"><nav class="run-tabs" aria-label="Views of this speaker">
        <a class="run-tab-link" aria-current="page" href="${href(s.name)}">Overview</a>
        ${s.horn_run ? `<a class="run-tab-link" href="#/run/${esc(s.horn_run)}" title="The same horn solved without the box and woofer, to 12.7 kHz">Horn on its own</a>` : ""}
        <a class="run-tab-link" href="#/hw/installed?a=${encodeURIComponent(s.solves[0].ref)}&slot=A" title="Change filters by hand and compare two speakers">Crossover tuner</a></nav>
      <div class="run-actions">${s.crossovers.length && s.horn_run ? `<button type="button" class="btn-sm" data-c="bl" title="Horn, box, real woofer and this crossover as one Boundary Lab project, with the air in the box">Use in Boundary Lab</button>` : ""}${prev ? `<a class="btn btn-sm" href="${href(prev.name)}">← #${prev.rank} ${esc(prev.name)}</a>` : ""}${next ? `<a class="btn btn-sm" href="${href(next.name)}">#${next.rank} ${esc(next.name)} →</a>` : ""}</div></div>
    <div class="bl-line" data-k="bl" role="status" hidden></div>
    <div class="filter-bar" style="margin:0" role="group" aria-label="What the plots show">
      <label>Crossover <select data-c="setting"><option value="">Solved settings</option></select></label>
      <label>Show <select data-c="source"><option value="total">Horn + woofer</option><option value="horn">Horn only</option><option value="woofer">Woofer only</option></select></label>
      ${s.solves.length > 1 ? `<label>Solve <select data-c="solve">${s.solves.map((x, i) => `<option value="${i}">${esc(solveName(x))}</option>`).join("")}</select></label>` : ""}
      <label>Compare with <select data-c="vs"><option value="">Nothing</option>${all.filter(x => x !== s && (x.score != null || x.solves.some(y => y.full_range))).sort((a, b) => (a.score ?? 99) - (b.score ?? 99)).map(x => `<option value="${esc(x.name)}">${x.rank ? `#${x.rank} ` : ""}${esc(x.name)}</option>`).join("")}</select></label>
    </div>
    <p class="muted" data-k="status" role="status" style="margin:-12px 0 0;font-size:0.82rem">Loading directivity…</p>
    <div class="fig" style="align-content:start"><h3>Directivity</h3><div class="cap">Level compared with straight ahead. The heavy line is the −6 dB edge. Dashed: 80° horizontal and 50° vertical targets. Dotted: crossover.</div>
      ${isobarLegendHtml({ target: true, f0: true, over: true }).replace("f0 scoring floor", "crossover")}
      <div class="grid2"><div><h4 data-k="ht">Horizontal</h4><svg data-k="hmap" role="img" aria-label="Horizontal directivity map"></svg></div>
        <div><h4 data-k="vt">Vertical (up is towards the horn)</h4><svg data-k="vmap" role="img" aria-label="Vertical directivity map"></svg></div></div></div>
    <div class="grid2">
      <div class="fig" style="align-content:start"><div class="fig-head"><h3>The speaker</h3><button type="button" class="btn-sm" data-c="look" aria-pressed="false">View options</button></div><div class="cap">Drag to turn, scroll to zoom, right-drag to move.</div><div data-k="model" data-v3d style="position:relative;height:460px"></div></div>
      <div class="fig" style="align-content:start"><h3>Radiation in 3D</h3><div class="cap">How loud it is in every direction at one frequency. Distance and colour both show level.</div>
        <div data-k="balloon" data-v3d style="height:412px"></div>
        <div style="display:flex;gap:10px;align-items:center;min-height:36px"><input type="range" data-c="freq" min="0" max="0" step="1" value="0" style="flex:1;min-width:0" aria-label="Frequency of the 3D plot"><b class="mono" data-k="freq" style="min-width:5.5em;text-align:right"></b></div>
        <div class="mono muted" data-k="hover" style="font-size:0.76rem;min-height:1.3em"></div></div>
    </div>
    <div class="grid2">
      <div class="fig" style="align-content:start"><h3>Beamwidth (−6 dB)</h3><div class="cap">Gaps: the level never falls 6 dB.</div><div class="legend" data-k="wleg"></div><svg data-k="width" role="img" aria-label="Beamwidth against frequency"></svg></div>
      <div class="fig" style="align-content:start"><h3>On-axis response</h3><div class="cap">Before any equaliser. Shows how the two drivers add up.</div><div class="legend"><span><i style="color:var(--ink)"></i>both</span><span><i style="color:${COL_H}"></i>horn</span><span><i style="color:${COL_V}"></i>woofer</span></div><svg data-k="axis" role="img" aria-label="On-axis response of the sum, horn and woofer"></svg></div>
      <div class="fig" style="align-content:start"><h3>Directivity index</h3><div class="cap">Higher means more of the sound goes forward. A smooth rise is good.</div><svg data-k="di" role="img" aria-label="Directivity index against frequency"></svg></div>
      <div class="fig" style="align-content:start"><h3>Side view</h3><div class="cap">Cut through the middle. Front is to the right.</div><div data-k="section"></div></div>
    </div>
    <div class="fig" style="align-content:start"><h3>Crossover settings</h3><div data-k="xo" style="min-width:0;overflow-x:auto"></div></div></div>`;

  const k = key => root.querySelector(`[data-k="${key}"]`), c = key => root.querySelector(`[data-c="${key}"]`);
  let data = null, other = null, balloon = null, gen = 0, ctl = null, geometry = null;
  if (params.get("solve") && c("solve")) c("solve").value = params.get("solve");
  if (params.get("vs")) c("vs").value = params.get("vs");
  const back = async () => {                                    // what Boundary Lab said about this speaker, newest first
    const line = k("bl"); if (!line?.isConnected) return;
    try { const h = speakerLineHtml((await getJson("/api/boundary-lab")).speakers || [], s.name); if (h && !c("bl").disabled) { line.innerHTML = h; line.hidden = false; } } catch { /* the page works without it */ }
  };
  if (c("bl")) { back(); addEventListener("focus", back); }
  c("bl")?.addEventListener("click", async e => {              // the crossover picked for the plots goes along
    const line = k("bl"), say = text => { line.textContent = text; line.hidden = false; };
    e.target.disabled = true;
    say("Building the speaker in Boundary Lab. This takes about 15 seconds.");
    try { say((await sendSpeaker(s.name, s.crossovers.includes(c("setting").value) ? c("setting").value : "")).note); } catch (err) { say(err.message); }
    e.target.disabled = false;
  });
  if (params.get("show")) c("source").value = params.get("show");
  const solve = () => s.solves[Number(c("solve")?.value || 0)] || s.solves[0];

  async function load(setting = c("setting").value) {
    const mine = ++gen;
    ctl?.abort(); ctl = new AbortController();
    k("status").textContent = "Loading directivity…";
    const ask = (ref, set) => postJson("/api/hw/installed-directivity", { ref, setting: set, source: c("source").value }, ctl.signal);
    try {
      const vs = all.find(x => x.name === c("vs").value);
      const [a, b] = await Promise.all([ask(solve().ref, setting), vs ? ask(vs.solves[0].ref, "") : null]);
      if (mine !== gen || !root.isConnected) return;
      if (!a.ok) { k("status").textContent = a.refusal?.message || "This solve could not be read."; return; }
      data = a; other = b?.ok ? { ...b, name: vs.name } : null;
      c("setting").innerHTML = a.settings.map(x => `<option value="${esc(x.name)}">${esc(x.name)} (solved)</option>`).join("") + `<option value="page">900 Hz, plain LR8, no delay</option>`;
      c("setting").value = a.setting;
      paint(); await paintBalloon(mine);
    } catch (e) {
      if (e?.name === "AbortError" || mine !== gen || !root.isConnected) return;
      k("status").innerHTML = errorHtml(e);
    }
  }

  function paint() {
    if (!data || !root.isConnected) return;
    const f = data.freqs_hz, set = data.settings.find(x => x.name === data.setting), xo = set ? set.crossing_hz : 900;
    const x2 = Math.min(f[f.length - 1], 12700), from = Math.min(1500, x2 / 2);
    const H = widthStats(f, data.width_h_deg, from, x2), V = widthStats(f, data.width_v_deg, from, x2);
    for (const x of ["h", "v"]) k(x).parentElement.title = `Average width and wander of the whole speaker, ${fmtHz(from)} – ${fmtHz(x2)}. The list shows the horn alone.`;
    k("h").textContent = H ? `${n0(H.mean)}° ± ${fmt(H.rms, 1)}` : "–"; k("v").textContent = V ? `${n0(V.mean)}° ± ${fmt(V.rms, 1)}` : "–";
    if (set?.loss != null) k("loss").textContent = fmt(set.loss, 2);
    k("status").textContent = set ? settingLabel(set).replace(/^Solved for this speaker: /, "Crossover ") : "No crossover was solved for this speaker here, so a plain 900 Hz one is used. It will look worse than it needs to.";
    const map = { H: 300, f0: Math.round(xo), f0Label: "crossover" };
    isobarMap(k("hmap"), data.horizontal_db, data.angles_deg, f, { ...map, target: 80, legend: false });
    isobarMap(k("vmap"), data.vertical_db, data.angles_deg, f, { ...map, target: 50, legend: false });
    const pts = (xs, ys) => xs.map((x, i) => [x, ys[i]]).filter(p => p[1] != null && isFinite(p[1]));
    const ticks = [50, 100, 200, 400, 800, 1600, 4000, 8000].filter(x => x >= f[0] * 0.99 && x <= f[f.length - 1] * 1.01);
    const base = { xlog: true, xlim: [f[0], f[f.length - 1]], xticks: ticks, xlabel: "Hz", vlines: [{ x: xo, color: "var(--muted)", dash: "2 3" }] };
    const o = other, dash = "5 4";
    k("wleg").innerHTML = `<span><i style="color:${COL_H}"></i>horizontal</span><span><i style="color:${COL_V}"></i>vertical</span>${o ? `<span class="muted">dashed: ${esc(o.name)}</span>` : ""}`;
    chart(k("width"), { ...base, ylim: [0, 180], yticks: [0, 30, 50, 80, 120, 180], ylabel: "degrees", ariaLabel: "Beamwidth",
      hlines: [{ y: 80, color: COL_H, dash: "2 4" }, { y: 50, color: COL_V, dash: "2 4" }],
      series: [...(o ? [{ pts: pts(o.freqs_hz, o.width_h_deg), color: COL_H, w: 1.2, dash }, { pts: pts(o.freqs_hz, o.width_v_deg), color: COL_V, w: 1.2, dash }] : []),
        { pts: pts(f, data.width_h_deg), color: COL_H, w: 2 }, { pts: pts(f, data.width_v_deg), color: COL_V, w: 2 }] });
    chart(k("axis"), { ...base, ylim: [-30, 12], yticks: [-30, -24, -18, -12, -6, 0, 6, 12], ylabel: "dB", ariaLabel: "On-axis response",
      series: [...(o ? [{ pts: pts(o.freqs_hz, o.on_axis_db.total), color: "var(--muted)", w: 1.2, dash }] : []),
        { pts: pts(f, data.on_axis_db.horn).filter(p => p[1] > -30), color: COL_H, w: 1.3 }, { pts: pts(f, data.on_axis_db.woofer).filter(p => p[1] > -30), color: COL_V, w: 1.3 }, { pts: pts(f, data.on_axis_db.total), color: "var(--ink)", w: 2 }] });
    if (data.di_db) chart(k("di"), { ...base, ylim: [0, 18], yticks: [0, 3, 6, 9, 12, 15, 18], ylabel: "dB", ariaLabel: "Directivity index",
      series: [...(o?.di_db ? [{ pts: pts(o.freqs_hz, o.di_db), color: "var(--muted)", w: 1.2, dash }] : []), { pts: pts(f, data.di_db), color: css("--accent") || COL_H, w: 2 }] });
    k("xo").innerHTML = data.settings.length ? `<div class="tbl-wrap"><table class="compact"><thead><tr><th>Crossover</th><th class="r">Loss</th><th>Horn filter</th><th>Woofer filter</th><th class="r">Woofer delay</th><th class="r">Horn level</th><th>Woofer polarity</th></tr></thead><tbody>${data.settings.map(x =>
      `<tr${x.name === data.setting ? ` style="font-weight:600"` : ""}><td>${esc(x.name)}</td><td class="r">${fmt(x.loss, 2)}</td><td>${esc(x.horn_slope)} high-pass, ${n0(x.horn_hz)} Hz</td><td>${esc(x.woofer_slope)} low-pass, ${n0(x.woofer_hz)} Hz</td><td class="r">${fmt(x.delay_ms, 3)} ms</td><td class="r">${x.horn_gain_db > 0 ? "+" : ""}${fmt(x.horn_gain_db, 1)} dB</td><td>${x.polarity < 0 ? "inverted" : "normal"}</td></tr>`).join("")}</tbody></table></div><p class="cap">Found by the search for this speaker. Horn level is relative to both drivers matched at the crossover. Simulated ideal drivers.</p>`
      : `<p class="muted">No crossover was solved for this speaker in the saved results.</p>`;
  }

  async function paintBalloon(mine) {
    const b = data.balloon, r = c("freq"), old = balloon ? Number(r.value) / Math.max(1, Number(r.max)) : null;
    balloon?.dispose?.(); balloon = null;
    if (!b) { k("balloon").textContent = "This solve stores no full sphere."; return; }
    const v = await initBalloon3d(k("balloon"), b, { hover: t => { const el = k("hover"); if (el) el.textContent = t; } });
    if (mine !== gen || !root.isConnected) { v?.dispose?.(); return; }
    balloon = v; r.max = String(b.freqs_hz.length - 1);
    const near = b.freqs_hz.reduce((m, x, i) => Math.abs(Math.log(x / 2000)) < Math.abs(Math.log(b.freqs_hz[m] / 2000)) ? i : m, 0);
    r.value = String(old == null ? near : Math.round(old * (b.freqs_hz.length - 1))); turn();
  }
  function turn() { const i = Number(c("freq").value), b = data?.balloon; if (!b) return; balloon?.setFreq?.(i); k("freq").textContent = fmtHz(b.freqs_hz[i]); }

  async function model() {
    try {
      geometry = await getJson(`/api/hw/installed-geometry?ref=${encodeURIComponent(s.solves[s.solves.length - 1].ref)}&detail=full`);
      if (!root.isConnected) return;
      if (!geometry.ok) { k("model").textContent = geometry.refusal?.message || "No 3D model."; return; }
      k("section").innerHTML = sectionSvg(geometry);
      // same viewer as a horn run; it mirrors the solved half, so the whole speaker is shown
      await init3d(k("model"), { quadrants: geometry.symmetry?.quadrants, verts: geometry.points_mm.flat(), tris: geometry.triangle_indices.flat() }, null, null, true);
      look(false);
    } catch (e) { if (root.isConnected) k("model").innerHTML = errorHtml(e); }
  }

  // the viewer's settings strip covers a card this size, so it opens on request
  function look(open) {
    const strip = k("model").querySelector("[data-v3d-pref]")?.closest("div");
    if (strip) strip.style.display = open ? "" : "none";
    c("look").setAttribute("aria-pressed", String(open));
  }
  c("look").addEventListener("click", () => look(c("look").getAttribute("aria-pressed") !== "true"));
  const remember = () => {
    const q = new URLSearchParams();
    if (c("solve") && c("solve").value !== "0") q.set("solve", c("solve").value);
    if (c("vs").value) q.set("vs", c("vs").value);
    if (c("source").value !== "total") q.set("show", c("source").value);
    history.replaceState(null, "", href(s.name) + (String(q) ? `?${q}` : ""));
  };
  c("setting").addEventListener("change", () => load());
  ["source", "vs", "solve"].forEach(x => c(x)?.addEventListener("change", () => { remember(); load(); }));
  c("freq").addEventListener("input", turn);
  const onResize = () => { if (!root.isConnected) { window.removeEventListener("resize", onResize); return; } paint(); };
  window.addEventListener("resize", onResize);
  await Promise.all([load(""), model()]);
}
