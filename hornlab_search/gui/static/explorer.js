// Horn Explorer (#/explorer?<query>) — find already-solved horns by real size and measured coverage.
// Read-only: every number comes from /api/explorer/* over one pinned snapshot generation; nothing
// here can start a solve. The URL hash carries the whole query, so refresh/back restore it.

const STYLE_ID = "explorer-style";
const CSS = `
.ex-grid{display:grid;grid-template-columns:minmax(250px,300px) minmax(0,1fr);gap:16px;align-items:start}
.ex-grid>*{min-width:0}
@media (max-width:900px){.ex-grid{grid-template-columns:1fr}}
.ex-form fieldset{border:1px solid var(--rule);border-radius:6px;padding:8px 10px;margin:0 0 10px}
.ex-form legend{font-weight:600;font-size:.85rem;color:var(--label);padding:0 4px}
.ex-form label{display:flex;justify-content:space-between;gap:8px;align-items:center;font-size:.85rem;margin:4px 0}
.ex-form input[type=number]{width:6.5em}
.ex-form select{max-width:12em}
.ex-help{font-size:.75rem;color:var(--muted);margin:2px 0 6px}
.ex-funnel{font-family:var(--f-mono);font-size:.78rem;margin:0;padding:0;list-style:none}
.ex-funnel li{display:flex;gap:10px}.ex-funnel b{min-width:5ch;text-align:right}
.ex-counts{display:flex;flex-wrap:wrap;gap:6px 14px;font-size:.85rem;margin:6px 0}
.ex-pill{border-radius:10px;padding:1px 7px;font-size:.72rem;background:var(--accent-soft);color:var(--accent-strong)}
.ex-pill.warn{background:var(--warn-soft);color:var(--warn)}
.ex-tbl tr{cursor:pointer}.ex-tbl tr.sel td{background:var(--accent-soft)}
.ex-tbl td.num{text-align:right;font-family:var(--f-mono)}
.ex-svg{width:100%;max-width:760px;height:auto;display:block;background:var(--viz-canvas);border-radius:6px}
.ex-detail{border-left:3px solid var(--accent);padding-left:12px;margin-top:12px}
.ex-kv{display:grid;grid-template-columns:max-content 1fr;gap:2px 12px;font-size:.8rem}
.ex-kv dt{color:var(--muted)}.ex-kv dd{margin:0;font-family:var(--f-mono);word-break:break-all}
.ex-pager{display:flex;gap:8px;align-items:center;margin:8px 0}
`;

const esc = s => String(s ?? "").replace(/[&<>"']/g, c => ({"&":"&amp;","<":"&lt;",">":"&gt;",'"':"&quot;","'":"&#39;"}[c]));
const fmt = (v, d = 2) => (v == null || !Number.isFinite(+v)) ? "—" : (+v).toFixed(d);

async function api(path) {
  const r = await fetch(path);
  if (!r.ok) {
    let msg = r.status + "";
    try { msg += " " + ((await r.json()).error || ""); } catch { /* not JSON */ }
    throw new Error(msg);
  }
  return r.json();
}

const FIELDS = ["w_max","h_max","d_max","family","tier","grade_max","evidence","band_lo","band_hi",
                "h_lo","h_hi","v_lo","v_hi","corridor_min_frac","max_gap_oct","require_endpoints",
                "no_multilobe","sort","px","py","page","page_size","show","gen"];

function numIn(name, label, unit, q, step = "any") {
  return `<label>${esc(label)}<span><input type="number" step="${step}" name="${name}" value="${esc(q.get(name) || "")}"
    aria-label="${esc(label)} ${esc(unit)}"> ${esc(unit)}</span></label>`;
}
function sel(name, label, opts, cur) {
  return `<label>${esc(label)}<select name="${name}" aria-label="${esc(label)}">${opts.map(([v, t]) =>
    `<option value="${esc(v)}"${String(v) === String(cur ?? "") ? " selected" : ""}>${esc(t)}</option>`).join("")}</select></label>`;
}

function formHtml(meta, q) {
  const sk = Object.entries(meta.sort_keys).map(([k, v]) => [k, `${v.label}${v.unit ? " [" + v.unit + "]" : ""}`]);
  const fams = [["", "all typologies"], ...meta.families.map(f => [f, f])];
  return `<form class="ex-form" id="ex-form" autocomplete="off">
  <fieldset><legend>Size (hard limits, actual mesh)</legend>
    ${numIn("w_max", "Max width", "mm", q)}${numIn("h_max", "Max height", "mm", q)}${numIn("d_max", "Max depth", "mm", q)}
    <p class="ex-help">Measured outer extent of the solved mesh, not the brief envelope. Unknown size is listed separately, never assumed to fit.</p>
  </fieldset>
  <fieldset><legend>Coverage corridor (measured −6 dB width)</legend>
    ${numIn("band_lo", "Band from", "Hz", q)}${numIn("band_hi", "Band to", "Hz", q)}
    ${numIn("h_lo", "H min", "°", q)}${numIn("h_hi", "H max", "°", q)}
    ${numIn("v_lo", "V min", "°", q)}${numIn("v_hi", "V max", "°", q)}
    ${numIn("corridor_min_frac", "Must pass at least", "fraction", q, "0.05")}
    <label>Exclude multi-lobe patterns<input type="checkbox" name="no_multilobe" value="1"${q.get("no_multilobe") ? " checked" : ""}></label>
    <p class="ex-help">Checked only on each horn's own solved frequencies; no interpolation. Legacy width = outermost −6 dB crossing, so a detached lobe can make it look wide — use the multi-lobe filter.</p>
  </fieldset>
  <fieldset><legend>Evidence</legend>
    ${sel("family", "Typology", fams, q.get("family"))}
    ${sel("tier", "Fidelity tier", [["any","any"],["screen","screen"],["verify","verify"]], q.get("tier") || "any")}
    ${sel("grade_max", "Evidence grade at least", meta.grades.map(g => [g, g]), q.get("grade_max") || "E3")}
  </fieldset>
  <fieldset><legend>Rank</legend>
    ${sel("sort", "Sort by", sk, q.get("sort") || "canonical_j")}
    ${sel("px", "Trade-off X", [["", "— none —"], ...sk], q.get("px"))}
    ${sel("py", "Trade-off Y", [["", "— none —"], ...sk], q.get("py"))}
  </fieldset>
  <div style="display:flex;gap:8px"><button type="submit" class="btn">Find horns</button>
    <button type="button" class="btn" id="ex-reset">Reset</button></div>
</form>`;
}

function readForm(form) {
  const p = new URLSearchParams();
  for (const el of form.elements) {
    if (!el.name || el.disabled) continue;
    if (el.type === "checkbox") { if (el.checked) p.set(el.name, "1"); continue; }
    if (el.value !== "") p.set(el.name, el.value);
  }
  return p;
}

function scatterSvg(sc, meta, selKey) {
  if (!sc || !sc.points.length) return "";
  const W = 640, H = 300, L = 56, B = 34, T = 10, R = 10;
  const xs = sc.points.map(p => p[1]), ys = sc.points.map(p => p[2]);
  const [x0, x1] = [Math.min(...xs), Math.max(...xs)], [y0, y1] = [Math.min(...ys), Math.max(...ys)];
  const sx = v => L + (x1 === x0 ? 0.5 : (v - x0) / (x1 - x0)) * (W - L - R);
  const sy = v => H - B - (y1 === y0 ? 0.5 : (v - y0) / (y1 - y0)) * (H - B - T);
  const dots = sc.points.filter(p => !p[3]).map(p =>
    `<circle cx="${sx(p[1]).toFixed(1)}" cy="${sy(p[2]).toFixed(1)}" r="1.6" fill="var(--cat-other)" opacity=".45"/>`).join("");
  const front = sc.points.filter(p => p[3]).sort((a, b) => a[1] - b[1]);
  const line = front.map(p => `${sx(p[1]).toFixed(1)},${sy(p[2]).toFixed(1)}`).join(" ");
  const fdots = front.map(p => `<circle data-key="${esc(p[0])}" cx="${sx(p[1]).toFixed(1)}" cy="${sy(p[2]).toFixed(1)}" r="${p[0] === selKey ? 5 : 3.2}"
     fill="var(--accent)" stroke="var(--surface)" stroke-width="1" style="cursor:pointer"><title>${esc(p[0])}\n${fmt(p[1], 3)}, ${fmt(p[2], 3)}</title></circle>`).join("");
  const lx = meta.sort_keys[sc.x], ly = meta.sort_keys[sc.y];
  return `<figure style="margin:0"><svg class="ex-svg" viewBox="0 0 ${W} ${H}" role="img" aria-label="trade-off scatter of ${sc.n_plotted} eligible horns">
    <polyline points="${line}" fill="none" stroke="var(--accent)" stroke-width="1.2"/>${dots}${fdots}
    <text x="${L}" y="${H - 8}" font-size="11" fill="var(--label)">${esc(lx.label)} ${lx.unit ? "[" + esc(lx.unit) + "]" : ""} · ${fmt(x0, 1)} … ${fmt(x1, 1)} (${esc(lx.better)} better)</text>
    <text x="12" y="${T + 10}" font-size="11" fill="var(--label)">${esc(ly.label)} · ${fmt(y0, 2)} … ${fmt(y1, 2)} (${esc(ly.better)} better)</text>
  </svg><figcaption class="ex-help">All ${sc.n_plotted} eligible horns plotted${sc.n_missing_axis ? `; ${sc.n_missing_axis} lack an axis value` : ""}. ${sc.n_pareto} non-dominated (teal), computed after your filters. Click a teal point for detail.</figcaption></figure>`;
}

function curveSvg(c, q) {
  if (!c || !c.freqs_hz) return `<p class="muted">No stored curves for this observation.</p>`;
  const W = 640, H = 240, L = 40, B = 26, T = 8, R = 8;
  const f = c.freqs_hz, lf = f.map(Math.log10);
  const [a, b] = [Math.min(...lf), Math.max(...lf)];
  const sx = v => L + (Math.log10(v) - a) / ((b - a) || 1) * (W - L - R);
  const ymax = 180, sy = v => H - B - Math.min(v, ymax) / ymax * (H - B - T);
  const poly = (ys, col) => `<polyline fill="none" stroke="${col}" stroke-width="1.6" points="${f.map((x, i) =>
    ys[i] == null ? "" : `${sx(x).toFixed(1)},${sy(ys[i]).toFixed(1)}`).join(" ")}"/>` +
    f.map((x, i) => ys[i] == null ? "" : `<circle cx="${sx(x).toFixed(1)}" cy="${sy(ys[i]).toFixed(1)}" r="2" fill="${col}"/>`).join("");
  const band = (lo, hi, col) => {
    const bl = +q.get("band_lo"), bh = +q.get("band_hi");
    if (q.get(lo) == null || q.get(lo) === "" || !bl || !bh) return "";
    const x0 = sx(Math.max(bl, f[0])), x1 = sx(Math.min(bh, f[f.length - 1]));
    return `<rect x="${x0}" width="${Math.max(0, x1 - x0)}" y="${sy(+q.get(hi))}" height="${sy(+q.get(lo)) - sy(+q.get(hi))}" fill="${col}" opacity=".13"/>`;
  };
  const ticks = [250, 500, 1000, 2000, 4000, 8000, 16000].filter(t => t >= f[0] && t <= f[f.length - 1])
    .map(t => `<text x="${sx(t)}" y="${H - 8}" font-size="10" text-anchor="middle" fill="var(--label)">${t >= 1000 ? t / 1000 + "k" : t}</text>`).join("");
  const yt = [0, 45, 90, 135, 180].map(v => `<text x="${L - 4}" y="${sy(v) + 3}" font-size="10" text-anchor="end" fill="var(--label)">${v}°</text>
    <line x1="${L}" x2="${W - R}" y1="${sy(v)}" y2="${sy(v)}" stroke="var(--rule)" stroke-width=".4"/>`).join("");
  return `<svg class="ex-svg" viewBox="0 0 ${W} ${H}" role="img" aria-label="stored horizontal and vertical beamwidth versus frequency">
    ${yt}${band("h_lo", "h_hi", "var(--cat-1)")}${band("v_lo", "v_hi", "var(--cat-2)")}
    ${poly(c.bw_h_deg, "var(--cat-1)")}${poly(c.bw_v_deg, "var(--cat-2)")}${ticks}</svg>
  <p class="ex-help"><span style="color:var(--cat-1)">■ H</span> <span style="color:var(--cat-2)">■ V</span> −6 dB width at each <b>stored</b> frequency (${f.length} points, ${fmt(f[0], 0)}–${fmt(f[f.length - 1], 0)} Hz; lines only join samples). Shaded = your corridor.</p>`;
}

function detailHtml(d, q) {
  const o = d.observation, can = o.canonical || {}, fid = o.fidelity || {}, sc = o.scalars || {};
  const kv = (k, v) => `<dt>${esc(k)}</dt><dd>${v}</dd>`;
  const brief = (b, name) => b ? kv(name, `${esc(b.status)} · J ${fmt(b.j_acoustic, 4)}${b.j_total != null ? ` · with size ${fmt(b.j_total, 3)} (util ${fmt(b.size_utilization, 2)})` : ""}`) : "";
  return `<section class="ex-detail card" aria-label="observation detail">
    <h3 style="margin:.2em 0">${esc(o.family || "?")} · ${esc(o.design_hash)} <span class="ex-pill">${esc(o.tier)}</span> <span class="ex-pill">${esc(o.grade)}</span>
      ${o.exclusion ? `<span class="ex-pill warn">${esc(o.exclusion)}</span>` : ""}</h3>
    ${curveSvg(o.curves, q)}
    <dl class="ex-kv">
      ${kv("Actual size W×H×D", o.dims_mm ? o.dims_mm.map(v => fmt(v, 0)).join(" × ") + ` mm (${esc(o.dims_source)})` : `unknown (${esc(o.dims_source)})`)}
      ${brief(o.canonical, "Home700 V11 canonical (CPU replay)")}${brief(o.brief_a, "Home400A")}${brief(o.brief_b, "Home400B")}
      ${kv("Native brief / stored J", `${esc(o.native?.brief)} · ${fmt(o.native?.stored_j, 4)} <span class="muted">(its own objective; not comparable across briefs)</span>`)}
      ${kv("Grid / DI source", `${esc(fid.n_freqs)} freqs ${fmt(fid.f_lo, 0)}–${fmt(fid.f_hi, 0)} Hz · DI ${esc(fid.di_source)} · ${esc(fid.backend)} · epw ${esc(fid.epw)}`)}
      ${kv("Multi-lobe freqs H/V", `${esc(sc.n_multilobe_h)} / ${esc(sc.n_multilobe_v)}`)}
      ${kv("f_load / DI slope", `${fmt(sc.f_load_hz, 0)} Hz · ${fmt(sc.di_slope_db_per_dec, 2)} dB/dec`)}
      ${kv("Artifact", esc(o.artifact))}
      ${kv("physical_id", esc(o.physical_id))}${kv("score_id (canonical)", esc(can.score_id))}
      ${kv("metrics.json sha256", esc(o.metrics_sha256))}
      ${o.also_in?.length ? kv("Same physical response also in", o.also_in.map(a => esc(a.run + " · " + a.brief)).join("<br>")) : ""}
      ${o.reason ? kv("Note", esc(o.reason)) : ""}
    </dl>
    <p><a class="btn" href="${esc(d.links.run)}">Open run →</a> <a class="btn" href="${esc(d.links.run)}/3d">3D →</a></p>
  </section>`;
}

function resultsHtml(r, meta, q, selKey) {
  const c = r.counts, rk = r.ranking;
  const funnel = `<ul class="ex-funnel">${r.funnel.map(s => `<li><b>${s.remaining}</b><span>${esc(s.stage)}</span></li>`).join("")}</ul>`;
  const reasons = (obj, cls) => Object.entries(obj).map(([k, v]) => `<span class="ex-pill ${cls}">${esc(k)}: ${v}</span>`).join(" ");
  const showSel = `<label class="ex-help">Show <select id="ex-show" aria-label="which rows">${[["ranked", `ranked (${c.ranked})`],
    ["unknown", `unknown (${c.unknown})`], ["excluded", `excluded (${c.excluded})`]].map(([v, t]) =>
    `<option value="${v}"${q.get("show") === v ? " selected" : ""}>${t}</option>`).join("")}</select></label>`;
  const isCorr = r.query.h_lo != null || r.query.v_lo != null;
  const rows = r.rows.map(x => {
    const d = x.dims_mm, cr = x.corridor || {};
    return `<tr data-key="${esc(x.key)}" tabindex="0"${x.key === selKey ? ' class="sel"' : ""}>
      <td class="num">${x.rank == null ? "" : x.rank + 1}</td>
      <td>${esc(x.family || "?")}${x.pareto ? ' <span class="ex-pill" title="non-dominated on the trade-off axes">front</span>' : ""}
        ${(x.n_multilobe_h || x.n_multilobe_v) ? ' <span class="ex-pill warn" title="multi-lobe at some stored frequency">lobes</span>' : ""}</td>
      <td class="num">${x.sort_value == null ? "—" : fmt(x.sort_value, 3)}</td>
      <td class="num">${d ? d.map(v => fmt(v, 0)).join("×") : "?"}</td>
      ${isCorr ? `<td class="num">${cr.status === "ok" ? `${fmt(cr.frac, 2)} / ${fmt(cr.worst_dev, 1)}°` : esc(cr.status || "")}</td>` : ""}
      <td class="num">${fmt(x.canonical_j, 3)}</td>
      <td>${esc(x.tier)} ${esc(x.grade)}</td>
      <td class="muted" style="font-size:.75rem">${esc(x.why || x.native_brief || "")}</td></tr>`;
  }).join("");
  const pg = +r.page;
  return `<div class="ex-counts">
      <span><b>${c.eligible}</b> eligible of ${c.total} stored observations</span>
      <span>${c.unknown} unknown · ${c.excluded} excluded${c.unranked_missing_sort_value ? ` · ${c.unranked_missing_sort_value} lack a sort value` : ""}</span>
      <span class="muted">snapshot ${esc(r.generation)} · query ${esc(r.query_hash)} · ${r.latency_ms} ms</span></div>
    <details><summary>Why this many? (filter funnel)</summary>${funnel}
      <p>${reasons(r.unknown_reasons, "warn")} ${reasons(r.excluded_reasons, "")}</p></details>
    ${c.eligible === 0 ? `<div class="card"><p><b>No stored horn meets every requirement.</b> The funnel above shows which limit removed the last candidates; nothing was widened for you. Relax the tightest limit, or check “unknown” — some horns may fit but lack the measurement.</p></div>` : ""}
    ${scatterSvg(r.scatter, meta, selKey)}
    <p class="ex-help">Ranked by <b>${esc(rk.label)}</b> (${esc(rk.better)} is better), exact over all ${c.ranked} eligible; ties broken by artifact path. ${esc(r.sources?.ledger || "")}</p>
    ${showSel}
    <div class="tbl-wrap"><table class="compact ex-tbl"><thead><tr><th>#</th><th>Typology</th><th>${esc(rk.label)}</th><th>W×H×D mm</th>
      ${isCorr ? "<th>corridor pass / worst</th>" : ""}<th>Home700 J</th><th>evidence</th><th>${q.get("show") && q.get("show") !== "ranked" ? "reason" : "native brief"}</th></tr></thead>
      <tbody>${rows || `<tr><td colspan="8" class="muted">nothing on this page</td></tr>`}</tbody></table></div>
    <div class="ex-pager"><button class="btn" id="ex-prev"${pg <= 0 ? " disabled" : ""}>← Prev</button>
      <span>page ${pg + 1} of ${Math.max(1, Math.ceil(r.n_pool / r.page_size))}</span>
      <button class="btn" id="ex-next"${r.has_more ? "" : " disabled"}>Next →</button></div>
    <div id="ex-detail"></div>`;
}

let _gen = 0;

export async function viewExplorer(root, query = "") {
  if (!document.getElementById(STYLE_ID)) {
    const s = document.createElement("style"); s.id = STYLE_ID; s.textContent = CSS; document.head.appendChild(s);
  }
  const q = new URLSearchParams(query || "");
  for (const k of [...q.keys()]) if (!FIELDS.includes(k)) q.delete(k);
  root.innerHTML = `<header><h2 style="margin:.2em 0">Horn Explorer</h2>
    <p class="muted" style="margin:0 0 10px">Find horns that were already solved, by real size and measured coverage. Browsing never starts a solve.</p></header>
    <div class="ex-grid"><div id="ex-left"><p class="muted">Loading…</p></div><div id="ex-right" aria-live="polite"></div></div>`;
  let meta;
  try { meta = await api("/api/explorer/meta"); }
  catch (e) {
    root.querySelector("#ex-left").innerHTML = `<div class="card"><p><b>No Explorer index yet.</b> Build it once (CPU only, ~15 s):</p>
      <pre>.venv\\Scripts\\python.exe -m hornlab_search.explorer build</pre><p class="muted">${esc(e.message)}</p></div>`;
    return;
  }
  const left = root.querySelector("#ex-left"), right = root.querySelector("#ex-right");
  left.innerHTML = formHtml(meta, q) + `<p class="ex-help">Cohort: ${esc(meta.cohort)} · ${meta.n_observations} observations · built ${esc(meta.built_utc)}</p>`;
  const go = p => { location.hash = "#/explorer" + (p.toString() ? "?" + p.toString() : ""); };
  const form = left.querySelector("#ex-form");
  form.addEventListener("submit", ev => { ev.preventDefault(); go(readForm(form)); });
  left.querySelector("#ex-reset").addEventListener("click", () => go(new URLSearchParams()));

  const my = ++_gen;
  right.innerHTML = `<p class="muted">Ranking…</p>`;
  let r;
  try { r = await api("/api/explorer/query?" + q.toString()); }
  catch (e) { if (my === _gen) right.innerHTML = `<div class="card"><p><b>Query refused:</b> ${esc(e.message)}</p></div>`; return; }
  if (my !== _gen) return;                         // a newer query superseded this one
  // Pin this query to the generation that actually answered it. Every later page/detail request
  // and browser refresh/back then reuses the same snapshot instead of silently crossing a rebuild.
  if (!q.get("gen") && r.generation) {
    q.set("gen", r.generation);
    history.replaceState(null, "", "#/explorer?" + q.toString());
  }
  let selKey = null;
  const render = () => {
    right.innerHTML = resultsHtml(r, meta, q, selKey);
    const page = d => { const p = new URLSearchParams(q); p.set("page", String(+r.page + d)); go(p); };
    right.querySelector("#ex-prev")?.addEventListener("click", () => page(-1));
    right.querySelector("#ex-next")?.addEventListener("click", () => page(1));
    right.querySelector("#ex-show")?.addEventListener("change", ev => { const p = new URLSearchParams(q); p.set("show", ev.target.value); p.delete("page"); go(p); });
    const open = async key => {
      selKey = key;
      for (const tr of right.querySelectorAll("tr[data-key]")) tr.classList.toggle("sel", tr.dataset.key === key);
      const host = right.querySelector("#ex-detail");
      host.innerHTML = `<p class="muted">Loading detail…</p>`;
      const du = new URLSearchParams({key}); if (q.get("gen")) du.set("gen", q.get("gen"));
      try { host.innerHTML = detailHtml(await api("/api/explorer/obs?" + du.toString()), q); host.scrollIntoView({block: "nearest"}); }
      catch (e) { host.innerHTML = `<p class="muted">Detail unavailable: ${esc(e.message)}</p>`; }
    };
    for (const tr of right.querySelectorAll("tr[data-key]")) {
      tr.addEventListener("click", () => open(tr.dataset.key));
      tr.addEventListener("keydown", ev => { if (ev.key === "Enter") open(tr.dataset.key); });
    }
    for (const c of right.querySelectorAll("circle[data-key]")) c.addEventListener("click", () => open(c.dataset.key));
  };
  render();
}
