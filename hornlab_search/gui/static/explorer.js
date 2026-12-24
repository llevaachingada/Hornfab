// Horn Explorer (#/explorer?<query>) — find already-solved horns by real size and measured coverage.
// Read-only: every number comes from /api/explorer/* over one pinned snapshot generation; nothing
// here can start a solve. The URL hash carries the whole query, so refresh/back restore it.
// v2: full run archive (CMA, CMA-ME, Bayesian studies, verification, manual) + preference ranking.

import { init3d, mirrorMesh } from "./view3d.js";
import { diTabsHtml, mountDI, cancelDI, missingExplorerGeneration } from "./explorer_di.js";
import { NS, chart, fixedRange, AXES, isobarMap, isobarLegendHtml, globePlot, wallSection, css } from "./charts.js";
import { HOME_WINDOW, beamDomain, beamLegendHtml, beamSvg, holdHtml, holdPlaneHtml, holdText, wireBeamHover } from "./beam.js";
export * from "./explorer_di.js";

const STYLE_ID = "explorer-style";
const CSS = `
.ex-head{display:flex;align-items:center;flex-wrap:wrap;gap:4px 14px;margin:0 0 8px}
.ex-head h2{margin:0}
.ex-head-note{color:var(--muted);font-size:.82rem;margin:0 auto 0 0}@media(max-width:1700px){.ex-head-note{display:none}.ex-head #ex-live{margin-left:auto}}
.ex-source{display:flex;align-items:center;flex-wrap:wrap;gap:4px 10px;font-size:.82rem}
.ex-source p{margin:0}
#ex-live{display:flex;flex-wrap:wrap;align-items:center;gap:2px 12px}
#ex-live [data-live-status]{display:flex;flex-wrap:wrap;align-items:baseline;gap:2px 12px}
#ex-live p{margin:0}#ex-live .ex-live-acc{margin:0!important}#ex-live .ex-live-acc[open]{flex-basis:100%}
.ex-search{border:1px solid var(--rule);border-radius:8px;background:var(--surface);padding:8px 12px;margin:0 0 10px}
.ex-bar{display:flex;flex-wrap:wrap;align-items:flex-end;gap:6px 12px}
.ex-search .ex-bar>label,.ex-bar>.ex-field{display:flex;flex-direction:column;align-items:flex-start;justify-content:flex-start;gap:2px;margin:0;font-size:.72rem;color:var(--label);border:0;padding:0;min-width:0}
.ex-bar .ex-dims{display:flex;align-items:center;gap:4px;font-size:.8rem;color:var(--ink)}
.ex-search .ex-bar input[type=number]{width:4.1em;padding:4px 6px;-moz-appearance:textfield}
.ex-bar input[type=number]::-webkit-inner-spin-button{display:none}
.ex-bar select{max-width:15em}
.ex-bar .btn{align-self:flex-end;min-height:32px;padding:4px 12px}
.ex-seg{display:flex;border:1px solid var(--control-border);border-radius:6px;overflow:hidden}
.ex-seg label{display:block;margin:0;cursor:pointer;font-size:.8rem;color:var(--ink)}
.ex-seg label+label{border-left:1px solid var(--rule)}
.ex-seg input{position:absolute;opacity:0;pointer-events:none}
.ex-seg span{display:block;padding:0 9px;line-height:30px;white-space:nowrap}
.ex-seg input:checked+span{background:var(--accent-soft);color:var(--accent-strong);font-weight:600}
.ex-seg input:focus-visible+span{outline:2px solid var(--accent);outline-offset:-2px}
.ex-filters{margin:8px 0 0}
.ex-filters>summary{cursor:pointer;font-size:.82rem;color:var(--label)}
.ex-filters[open]>summary{margin-bottom:8px}
.ex-filter-grid{display:grid;grid-template-columns:repeat(auto-fit,minmax(300px,1fr));gap:0 14px;align-items:start}
.ex-card-score{margin:.2em 0 .4em;font-size:.85rem}
.ex-atlas-layout{display:grid;grid-template-columns:minmax(0,1fr) minmax(0,230px);gap:10px}
.ex-atlas-layout>*{min-width:0}.ex-atlas-layout select{max-width:100%}
.ex-atlas-members{display:grid;gap:5px;max-height:400px;overflow:auto}
.ex-atlas-member{padding:6px;border:1px solid var(--rule);border-radius:4px;overflow-wrap:anywhere}
.ex-recipe-grid{display:grid;grid-template-columns:repeat(auto-fit,minmax(min(100%,280px),1fr));gap:8px}
.ex-recipe-card{min-width:0;padding:8px;border:1px solid var(--rule);border-radius:6px;overflow-wrap:anywhere}
.ex-recipe-card p{margin:.25em 0}
#ex-atlas-form{display:flex;flex-wrap:wrap;gap:8px;align-items:center}
.ex-atlas-grid{display:grid;gap:2px;max-width:560px}
.ex-atlas-cell{display:block;aspect-ratio:1;min-width:0;border:1px solid var(--rule);border-radius:2px;padding:0;background:var(--viz-canvas)}
.ex-atlas-hit{background:var(--accent-soft);color:var(--accent-strong);cursor:pointer;font-size:.65rem;line-height:1}
.ex-atlas-hit:focus-visible{outline:2px solid var(--accent);outline-offset:1px}
@media(max-width:600px){.ex-atlas-layout{grid-template-columns:1fr}.ex-atlas-grid{gap:1px}.ex-atlas-hit{font-size:0}}
.ex-form fieldset{border:1px solid var(--rule);border-radius:6px;padding:8px 10px;margin:0 0 10px}
.ex-form legend{font-weight:600;font-size:.85rem;color:var(--label);padding:0 4px}
.ex-form label{display:flex;justify-content:space-between;gap:8px;align-items:center;font-size:.85rem;margin:4px 0}
.ex-form input[type=number]{width:6em}
.ex-form select{max-width:13em}
.ex-help{font-size:.75rem;color:var(--muted);margin:2px 0 6px}
.ex-funnel{font-family:var(--f-mono);font-size:.78rem;margin:0;padding:0;list-style:none}
.ex-funnel li{display:flex;gap:10px}.ex-funnel b{min-width:5ch;text-align:right}
.ex-counts{display:flex;flex-wrap:wrap;gap:6px 14px;font-size:.85rem;margin:6px 0}
.ex-pill{border-radius:10px;padding:1px 7px;font-size:.72rem;background:var(--accent-soft);color:var(--accent-strong);white-space:nowrap}
.ex-pill.warn{background:var(--warn-soft);color:var(--warn)}
.ex-tbl tr[data-key]{cursor:pointer}.ex-tbl tr.sel td{background:var(--accent-soft)}
.ex-tbl td.num{text-align:right;font-family:var(--f-mono)}
.ex-svg{width:100%;max-width:760px;height:auto;display:block;background:var(--viz-canvas);border-radius:6px}
.ex-detail{border-left:3px solid var(--accent);padding-left:12px;margin-top:12px}
.ex-kv{display:grid;grid-template-columns:max-content 1fr;gap:2px 12px;font-size:.8rem}
.ex-kv dt{color:var(--muted)}.ex-kv dd{margin:0;font-family:var(--f-mono);word-break:break-all}
.ex-pager{display:flex;gap:8px;align-items:center;margin:8px 0;flex-wrap:wrap}
.ex-pref{display:grid;grid-template-columns:1fr 5.2em 4em 4em 3.2em 1.6em;gap:3px;align-items:center;font-size:.78rem;margin:3px 0}
.ex-pref input,.ex-pref select{width:100%;min-width:0;font-size:.78rem}
.ex-meth{max-height:9em;overflow:auto;font-size:.78rem;border:1px solid var(--rule);border-radius:4px;padding:3px 6px}
.ex-meth label{justify-content:flex-start;margin:1px 0}
.ex-dock{position:sticky;bottom:0;z-index:20;background:var(--surface);border:1px solid var(--accent);border-radius:8px 8px 0 0;padding:6px 12px;margin:10px 0 0;box-shadow:0 -6px 18px rgba(0,0,0,.18)}
.ex-dock-bar{display:flex;flex-wrap:wrap;align-items:center;gap:6px 10px}
.ex-dock-chip{display:inline-flex;align-items:center;gap:6px;border:1px solid var(--rule);border-radius:6px;padding:1px 4px 1px 8px;font-size:.8rem}
.ex-dock-chip button{appearance:none;border:0;background:none;color:var(--muted);cursor:pointer;font-size:.95rem;line-height:1;padding:2px 4px}
.ex-dock-chip button:hover{color:var(--ink)}
.ex-dock-body{max-height:58vh;overflow:auto;margin-top:8px;border-top:1px solid var(--rule);padding-top:8px}
.ex-presets{display:flex;flex-wrap:wrap;gap:4px;margin:0 0 8px}
.ex-presets .btn{font-size:.8rem;padding:3px 10px}
.ex-presets .btn[aria-pressed=true]{background:var(--accent-soft);color:var(--accent-strong);border-color:var(--accent);font-weight:600}
.ex-hp-top{display:grid;grid-template-columns:minmax(0,1.4fr) minmax(260px,1fr);gap:14px;align-items:start;margin:8px 0}
@media (max-width:900px){.ex-hp-top{grid-template-columns:1fr}}
.ex-3d-big{height:clamp(320px,52vh,560px)!important}
.ex-hp-isogrid{display:grid;grid-template-columns:repeat(auto-fit,minmax(280px,1fr));gap:10px;margin-top:8px}
.ex-hp-charts{display:grid;grid-template-columns:repeat(auto-fit,minmax(min(100%,280px),1fr));gap:14px;margin-top:6px}
.ex-hp-fig{min-width:0}
.ex-hp-fig h4{margin:.1em 0 .25em;font-size:.86rem;font-weight:600}
.ex-hp-fig svg{width:100%;height:auto;display:block;min-height:140px}
.ex-hp-fig p{margin:.2em 0 0}
.ex-term{display:grid;grid-template-columns:8.2em minmax(40px,1fr) 4.2em;gap:8px;align-items:center;font-size:.8rem;margin:3px 0}
.ex-term-name{color:var(--label);white-space:nowrap;overflow:hidden;text-overflow:ellipsis}
.ex-term-track{height:8px;border-radius:2px;background:var(--viz-canvas);overflow:hidden}
.ex-term-track i{display:block;height:100%;background:var(--accent);opacity:.8}
.ex-term-val{font-family:var(--f-mono);text-align:right}
.ex-hp-params{display:grid;grid-template-columns:repeat(auto-fill,minmax(210px,1fr));gap:2px 14px;font-size:.82rem}
#hp section.card{margin:10px 0}
.ex-cards{display:grid;grid-template-columns:repeat(auto-fill,minmax(min(100%,350px),1fr));gap:10px;margin:8px 0}
.ex-card{border:1px solid var(--rule);border-radius:8px;overflow:hidden;background:var(--surface);cursor:pointer;display:flex;flex-direction:column}
.ex-card:hover,.ex-card:focus{outline:2px solid var(--accent);outline-offset:-1px}
.ex-card-media{display:grid;grid-template-columns:minmax(0,5fr) minmax(0,8fr);background:var(--viz-canvas)}
.ex-thumb{width:100%;height:100%;object-fit:contain;display:block;background:var(--viz-canvas);min-height:112px}
.ex-nothumb{display:flex;align-items:center;justify-content:center;color:var(--muted);font-size:.75rem;text-align:center;padding:4px}
.ex-card-beam{min-height:112px;display:flex;align-items:center;justify-content:center;color:var(--muted);font-size:.75rem;padding:2px 4px 0 0}
.ex-card-body{padding:6px 10px 8px;display:flex;flex-direction:column;gap:3px;flex:1}
.ex-card-head{display:flex;align-items:baseline;gap:8px;min-width:0}
.ex-card-head a{color:var(--ink);text-decoration:none;font-weight:600;min-width:0;overflow:hidden;text-overflow:ellipsis;white-space:nowrap}
.ex-card-head a:hover{color:var(--accent);text-decoration:underline}
.ex-card-head .ex-pill{margin-left:auto}
.ex-rank{font-family:var(--f-mono);font-size:.8rem;color:var(--muted)}
.ex-hash{font-family:var(--f-mono);font-size:.75rem;color:var(--muted)}
.ex-card-line{font-size:.8rem;margin:0;color:var(--label);line-height:1.4}
.ex-card-line b{color:var(--ink)}
.ex-card-foot{display:flex;justify-content:space-between;align-items:baseline;gap:8px;font-size:.78rem;color:var(--muted);margin-top:auto}
.ex-card-foot>span{min-width:0;overflow:hidden;text-overflow:ellipsis;white-space:nowrap}
.ex-card-foot label{white-space:nowrap;color:var(--ink);cursor:pointer}
.ex-card.ex-picked{border-color:var(--accent);box-shadow:inset 0 0 0 1px var(--accent)}
.ex-res-head{display:flex;flex-wrap:wrap;align-items:center;gap:4px 16px;margin:4px 0 6px}
.ex-res-head p{margin:0}.ex-res-left{color:var(--muted);font-size:.82rem}.ex-res-left a{color:var(--label)}
.ex-res-tools{margin-left:auto;display:flex;flex-wrap:wrap;align-items:center;gap:8px 14px}
.ex-res-tools .ex-pager{margin:0}
.ex-tbl .beam-spark{width:120px;height:30px}
.ex-tbl td{vertical-align:middle;padding-top:3px;padding-bottom:3px}
.ex-tbl-name{max-width:min(34vw,420px);overflow:hidden;text-overflow:ellipsis}
.ex-tbl-name a{font-weight:600;color:var(--ink);text-decoration:none}.ex-tbl-name a:hover{color:var(--accent);text-decoration:underline}
.ex-tbl th a{color:inherit;text-decoration:none;white-space:nowrap}
.ex-tbl th a:hover{color:var(--accent)}
.ex-tbl th[aria-sort] a{color:var(--accent)}
.ex-viewtoggle .btn.ex-on{background:var(--accent-soft);color:var(--accent-strong);font-weight:600}
.ex-more{margin:12px 0;border-top:1px solid var(--rule);padding-top:6px}
.ex-guide-q{border:0;padding:0;margin:0 0 12px}.ex-guide-q legend{font-weight:600;margin-bottom:4px}
.ex-chip{display:inline-flex;margin:3px 6px 3px 0;cursor:pointer}.ex-chip input{position:absolute;opacity:0}
.ex-chip span{border:1px solid var(--rule);border-radius:8px;padding:6px 10px;min-width:9em;line-height:1.25}
.ex-chip input:checked+span{border-color:var(--accent);background:var(--accent-soft)}
.ex-chip input:focus-visible+span{outline:2px solid var(--accent)}
.ex-3d{position:relative;height:clamp(260px,38vh,380px);border:1px solid var(--rule);border-radius:6px;overflow:hidden;background:var(--viz-canvas);margin:6px 0 2px}
.di-tabs{display:flex;gap:4px;border-bottom:1px solid var(--rule);margin:10px 0 14px;overflow-x:auto}
.di-tab{appearance:none;background:none;border:0;border-bottom:3px solid transparent;color:var(--label);font:inherit;font-weight:600;padding:8px 14px;cursor:pointer;white-space:nowrap}
.di-tab[aria-selected=true]{color:var(--accent-strong);border-bottom-color:var(--accent)}
.di-tab:focus-visible{outline:2px solid var(--accent);outline-offset:2px}
.di-goalbar{margin:0 0 12px}
.di-goal-radios{display:flex;flex-wrap:wrap;gap:4px 18px;font-size:.92rem;margin:.2em 0}
.di-goal-radios label{display:inline-flex;gap:6px;align-items:baseline}
.di-goal-chips{display:flex;flex-wrap:wrap;gap:6px;margin:6px 0}
.di-chip{display:inline-flex;align-items:baseline;gap:4px;border:1px solid var(--rule);border-radius:999px;padding:2px 9px;font-size:.78rem;background:var(--surface);white-space:nowrap}
.di-chip-off{color:var(--muted);border-style:dashed}
.di-grid{display:grid;grid-template-columns:minmax(0,3fr) minmax(280px,2fr);gap:16px;align-items:start}
.di-grid>*{min-width:0}
@media (max-width:1099px){.di-grid{grid-template-columns:1fr}}
.di-col-chart{position:sticky;top:8px}
@media (max-width:1099px){.di-col-chart{position:static}}
.di-summary{border-left:3px solid var(--rule);padding-left:10px;margin:8px 0 14px}
.di-counts{display:flex;flex-wrap:wrap;gap:6px 12px;margin:.2em 0;font-size:.86rem;align-items:center}
.di-report{margin:.3em 0;font-weight:600}
.di-caveats{font-size:.8rem;color:var(--muted);margin:.2em 0}
.di-checks{font-size:.82rem;margin:.3em 0}
.di-pill{display:inline-flex;align-items:center;gap:4px;border-radius:999px;padding:1px 8px;font-size:.72rem;background:var(--accent-soft);color:var(--accent-strong);white-space:nowrap;font-weight:600}
.di-ico{font-weight:700}
.di-pill-not_applicable,.di-pill-unsupported{background:transparent;color:var(--muted);border:1px solid var(--rule)}
.di-pill-incomplete{background:var(--warn-soft);color:var(--warn)}
.di-pill-conflict{background:var(--bad-soft);color:var(--bad)}
.di-finding{border:1px solid var(--rule);border-left:3px solid var(--accent);border-radius:8px;padding:8px 10px;margin:0 0 10px;background:var(--surface)}
.di-finding-sel{outline:2px solid var(--accent);outline-offset:-1px}
.di-finding-head{cursor:pointer}
.di-finding-head:focus-visible{outline:2px solid var(--accent);outline-offset:2px}
.di-finding-title{display:flex;flex-wrap:wrap;gap:6px;align-items:baseline;font-size:.95rem;margin:.1em 0}
.di-finding-where,.di-finding-nums{margin:.15em 0;font-size:.8rem;color:var(--label)}
.di-finding-actions{display:flex;flex-wrap:wrap;gap:6px;margin:.4em 0 0}
.di-hyps-wrap{margin:10px 0}
.di-hyps-head{margin:.2em 0;font-size:.92rem}
.di-hyps{list-style:none;padding:0;margin:0}
.di-hyp{border-top:1px solid var(--rule);padding:6px 0}
.di-hyp-label{margin:.1em 0;font-size:.88rem}
.di-hyp p{margin:.15em 0}
.di-hyp-group summary{cursor:pointer;font-weight:600;font-size:.82rem;margin:.3em 0}
.di-app-applies{background:var(--accent-soft);color:var(--accent-strong)}
.di-app-does_not_apply{background:transparent;color:var(--muted);border:1px solid var(--rule)}
.di-evid{font-family:var(--f-mono);font-size:.72rem}
.di-evid-contradicts{border-color:var(--bad);color:var(--bad)}
.di-evid-supports{border-color:var(--good)}
.di-evid-link{text-decoration:none}
.di-inv{border:1px solid var(--rule);border-radius:8px;padding:10px 12px;margin:0 0 12px;background:var(--surface)}
.di-inv-head{margin:.1em 0;font-size:1rem}
.di-inv p{margin:.2em 0;font-size:.86rem}
.di-key{font-family:var(--f-mono);font-size:.78rem;color:var(--label)}
.di-tblwrap{overflow-x:auto}
.di-tbl{width:100%;border-collapse:collapse;font-size:.82rem}
.di-tbl caption{text-align:left;font-size:.78rem;color:var(--muted);padding:0 0 4px}
.di-tbl th,.di-tbl td{text-align:left;padding:4px 6px;border-bottom:1px solid var(--rule);vertical-align:top}
.di-tbl td.num{text-align:right;font-family:var(--f-mono)}
.di-mono{font-family:var(--f-mono);font-size:.78rem;word-break:break-all}
.di-banner{background:var(--warn-soft);color:var(--warn);border-radius:6px;padding:6px 10px;font-weight:600;margin:.3em 0 .6em}
.di-note{border-left:3px solid var(--warn);padding-left:10px;margin:.4em 0;font-size:.86rem}
.di-prev-grid{display:grid;grid-template-columns:repeat(auto-fit,minmax(260px,1fr));gap:10px}
.di-svg{width:100%;height:auto;display:block;background:var(--viz-canvas);border-radius:6px}
.di-prec-bad{background:var(--bad-soft)}
.di-help{font-size:.75rem;color:var(--muted);margin:.2em 0}
.di-plan-actions{display:flex;flex-wrap:wrap;gap:8px;margin:.5em 0}
@media (max-width:760px){
  .di-goal-radios{flex-direction:column;gap:6px}
  .di-finding-actions .btn,.di-inv .btn,.di-plan-actions .btn{min-height:44px}
  .di-tbl thead{display:none}
  .di-tbl tr{display:grid;grid-template-columns:1fr;gap:2px;border-bottom:1px solid var(--rule);padding:6px 0}
  .di-tbl td{border:0;padding:1px 0}
  .di-tbl td[data-label]::before{content:attr(data-label) ": ";color:var(--muted);font-size:.72rem}
}
@media (width < 760px){
  .di-finding:not(.di-finding-sel)>:not(.di-finding-head){display:none}
  .di-inv .di-finding-actions{flex-direction:column;align-items:stretch}
}
`;

export const esc = s => String(s ?? "").replace(/[&<>"']/g, c => ({"&":"&amp;","<":"&lt;",">":"&gt;",'"':"&quot;","'":"&#39;"}[c]));
export const fmt = (v, d = 2) => (v == null || !Number.isFinite(+v)) ? "—" : (+v).toFixed(d);

// Live revisions are transient views, not published snapshot generation tokens.
export const isLiveGeneration = gen => /^live-\d+$/.test(gen || "");
export const meshFailureLabel = error => error.status === 404 && /no stored mesh\.msh/i.test(error.message || "")
  ? "no stored mesh" : "mesh preview unavailable";

export function explorerHref(q, generation) {
  const p = new URLSearchParams(q);
  if (generation) p.set("gen", generation); else p.delete("gen");
  p.delete("page");
  p.delete("inv");
  p.delete("pr");
  return "#/explorer" + (p.size ? "?" + p.toString() : "");
}

// The existing capabilities route resolves CURRENT and identifies the published generation.
// Switch only on request, and verify the horn is in that snapshot before opening its DI page.
export function mountPublishedSwitch(host, q) {
  if (!host) return;
  const button = host.querySelector("[data-open-published]");
  const status = host.querySelector("[data-published-status]");
  button?.addEventListener("click", async () => {
    button.disabled = true;
    status.textContent = "Checking the published archive…";
    try {
      const caps = await api("/api/explorer/di/capabilities");
      const gen = caps.index?.generation;
      if (!gen) throw new Error("No published generation was reported.");
      const key = q.get("horn");
      if (key) {
        try {
          await api("/api/explorer/obs?" + new URLSearchParams({key, gen}));
        } catch (e) {
          if (e.status !== 404 || !e.message.includes("no observation")) throw e;
          const list = new URLSearchParams(q);
          for (const k of ["horn", ...DI_UI_FIELDS]) list.delete(k);
          if (host.isConnected) status.innerHTML = `This horn is not in the latest published archive. <a href="${esc(explorerHref(list, gen))}">Browse horns with published analysis</a>.`;
          return;
        }
      }
      if (host.isConnected) location.hash = explorerHref(q, gen);
    } catch (e) {
      if (host.isConnected) status.textContent = e.status === 404
        ? "The published archive is unavailable. Check again after a snapshot is built."
        : "Could not open the published archive. " + e.message;
    } finally {
      button.disabled = false;
    }
  });
}

export const publishedSwitchHtml = (label = "Open published archive") =>
  `<button class="btn btn-sm" type="button" data-open-published>${esc(label)}</button> <span role="status" data-published-status></span>`;

export function scoreSummary(nativeJ, sharedJ) {
  return [
    Number.isFinite(nativeJ) ? `<b>Run J ${fmt(nativeJ, 3)}</b>` : "Run J unavailable",
    Number.isFinite(sharedJ) ? `Home700 V11 J ${fmt(sharedJ, 3)}` : "",
  ].filter(Boolean).join(" · ");
}

async function api(path, signal) {
  const r = await fetch(path, {signal});
  if (!r.ok) {
    let msg = r.status + "";
    try { msg += " " + ((await r.json()).error || ""); } catch { /* not JSON */ }
    const error = new Error(msg); error.status = r.status; throw error;
  }
  return r.json();
}

export const FIELDS = ["w_max","h_max","d_max","w_min","h_min","d_min","family","method","tier","grade_max","evidence",
                "cohort","dedup","size_basis","band_lo","band_hi","h_lo","h_hi","v_lo","v_hi","corridor_min_frac",
                "corridor_min_wfrac","max_gap_oct","require_endpoints","no_multilobe","rank","sort","pref","rho",
                "px","py","page","page_size","show","gen","one_per","run","width_basis","max_outside_db","max_balloon_outside_db",
                "load_threshold","load_dwell","load_onset_max","conv","distance","source_motion","horn","view",
                "tab","goal","inv","pr","g_band_lo","g_band_hi","g_h_lo","g_h_hi","g_v_lo","g_v_hi",
                "g_max_gap_oct","g_width_basis","g_load_threshold","g_di_slope","g_di_slope_tol"];

// UI-only names: they shape the horn page (tab, goal, investigation, precedent) and never reach the
// strict query API. serverQuery strips them; hornHref keeps goal and g_* for the next horn.
const DI_UI_FIELDS = ["tab","goal","inv","pr","g_band_lo","g_band_hi","g_h_lo","g_h_hi","g_v_lo","g_v_hi",
                      "g_max_gap_oct","g_width_basis","g_load_threshold","g_di_slope","g_di_slope_tol"];

// Starting points only: every value lands in the form and stays editable. None is a universal score.
const HOME_GOAL = "Home two-way 80×50";
const PRESETS = {
  // Steadiness first, then angle within 5°, H and V equal. docs/evidence/home_goal_2026-12-08/README.md
  [HOME_GOAL]: {w_max: "500", sort: "home_fit_deg", one_per: "kind"},
  "Compact home": {w_max: "500", h_max: "300", band_lo: "1000", band_hi: "8000", h_lo: "60", h_hi: "100",
    v_lo: "40", v_hi: "70", width_basis: "main_lobe", max_outside_db: "-6", rank: "pref",
    pref: ["corridor_wfrac:1:0.05:2", "corridor_mean_dev:0:5:1", "depth_mm:250:50:1"]},
  "Constant directivity 90×50": {band_lo: "1000", band_hi: "8000", h_lo: "80", h_hi: "100", v_lo: "40", v_hi: "60",
    width_basis: "main_lobe", max_gap_oct: "1.0", rank: "pref",
    pref: ["corridor_wfrac:1:0.05:2", "corridor_worst_dev:0:10:1", "di_band_slope_db_per_dec:0:0.5:1:target"]},
  // Intentional narrowing: DI slope is a TARGET (two-sided), never "lower is better".
  "Smooth narrowing": {band_lo: "700", band_hi: "8000", rank: "pref",
    pref: ["di_band_slope_db_per_dec:3:1:2:target", "outside_peak_db:-6:3:1", "box_volume_l:30:10:1"]},
  "Loading first": {sort: "loading_onset_hz", load_onset_max: "800", source_motion: "normal"},
  "Home700 V11 (canonical J)": {cohort: "v11_ledger", sort: "canonical_j"},
};

export function numIn(name, label, unit, q, step = "any") {
  return `<label>${esc(label)}<span><input type="number" step="${step}" name="${name}" value="${esc(q.get(name) || "")}"
    aria-label="${esc(label)} ${esc(unit)}"> ${esc(unit)}</span></label>`;
}
function sel(name, label, opts, cur) {
  return `<label>${esc(label)}<select name="${name}" aria-label="${esc(label)}">${opts.map(([v, t]) =>
    `<option value="${esc(v)}"${String(v) === String(cur ?? "") ? " selected" : ""}>${esc(t)}</option>`).join("")}</select></label>`;
}
function chk(name, label, on) {
  return `<label>${esc(label)}<input type="checkbox" name="${name}" value="1"${on ? " checked" : ""}></label>`;
}

function prefRow(meta, p = ["", "", "", "1", ""]) {
  const opts = [["", "— criterion —"], ...Object.entries(meta.sort_keys).map(([k, v]) =>
    [k, `${v.label}${v.unit ? " [" + v.unit + "]" : ""} · ${v.better === "none" ? "aim at a value" : v.better + " better"}`])];
  const modes = [["", "natural"], ["target", "hit target"], ["lower", "lower better"], ["higher", "higher better"]];
  return `<div class="ex-pref" data-pref>
    <select aria-label="criterion">${opts.map(([v, t]) => `<option value="${esc(v)}"${v === p[0] ? " selected" : ""}>${esc(t)}</option>`).join("")}</select>
    <select aria-label="direction" title="natural = the criterion's own direction; DI-type criteria need 'hit target'">${modes.map(([v, t]) =>
      `<option value="${v}"${v === (p[4] || "") ? " selected" : ""}>${t}</option>`).join("")}</select>
    <input type="number" step="any" aria-label="aspiration" title="aspiration (target value, criterion unit)" value="${esc(p[1])}">
    <input type="number" step="any" min="0" aria-label="tolerance" title="tolerance: how much deviation equals one unit of regret (criterion unit, &gt; 0)" value="${esc(p[2])}">
    <input type="number" step="any" min="0" aria-label="weight" title="relative importance (0 removes the criterion)" value="${esc(p[3])}">
    <button type="button" class="btn" data-del aria-label="remove criterion">×</button></div>`;
}

/** How much of the archive to show when many stored horns are close copies of one another. */
const SIMILAR = [["", "All", "every stored horn, copies included"],
                 ["kind", "No near-copies", "a horn is folded into a better one of the same typology within 15 mm and 3°"],
                 ["run", "Best per run", "each search run's best horn, with near-copies between runs folded"],
                 ["family", "Best per typology", "one horn per typology"]];

/** Short names for the sort list. The server's full definition stays on the control's title. */
const SORT_SHORT = {home_fit_deg: "Home two-way fit", h_wobble_deg: "H wobble", v_wobble_deg: "V wobble",
  canonical_j: "Home700 V11 J", brief_a_j_total: "Home400A J", brief_b_j_total: "Home400B J",
  corridor_mean_dev: "Coverage: mean miss", corridor_worst_dev: "Coverage: worst miss",
  corridor_frac: "Coverage: share of samples inside", corridor_wfrac: "Coverage: share of band inside",
  width_mm: "Width", height_mm: "Height", depth_mm: "Depth", box_volume_l: "Box volume",
  f_load_hz: "Loading frequency", di_slope_db_per_dec: "DI slope (stored)", di_mean_db: "Mean DI (stored)",
  di_band_mean_db: "Mean DI over the band", di_band_slope_db_per_dec: "DI slope over the band",
  outside_peak_db: "Strongest side beam", loading_onset_hz: "Loading onset"};

// Filters inside "More filters": counted on the closed summary so an active one is never hidden.
const MORE_FIELDS = ["w_min","h_min","d_min","size_basis","band_lo","band_hi","h_lo","h_hi","v_lo","v_hi",
  "corridor_min_frac","corridor_min_wfrac","max_gap_oct","width_basis","max_outside_db","require_endpoints","no_multilobe",
  "distance","source_motion","load_onset_max","load_threshold","evidence","cohort","grade_max","method","dedup","pref","px","py"];
const MORE_DEFAULTS = {size_basis: "browse", width_basis: "legacy", source_motion: "any", evidence: "measured", cohort: "all"};
// The server applies these when a field is absent, so leaving them out keeps the link short and the query identical.
const FORM_DEFAULTS = {...MORE_DEFAULTS, tier: "any", rank: "sort"};
export function activeMoreFilters(q) {
  return MORE_FIELDS.filter(k => { const v = q.get(k); return v != null && v !== "" && v !== MORE_DEFAULTS[k]; });
}

/** Which starting point the current search still equals, so its button can show as active. */
function activePreset(q) {
  const plain = p => JSON.stringify([...p.entries()].filter(([k]) => !["gen", "view", "page", "run", ...DI_UI_FIELDS].includes(k)).sort());
  return Object.keys(PRESETS).find(name => {
    const p = new URLSearchParams();
    for (const [k, v] of Object.entries(PRESETS[name])) (Array.isArray(v) ? v : [v]).forEach(x => p.append(k, x));
    return plain(p) === plain(q);
  });
}

function formHtml(meta, q, {guideHref = "", guide = false} = {}) {
  const sk = Object.entries(meta.sort_keys).map(([k, v]) => [k, SORT_SHORT[k] || `${v.label}${v.unit ? " [" + v.unit + "]" : ""}`]);
  const fams = [["", "all typologies"], ...meta.families.map(f => [f, f])];
  const meths = new Set(q.getAll("method").flatMap(m => m.split(",")));
  const methHtml = meta.methods.map(m => `<label><input type="checkbox" data-method value="${esc(m)}"${meths.has(m) ? " checked" : ""}>
     ${esc(m)} <span class="muted">(${meta.method_counts[m] ?? 0})</span></label>`).join("");
  const prefs = q.getAll("pref").map(s => s.split(":"));
  const rank = q.get("rank") || "sort", on = guide ? null : activePreset(q);
  const sortKey = q.get("sort") || "canonical_j";
  const more = activeMoreFilters(q);
  const dim = (name, letter, word) => `<input type="number" step="any" name="${name}" value="${esc(q.get(name) || "")}" placeholder="${letter}" aria-label="Max ${word} mm">`;
  return `<div class="ex-presets" role="group" aria-label="starting points">
      <a class="btn" href="${esc(guideHref)}"${guide ? ' aria-current="page"' : ""}>Help me choose</a>${Object.keys(PRESETS).map(k =>
      `<button type="button" class="btn" data-preset="${esc(k)}" aria-pressed="${k === on}">${esc(k)}</button>`).join("")}</div>
  <form class="ex-form ex-search" id="ex-form" autocomplete="off">
  <div class="ex-bar">
    <div class="ex-field"><span>Fits within (mm)</span><span class="ex-dims">${dim("w_max", "W", "width")}×${dim("h_max", "H", "height")}×${dim("d_max", "D", "depth")}</span></div>
    ${sel("family", "Typology", fams, q.get("family"))}
    <label id="ex-sort"${rank === "pref" ? " hidden" : ""}>Sort by<select name="sort" aria-label="Sort by" title="${esc(meta.sort_keys[sortKey]?.label || "")}">${sk.map(([v, t]) =>
      `<option value="${esc(v)}" title="${esc(meta.sort_keys[v].label)}"${v === sortKey ? " selected" : ""}>${esc(t)}</option>`).join("")}</select></label>
    ${sel("tier", "Solved at", [["any", "any fidelity"], ["screen", "screen"], ["verify", "verify"]], q.get("tier") || "any")}
    <div class="ex-field"><span id="ex-similar">Close copies</span><div class="ex-seg" role="radiogroup" aria-labelledby="ex-similar">${SIMILAR.map(([v, t, why]) =>
      `<label title="${esc(why)}"><input type="radio" name="one_per" value="${v}"${v === (q.get("one_per") || "") ? " checked" : ""}><span>${esc(t)}</span></label>`).join("")}</div></div>
    <button type="submit" class="btn primary">Find</button><button type="button" class="btn" id="ex-reset">Reset</button>
    ${q.get("run") ? `<span class="ex-run-scope">Only run <a href="#/run/${esc(q.get("run"))}">${esc(q.get("run"))}</a>
      <input type="hidden" name="run" value="${esc(q.get("run"))}"><button type="button" class="linkish" id="ex-run-clear" aria-label="search every run again">✕</button></span>` : ""}
  </div>
  <details class="ex-filters"><summary>More filters${more.length ? ` <b>(${more.length} active: ${esc(more.join(", "))})</b>` : ""}</summary><div class="ex-filter-grid">
  <fieldset><legend title="coverage corridor on the −6 dB beam width">How wide the sound spreads</legend>
    ${numIn("band_lo", "Check from", "Hz", q)}${numIn("band_hi", "Check up to", "Hz", q)}
    ${numIn("h_lo", "Wide: at least", "°", q)}${numIn("h_hi", "Wide: at most", "°", q)}
    ${numIn("v_lo", "Tall: at least", "°", q)}${numIn("v_hi", "Tall: at most", "°", q)}
    ${numIn("corridor_min_wfrac", "Inside the range for at least", "share", q, "0.05")}
    ${numIn("corridor_min_frac", "…of the simulated frequencies at least", "share", q, "0.05")}
    ${numIn("max_gap_oct", "Largest unsimulated gap allowed", "oct", q, "0.05")}
    ${sel("width_basis", "Width measure", [["legacy", "older measure (outermost −6 dB)"], ["main_lobe", "main beam only (recommended)"]], q.get("width_basis") || "legacy")}
    ${numIn("max_outside_db", "Side beams no louder than", "dB", q, "0.5")}
    ${chk("require_endpoints", "Require band endpoints sampled", q.get("require_endpoints"))}
    ${chk("no_multilobe", "Exclude multi-lobe patterns", q.get("no_multilobe"))}
    <details><summary class="ex-help">How these widths are measured</summary><p class="ex-help">Main lobe: width to the first −6 dB crossing each side; when the lobe is wider than the cut the width is only a lower bound and such a frequency counts as “not demonstrated” unless it already exceeds the maximum. Detached lobe: strongest level outside the main lobe; −6 dB means none (lower values are just the lobe skirt). Only each horn's own solved frequencies; no interpolation. “Band share” counts unsampled edges as <i>not demonstrated</i>; “sampled bins” just counts bins. The gap limit applies to edges and interior. Legacy width = outermost −6 dB crossing; a detached lobe can make it look wide.</p></details>
  </fieldset>
  <fieldset><legend>Source, distance and loading</legend>
    ${sel("distance", "Observation distance", [["", "any (warn if mixed)"], ...(meta.distances || []).map(d => [String(d), d + " m"])], q.get("distance") || "")}
    ${sel("source_motion", "Source motion", [["any", "any"], ["normal", "normal (breathing cap)"], ["axial", "axial (rigid piston)"]], q.get("source_motion") || "any")}
    ${numIn("load_onset_max", "Loading onset at most", "Hz", q)}
    ${numIn("load_threshold", "Loading threshold Re(z/ρc) ≥", "", q, "0.05")}
    <details><summary class="ex-help">What loading means here</summary><p class="ex-help">Widths and DI are finite-radius pressures at the recorded distance (2 m and 10 m exist); a ranking that mixes them is flagged. Loading is Re(z_throat)/ρc, sustained from the onset upward (default 0.7, 2 bins), from the stored throat impedance; it depends on the source model, not the distance.</p></details>
  </fieldset>
  <fieldset><legend title="hard limits on the solved outer size">Minimum size and size evidence</legend>
    ${numIn("w_min", "Min width", "mm", q)}${numIn("h_min", "Min height", "mm", q)}${numIn("d_min", "Min depth", "mm", q)}
    ${sel("size_basis", "Size evidence", [["browse", "any recorded bbox (browse)"], ["recorded_scope", "recorded mounting scope only"]], q.get("size_basis") || "browse")}
    <p class="ex-help">Outer size of the solved surface, mirrored to the full horn. Not a printed shell or a product fit. Horns of unknown size are listed separately.</p>
  </fieldset>
  <fieldset><legend>Which results to include</legend>
    ${sel("evidence", "Evidence", [["measured", "measured (metrics present)"], ["all", "all incl. failed/missing"]], q.get("evidence") || "measured")}
    ${sel("cohort", "Cohort", [["all", "whole archive"], ["v11_ledger", "V11 ledger (replayed)"]], q.get("cohort") || "all")}
    ${sel("grade_max", "Ledger grade at least", [["", "any (no grade filter)"], ...meta.grades.map(g => [g, g])], q.get("grade_max") || "")}
    <label style="display:block">Discovery method <span class="ex-help">(none ticked = all)</span></label>
    <div class="ex-meth" role="group" aria-label="discovery method">${methHtml}</div>
    <label>Fold identical responses<input type="checkbox" name="dedup" value="1"${q.get("dedup") === "false" ? "" : " checked"}></label>
  </fieldset>
  <fieldset><legend>Rank by several targets at once</legend>
    ${sel("rank", "Rank by", [["sort", "the one value in Sort by"], ["pref", "how well it matches my targets"]], rank)}
    <div id="ex-prefs"${rank === "pref" ? "" : " hidden"}>
      <div class="ex-pref ex-help"><span>criterion</span><span>direction</span><span>aim</span><span>tol.</span><span>wt</span><span></span></div>
      <div id="ex-pref-rows">${(prefs.length ? prefs : [["", "", "", "1"]]).map(p => prefRow(meta, p)).join("")}</div>
      <button type="button" class="btn" id="ex-pref-add">+ criterion</button>
      <p class="ex-help">Score R = worst weighted shortfall + 0.01 × their sum, each shortfall measured in your tolerance units (lower is better). Missing values are listed as unranked, never guessed. R is a selection aid, not J.</p>
    </div>
    ${sel("px", "Trade-off X", [["", "— none —"], ...sk], q.get("px"))}
    ${sel("py", "Trade-off Y", [["", "— none —"], ...sk], q.get("py"))}
  </fieldset>
  </div></details>
</form>`;
}

function readForm(form) {
  const p = new URLSearchParams();
  for (const el of form.elements) {
    if (!el.name || el.disabled) continue;
    if (el.name === "dedup") { if (!el.checked) p.set("dedup", "false"); continue; }
    if (el.type === "radio" && !el.checked) continue;
    if (el.type === "checkbox") { if (el.checked) p.set(el.name, "1"); continue; }
    if (el.value !== "" && el.value !== FORM_DEFAULTS[el.name]) p.set(el.name, el.value);
  }
  for (const c of form.querySelectorAll("input[data-method]:checked")) p.append("method", c.value);
  if (p.get("rank") === "pref") {
    p.delete("sort");
    for (const row of form.querySelectorAll("[data-pref]")) {
      const [s, mode, a, t, w] = row.querySelectorAll("select,input");
      if (s.value && a.value !== "" && t.value !== "")
        p.append("pref", [s.value, a.value, t.value, w.value || "1", ...(mode.value ? [mode.value] : [])].join(":"));
    }
  }
  return p;
}

function scatterSvg(sc, meta, selKey) {
  if (!sc || !sc.points.length) return "";
  const W = 640, H = 300, L = 56, B = 34, T = 10, R = 10;
  const xs = sc.points.map(p => p[1]), ys = sc.points.map(p => p[2]);
  let x0 = xs[0], x1 = xs[0], y0 = ys[0], y1 = ys[0];
  for (const v of xs) { if (v < x0) x0 = v; if (v > x1) x1 = v; }
  for (const v of ys) { if (v < y0) y0 = v; if (v > y1) y1 = v; }
  const sx = v => L + (x1 === x0 ? 0.5 : (v - x0) / (x1 - x0)) * (W - L - R);
  const sy = v => H - B - (y1 === y0 ? 0.5 : (v - y0) / (y1 - y0)) * (H - B - T);
  const dots = sc.points.filter(p => !p[3]).map(p =>
    `<circle cx="${sx(p[1]).toFixed(1)}" cy="${sy(p[2]).toFixed(1)}" r="1.5" fill="${p[4] && p[4].startsWith("bo_") ? "var(--cat-2)" : "var(--cat-other)"}" opacity=".45"/>`).join("");
  const front = sc.points.filter(p => p[3]).sort((a, b) => a[1] - b[1]);
  const line = front.map(p => `${sx(p[1]).toFixed(1)},${sy(p[2]).toFixed(1)}`).join(" ");
  const fdots = front.map(p => `<circle data-key="${esc(p[0])}" cx="${sx(p[1]).toFixed(1)}" cy="${sy(p[2]).toFixed(1)}" r="${p[0] === selKey ? 5 : 3.2}"
     fill="var(--accent)" stroke="var(--surface)" stroke-width="1" style="cursor:pointer"><title>${esc(p[0])}\n${esc(p[4])}\n${fmt(p[1], 3)}, ${fmt(p[2], 3)}</title></circle>`).join("");
  const lx = meta.sort_keys[sc.x], ly = meta.sort_keys[sc.y];
  return `<figure style="margin:0"><svg class="ex-svg" viewBox="0 0 ${W} ${H}" role="img" aria-label="trade-off scatter of ${sc.n_plotted} eligible horns">
    <polyline points="${line}" fill="none" stroke="var(--accent)" stroke-width="1.2"/>${dots}${fdots}
    <text x="${L}" y="${H - 8}" font-size="11" fill="var(--label)">${esc(lx.label)} ${lx.unit ? "[" + esc(lx.unit) + "]" : ""} · ${fmt(x0, 1)} … ${fmt(x1, 1)} (${esc(lx.better)} better)</text>
    <text x="12" y="${T + 10}" font-size="11" fill="var(--label)">${esc(ly.label)} · ${fmt(y0, 2)} … ${fmt(y1, 2)} (${esc(ly.better)} better)</text>
  </svg><figcaption class="ex-help">All ${sc.n_plotted} eligible horns plotted${sc.n_missing_axis ? `; ${sc.n_missing_axis} lack an axis value` : ""} (<span style="color:var(--cat-2)">●</span> Bayesian-study, <span style="color:var(--cat-other)">●</span> other). ${sc.n_pareto} non-dominated (teal), computed after your filters. Click a teal point for detail.</figcaption></figure>`;
}

function curveSvg(c, q, extra = [], dashLabel = "compared horns") {
  if (!c || !c.freqs_hz) return `<p class="muted">No stored curves for this observation.</p>`;
  const W = 640, H = 240, L = 40, B = 26, T = 8, R = 8;
  const all = [c, ...extra.filter(e => e && e.freqs_hz)];
  const lfs = all.flatMap(x => x.freqs_hz.map(Math.log10));
  const a = Math.min(...lfs), b = Math.max(...lfs);
  const sx = v => L + (Math.log10(v) - a) / ((b - a) || 1) * (W - L - R);
  const ymax = 180, sy = v => H - B - Math.min(v, ymax) / ymax * (H - B - T);
  const poly = (f, ys, col, dash = "") => `<polyline fill="none" stroke="${col}" stroke-width="1.6"${dash ? ` stroke-dasharray="${dash}"` : ""} points="${f.map((x, i) =>
    ys?.[i] == null ? "" : `${sx(x).toFixed(1)},${sy(ys[i]).toFixed(1)}`).join(" ")}"/>` +
    f.map((x, i) => ys?.[i] == null ? "" : `<circle cx="${sx(x).toFixed(1)}" cy="${sy(ys[i]).toFixed(1)}" r="1.8" fill="${col}"/>`).join("");
  const band = (lo, hi, col) => {
    const bl = +q.get("band_lo"), bh = +q.get("band_hi");
    if (q.get(lo) == null || q.get(lo) === "" || !bl || !bh) return "";
    const x0 = sx(bl), x1 = sx(bh);
    return `<rect x="${x0}" width="${Math.max(0, x1 - x0)}" y="${sy(+q.get(hi))}" height="${sy(+q.get(lo)) - sy(+q.get(hi))}" fill="${col}" opacity=".13"/>`;
  };
  const f = c.freqs_hz;
  const ticks = [250, 500, 1000, 2000, 4000, 8000, 16000].filter(t => Math.log10(t) >= a - 1e-9 && Math.log10(t) <= b + 1e-9)
    .map(t => `<text x="${sx(t)}" y="${H - 8}" font-size="10" text-anchor="middle" fill="var(--label)">${t >= 1000 ? t / 1000 + "k" : t}</text>`).join("");
  const yt = [0, 45, 90, 135, 180].map(v => `<text x="${L - 4}" y="${sy(v) + 3}" font-size="10" text-anchor="end" fill="var(--label)">${v}°</text>
    <line x1="${L}" x2="${W - R}" y1="${sy(v)}" y2="${sy(v)}" stroke="var(--rule)" stroke-width=".4"/>`).join("");
  const others = extra.map((e, k) => e && e.freqs_hz ? poly(e.freqs_hz, e.bw_h_deg, "var(--cat-1)", ["4 3", "1 3", "6 2 1 2"][k % 3]) +
    poly(e.freqs_hz, e.bw_v_deg, "var(--cat-2)", ["4 3", "1 3", "6 2 1 2"][k % 3]) : "").join("");
  return `<svg class="ex-svg" viewBox="0 0 ${W} ${H}" role="img" aria-label="stored horizontal and vertical beamwidth versus frequency">
    ${yt}${band("h_lo", "h_hi", "var(--cat-1)")}${band("v_lo", "v_hi", "var(--cat-2)")}
    ${poly(f, c.bw_h_deg, "var(--cat-1)")}${poly(f, c.bw_v_deg, "var(--cat-2)")}${others}${ticks}</svg>
  <p class="ex-help"><span style="color:var(--cat-1)">■ H</span> <span style="color:var(--cat-2)">■ V</span> −6 dB width at each <b>stored</b> frequency (${f.length} points, ${fmt(f[0], 0)}–${fmt(f[f.length - 1], 0)} Hz; lines only join samples)${extra.length ? "; dashed = " + dashLabel : ""}.${q.get("band_lo") && q.get("band_hi") && (q.get("h_lo") || q.get("v_lo")) ? " Shading shows your selection corridor." : ""}</p>`;
}

async function showPairComparison(host, keys, q, signal) {
  const panel = document.createElement("section");
  panel.setAttribute("aria-label", "Stored beamwidth comparison");
  panel.textContent = "Loading stored curves…";
  host.replaceChildren(panel);
  host.focus();
  try {
    const pair = await Promise.all(keys.map(key => {
      const params = new URLSearchParams({key});
      if (q.get("gen")) params.set("gen", q.get("gen"));
      return api("/api/explorer/obs?" + params, signal);
    }));
    if (!panel.isConnected || signal.aborted) return;
    const hasWidth = d => d?.curves?.freqs_hz?.length &&
      [d.curves.bw_h_deg, d.curves.bw_v_deg].some(values => values?.some(Number.isFinite));
    if (pair.length !== 2 || !pair.every(hasWidth)) {
      panel.textContent = "A pair comparison needs stored beamwidth samples for both horns.";
      return;
    }
    const labels = pair.map(d => esc(d.observation.family) + " " + esc(d.observation.design_hash));
    const corridor = q.get("goal") === "selection" ? q : new URLSearchParams();
    panel.innerHTML = `<h4>Stored beamwidth comparison</h4><p>Solid: ${labels[0]}. Dashed: ${labels[1]}.</p>` +
      curveSvg(pair[0].curves, corridor, [pair[1].curves], "second horn");
  } catch (error) {
    if (panel.isConnected && !signal.aborted) panel.textContent = "Could not load this pair. " + error.message;
  }
}

export function auxSvg(c, finding = null) {
  if (!c || !c.freqs_hz || (!c.di_fullsphere_db && !c.re_z_throat)) return "";
  const W = 640, H = 170, L = 40, B = 24, T = 8, R = 40, f = c.freqs_hz, lf = f.map(Math.log10);
  const a = Math.min(...lf), b = Math.max(...lf), sx = v => L + (Math.log10(v) - a) / ((b - a) || 1) * (W - L - R);
  const di = finding?.metric !== "loading" ? c.di_fullsphere_db || [] : [];
  const rz = finding?.metric !== "di" ? c.re_z_throat || [] : [];
  const showDI = !finding || di.some(Number.isFinite), showLoading = !finding || rz.some(Number.isFinite);
  if (!showDI && !showLoading) return "";
  const dv = di.filter(v => v != null), d0 = Math.min(0, ...dv), d1 = Math.max(20, ...dv);
  const threshold = finding ? finding.threshold : 0.7;
  const zValues = finding ? rz.filter(Number.isFinite) : [];
  if (finding && Number.isFinite(threshold)) zValues.push(threshold);
  const z0 = Math.min(0, ...zValues), z1 = Math.max(2, ...zValues);
  const syD = v => H - B - (v - d0) / (d1 - d0) * (H - B - T);
  const syZ = v => H - B - (Math.min(Math.max(v, z0), z1) - z0) / (z1 - z0) * (H - B - T);
  const line = (ys, sy, col) => `<polyline fill="none" stroke="${col}" stroke-width="1.5" points="${f.map((x, i) => ys[i] == null ? "" : `${sx(x).toFixed(1)},${sy(ys[i]).toFixed(1)}`).join(" ")}"/>`;
  const label = finding ? `${finding.metric === "di" ? "full-sphere DI" : "throat loading"} versus frequency; ${finding.title}`
    : "full-sphere DI and throat loading versus frequency";
  const band = finding?.band || [];
  const x0 = Math.max(L, sx(Math.max(f[0], band[0]))), x1 = Math.min(W - R, sx(Math.min(f.at(-1), band[1])));
  const marked = Number.isFinite(x0) && Number.isFinite(x1) && x0 <= x1;
  const dashed = showLoading && Number.isFinite(threshold);
  return `<svg class="ex-svg" viewBox="0 0 ${W} ${H}" role="img" aria-label="${esc(label)}">
    ${marked ? `<rect x="${x0}" y="${T}" width="${Math.max(1, x1 - x0)}" height="${H - B - T}" fill="var(--accent)" opacity=".10"/>` : ""}
    ${dashed ? `<line x1="${L}" x2="${W - R}" y1="${syZ(threshold)}" y2="${syZ(threshold)}" stroke="var(--cat-3)" stroke-dasharray="3 3" stroke-width=".8"/>` : ""}
    ${showDI ? line(di, syD, "var(--cat-1)") + `<text x="4" y="${T + 10}" font-size="10" fill="var(--cat-1)">DI ${fmt(d0, 0)}–${fmt(d1, 0)} dB</text>` : ""}
    ${showLoading ? line(rz, syZ, "var(--cat-3)") + `<text x="${W - R + 4}" y="${T + 10}" font-size="10" fill="var(--cat-3)">Re(z) ${z0}–${z1}</text>` : ""}</svg>
  <p class="ex-help">${showDI ? '<span style="color:var(--cat-1)">■ full-sphere DI</span> (sin θ quadrature)' : ""}${showDI && showLoading ? " · " : ""}${showLoading ? '<span style="color:var(--cat-3)">■ Re(z_throat)/ρc</span>' : ""}${dashed ? ` with the ${threshold} reference dashed` : ""}. Stored frequencies only.</p>`;
}

export function hornHref(q, key) {
  const p = new URLSearchParams(q); p.set("horn", key); p.delete("show");
  for (const k of ["tab", "inv", "pr"]) p.delete(k);
  return "#/explorer?" + p.toString();
}

function detailHtml(d, q) {
  const o = d.observation, led = o.ledger || {}, fid = led.fidelity || {}, sc = o.scalars || {}, sz = o.size || {};
  const kv = (k, v) => `<dt>${esc(k)}</dt><dd>${v}</dd>`;
  const brief = (b, name) => b ? kv(name, `${esc(b.status)} · J ${fmt(b.j_acoustic, 4)}${b.j_total != null ? ` · with size ${fmt(b.j_total, 3)} (util ${fmt(b.size_utilization, 2)})` : ""}`) : "";
  const props = (d.proposals || []).map(p => `${esc(p.policy)} · ${esc(p.selection_reason || "selection not recorded")} · ${esc(p.state)}${p.predicted ?
    ` · <i>model prediction (not measured)</i>: ${esc(JSON.stringify(p.predicted).slice(0, 160))}` : ""}`).join("<br>");
  return `<section class="ex-detail card" aria-label="observation detail">
    <h3 style="margin:.2em 0">${esc(o.family || "?")} · ${esc(o.design_hash)} <span class="ex-pill">${esc(o.tier)}</span>
      <span class="ex-pill">${esc(o.method)}</span>${led.grade ? ` <span class="ex-pill">${esc(led.grade)}</span>` : ""}
      ${o.exclusion ? `<span class="ex-pill warn">${esc(o.exclusion)}</span>` : ""}
      ${o.physical_id_conflict ? `<span class="ex-pill warn" title="same design/mesh/solve hash, different stored response (solver version differs)">response variant</span>` : ""}
      ${o.metric_scalars_vary ? `<span class="ex-pill warn" title="identical curves, derived scalars from different metric-code versions">scalar drift</span>` : ""}</h3>
    <div class="ex-3d" data-v3d aria-label="3D view of the stored solve mesh"><div class="view3d-fallback">Loading 3D…</div></div>
    <p class="ex-help ex-3d-note">Drag to orbit, scroll to zoom.</p>
    ${curveSvg(d.curves, q, d.curves?.main_lobe_h_deg ? [{freqs_hz: d.curves.freqs_hz, bw_h_deg: d.curves.main_lobe_h_deg, bw_v_deg: d.curves.main_lobe_v_deg}] : [], "main-lobe width")}
    ${d.curves?.main_lobe_h_deg ? `<p class="ex-help">Main lobe = first −6 dB crossing each side${(d.curves.main_lobe_h_censored || []).some(v => v) ? "; some frequencies are censored lower bounds" : ""}.</p>` : ""}
    ${auxSvg(d.curves)}
    <dl class="ex-kv">
      ${kv("Size W×H×D", o.dims_mm ? o.dims_mm.map(v => fmt(v, 0)).join(" × ") + ` mm (${esc(o.dims_source)}; scope ${esc(sz.scope)}${sz.scope_source ? " from " + esc(sz.scope_source) : ""})` : `unknown — ${esc(sz.reason || "")}`)}
      ${brief(led.canonical, "Home700 V11 canonical (CPU replay)")}${brief(led.brief_a, "Home400A")}${brief(led.brief_b, "Home400B")}
      ${kv("Native stored J", `${fmt(o.native_j, 4)} <span class="muted">(its own brief/objective; not comparable across briefs)</span>`)}
      ${led.fidelity ? kv("Ledger grid / DI", `${esc(fid.n_freqs)} freqs ${fmt(fid.f_lo, 0)}–${fmt(fid.f_hi, 0)} Hz · DI ${esc(fid.di_source)} · ${esc(fid.backend)}`) : ""}
      ${kv("Multi-lobe freqs H/V", `${esc(sc.n_multilobe_h)} / ${esc(sc.n_multilobe_v)}`)}
      ${o.features ? kv("Response features", `${esc(o.features.status)} · ${esc(o.features.distance_m)} m · source ${esc(o.features.source_motion)}${o.features.source_motion_basis === "inferred_pre_wp5_default" ? " (inferred: predates the recorded field)" : ""} · loading onset ${fmt(o.features.loading_onset_hz, 0)} Hz (${esc(o.features.loading_status)}, Re(z/ρc) ≥ 0.7) · balloon ${esc(JSON.stringify(o.features.balloon_grid))}${o.features.reasons?.length ? " · " + esc(o.features.reasons.join("; ")) : ""}`) : kv("Response features", "not derived (no response, failed, or folded duplicate)")}
      ${kv("f_load / DI slope / mean DI", `${fmt(sc.f_load_hz, 0)} Hz · ${fmt(sc.di_slope_db_per_dec, 2)} dB/dec · ${fmt(sc.di_mean_db, 1)} dB`)}
      ${d.lineage ? kv("Descended from", `<a href="${esc(hornHref(q, d.lineage.parent_key))}">${esc(d.lineage.design_hash || d.lineage.parent_key)}</a> via setup ${esc(d.lineage.setup)}${d.lineage.parent_in_snapshot ? "" : " (parent not in this snapshot)"}${d.lineage.setup_changed ? " — the setup file changed after it was saved" : ""}`) : ""}
      ${kv("Artifact", esc(o.key))}
      ${kv("physical_id / solver", `${esc(o.physical_id)} · beat_bem ${esc((o.solver_sha || "").slice(0, 10))}`)}
      ${kv("metrics.json sha256", esc(o.metrics_sha256))}
      ${o.dup_keys?.length ? kv(o.dup_of ? "Folded into" : "Same response also at", (o.dup_of ? [o.dup_of] : o.dup_keys).map(esc).join("<br>")) : ""}
      ${o.response_variants?.length ? kv("Different response, same hashes", o.response_variants.map(esc).join("<br>")) : ""}
      ${d.same_geometry?.length ? kv("Same geometry elsewhere", d.same_geometry.map(s => `${esc(s.key)} (${esc(s.tier)}, ${esc(s.method)})`).join("<br>")) : ""}
      ${props ? kv("Study attempt(s)", props) : ""}
    </dl>
    <p><a class="btn" href="${esc(hornHref(q, o.key))}"><b>Open horn page →</b></a>
      ${d.links.run_id ? `<a class="btn" href="${esc(d.links.run)}" title="the whole run this horn came from">Its run →</a>` : `<span class="muted">${esc(d.links.note || "")}</span>`}</p>
  </section>`;
}

async function load3d(host, url) {
  const el = host.querySelector(".ex-3d"), note = host.querySelector(".ex-3d-note");
  if (!el) return;
  try {
    const m = await api(url);
    if (!el.isConnected) return;                    // another horn was opened meanwhile
    await init3d(el, m, null, null, false);
    const quad = String(m.quadrants || "") === "1" ? "quarter model mirrored to the full horn"
      : (m.quadrants === "14" || m.quadrants === "12") ? "half model mirrored to the full horn" : "full model";
    const shown = Math.floor(((m.tris || []).length) / 3);
    if (note) note.textContent = `Stored solve mesh (${quad}), ${m.n_tris ?? "?"} triangles` +
      (m.decimated ? `, shown decimated to ${shown} for a quick preview` : "") +
      ". Solved surface only, not a printed shell. Drag to orbit, scroll to zoom.";
  } catch (e) {
    if (el.isConnected) el.innerHTML = `<div class="view3d-fallback">No 3D preview: ${esc(e.message)}</div>`;
    if (note) note.textContent = "";
  }
}

function summaryTable(rows, field, title) {
  if (!rows?.length) return "";
  return `<details><summary>${esc(title)} (${rows.length})</summary><div class="tbl-wrap"><table class="compact">
    <thead><tr><th>${esc(field)}</th><th>eligible</th><th>ranked</th><th>best rank</th><th>best value</th></tr></thead><tbody>
    ${rows.slice(0, 40).map(a => `<tr><td>${esc(a[field])}</td><td class="num">${a.n_eligible}</td><td class="num">${a.n_ranked}</td>
      <td class="num">${a.best_rank == null ? "—" : a.best_rank + 1}</td><td class="num">${fmt(a.best_value, 3)}</td></tr>`).join("")}
    </tbody></table></div></details>`;
}

export function observedAtlasHtml(a,q) {
  const axis=a.axes, n=axis.n_bins, step=axis.step, unit=axis.unit;
  const by=new Map(a.cells.map(c=>[c.x+","+c.y,c]));
  let tiles="";
  for(let y=n-1;y>=0;y--) for(let x=0;x<n;x++){
    const c=by.get(x+","+y);
    const label=axis.x_label+" "+x*step+"–"+(x+1)*step+" "+unit+", "+axis.y_label+" "+y*step+"–"+(y+1)*step+" "+unit;
    tiles+=c?'<button type="button" class="ex-atlas-cell ex-atlas-hit" data-atlas-cell="'+x+','+y+'" aria-label="'+esc(label+', '+c.count+' observed, leader rank '+(c.leader.rank+1))+'" title="'+esc(label+', '+c.count+' observed')+'">·</button>':'<span class="ex-atlas-cell" aria-hidden="true"></span>';
  }
  const c=a.counts;
  return '<p class="ex-help">'+esc(a.note)+'</p>'+
    (a.band?'<p class="ex-help">Band '+esc(a.band.hz.join("–"))+' Hz · '+esc(a.band.basis)+' · maximum gap '+a.band.max_gap_oct+' octave. Same recorded convention, grid and tier; not a proof of identical mounting or source geometry.</p>':"")+
    '<p><b>'+c.occupied_cells+'</b> occupied cells · '+c.plotted+' observed occurrences · '+c.unobserved_cells+' unobserved cells</p>'+
    '<p class="ex-help">Excluded from display: '+c.missing_dimensions+' missing/unsupported axis evidence · '+c.outside_display+' outside grid · '+c.outside_cohort+' other cohorts · '+c.unmeasured_excluded+' without measured evidence. Ranking: '+esc(a.ranking.label)+'</p>'+
    '<div class="ex-atlas-layout"><div><p class="ex-help">'+esc(axis.y_label)+' ↑ '+axis.range[1]+' '+unit+'</p><div class="ex-atlas-grid" style="grid-template-columns:repeat('+n+',minmax(0,1fr))">'+tiles+'</div>'+
    '<p class="ex-help">'+esc(axis.x_label)+' → '+axis.range[1]+' '+unit+' · cell '+step+' '+unit+' × '+step+' '+unit+'</p></div>'+
    '<div><label>Inspect cell <select data-atlas-select><option value="">Choose occupied cell</option>'+
    a.cells.map(c=>'<option value="'+c.x+','+c.y+'">'+esc(axis.x_label+' '+c.x*step+'–'+(c.x+1)*step+' / '+axis.y_label+' '+c.y*step+'–'+(c.y+1)*step+' '+unit+' · '+c.count+' obs.')+'</option>').join("")+
    '</select></label><div data-atlas-detail><p class="ex-help">Choose an occupied cell to inspect its best-ranked observed horn.</p></div></div></div>';
}
function atlasCellHtml(cell,q,axes){
  const l=cell.leader;
  return '<h4>'+esc(l.family || "?")+' · '+esc(l.design_hash)+'</h4><p>Archive rank '+(l.rank+1)+' · '+esc(l.method)+' · '+esc(l.tier)+'</p><p>'+
    esc((l.dims_mm || []).map(v=>fmt(v,1)).join(" × "))+' mm · '+cell.count+' observations in cell</p>'+
    '<p class="ex-help">Atlas coordinates: '+esc((l.atlas_values||[]).map(v=>fmt(v,2)).join(" × "))+' '+esc(axes.unit)+'</p>'+
    '<p class="ex-help">Methods represented: '+Object.entries(cell.methods).map(([k,v])=>esc(k)+': '+v).join(" · ")+'</p>'+
    '<p><a class="btn" href="'+esc(hornHref(q,l.key))+'">Open horn</a> <button class="btn" data-atlas-tray="'+esc(l.key)+'">Add to compare</button></p><div data-atlas-members aria-live="polite"><button class="btn" type="button" data-atlas-member-page="0">Browse all '+cell.count+' members</button></div>';
}
function atlasMembersHtml(d,q,axes){
  return '<p class="ex-help">Members '+(d.page*d.page_size+1)+'–'+(d.page*d.page_size+d.rows.length)+' of '+d.count+' · original global rank</p>'+
    '<div class="ex-atlas-members">'+d.rows.map(r=>'<div class="ex-atlas-member"><a href="'+esc(hornHref(q,r.key))+'">#'+(r.rank+1)+' · '+esc(r.family)+' · '+esc(r.design_hash)+'</a><p class="ex-help">'+esc(r.method)+' · '+esc(r.tier)+' · '+esc(r.atlas_values.map(v=>fmt(v,1)).join(" × "))+' '+esc(axes.unit)+' · rank value '+fmt(r.sort_value,3)+'</p><button type="button" class="btn" data-atlas-tray="'+esc(r.key)+'">Compare</button></div>').join("")+'</div>'+
    '<p>'+(d.page>0?'<button type="button" class="btn" data-atlas-member-page="'+(d.page-1)+'">Previous</button> ':"")+
    (d.has_more?'<button type="button" class="btn" data-atlas-member-page="'+(d.page+1)+'">Next</button>':"")+'</p>';
}
function atlasCohortHtml(data){
  if(!data.cohorts.length)return '<p>No ranked observations have supported uncensored main-lobe widths with a known convention in this band.</p>';
  return '<p class="ex-help">Choose one recorded cohort before plotting acoustic axes. Unknown convention, unsupported band and censored widths are excluded.</p><label>Convention / frequency grid / tier <select data-atlas-cohort><option value="">Choose cohort</option>'+
    data.cohorts.map(c=>'<option value="'+esc(c.id)+'">'+esc(c.distance_m+' m · '+c.source_motion+' · '+c.tier+' · grid '+c.grid+' · '+c.count+' observations')+'</option>').join("")+'</select></label>';
}
function atlasAbort(host){
  host._atlasAbort?.abort();host._atlasAbort=new AbortController();return host._atlasAbort.signal;
}
function recipeCardsHtml(d,q){
  const c=d.counts;
  const row=r=>{
    const x=r.representative;
    return '<article class="ex-recipe-card"><p><b>#'+(x.rank+1)+' · '+esc(x.family||"?")+' · '+esc(x.design_hash)+'</b> · '+fmt(x.sort_value,3)+' '+esc(d.ranking.unit||"")+'</p><p class="ex-help">'+esc((x.dims_mm||[]).map(v=>fmt(v,1)).join(" × "))+' mm · '+esc(x.method)+' · '+esc(x.tier)+'</p>'+
      '<p>'+r.count+' observation'+(r.count===1?"":"s")+' · '+r.n_recorded_contexts+' recorded response context'+(r.n_recorded_contexts===1?"":"s")+' · '+esc(Object.entries(r.tiers).map(([k,v])=>k+" "+v).join(" / "))+'</p>'+
      (r.count>1?'<p class="ex-help">Identical archived recipe bytes; realized shape and acoustic equivalence not verified.</p>':"")+
      '<a class="btn" href="'+esc(hornHref(q,x.key))+'">Open leader</a> <button class="btn" type="button" data-recipe-compare="'+esc(x.key)+'">Compare</button> '+(r.count>1?'<button class="btn" type="button" data-recipe-group="'+esc(r.group_id)+'">Inspect all '+r.count+' contexts</button><div data-recipe-members aria-live="polite"></div>':"")+'</article>';
  };
  return '<p class="ex-help">'+esc(d.note)+'</p><p><b>'+c.cards+'</b> cards / '+c.ranked+' ranked observations · '+c.multi_recipe_cards+' repeated-recipe cards · '+c.unranked+' eligible without rank value</p>'+
    '<p class="ex-help">Record checks (cap '+d.artifact_cap+'): '+esc(Object.entries(d.record_checks).map(([k,v])=>k+': '+v).join(" · ")||"no repeated-hash candidates")+'</p>'+
    '<div class="ex-recipe-grid">'+d.rows.map(row).join("")+'</div><div class="ex-pager">'+(d.page?'<button type="button" class="btn" data-recipe-page="'+(d.page-1)+'">Previous</button>':"")+
    '<span>Page '+(d.page+1)+' of '+Math.max(1,Math.ceil(d.visible_cards/d.page_size))+'</span>'+(d.has_more?'<button type="button" class="btn" data-recipe-page="'+(d.page+1)+'">Next</button>':"")+'</div>';
}
function recipeMembersHtml(d,q){
  return '<p class="ex-help">Original ranked observations, not equivalent acoustic responses.</p>'+d.rows.map(r=>{
    const c=r.context||{};
    return '<div class="ex-atlas-member"><a href="'+esc(hornHref(q,r.key))+'">#'+(r.rank+1)+' · '+esc(r.design_hash)+'</a><p class="ex-help">'+esc(r.run)+' · '+esc(r.method)+' · '+esc(c.tier)+' · '+fmt(c.distance_m,1)+' m · '+esc(c.source_motion||"source unknown")+' · grid '+esc(c.grid||"?")+'</p><p class="ex-help">Physical response '+esc(c.physical_id||"unknown")+' · solver '+esc((c.solver_sha||"?").slice(0,12))+'</p><button type="button" class="btn" data-recipe-compare="'+esc(r.key)+'">Compare</button></div>';
  }).join("")+'<div class="ex-pager">'+(d.page?'<button type="button" class="btn" data-recipe-member-page="'+(d.page-1)+'">Previous</button>':"")+
    '<span>Members '+(d.page*d.page_size+1)+'–'+(d.page*d.page_size+d.rows.length)+' / '+d.count+'</span>'+(d.has_more?'<button type="button" class="btn" data-recipe-member-page="'+(d.page+1)+'">Next</button>':"")+'</div>';
}
function atlasControlsHtml(){
  const options=selected=>[["width_mm","Width"],["height_mm","Height"],["depth_mm","Depth"]].map(([k,v])=>'<option value="'+k+'"'+(k===selected?' selected':'')+'>'+v+'</option>').join("");
  return '<section class="card"><h3>Discover observed designs</h3><p class="ex-help">Explore the current filtered archive as physical-size cells, with the best-ranked horn in each cell. This is not an optimizer run or a similarity grouping.</p>'+
    '<form id="ex-atlas-form"><label>Atlas <select name="atlas_mode"><option value="physical">Physical dimensions</option><option value="beamwidth">H/V beamwidth (same cohort)</option></select></label><label>Horizontal axis <select name="atlas_x">'+options("width_mm")+'</select></label> <label>Vertical axis <select name="atlas_y">'+options("height_mm")+'</select></label> <label>Cell size <select name="atlas_step"><option>25</option><option selected>50</option><option>100</option><option>200</option></select> mm</label> <button class="btn" type="submit">Show atlas</button></form><div id="ex-atlas-result" aria-live="polite"></div>'+
    '<details id="ex-recipe-gallery"><summary>Recorded recipe cards (experimental)</summary><p class="ex-help">Group matching archived recipe records for browsing. All original results remain below. No approximate geometry grouping until calibration.</p><label>Show <select id="ex-recipe-filter"><option value="repeated">Repeated records only</option><option value="all">All recipe cards</option></select></label> <button class="btn" id="ex-recipe-show" type="button">Show recipe cards</button><div id="ex-recipe-result" aria-live="polite"></div></details>'+
    '<details id="ex-model-readiness"><summary>Model evidence and eligibility (DI6)</summary><div data-model-status>Open to inspect the published census.</div></details></section>';
}
function modelReadinessHtml(d){
  if(d.status!=="historical_census")return '<p>'+esc(d.note)+'</p>';
  const f=d.funnel||{}, t=d.thresholds||{}, fw=t.forward_model||{}, dt=t.delta_model||{};
  return '<p><b>No model enabled.</b> '+esc(d.note)+'</p><p class="ex-help">Generation '+esc(d.generation)+' · '+esc((d.scope||{}).mode||"unknown")+' scope</p>'+
    '<p>Usable responses: '+esc(f.L2?.n ?? "?")+' · Independent compatible parent groups: '+esc(f.L6?.n ?? "?")+'</p>'+
    '<p>Forward-model threshold: '+(fw.any_cohort_met===true?"met in published census":"not met")+'; delta-model threshold: '+(dt.any_operator_met===true?"met in published census":"not met")+'. Meeting a threshold is not model validation.</p>';
}

/** The coverage target drawn behind the small charts: the search's own range, or the owner's 80×50 home
 *  window when that is the goal in use. Any other search shows no target, because none was asked for. */
export function goalWindow(query) {
  if (query.h_lo != null || query.v_lo != null) {
    const at = {h: query.band_lo, v: query.band_lo};
    return {h: query.h_lo != null ? [query.h_lo, query.h_hi] : null, v: query.v_lo != null ? [query.v_lo, query.v_hi] : null,
            from: at, to: query.band_hi, name: "your range"};
  }
  return query.rank === "sort" && query.sort === "home_fit_deg" ? HOME_WINDOW : null;
}

function sortHref(q, key) {
  const p = new URLSearchParams(q);
  for (const k of ["page", "pref", "rho", "rank"]) p.delete(k);
  p.set("sort", key);
  return "#/explorer?" + p.toString();
}

/** Why nothing is listed, in terms of what can be changed. Two different situations, never one message. */
export function emptyResultHtml(r, q) {
  if (r.counts.ranked) return "";
  if (r.counts.eligible) {
    return `<div class="card" role="status"><p><b>${r.counts.eligible.toLocaleString()} horn${r.counts.eligible === 1 ? " fits" : "s fit"} your limits, but none has a value for “${esc(SORT_SHORT[r.ranking.key] || r.ranking.label)}”.</b>
      They cannot be put in that order, and nothing was guessed for them.</p>
      <p>${[["home_fit_deg", "home two-way fit"], ["width_mm", "width"], ["di_band_mean_db", "mean DI over the band"]].filter(([k]) => k !== r.ranking.key)
        .map(([k, t]) => `<a class="btn" href="${esc(sortHref(q, k))}">Sort by ${t}</a>`).join(" ")}</p></div>`;
  }
  const admits = (r.relaxations || []).filter(x => x.admitted_if_removed > 0);
  const stuck = (r.relaxations || []).filter(x => !x.admitted_if_removed);
  return `<div class="card" role="status"><p><b>No stored horn meets every requirement.</b> Nothing was widened for you.${admits.length ? " Removing one limit would admit:" : ""}</p>
    ${admits.length ? `<ul>${admits.map(x => `<li><code>${esc(x.constraint)}</code> (now ${esc(JSON.stringify(x.current))}) → ${x.admitted_if_removed.toLocaleString()} horns${
      x.smallest_value_needed != null ? `; nearest needs ${fmt(x.smallest_value_needed, 0)} mm` : ""}${
      x.largest_value_admitting_one != null ? `; best available share ${fmt(x.largest_value_admitting_one, 2)}` : ""}</li>`).join("")}</ul>` : ""}
    ${stuck.length ? `<p class="ex-help">Removing only ${stuck.map(x => `<code>${esc(x.constraint)}</code>`).join(" or ")} would still leave nothing.</p>` : ""}
    <p class="ex-help">“No observed design” is not “physically infeasible”: the archive is a biased sample of past searches.</p></div>`;
}

/** What the "Close copies" choice left out, said in its own terms. */
export function foldedText(onePer, n) {
  if (!n) return "";
  const count = n.toLocaleString();
  return onePer === "run" ? `${count} more from the same runs or near-copies`
    : onePer === "family" ? `${count} more of the same typologies` : `${count} near-copies folded`;
}

function pagerHtml(r, where) {
  const pg = +r.page, last = Math.max(1, Math.ceil(r.n_pool / r.page_size));
  if (last <= 1) return "";
  return `<div class="ex-pager" role="group" aria-label="pages (${where})"><button class="btn" type="button" data-page-step="-1" aria-label="previous page"${pg <= 0 ? " disabled" : ""}>←</button>
      <span>page ${pg + 1} of ${last.toLocaleString()}</span>
      <button class="btn" type="button" data-page-step="1" aria-label="next page"${r.has_more ? "" : " disabled"}>→</button></div>`;
}

const TABLE_SORTS = {home_fit_deg: 1, h_wobble_deg: 1, v_wobble_deg: 1, width_mm: 1, height_mm: 1, depth_mm: 1};

function tableHtml(r, q, tray, selKey) {
  const rk = r.ranking, bySort = rk.mode && !rk.mode.startsWith("pref") ? rk.key : null;
  const isCorr = r.query.h_lo != null || r.query.v_lo != null, ranked = !q.get("show") || q.get("show") === "ranked";
  const target = goalWindow(r.query), extraSort = !bySort || !TABLE_SORTS[bySort];
  const th = (key, label, title = "", cls = "r") => `<th class="${cls}"${bySort === key ? ' aria-sort="ascending"' : ""}${title ? ` title="${esc(title)}"` : ""}><a href="${esc(sortHref(q, key))}">${label}${bySort === key ? " ▲" : ""}</a></th>`;
  const why = x => x.pref_terms ? x.pref_terms.map(t => `${t.binding ? "<b>" : ""}${esc(t.key)} ${fmt(t.value, 2)}→${fmt(t.weighted_deviation, 2)}${t.binding ? "</b>" : ""}`).join(" · ") : "";
  const showWhy = !ranked || r.rows.some(x => x.pref_terms);
  const rows = r.rows.map(x => {
    const d = x.dims_mm, cr = x.corridor || {};
    return `<tr data-key="${esc(x.key)}" tabindex="0"${x.key === selKey ? ' class="sel"' : ""}>
      <td><input type="checkbox" data-tray="${esc(x.key)}" aria-label="compare ${esc(x.design_hash)}"${tray.has(x.key) ? " checked" : ""}></td>
      <td class="num">${x.rank == null ? "" : x.rank + 1}</td>
      <td class="ex-tbl-name"><a href="${esc(hornHref(q, x.key))}" onclick="event.stopPropagation()" data-run-name="${esc(x.run)}">${esc(x.run.replace(/^runs\//, ""))}</a> <span class="ex-hash">${esc(x.family || "?")} ${esc(x.design_hash)}</span>${x.pareto ? ' <span class="ex-pill" title="non-dominated on the trade-off axes">front</span>' : ""}${
        (x.n_multilobe_h || x.n_multilobe_v) ? ' <span class="ex-pill warn" title="multi-lobe at some stored frequency">lobes</span>' : ""}${
        x.physical_id_conflict ? ' <span class="ex-pill warn" title="solver-version response variant">variant</span>' : ""}</td>
      <td data-beam-for="${esc(x.key)}" data-spark="1"></td>
      <td>${holdPlaneHtml(x.home, "h", {window: target === HOME_WINDOW ? target : null, bar: true, letter: false})}</td>
      <td>${holdPlaneHtml(x.home, "v", {window: target === HOME_WINDOW ? target : null, bar: true, letter: false})}</td>
      <td class="num">${x.home?.v_900_deg == null ? "–" : x.home.v_900_deg >= 180 ? "180+" : fmt(x.home.v_900_deg, 0)}</td>
      <td class="num">${d ? fmt(d[0], 0) : "?"}</td><td class="num">${d ? fmt(d[1], 0) : "?"}</td><td class="num">${d ? fmt(d[2], 0) : "?"}</td>
      ${extraSort ? `<td class="num">${x.sort_value == null ? "–" : fmt(x.sort_value, 3)}</td>` : ""}
      ${isCorr ? `<td class="num">${cr.frac != null ? `${fmt(cr.wfrac_band, 2)} / ${fmt(cr.frac, 2)} / ${fmt(cr.worst_dev, 0)}°` : esc(cr.status || "")}</td>` : ""}
      <td class="num" data-run-j="${esc(x.run)}">${fmt(x.native_j, 2)}</td>
      ${r.rows.some(y => y.canonical_j != null) ? `<td class="num">${fmt(x.canonical_j, 2)}</td>` : ""}
      <td>${esc(SHORT_METHOD(x.method))}</td><td>${x.tier === "verify" ? "verified" : "screen"}</td>
      ${showWhy ? `<td class="muted" style="font-size:.72rem">${x.why ? esc(x.why) : why(x)}</td>` : ""}</tr>`;
  }).join("");
  return `<div class="tbl-wrap"><table class="compact ex-tbl"><thead><tr><th title="compare">⊕</th><th class="r">#</th><th>Horn</th><th>H, V width</th>
      ${th("h_wobble_deg", "H holds", "mean −6 dB width over 0.9–8 kHz ± rms wobble about it. Click to sort by wobble; the tick on the bar is 5°.", "")}${th("v_wobble_deg", "V holds", "mean −6 dB width over 1.6–8 kHz ± rms wobble about it. Click to sort by wobble; the tick on the bar is 5°.", "")}<th class="r" title="vertical −6 dB width near 900 Hz">V at 900</th>
      ${th("width_mm", "W mm")}${th("height_mm", "H mm")}${th("depth_mm", "D mm")}
      ${extraSort ? `<th class="r" title="${esc(rk.label)}">${esc(SORT_SHORT[rk.key] || "match R")}</th>` : ""}
      ${isCorr ? "<th class='r' title='share of the band inside your range / share of sampled frequencies inside / worst miss'>coverage fit</th>" : ""}<th class="r" title="each run's own score, for its own goal and version. Not comparable between runs.">Run J</th>${
        r.rows.some(y => y.canonical_j != null) ? "<th class='r'>Home700 V11 J</th>" : ""}<th>Found by</th><th>Solved at</th>${showWhy ? `<th>${ranked ? "why (binding term bold)" : "reason"}</th>` : ""}</tr></thead>
      <tbody>${rows || `<tr><td colspan="16" class="muted">nothing on this page</td></tr>`}</tbody></table></div>`;
}

function resultsHtml(r, meta, q, selKey, tray) {
  const c = r.counts, rk = r.ranking;
  const funnel = `<ul class="ex-funnel">${r.funnel.map(s => `<li><b>${s.remaining}</b><span>${esc(s.stage)}</span></li>`).join("")}</ul>`;
  const reasons = (obj, cls) => Object.entries(obj).map(([k, v]) => `<span class="ex-pill ${cls}">${esc(k)}: ${v}</span>`).join(" ");
  const show = q.get("show") || "ranked";
  const showLink = (name, text) => name === show ? text : `<a href="${esc(withParam(q, "show", name))}">${text}</a>`;
  const isCorr = r.query.h_lo != null || r.query.v_lo != null;
  const view = q.get("view") === "table" ? "table" : "cards";
  const toggle = `<div class="ex-viewtoggle" role="group" aria-label="result layout">
      <a class="btn${view === "cards" ? " ex-on" : ""}"${view === "cards" ? ' aria-current="true"' : ""} href="${esc(withParam(q, "view", "cards"))}">Pictures</a>
      <a class="btn${view === "table" ? " ex-on" : ""}"${view === "table" ? ' aria-current="true"' : ""} href="${esc(withParam(q, "view", "table"))}">Table</a></div>`;
  const ranking = rk.mode && rk.mode.startsWith("pref")
    ? "closest to your targets first"
    : `by ${esc((SORT_SHORT[rk.key] || rk.label).replace(/^./, ch => ch.toLowerCase()))}${rk.better === "lower" ? ", lowest first" : rk.better === "higher" ? ", highest first" : ""}`;
  const left = [esc(foldedText(r.query.one_per, c.folded_similar)), c.excluded ? showLink("excluded", `${c.excluded.toLocaleString()} don't fit`) : "",
    c.unknown ? showLink("unknown", `${c.unknown.toLocaleString()} couldn't be checked`) : "",
    c.unranked_missing_sort_value ? `${c.unranked_missing_sort_value.toLocaleString()} lack the value used for sorting` : ""].filter(Boolean).join(" · ");
  const more = q.get("show") && q.get("show") !== "ranked" || isLiveGeneration(r.generation) ? "" : `<details class="ex-more"><summary>Map of designs, recipe cards and model evidence</summary>${atlasControlsHtml()}</details>`;
  const heading = show === "ranked"
    ? `<b>${c.ranked.toLocaleString()} horn${c.ranked === 1 ? "" : "s"}</b>, <span title="${esc(rk.label)}">${ranking}</span><span class="ex-res-left">${left ? " · " + left : ""}</span>`
    : `<b>${(show === "unknown" ? c.unknown : c.excluded).toLocaleString()} horns that ${show === "unknown" ? "couldn't be checked against your limits" : "don't fit your limits"}</b><span class="ex-res-left"> · unranked, with the reason for each · ${showLink("ranked", `back to the ${c.ranked.toLocaleString()} that fit`)}</span>`;
  return `<div class="ex-res-head"><p role="status">${heading}</p>
      <div class="ex-res-tools">${beamLegendHtml({window: goalWindow(r.query)})}${toggle}${pagerHtml(r, "top")}</div></div>
    ${emptyResultHtml(r, q)}
    ${r.comparability?.warnings?.length ? `<p class="ex-help" role="note" style="color:var(--warn)">⚠ Some of these horns were simulated with the listener at a different distance (2 m or 10 m); beam widths are close but not identical. Pick one distance under “More filters” for a strict comparison.</p>` : ""}
    ${view === "cards" ? cardsHtml(r, q, tray) : tableHtml(r, q, tray, selKey)}
    ${pagerHtml(r, "bottom")}
    ${more}
    <details class="ex-more"><summary>Counts, trade-off chart, breakdowns and export</summary>
<div class="ex-counts">
      <span><b>${c.eligible}</b> eligible of ${c.total} stored observations</span>
      <span>${c.unknown} unknown · ${c.excluded} excluded${c.unranked_missing_sort_value ? ` · ${c.unranked_missing_sort_value} lack a ranking value` : ""}${c.folded_similar ? ` · ${esc(foldedText(r.query.one_per, c.folded_similar))}` : ""}</span>
      <span class="muted">snapshot ${esc(r.generation)} · query ${esc(r.query_hash)} · ${r.latency_ms} ms</span></div>
    <details><summary>Why this many? (filter funnel)</summary>${funnel}
      <p>${reasons(r.unknown_reasons, "warn")} ${reasons(r.excluded_reasons, "")}</p></details>
    ${summaryTable(r.by_method, "method", "By discovery method")}
    ${summaryTable(r.by_family, "family", "By typology")}
    <p class="ex-help">${esc(r.summary_note)}</p>
    ${r.comparability?.warnings?.length ? `<div class="card" role="note">${r.comparability.warnings.map(w => `<p class="ex-help" style="color:var(--warn)">⚠ ${esc(w)}</p>`).join("")}</div>` : ""}
    ${scatterSvg(r.scatter, meta, selKey)}
    <p class="ex-help">Ranked by <b>${esc(rk.label)}</b> (${esc(rk.better)} is better), exact over all ${c.ranked} rankable eligible horns; ties broken by artifact path.
      ${rk.criteria ? `Criteria: ${rk.criteria.map(p => `${esc(p.key)} aim ${fmt(p.aspiration, 2)} ± ${fmt(p.tolerance, 2)} ×${fmt(p.weight, 1)}`).join("; ")}.` : ""}
      ${isCorr ? "Coverage fit column: band share demonstrated / sampled-bin share / worst deviation." : ""}
      Run J is the saved score for each run’s own goal: compare J values only when the goal and scoring version match.</p>
    ${isLiveGeneration(r.generation) ? '<p class="ex-help">Export and study proposals are available in the published archive.</p>'
      : '<p><button class="btn" id="ex-export">Export manifest</button> <button class="btn" id="ex-proposals">Study proposals</button> <span role="status" id="ex-export-status"></span></p>'}
    </details>
    <div id="ex-props"></div>
    <div id="ex-detail"></div>
    <div id="ex-tray"></div>`;
}

function proposalsHtml(p) {
  return `<section class="card" aria-label="Bayesian study proposals"><h3 style="margin:.2em 0">Study proposals — model output, not measured horns</h3>
    <p class="ex-help">${esc(p.note)}. States: ${Object.entries(p.states).map(([k, v]) => `${esc(k)} ${v}`).join(" · ")}. Evaluated ones are linked to their measured observation, which is what the ranking uses.</p>
    <div class="tbl-wrap"><table class="compact"><thead><tr><th>policy</th><th>state</th><th>selection</th><th>design</th><th>model prediction (as recorded)</th><th>observation</th></tr></thead><tbody>
    ${p.rows.map(x => `<tr><td>${esc(x.policy)}</td><td>${esc(x.state)}</td><td>${esc(x.selection_reason || "—")}</td><td>${esc(x.design_hash)}</td>
      <td class="muted" style="font-size:.72rem">${x.predicted ? esc(JSON.stringify(x.predicted).slice(0, 140)) : "—"}</td>
      <td style="font-size:.72rem">${x.observation_key ? esc(x.observation_key) : "—"}</td></tr>`).join("")}</tbody></table></div></section>`;
}

const TRAY_KEY = "hornlab.explorer.tray";
const loadTray = () => { try { return new Set(JSON.parse(sessionStorage.getItem(TRAY_KEY) || "[]")); } catch { return new Set(); } };
const TRAY_MAX = 6;
const saveTray = t => sessionStorage.setItem(TRAY_KEY, JSON.stringify([...t].slice(0, TRAY_MAX)));

function liveAgoText(iso) {
  if (!iso) return "not scanned yet";
  const t = Date.parse(iso);
  if (!Number.isFinite(t)) return "not scanned yet";
  const s = Math.max(0, Math.round((Date.now() - t) / 1000));
  const rel = s < 90 ? `${s} s ago` : s < 5400 ? `${Math.round(s / 60)} min ago` : `${(s / 3600).toFixed(1)} h ago`;
  return `up to date ${rel}`;
}

// Live index strip: every folder in exactly one state, with the count of horns found since the
// revision the page is showing. Display only; it never changes a query or a ranking.
export function liveStripHtml(s) {
  if (!s) return "";
  if (s.available === false) {
    return `<p class="ex-help" id="ex-live-line" role="status">Live index not running (${esc(s.reason || "not built yet")}). Showing the last published generation.</p>`;
  }
  const c = s.counts || {};
  const bad = Number(c.refused || 0) + Number(c.failed || 0);
  const acc = `scorable ${c.scorable ?? "?"} · band-short ${c.band_short ?? "?"} · duplicate ${c.duplicate ?? "?"} · refused/failed ${bad} · pending ${c.pending ?? "?"} of ${s.folder_total ?? "?"} folders`;
  const n = s.new_since_revision;
  const shown = s.result_revision ?? s.view_revision;
  const newBit = n > 0 ? ` · <b>${n}</b> new design folder${n === 1 ? "" : "s"} indexed since this result list` : "";
  const ready = typeof shown === "number" && s.view_revision > shown;
  const pending = typeof shown === "number" && s.revision > shown && !ready;
  const refresh = ready ? ' · <button type="button" class="btn" id="ex-live-show">Update results</button>'
    : pending ? " · New index data is waiting to become available for browsing." : "";
  return `<p class="ex-help" id="ex-live-line" role="status" title="${esc(`index revision ${s.revision ?? "?"} · ${acc}`)}"><span class="muted">${esc(liveAgoText(s.last_scan_utc))}</span>${newBit}${refresh}</p>`;
}

// The accounting table: every state the index can hold, its folder count, and the recorded reasons
// behind it. This is the plan's "every solve accounted for" table; the reasons are the recorder's
// own messages, never re-worded here.
export function liveAccountingHtml(s) {
  if (!s || s.available === false || !s.counts) return "";
  const order = ["scorable", "band_short", "duplicate", "pending", "refused", "failed", "no_metrics", "error"];
  const label = {
    scorable: "can be scored for the 700 Hz-8 kHz goal",
    band_short: "stored grid does not cover the band",
    duplicate: "copy of a solve already counted",
    pending: "solve still running (no metrics.json)",
    refused: "refused before a solve (shape, envelope, mesh size)",
    failed: "solve or worker failure",
    no_metrics: "no metrics stored, no failure recorded",
    error: "could not be read",
  };
  const rows = order.filter(k => (s.counts[k] || 0) > 0).map(k => {
    const reasons = Object.entries((s.reasons || {})[k] || {})
      .sort((a, b) => b[1] - a[1]).slice(0, 3)
      .map(([r, n]) => `${n} x ${esc(r.length > 140 ? r.slice(0, 137) + "..." : r)}`).join("<br>");
    return `<tr><td style="white-space:nowrap"><b>${esc(k)}</b></td><td style="text-align:right">${s.counts[k]}</td>`
      + `<td>${esc(label[k] || "")}</td><td class="muted">${reasons}</td></tr>`;
  }).join("");
  return `<details class="ex-live-acc" style="margin:2px 0 10px"><summary class="ex-help" title="${s.folder_total} design folders">every solve accounted for</summary>`
    + `<table class="ex-help" style="border-collapse:collapse;width:100%">`
    + `<thead><tr><th style="text-align:left">state</th><th>folders</th><th style="text-align:left">meaning</th><th style="text-align:left">recorded reasons (top 3)</th></tr></thead>`
    + `<tbody>${rows}</tbody></table>`
    + `<p class="ex-help muted">${s.folder_total} design folders, index revision ${s.revision ?? "?"}. Scanned ${esc(liveAgoText(s.last_scan_utc))}; a folder moves between states only when its stored evidence changes.</p></details>`;
}

function mountLiveStrip(host, generation) {
  if (!host) return;
  const resultRevision = Number(generation.slice("live-".length));
  host.innerHTML = '<div data-live-status></div><button type="button" class="btn btn-sm">Check for updates</button>';
  const button = host.querySelector("button");
  const status = host.querySelector("[data-live-status]");
  const check = async () => {
    button.disabled = true;
    try {
      const s = await api("/api/explorer/live?since=" + resultRevision);
      if (!host.isConnected) return;
      status.innerHTML = liveStripHtml({...s, result_revision: resultRevision}) + liveAccountingHtml(s);
      status.querySelector("#ex-live-show")?.addEventListener("click", () => location.reload());
    } catch (e) {
      if (host.isConnected) status.innerHTML = '<p role="status">Could not check for new results. Try again.</p>';
    } finally {
      button.disabled = false;
    }
  };
  button.addEventListener("click", check);
  check();
}

export async function viewExplorer(root, query = "") {
  cancelDI();
  if (!document.getElementById(STYLE_ID)) {
    const s = document.createElement("style"); s.id = STYLE_ID; s.textContent = CSS; document.head.appendChild(s);
  }
  const q = new URLSearchParams(query || "");
  for (const k of [...q.keys()]) if (!FIELDS.includes(k)) q.delete(k);
  // Recover links produced by older versions that incorrectly pinned a live revision.
  if (isLiveGeneration(q.get("gen"))) {
    q.delete("gen");
    history.replaceState(null, "", "#/explorer" + (q.toString() ? "?" + q.toString() : ""));
  }
  if (q.get("horn")) return viewHorn(root, q);
  const blank = ![...q.keys()].some(k => !["gen", "view", ...DI_UI_FIELDS].includes(k));
  const guide = blank && q.get("view") === "guide";
  if (blank && !guide) for (const [k, v] of Object.entries(PRESETS[HOME_GOAL])) q.set(k, v);      // open on the main goal
  root.innerHTML = `<header class="ex-head"><h2>Horn Explorer</h2>
    <p class="ex-head-note">Every horn already solved, by any search, study or manual run. Browsing never starts a solve.</p>
    <div id="ex-live"></div><div id="ex-source"></div></header>
    <div id="ex-left"><p class="muted" role="status">Loading Explorer…</p></div><div id="ex-right"></div>`;
  const left = root.querySelector("#ex-left"), right = root.querySelector("#ex-right");
  let meta;
  try { meta = await api("/api/explorer/meta" + (q.get("gen") ? "?gen=" + encodeURIComponent(q.get("gen")) : "")); }
  catch (e) {
    if (!left.isConnected) return;
    left.innerHTML = `<div class="card" role="alert"><p><b>Could not load Explorer.</b> ${esc(e.message)}</p>
      ${q.get("gen") ? `<p><a href="${esc(explorerHref(q, null))}">Return to live results</a></p>` : ""}</div>`;
    return;
  }
  if (!left.isConnected) return;
  const renderSource = generation => {
    const host = root.querySelector("#ex-source");
    const live = isLiveGeneration(generation);
    const date = generation === meta.generation ? new Date(meta.built_utc) : null;
    const dateLabel = date && Number.isFinite(+date) ? ` · ${esc(date.toLocaleString())}` : "";
    host.innerHTML = `<div class="ex-source"><p><b>${live ? "Live results" : "Published archive"}</b> · ${Number(meta.n_observations || 0).toLocaleString()} horns${live ? "" : dateLabel}</p>
      ${live ? publishedSwitchHtml("Published archive and design tools") : `<a class="btn btn-sm" href="${esc(explorerHref(q, null))}">Browse live results</a>`}</div>`;
    mountPublishedSwitch(host, q);
  };
  if (meta.generation && !isLiveGeneration(meta.generation) && !q.get("gen")) q.set("gen", meta.generation);
  renderSource(meta.generation);
  const go = p => { location.hash = "#/explorer" + (p.toString() ? "?" + p.toString() : ""); };
  const applyFilters = p => {
    if (q.get("gen")) p.set("gen", q.get("gen"));
    if (!p.has("view") && q.get("view") === "table") p.set("view", "table");
    go(p);
  };
  const guideParams = new URLSearchParams({view: "guide"});
  if (q.get("gen")) guideParams.set("gen", q.get("gen"));
  left.innerHTML = formHtml(meta, q, {guide, guideHref: "#/explorer?" + guideParams.toString()});
  const form = left.querySelector("#ex-form");
  // One-click controls apply at once; typed limits wait for Enter or "Find".
  for (const el of form.querySelectorAll(".ex-bar select, .ex-bar input[type=radio]"))
    el.addEventListener("change", () => applyFilters(readForm(form)));
  form.addEventListener("submit", ev => { ev.preventDefault(); applyFilters(readForm(form)); });
  left.querySelector("#ex-reset").addEventListener("click", () => applyFilters(new URLSearchParams()));
  left.querySelector("#ex-run-clear")?.addEventListener("click", ev => { ev.target.previousElementSibling.disabled = true; applyFilters(readForm(form)); });
  form.querySelector("select[name=rank]").addEventListener("change", ev => {
    form.querySelector("#ex-sort").hidden = ev.target.value === "pref";
    form.querySelector("#ex-prefs").hidden = ev.target.value !== "pref";
  });
  form.querySelector("#ex-pref-add").addEventListener("click", () => {
    const rows = form.querySelector("#ex-pref-rows");
    if (rows.children.length < (meta.max_pref || 6)) rows.insertAdjacentHTML("beforeend", prefRow(meta));
  });
  form.addEventListener("click", ev => { if (ev.target.matches("[data-del]")) ev.target.closest("[data-pref]").remove(); });
  for (const b of left.querySelectorAll("[data-preset]")) b.addEventListener("click", () => {
    const p = new URLSearchParams();
    for (const [k, v] of Object.entries(PRESETS[b.dataset.preset])) (Array.isArray(v) ? v : [v]).forEach(x => p.append(k, x));
    if (q.get("run")) p.set("run", q.get("run"));
    applyFilters(p);
  });

  if (guide) {
    right.innerHTML = guidedHtml();
    right.querySelector("#ex-guide-form").addEventListener("submit", ev => {
      ev.preventDefault();
      const f = new FormData(ev.target);
      applyFilters(guidedQuery(f.get("g_size"), f.get("g_cov"), f.get("g_goal")));
    });
    return;
  }
  right.innerHTML = `<p class="muted" role="status">Finding horns…</p>`;
  right.setAttribute("aria-busy", "true");
  let r;
  try { r = await api("/api/explorer/query?" + serverQuery(q)); }
  catch (e) {
    if (right.isConnected) {
      right.innerHTML = `<div class="card" role="alert"><p><b>Could not find horns.</b> ${esc(e.message)}</p></div>`;
      form.querySelector(".ex-filters").open = true;
    }
    return;
  }
  if (!right.isConnected) return;
  right.removeAttribute("aria-busy");
  // Pin this query to the generation that answered it: later pages, detail, export and refresh
  // reuse the same snapshot instead of silently crossing a rebuild.
  if (!q.get("gen") && r.generation && !isLiveGeneration(r.generation)) {
    q.set("gen", r.generation);
  }
  if (q.get("gen")) history.replaceState(null, "", "#/explorer?" + q.toString());
  if (r.generation !== meta.generation) renderSource(r.generation);
  if (isLiveGeneration(r.generation)) mountLiveStrip(root.querySelector("#ex-live"), r.generation);
  let selKey = null;
  const tray = loadTray();
  const withGen = obj => { const u = new URLSearchParams(obj); if (q.get("gen")) u.set("gen", q.get("gen")); return u; };
  let trayOpen = false;
  const renderTray = async () => {
    const host = right.querySelector("#ex-tray");
    for (const card of right.querySelectorAll(".ex-card")) card.classList.toggle("ex-picked", tray.has(card.querySelector("[data-tray]")?.dataset.tray));
    if (!tray.size) { trayOpen = false; host.innerHTML = ""; host.className = ""; return; }
    const keys = [...tray], onPage = Object.fromEntries(r.rows.map(x => [x.key, x]));
    host.className = "ex-dock";
    host.innerHTML = `<div class="ex-dock-bar"><b>Compare</b>${keys.map(k => `<span class="ex-dock-chip" title="${esc(k)}">${
        onPage[k]?.rank != null ? `#${onPage[k].rank + 1} ` : ""}${esc(onPage[k]?.family || "")} <span class="ex-hash">${esc(k.split("/").pop())}</span><button type="button" data-untray="${esc(k)}" aria-label="remove ${esc(k.split("/").pop())} from compare">×</button></span>`).join("")}
      <button class="btn primary" type="button" id="ex-tray-open" aria-expanded="${trayOpen}">${trayOpen ? "Hide comparison" : keys.length > 1 ? `Compare ${keys.length} horns` : "Show its curves"}</button>
      <button class="btn" type="button" id="ex-tray-clear">Clear</button><span class="ex-help" role="status" id="ex-tray-note" style="margin:0"></span></div>${trayOpen ? `<div class="ex-dock-body" id="ex-tray-body"><span class="muted">loading…</span></div>` : ""}`;
    host.querySelector("#ex-tray-clear").addEventListener("click", () => { tray.clear(); saveTray(tray); syncTray(); });
    host.querySelector("#ex-tray-open").addEventListener("click", () => { trayOpen = !trayOpen; renderTray(); });
    for (const b of host.querySelectorAll("[data-untray]")) b.addEventListener("click", () => { tray.delete(b.dataset.untray); saveTray(tray); syncTray(); });
    const body = host.querySelector("#ex-tray-body");
    if (!body) return;
    const ds = await Promise.allSettled(keys.map(k => api("/api/explorer/obs?" + withGen({key: k}))));
    if (!body.isConnected) return;
    const ok = ds.filter(d => d.status === "fulfilled").map(d => d.value);
    const missing = keys.length - ok.length;
    const notice = missing ? `<p role="status">${missing} selected horn${missing === 1 ? "" : "s"} could not be loaded from this index.</p>` : "";
    if (!ok.length) { body.innerHTML = notice; return; }
    body.innerHTML = notice + curveSvg(ok[0].curves, q, ok.slice(1).map(d => d.curves)) +
      `<div class="tbl-wrap"><table class="compact"><thead><tr><th>Horn</th><th>Method</th><th>W×H×D (mm)</th><th>DI slope</th><th>Loading frequency (Hz)</th><th>Run J</th><th>Home700 V11 J</th></tr></thead><tbody>${
        ok.map((d, k) => { const o = d.observation, s = o.scalars || {}, can = (o.ledger || {}).canonical || {};
          return `<tr><td>${k ? ["dash", "dot", "dash-dot"][(k - 1) % 3] : "solid"} · <a href="${esc(hornHref(q, o.key))}">${esc(o.family)} ${esc(o.design_hash)}</a> (${esc(o.tier)})</td><td>${esc(o.method)}</td>
            <td class="num">${o.dims_mm ? o.dims_mm.map(v => fmt(v, 0)).join("×") : "?"}</td><td class="num">${fmt(s.di_slope_db_per_dec, 2)}</td>
            <td class="num">${fmt(s.f_load_hz, 0)}</td><td class="num">${fmt(o.native_j, 3)}</td><td class="num">${can.status === "exact_complete" ? fmt(can.j_acoustic, 3) : "—"}</td></tr>`; }).join("")}</tbody></table></div>`;
  };
  // Checkboxes and the dock always tell the same story, whichever one was used.
  const syncTray = () => {
    for (const cb of right.querySelectorAll("input[data-tray]")) cb.checked = tray.has(cb.dataset.tray);
    renderTray();
  };
  const render = () => {
    right.innerHTML = resultsHtml(r, meta, q, selKey, tray);
    exMark("list-rendered");
    const page = d => { const p = new URLSearchParams(q); p.set("page", String(+r.page + d)); go(p); };
    const atlasForm=right.querySelector("#ex-atlas-form");
    let atlasSeq=0;
    const syncAtlasMode=()=>{
      const acoustic=atlasForm.elements.atlas_mode.value==="beamwidth";
      for(const name of ["atlas_x","atlas_y","atlas_step"])atlasForm.elements[name].disabled=acoustic;
    };
    atlasForm?.elements.atlas_mode.addEventListener("change",syncAtlasMode);
    const loadAtlas=async (p)=>{
      const id=++atlasSeq,host=right.querySelector("#ex-atlas-result"),signal=atlasAbort(host);
      host.textContent="Reading pinned ranked archive…";
      try{
        const data=await api("/api/explorer/di/atlas?"+p,signal);
        if(id!==atlasSeq||my!==_gen||!host.isConnected)return;
        if(data.status==="choose_cohort"){
          host.innerHTML=atlasCohortHtml(data);
          host.querySelector("[data-atlas-cohort]")?.addEventListener("change",ev=>{
            if(!ev.target.value)return;
            const next=new URLSearchParams(p);next.set("atlas_cohort",ev.target.value);loadAtlas(next);
          },{signal});
          return;
        }
        host.innerHTML=(data.mode==="beamwidth"?'<p><button type="button" class="btn" data-atlas-change-cohort>Change acoustic cohort</button></p>':"")+observedAtlasHtml(data,q);
        const select=host.querySelector("[data-atlas-select]");
        let cellId=null, memberSeq=0;
        const choose=cell=>{
          const c=data.cells.find(c=>c.x+","+c.y===cell);
          if(c){++memberSeq;cellId=cell;select.value=cell;host.querySelector("[data-atlas-detail]").innerHTML=atlasCellHtml(c,q,data.axes);}
        };
        select.addEventListener("change",()=>choose(select.value),{signal});
        host.addEventListener("click",async ev=>{
          if(!host.isConnected)return;
          if(ev.target.closest("[data-atlas-change-cohort]")){
            const next=new URLSearchParams(p);next.delete("atlas_cohort");loadAtlas(next);return;
          }
          const mp=ev.target.closest("[data-atlas-member-page]");
          if(mp&&cellId){
            const seq=++memberSeq,slot=host.querySelector("[data-atlas-members]");
            const next=new URLSearchParams(p);next.set("atlas_id",data.atlas_id);next.set("cell",cellId);next.set("member_page",mp.dataset.atlasMemberPage);
            slot.textContent="Loading ranked members…";
            try{
              const m=await api("/api/explorer/di/atlas-members?"+next,signal);
              if(seq===memberSeq&&slot.isConnected&&!signal.aborted)slot.innerHTML=atlasMembersHtml(m,q,data.axes);
            }catch(e){if(seq===memberSeq&&slot.isConnected&&!signal.aborted)slot.textContent="Members unavailable: "+e.message;}
            return;
          }
          const b=ev.target.closest("[data-atlas-cell]");
          if(b)choose(b.dataset.atlasCell);
          const add=ev.target.closest("[data-atlas-tray]");
          if(add){
            if(tray.size>=6&&!tray.has(add.dataset.atlasTray)){add.textContent="Compare full";return;}
            tray.add(add.dataset.atlasTray);saveTray(tray);renderTray();add.textContent="Added to compare";
          }
        },{signal});
      }catch(e){if(id===atlasSeq&&my===_gen&&host.isConnected&&!signal.aborted)host.textContent="Atlas unavailable: "+e.message;}
    };
    atlasForm?.addEventListener("submit",ev=>{
      ev.preventDefault();
      const p=new URLSearchParams(serverQuery(q));
      for(const [k,v] of new FormData(atlasForm))p.set(k,v);
      loadAtlas(p);
    });
    const recipeHost=right.querySelector("#ex-recipe-result");
    let recipeSeq=0;
    const recipeParams=()=>new URLSearchParams(serverQuery(q));
    const loadRecipes=async page=>{
      const seq=++recipeSeq,signal=atlasAbort(recipeHost),p=recipeParams();
      p.set("grouping","recorded_recipe");p.set("group_page",String(page));p.set("group_filter",right.querySelector("#ex-recipe-filter").value);
      recipeHost.textContent="Checking bounded archived recipe records…";
      try{
        const d=await api("/api/explorer/di/neighborhoods?"+p,signal);
        if(seq!==recipeSeq||my!==_gen||!recipeHost.isConnected||signal.aborted)return;
        recipeHost.innerHTML=recipeCardsHtml(d,q);
        recipeHost.addEventListener("click",async ev=>{
          const pg=ev.target.closest("[data-recipe-page]");
          if(pg){loadRecipes(Number(pg.dataset.recipePage));return;}
          const compare=ev.target.closest("[data-recipe-compare]");
          if(compare){
            if(tray.size>=6&&!tray.has(compare.dataset.recipeCompare)){compare.textContent="Compare full";return;}
            tray.add(compare.dataset.recipeCompare);saveTray(tray);renderTray();compare.textContent="Added";return;
          }
          const btn=ev.target.closest("[data-recipe-group],[data-recipe-member-page]");
          if(!btn)return;
          const card=btn.closest(".ex-recipe-card"),slot=card.querySelector("[data-recipe-members]");
          const group=card.querySelector("[data-recipe-group]").dataset.recipeGroup;
          const mp=btn.dataset.recipeMemberPage||"0",ticket=(slot._ticket||0)+1;slot._ticket=ticket;
          const query=recipeParams();query.set("grouping","recorded_recipe");query.set("group",group);
          query.set("grouping_hash",d.grouping_hash);query.set("member_page",mp);
          slot.textContent="Loading contexts…";
          try{
            const m=await api("/api/explorer/di/neighborhood-members?"+query,signal);
            if(slot.isConnected&&!signal.aborted&&seq===recipeSeq&&ticket===slot._ticket)slot.innerHTML=recipeMembersHtml(m,q);
          }catch(e){if(slot.isConnected&&!signal.aborted&&ticket===slot._ticket)slot.textContent="Contexts unavailable: "+e.message;}
        },{signal});
      }catch(e){if(recipeHost.isConnected&&seq===recipeSeq&&!signal.aborted)recipeHost.textContent="Recipe cards unavailable: "+e.message;}
    };
    right.querySelector("#ex-recipe-show")?.addEventListener("click",()=>loadRecipes(0));
    right.querySelector("#ex-recipe-filter")?.addEventListener("change",()=>loadRecipes(0));
    const readiness=right.querySelector("#ex-model-readiness");
    readiness?.addEventListener("toggle",async()=>{
      const host=readiness.querySelector("[data-model-status]");
      if(!readiness.open||host.dataset.loaded)return;
      host.dataset.loaded="1";
      try{const d=await api("/api/explorer/di/model-readiness?"+withGen({}));if(host.isConnected)host.innerHTML=modelReadinessHtml(d);}
      catch(e){if(host.isConnected){host.textContent="Census unavailable: "+e.message;delete host.dataset.loaded;}}
    });
    for (const b of right.querySelectorAll("[data-page-step]")) b.addEventListener("click", () => page(+b.dataset.pageStep));
    right.querySelector("#ex-export")?.addEventListener("click", async ev => {
      const button = ev.currentTarget, status = right.querySelector("#ex-export-status");
      button.disabled = true;
      status.textContent = "Preparing export…";
      try {
        const m = await api("/api/explorer/manifest?" + serverQuery(q));
        if (!button.isConnected) return;
        const a = document.createElement("a");
        a.href = URL.createObjectURL(new Blob([JSON.stringify(m, null, 1)], {type: "application/json"}));
        a.download = `horn-explorer-${m.query_hash}.json`;
        a.click();
        setTimeout(() => URL.revokeObjectURL(a.href), 0);
        status.textContent = "Export prepared.";
      } catch (e) {
        status.textContent = "Could not export these results. " + e.message;
      } finally {
        button.disabled = false;
      }
    });
    right.querySelector("#ex-proposals")?.addEventListener("click", async () => {
      const host = right.querySelector("#ex-props");
      host.innerHTML = `<p class="muted">Loading proposals…</p>`;
      try { host.innerHTML = proposalsHtml(await api("/api/explorer/proposals?" + withGen({page_size: "200"}))); }
      catch (e) { host.innerHTML = `<p class="muted">Proposals unavailable: ${esc(e.message)}</p>`; }
    });
    const open = async key => {
      selKey = key;
      for (const tr of right.querySelectorAll("tr[data-key]")) tr.classList.toggle("sel", tr.dataset.key === key);
      const host = right.querySelector("#ex-detail");
      host.querySelectorAll("[data-v3d]").forEach(el => { if (el._dispose3d) el._dispose3d(); });
      host.innerHTML = `<p class="muted">Loading detail…</p>`;
      const loading = host.firstElementChild;
      try {
        const detail = await api("/api/explorer/obs?" + withGen({key}));
        if (!loading.isConnected) return;
        host.innerHTML = detailHtml(detail, q);
        host.scrollIntoView({block: "nearest"});
        load3d(host, "/api/explorer/mesh?" + withGen({key}));
      }
      catch (e) { if (loading.isConnected) host.innerHTML = `<p class="muted" role="status">Detail unavailable: ${esc(e.message)}</p>`; }
    };
    for (const tr of right.querySelectorAll("tr[data-key]")) {
      tr.addEventListener("click", ev => { if (!ev.target.matches("input[data-tray]")) open(tr.dataset.key); });
      tr.addEventListener("keydown", ev => { if (ev.key === "Enter") open(tr.dataset.key); });
    }
    for (const cb of right.querySelectorAll("input[data-tray]")) cb.addEventListener("change", () => {
      if (cb.checked && tray.size >= TRAY_MAX) {
        cb.checked = false;
        const note = right.querySelector("#ex-tray-note");
        if (note) note.textContent = `Compare holds ${TRAY_MAX} horns. Remove one first.`;
        return;
      }
      if (cb.checked) tray.add(cb.dataset.tray); else tray.delete(cb.dataset.tray);
      saveTray(tray); renderTray();
    });
    for (const c of right.querySelectorAll("circle[data-key]")) c.addEventListener("click", () => open(c.dataset.key));
    renderTray();
    wireCards(right, q, r.generation);
    paintBeams(right, r, q);
    wireBeamHover(right);
  };
  render();
}


// ---------------------------------------------------------------- Horn page (#/explorer?horn=<key>)
// One horn, everything we know, in plain words first and precise numbers second. Read-only.

const METHOD_WORDS = m => {
  if (!m) return "origin not recorded";
  if (m.startsWith("bo_study:")) return `found by Bayesian optimisation (${m.slice(9)} policy)`;
  if (m.startsWith("study:")) return "found in an optimisation study (policy not recorded)";
  return ({search_cma: "found by a CMA search", search_cma_strict: "found by a CMA search (strict protocol)",
           cma_me: "found by a diversity search (CMA-ME)", cma_mae: "found by a diversity search (CMA-MAE)",
           verification: "a higher-fidelity re-check of an earlier horn",
           "run_algorithm:fixed_candidate": "a hand-picked candidate", "run_algorithm:matched_screen": "a matched re-screen",
           unknown: "origin not recorded"})[m] || m;
};

function nearestIdx(freqs, f) {
  let best = 0;
  for (let i = 1; i < freqs.length; i++) if (Math.abs(Math.log(freqs[i] / f)) < Math.abs(Math.log(freqs[best] / f))) best = i;
  return Math.abs(Math.log(freqs[best] / f)) < Math.log(1.3) ? best : -1;
}

function glanceHtml(o, c) {
  const items = [];
  const d = o.dims_mm;
  items.push(d ? `About <b>${fmt(d[0] / 10, 1)} × ${fmt(d[1] / 10, 1)} cm</b> at the mouth and <b>${fmt(d[2] / 10, 1)} cm</b> deep (the solved surface; a printed shell adds wall thickness).`
               : "Its outer size was not recorded.");
  items.push(`${METHOD_WORDS(o.method).replace(/^./, s => s.toUpperCase())}.`);
  const shared = o.ledger?.canonical;
  items.push(scoreSummary(o.native_j, shared?.status === "exact_complete" ? shared.j_acoustic : null)
    + " <span class='muted'>Lower is better for the same goal and scoring version.</span>");
  const f = c?.freqs_hz || [];
  if (f.length) {
    items.push(`Evidence: a ${o.tier === "verify" ? "higher-fidelity verification" : "quick screening"} solve at ${f.length} frequencies from ${fmt(f[0], 0)} Hz to ${fmt(f[f.length - 1] / 1000, 1)} kHz${o.features?.distance_m ? `, listened to from ${o.features.distance_m} m` : ""}.`);
    const H = c.main_lobe_h_deg || c.bw_h_deg, V = c.main_lobe_v_deg || c.bw_v_deg;
    const pts = [1000, 2000, 4000, 8000].map(x => [x, nearestIdx(f, x)]).filter(([, i]) => i >= 0 && H[i] != null && V[i] != null);
    if (pts.length) items.push("Beam width (wide × tall): " + pts.map(([x, i]) => `<b>${fmt(H[i], 0)}° × ${fmt(V[i], 0)}°</b> at ${x >= 1000 ? x / 1000 + " kHz" : x + " Hz"}`).join(", ") + ".");
    const di = (c.di_fullsphere_db || []).filter(v => v != null);
    if (di.length) items.push(`Directivity rises from ${fmt(Math.min(...di), 1)} to ${fmt(Math.max(...di), 1)} dB across the solved band.`);
    const side = [...(c.outside_peak_h_db || []), ...(c.outside_peak_v_db || [])].filter(v => v != null);
    if (side.length) {
      const worst = Math.max(...side);
      items.push(worst > -6 ? `<b>Has side beams</b> (up to ${fmt(worst, 1)} dB relative to on-axis) at some frequencies.`
                            : "No side beams above −6 dB in the stored cuts.");
    }
  }
  if (o.features?.loading_onset_hz) items.push(`The driver is well loaded (Re z/ρc ≥ 0.7) from about <b>${fmt(o.features.loading_onset_hz, 0)} Hz</b> upward.`);
  else if (o.features?.loading_status === "not_reached") items.push("The throat loading never stays above the 0.7 reference in the solved band.");
  if (o.physical_id_conflict) items.push("⚠ Another solve of the same design with a different solver version gave different curves; both are kept.");
  return `<ul style="margin:.3em 0 0 1.1em;padding:0;line-height:1.5">${items.map(x => `<li>${x}</li>`).join("")}</ul>`;
}

// ── Horn-page charts ─────────────────────────────────────────────────────────────────────────────
// The run page's own readers (charts.js) drive every figure, fed by ONE design payload per horn:
// isobar maps first (this block), then the remaining charts when their section scrolls into view.
const TERM_WORDS = { cov: "Coverage", rip: "Ripple", di: "Directivity", dislope: "DI slope",
                     flat: "Flatness", load: "Loading", penalty: "Penalty" };

function exMark(name) { try { performance.mark("explorer:" + name); } catch { /* no performance API */ } }

function chartFail(svg, text) {
  if (!svg) return;
  const p = document.createElement("p");
  p.className = "muted";
  p.textContent = text;
  svg.replaceWith(p);
}

function stepTicks(lo, hi, step) {
  const t = [];
  for (let v = lo; v <= hi + 1e-9; v += step) t.push(+v.toFixed(4));
  return t;
}

/** Directivity maps: rectangular isobars, half globe and (when a balloon is stored) full globe. */
function mountHornMaps(host, dp, c) {
  const hostEl = host.querySelector("#hp-iso");
  const legEl = host.querySelector("#hp-iso-legend");
  const capEl = host.querySelector("#hp-iso-cap");
  if (!hostEl) return;
  const freqs = dp.freqs || c?.freqs_hz || [];
  const angles = dp.angles || [];
  const H = dp.polar_h, V = dp.polar_v;
  const has360 = Array.isArray(dp.polar_h360) && Array.isArray(dp.angles360) && dp.polar_h360.length > 1;
  if (!freqs.length || !angles.length || (!H && !V)) {
    hostEl.innerHTML = `<p class="muted">No stored polar cuts for this horn.</p>`;
    return;
  }
  const anyOver = [H, V, dp.polar_h360, dp.polar_v360].some(rows => Array.isArray(rows) &&
    rows.some(r => Array.isArray(r) && r.some(v => v != null && v > 1)));
  if (legEl) legEl.innerHTML = isobarLegendHtml({ over: anyOver });

  let view = "rect";
  try { const v = localStorage.getItem("hl.exIsoView"); if (v === "globe" || v === "globe360") view = v; } catch { /* storage blocked */ }
  if (view === "globe360" && !has360) view = "rect";
  const btns = [...host.querySelectorAll("[data-isoview]")];

  const draw = () => {
    hostEl.classList.toggle("iso-globes", view !== "rect");
    hostEl.innerHTML = "";
    const specs = view === "globe360"
      ? [["Horizontal · full globe", dp.polar_h360, dp.angles360], ["Vertical · full globe", dp.polar_v360, dp.angles360]]
      : [["Horizontal", H, angles], ["Vertical", V, angles]];
    for (const [title, rows, ang] of specs) {
      if (!rows || !ang) continue;
      const wrap = document.createElement("div");
      wrap.className = "map";
      const svg = document.createElementNS(NS, "svg");
      svg.setAttribute("class", "polar");
      svg.setAttribute("role", "img");
      svg.setAttribute("aria-label", title + " isobar map");
      wrap.appendChild(svg);
      hostEl.appendChild(wrap);
      if (view === "rect") isobarMap(svg, rows, ang, freqs, { title, H: 280, legend: false });
      else globePlot(svg, rows, ang, freqs, { title, H: 320, legend: false });
    }
    if (capEl) {
      const f0 = freqs[0], f1 = freqs[freqs.length - 1];
      capEl.textContent = "Level relative to on-axis, in 3 dB colour bands; thin white lines every 3 dB and the " +
        "heavier line is the −6 dB beamwidth edge. " + freqs.length + " frequencies were solved (" +
        fmt(f0, 0) + " Hz to " + (f1 >= 1000 ? fmt(f1 / 1000, 1) + " kHz" : fmt(f1, 0) + " Hz") +
        "); the map is interpolated between them, and angular interpolation cannot recover unsampled lobes.";
    }
    for (const b of btns) b.setAttribute("aria-pressed", String(b.dataset.isoview === view));
  };

  for (const b of btns) {
    b.disabled = b.dataset.isoview === "globe360" && !has360;
    if (b.disabled) b.title = "No stored full-sphere balloon for this horn";
    b.onclick = () => {
      if (b.disabled) return;
      view = b.dataset.isoview;
      try { localStorage.setItem("hl.exIsoView", view); } catch { /* storage blocked */ }
      draw();
    };
  }
  draw();
}

/** On-axis response: stored curve, mean removed, fixed dB range that only expands to fit the data. */
function drawResponseChart(svg, dp) {
  const f = dp.freqs || [], v = dp.on_axis || [];
  if (!svg) return;
  if (f.length < 2 || !v.some(Number.isFinite)) return chartFail(svg, "No on-axis response stored for this horn.");
  const range = fixedRange(AXES.onAxis, v.filter(Number.isFinite));
  chart(svg, {
    xlog: true, xlim: [f[0], f[f.length - 1]], ylim: [range.lo, range.hi],
    yticks: stepTicks(range.lo, range.hi, AXES.onAxis.major), xlabel: "Hz", ylabel: "dB",
    refLines: [{ y: 0, label: "0 dB" }],
    series: [{ pts: f.map((x, i) => [x, v[i] ?? null]), color: css("--best"), w: 2 }],
    markers: true, ariaLabel: "On-axis response, mean removed, versus frequency",
  });
}

/** Directivity index, with its source stated (full-sphere or a cuts estimate). */
function drawDiChart(svg, dp) {
  const f = dp.freqs || [], v = dp.di || [];
  if (!svg) return;
  if (f.length < 2 || !v.some(Number.isFinite)) return chartFail(svg, "No directivity index stored for this horn.");
  const range = fixedRange(AXES.di, v.filter(Number.isFinite));
  chart(svg, {
    xlog: true, xlim: [f[0], f[f.length - 1]], ylim: [range.lo, range.hi],
    yticks: stepTicks(range.lo, range.hi, AXES.di.major), xlabel: "Hz", ylabel: "dB",
    series: [{ pts: f.map((x, i) => [x, v[i] ?? null]), color: css("--best"), w: 2 }],
    markers: true, ariaLabel: "Directivity index versus frequency",
  });
  const cap = svg.closest(".ex-hp-fig")?.querySelector("[data-di-cap]");
  if (cap) cap.textContent = dp.di_source === "balloon"
    ? "Full-sphere DI at each solved frequency."
    : "DI estimated from the stored cuts — not a full-sphere measurement; read the shape, not the absolute level.";
}

/** Throat impedance: resistance and reactance (−Im z), normalised to ρc like the run page. */
function drawZChart(svg, dp) {
  const f = dp.freqs || [], re = dp.z_re || [], im = dp.z_im || [];
  if (!svg) return;
  const react = im.map(x => x == null ? null : -x);
  if (f.length < 2 || !re.some(Number.isFinite)) return chartFail(svg, "No throat impedance stored for this horn.");
  const vals = [...re, ...react].filter(Number.isFinite);
  const range = fixedRange(AXES.zrho, vals);
  const lo = Math.min(range.lo, 0);
  chart(svg, {
    xlog: true, xlim: [f[0], f[f.length - 1]], ylim: [lo, range.hi],
    yticks: stepTicks(lo, range.hi, AXES.zrho.major), xlabel: "Hz", ylabel: "× ρc",
    refLines: [{ y: 1, label: "1 ρc" }, { y: 0.7, label: "0.7 ρc" }],
    hlines: [{ y: 0, color: css("--label") }],
    series: [
      { pts: f.map((x, i) => [x, re[i] ?? null]), color: css("--best"), w: 2 },
      { pts: f.map((x, i) => [x, react[i] ?? null]), color: css("--best"), w: 1.6, dash: true },
    ],
    markers: true, ariaLabel: "Throat impedance normalised to rho c",
  });
}

function drawWallChart(svg, dp) {
  if (!svg) return;
  const prof = dp.profile;
  if (!prof || (!prof.h?.length && !prof.v?.length)) return chartFail(svg, "No wall cross-section stored for this horn.");
  wallSection(svg, [{ profile: prof, color: css("--best"), filled: true }], { H: 280, split: true });
}

/** Exact stored score terms (raw J units); other row values are kept behind a disclosure. */
function drawTerms(hostEl, dp) {
  if (!hostEl) return;
  const terms = dp.row?.terms;
  if (!terms || typeof terms !== "object") {
    hostEl.innerHTML = `<p class="muted">No stored score terms for this horn (study packages do not carry the search row).</p>`;
    return;
  }
  const skip = new Set(["total", "n_nan", "n_in_band", "di_estimated", "term_semantics"]);
  const order = ["cov", "rip", "di", "dislope", "flat", "load", "penalty"];
  const numeric = Object.keys(terms).filter(k => !skip.has(k) && Number.isFinite(+terms[k]));
  const primary = order.filter(k => numeric.includes(k));
  const other = numeric.filter(k => !order.includes(k));
  if (!primary.length && !other.length) { hostEl.innerHTML = `<p class="muted">No numeric score terms for this horn.</p>`; return; }
  const shown = primary.length ? primary : other;
  const vmax = Math.max(...shown.map(k => Math.abs(+terms[k])), 1e-9);
  const rows = shown.map(k => {
    const v = +terms[k], pct = Math.max(1, Math.min(100, Math.abs(v) / vmax * 100));
    return `<div class="ex-term"><span class="ex-term-name" title="${esc(k)}">${esc(TERM_WORDS[k] || k)}</span>` +
      `<span class="ex-term-track"><i style="width:${pct.toFixed(1)}%"></i></span>` +
      `<span class="ex-term-val">${fmt(v, 3)}</span></div>`;
  }).join("");
  const extras = primary.length && other.length
    ? `<details style="margin-top:6px"><summary class="ex-help">${other.length} other stored row values (not necessarily scored terms)</summary>
       <div class="tbl-wrap"><table class="compact"><tbody>${other.map(k => `<tr><td class="mono">${esc(k)}</td><td class="num">${fmt(+terms[k], 3)}</td></tr>`).join("")}</tbody></table></div></details>`
    : "";
  hostEl.innerHTML = rows + extras;
}

/** Draw the remaining charts only when their section is near the viewport (isobars come first). */
function mountHornCharts(host, dp) {
  const draw = {
    axis: () => drawResponseChart(host.querySelector('[data-exchart="axis"] svg'), dp),
    di: () => drawDiChart(host.querySelector('[data-exchart="di"] svg'), dp),
    z: () => drawZChart(host.querySelector('[data-exchart="z"] svg'), dp),
    wall: () => drawWallChart(host.querySelector('[data-exchart="wall"] svg'), dp),
    terms: () => drawTerms(host.querySelector('[data-exchart="terms"] [data-terms]'), dp),
  };
  const figs = [...host.querySelectorAll("[data-exchart]")];
  const used = new Set();
  const run = el => {
    const k = el.dataset.exchart;
    if (used.has(k) || !draw[k]) return;
    used.add(k);
    try { draw[k](); } catch (e) {
      el.insertAdjacentHTML("beforeend", `<p class="muted">Chart unavailable: ${esc(e.message)}</p>`);
    }
    exMark("chart-" + k);
  };
  if (!("IntersectionObserver" in window)) { figs.forEach(run); return; }
  const io = new IntersectionObserver(es => {
    for (const e of es) if (e.isIntersecting) { io.unobserve(e.target); run(e.target); }
  }, { rootMargin: "300px" });
  figs.forEach(f => io.observe(f));
}

async function viewHorn(root, q) {
  const key = q.get("horn");
  const back = new URLSearchParams(q);
  for (const k of ["horn", ...DI_UI_FIELDS]) back.delete(k);
  const backHref = "#/explorer" + (back.toString() ? "?" + back.toString() : "");
  const withGen = obj => { const u = new URLSearchParams(obj); if (q.get("gen")) u.set("gen", q.get("gen")); return u; };
  root.innerHTML = `<p><a class="btn" href="${esc(backHref)}">← Back to results</a></p><div id="hp" aria-live="polite"><p class="muted">Loading horn…</p></div>`;
  const host = root.querySelector("#hp");
  let d;
  try { d = await api("/api/explorer/obs?" + withGen({key})); }
  catch (e) {
    if (!host.isConnected) return;
    if (missingExplorerGeneration(e, q.get("gen"))) {
      const current = new URLSearchParams(q); current.delete("gen");
      host.innerHTML = `<p class="di-banner" role="alert">This index generation is no longer available. <a href="#/explorer?${esc(current.toString())}">Open the current index</a></p>`;
    } else host.innerHTML = `<div class="card" role="alert"><p><b>${e.status === 404 ? "Horn unavailable in this index." : "Could not load this horn."}</b> ${esc(e.message)}</p></div>`;
    return;
  }
  if (!host.isConnected) return;
  if (!q.get("gen") && d.generation && !isLiveGeneration(d.generation)) q.set("gen", d.generation);
  const o = d.observation, c = d.curves, L = d.links || {}, led = o.ledger || {}, sz = o.size || {};
  const kv = (k, v) => `<dt>${esc(k)}</dt><dd>${v}</dd>`;
  const can = led.canonical || {};
  const activeTab = ["improve", "history"].includes(q.get("tab")) ? q.get("tab") : "overview";
  if (activeTab !== "overview") {
    host.innerHTML = `<header><h2>${esc(o.family || "Horn")} horn</h2><p class="muted">${esc(o.design_hash)}</p></header>${diTabsHtml(activeTab)}<div id="di-panel-${activeTab}" role="tabpanel" aria-labelledby="di-tab-${activeTab}" aria-live="polite"><h3 tabindex="-1">${activeTab === "improve" ? "Improve" : "History"}</h3><div data-di-content>Loading…</div></div>`;
    mountDI(host, q, d, auxSvg, showPairComparison);
    return;
  }
  host.innerHTML = `
    <header><h2 style="margin:.2em 0">${esc(o.family || "Horn")} horn ${o.dims_mm ? `· ${o.dims_mm.map(v => fmt(v, 0)).join(" × ")} mm` : ""}</h2>
      <p class="muted" style="margin:0">${esc(o.design_hash)} · <span class="ex-pill">${o.tier === "verify" ? "verified" : "screened"}</span>
        <span class="ex-pill">${esc(METHOD_WORDS(o.method))}</span>${o.exclusion ? ` <span class="ex-pill warn">${esc(o.exclusion)}</span>` : ""}</p></header>
    ${diTabsHtml("overview")}<div id="di-panel-overview" role="tabpanel" aria-labelledby="di-tab-overview"><h3 class="di-sr-only" tabindex="-1">Overview</h3></div>
    <div class="ex-hp-top">
      <div><div class="ex-3d ex-3d-big" data-v3d aria-label="3D view of the stored solve mesh"><div class="view3d-fallback">Loading 3D…</div></div>
        <p class="ex-help ex-3d-note">Drag to orbit, scroll to zoom.</p></div>
      <section class="card"><h3 style="margin:.1em 0">At a glance</h3>${glanceHtml(o, c)}</section>
    </div>
    <section class="card" id="hp-maps-card">
      <div class="fig-head"><h3 style="margin:.1em 0">Directivity (isobars)</h3>
        <div class="seg-toggle" role="group" aria-label="Directivity view">
          <button type="button" data-isoview="rect" aria-pressed="true">Rectangular</button>
          <button type="button" data-isoview="globe" aria-pressed="false">Globe</button>
          <button type="button" data-isoview="globe360" aria-pressed="false">Full globe</button>
        </div></div>
      <div id="hp-iso-legend"></div>
      <div id="hp-iso" class="maps iso-maps"><p class="muted">Loading polar maps…</p></div>
      <p class="ex-help" id="hp-iso-cap"></p>
    </section>
    <section class="card" id="hp-fallback" hidden></section>
    <section class="card"><h3 style="margin:.1em 0">Coverage</h3>
      ${curveSvg(c, q, c?.main_lobe_h_deg ? [{freqs_hz: c.freqs_hz, bw_h_deg: c.main_lobe_h_deg, bw_v_deg: c.main_lobe_v_deg}] : [], "main-lobe width")}
    </section>
    <section class="card"><h3 style="margin:.1em 0">Directivity and loading</h3>
      <p class="ex-help" style="margin:.1em 0 .4em">On-axis response, directivity index and throat impedance from the same stored solve.</p>
      <div class="ex-hp-charts">
        <div class="ex-hp-fig" data-exchart="axis"><h4>On-axis response (mean removed)</h4>
          <svg class="ex-svg" role="img" aria-label="On-axis response versus frequency"></svg>
          <p class="ex-help">Stored response, mean removed; markers at solved frequencies.</p></div>
        <div class="ex-hp-fig" data-exchart="di"><h4>Directivity index</h4>
          <svg class="ex-svg" role="img" aria-label="Directivity index versus frequency"></svg>
          <p class="ex-help" data-di-cap>Stored DI at each solved frequency.</p></div>
        <div class="ex-hp-fig" data-exchart="z"><h4>Throat impedance (× ρc)</h4>
          <svg class="ex-svg" role="img" aria-label="Throat impedance versus frequency"></svg>
          <p class="ex-help">Resistance near 1 = good loading; dashed = reactance (−Im z).</p></div>
      </div>
    </section>
    <section class="card" data-exchart="wall"><h3 style="margin:.1em 0">Wall cross-section</h3>
      <svg class="ex-svg" role="img" aria-label="Wall cross-section, horizontal and vertical cuts"></svg>
      <p class="ex-help">Horizontal and vertical cuts through the solved mesh, same mm scale, throat at the bottom. Interior = sound bore.</p>
    </section>
    <section class="card" data-exchart="terms"><h3 style="margin:.1em 0">Score terms</h3><div data-terms><p class="muted">Loading…</p></div>
      <p class="ex-help">Exact stored term values for this horn (J units; lower is better). Weights and the weighted breakdown stay on the run page.</p>
    </section>
    <section class="card"><h3 style="margin:.1em 0">Shape parameters</h3><div id="hp-params"><p class="muted">Loading…</p></div></section>
    <section class="card"><h3 style="margin:.1em 0">Where it came from</h3><dl class="ex-kv">
      ${kv("Found by", esc(METHOD_WORDS(o.method)))}
      ${kv("Stored at", esc(o.key))}
      ${d.lineage ? kv("Descended from", `<a href="${esc(hornHref(q, d.lineage.parent_key))}">horn ${esc(d.lineage.design_hash || d.lineage.parent_key)}</a> <span class="muted">(a search started from its page; setup ${esc(d.lineage.setup)}${d.lineage.parent_in_snapshot ? "" : "; that horn is not in this index"}${d.lineage.setup_changed ? "; the setup file was edited after saving" : ""})</span>`) : ""}
      ${L.studies?.length ? kv("Study", L.studies.map(s => `<a href="${esc(s.href)}">${esc(s.study_id.slice(0, 12))}…</a>`).join(", ")) : ""}
      ${kv("Size basis", `${esc(o.dims_source || "unknown")} · scope ${esc(sz.scope || "unknown")}`)}
      ${can.status === "exact_complete" ? kv("Home700 V11 score", `${fmt(can.j_acoustic, 3)} <span class="muted">(one common yardstick for the V11 cohort; lower is better)</span>`) : ""}
      ${kv("Its own search score", `${fmt(o.native_j, 3)} <span class="muted">(each search had its own brief; not comparable between horns)</span>`)}
      ${kv("Identity", `${esc(o.physical_id || "—")} · metrics ${esc((o.metrics_sha256 || "").slice(0, 12))}`)}
    </dl></section>
    ${nextHtml(o, L, isLiveGeneration(d.generation))}
    <section class="card"><h3 style="margin:.1em 0">Open in the full analysis</h3>
      ${L.run_id ? `<p><a class="btn" href="${esc(L.run)}" title="every horn of that search, its history and verification">The search it came from →</a>
        <a class="btn" href="#/explorer?${esc(withGen({run: L.run_id, sort: "home_fit_deg", one_per: "kind"}))}" title="this search's other horns, near-copies folded">Its other horns →</a>
        ${L.balloon ? `<a class="btn" href="${esc(L.balloon)}" title="the stored full-sphere radiation of this horn in 3D">3D balloon of this horn →</a>` : ""}
        ${L.studies?.length ? L.studies.map(s => `<a class="btn" href="${esc(s.href)}">Study horns →</a>`).join(" ") : ""}</p>
        ${L.balloon ? `<p class="ex-help">The balloon opens on click; nothing 3D is loaded here.</p>` : `<p class="ex-help">A 3D balloon is stored for search-run horns; this is a verify-tier re-check, so the run page's balloon shows the run's best design instead.</p>`}
        ${L.note ? `<p class="ex-help">${esc(L.note)}</p>` : ""}`
        : `<p class="muted">${esc(L.note || "No run page can show this horn.")}</p>`}
    </section>`;
  load3d(host, "/api/explorer/mesh?" + withGen({key}));
  wireNext(host, o, L, q);
  mountPublishedSwitch(host.querySelector("#hp-next"), q);
  mountDI(host, q, d, auxSvg);
  const iso = host.querySelector("#hp-iso"), par = host.querySelector("#hp-params");
  const showFallback = () => {
    const fb = host.querySelector("#hp-fallback"), a = auxSvg(c);
    if (fb && a) { fb.hidden = false; fb.innerHTML = `<h3 style="margin:.1em 0">Directivity and loading</h3>${a}`; }
  };
  if (!L.design_api) {
    iso.innerHTML = `<p class="muted">Polar maps need the run pages, which cannot address this folder.</p>`;
    par.innerHTML = `<p class="muted">Parameters need the run pages, which cannot address this folder.</p>`;
    for (const fig of host.querySelectorAll("[data-exchart]"))
      fig.insertAdjacentHTML("beforeend", `<p class="muted">Charts need the run pages, which cannot address this folder.</p>`);
    showFallback();
    return;
  }
  try {
    // One request feeds every chart on this page: the run page's own design payload.
    const dp = await api(L.design_api);
    if (!iso.isConnected) return;
    mountHornMaps(host, dp, c);
    exMark("hp-isobars");
    const p = dp.params || {};
    const keys = Object.keys(p).sort();
    par.innerHTML = keys.length ? `<div class="ex-hp-params">${keys.map(k => {
      const val = p[k];
      const txt = typeof val === "number" ? fmt(val, Math.abs(val) >= 100 ? 1 : 3)
        : typeof val === "string" ? esc(val)
        : typeof val === "boolean" ? String(val)
        : Array.isArray(val) ? `${val.length} values`
        : val && typeof val === "object" ? `${Object.keys(val).length} keys`
        : esc(JSON.stringify(val));
      const tip = val && typeof val === "object" ? ` title="${esc(JSON.stringify(val).slice(0, 300))}"` : "";
      return `<div${tip}><span class="muted">${esc(k)}</span> <b>${txt}</b></div>`;
    }).join("")}</div>
      <p class="ex-help">The generator's own parameter values for this exact horn (${esc(o.family || "")}${dp.profile?.kind ? ", " + esc(dp.profile.kind) + " profile" : ""}).</p>` : `<p class="muted">No parameters recorded.</p>`;
    exMark("hp-params");
    mountHornCharts(host, dp);
  } catch (e) {
    if (iso.isConnected) iso.innerHTML = `<p class="muted">Polar maps unavailable: ${esc(e.message)}</p>`;
    if (par.isConnected) par.innerHTML = `<p class="muted">Parameters unavailable: ${esc(e.message)}</p>`;
    showFallback();
  }
}


// ---------------------------------------------------------------- "What next?" (verify / new search)
// Every GPU action needs: a CPU-checked plan, the exact command shown, and an explicit click.

async function post(path, body) {
  const r = await fetch(path, {method: "POST", headers: {"Content-Type": "application/json"}, body: JSON.stringify(body)});
  let j = null;
  try { j = await r.json(); } catch { /* not JSON */ }
  if (!r.ok || (j && j.error)) throw new Error((j && j.error) || String(r.status));
  return j;
}

function checksHtml(d) {
  return `<ul style="list-style:none;padding:0;margin:.3em 0">${d.checks.map(c =>
    c.ok ? `<li>✅ ${esc(c.message)}</li>`
         : `<li>❌ ${esc(c.plain || c.message)}${c.plain ? `<br><small class="muted">${esc(c.message)}</small>` : ""}</li>`).join("")}</ul>
    ${d.notes?.length ? `<p class="ex-help">${d.notes.map(esc).join("<br>")}</p>` : ""}`;
}

const sig4 = v => v == null || !Number.isFinite(+v) ? "" : String(+(+v).toPrecision(4));

function paramTableHtml(d) {
  const row = r => {
    const lim = (r.hard_lo != null || r.hard_hi != null) ? `${fmt(r.hard_lo, 3)} … ${fmt(r.hard_hi, 3)}` : "none recorded";
    return `<tr data-knob="${esc(r.key)}">
      <td title="${esc(r.summary || "")}">${esc(r.label || r.key)}${r.unit ? ` <span class="muted">[${esc(r.unit)}]</span>` : ""}</td>
      <td class="num">${sig4(r.seed)}</td>
      <td><input type="number" step="any" data-lo data-raw="${r.lo ?? ""}" value="${sig4(r.lo)}" aria-label="${esc(r.key)} lowest"${r.search ? "" : " disabled"}></td>
      <td><input type="number" step="any" data-hi data-raw="${r.hi ?? ""}" value="${sig4(r.hi)}" aria-label="${esc(r.key)} highest"${r.search ? "" : " disabled"}></td>
      <td><label style="margin:0"><input type="checkbox" data-search${r.search ? " checked" : ""}${r.source_lo === r.source_hi ? " disabled" : ""}> vary</label></td>
      <td class="muted" style="font-size:.75rem">${fmt(r.source_lo, 3)} … ${fmt(r.source_hi, 3)}</td>
      <td class="muted" style="font-size:.75rem">${lim}</td></tr>`;
  };
  const all = d.params.filter(r => r.seed != null);
  const varied = all.filter(r => r.search), fixed = all.filter(r => !r.search);
  const head = `<thead><tr><th>shape knob</th><th>this horn</th><th>search from</th><th>to</th><th></th>
    <th>original search range</th><th>hard limits</th></tr></thead>`;
  return `<div class="tbl-wrap"><table class="compact">${head}<tbody>${varied.map(row).join("")}</tbody></table></div>
    ${fixed.length ? `<details><summary class="ex-help">show the ${fixed.length} fixed knobs (they keep this horn's values)</summary>
      <div class="tbl-wrap"><table class="compact">${head}<tbody>${fixed.map(row).join("")}</tbody></table></div></details>` : ""}
    <p class="ex-help">Each varied knob starts at this horn's value and may move inside its range. Unticked knobs stay exactly as in this horn.
    Knobs the original search did not vary stay fixed.</p>`;
}

function readOverrides(host, d) {
  const out = {};
  for (const tr of host.querySelectorAll("tr[data-knob]")) {
    const k = tr.dataset.knob, r = d.params.find(p => p.key === k);
    if (!r || r.source_lo === r.source_hi) continue;
    const lo = tr.querySelector("[data-lo]").value, hi = tr.querySelector("[data-hi]").value;
    const on = tr.querySelector("[data-search]").checked;
    if (!on) out[k] = {search: false};
    else if (lo !== sig4(r.lo) || hi !== sig4(r.hi) || !r.search) out[k] = {lo: +lo, hi: +hi};
  }
  return out;
}

function nextHtml(o, L, live) {
  const screened = o.tier !== "verify";
  return `<section class="card" id="hp-next"><h3 style="margin:.1em 0">What next?</h3>
    <p>${screened
      ? "This horn was only <b>screened</b> (a quick, coarser solve). Before investing in a new search, verifying it re-solves the same shape at higher fidelity."
      : "This horn has a <b>higher-fidelity verification</b> solve. A new search can refine the shape around it."}</p>
    <p>${screened && L.run_id ? `<button class="btn" id="hp-verify">Verify this horn…</button> ` : ""}
       <a class="btn" href="#/hw/quick?${esc(new URLSearchParams({horn: o.key}))}" title="beam match, crossover and bass with a real woofer">Try with a woofer →</a></p>
    ${live ? `<p class="ex-help">Refining this shape or starting a new search uses the published archive.</p>
       <p>${publishedSwitchHtml("Check this horn in the published archive")}</p>`
      : `<p><button class="btn" id="hp-refine" title="CMA search: small steps around this exact shape"><b>Refine it…</b></button>
       <button class="btn" id="hp-explore" title="CMA-ME: deliberately varied shapes with different beam widths">Explore around it…</button>
       <button class="btn" id="hp-bayes" title="Bayesian optimisation: a model trained on every compatible solved horn proposes new shapes">Let the model propose…</button></p>
       <p class="ex-help"><b>Refine</b> fine-tunes this shape. <b>Explore</b> looks for different beam widths nearby. A <b>model study</b> uses compatible solved horns to propose shapes.</p>`}
    <div id="hp-action" aria-live="polite"></div>
    <p class="ex-help">Nothing runs until you press a Launch button. The GPU solves one job at a time; a busy GPU is refused, not queued silently.</p>
  </section>`;
}

export function briefOverrideDiffHtml(d) {
  if (d.brief_override_error)
    return `<h4 style="margin:.6em 0 .1em">Target profile</h4><p style="color:var(--warn)">Not applied: ${esc(d.brief_override_error.reason)}</p>`;
  if (!d.brief_override_diff) return "";
  const show = v => v == null ? "not set" : typeof v === "object" ? JSON.stringify(v) : String(v);
  return `<h4 style="margin:.6em 0 .1em">Target profile: what changes in this setup's brief</h4>
    <table class="di-tbl"><thead><tr><th>field</th><th>now</th><th>new</th></tr></thead><tbody>${(d.brief_override_diff.changes || []).map(c =>
      `<tr><td>${esc(c.field)}</td><td><code>${esc(show(c.old))}</code></td><td><code>${esc(show(c.new))}</code></td></tr>`).join("")}</tbody></table>
    <p class="ex-help">Scores under the new target are not comparable with the original run's scores.</p>`;
}

function wireNext(host, o, L, q) {
  const box = host.querySelector("#hp-action");
  const launchBlock = (container, kind, args, label) => {
    const slot = document.createElement("div");
    container.appendChild(slot);
    slot.innerHTML = `<p class="muted">Checking the exact command…</p>`;
    post("/api/preview", {kind, args}).then(pv => {
      slot.innerHTML = `<p>Command that will run:</p><pre style="white-space:pre-wrap">${esc(pv.command)}</pre>
        ${pv.gpu_busy ? `<p style="color:var(--warn)">⚠ GPU busy: ${esc(pv.gpu_busy)} — launching now would be refused.</p>` : ""}
        <button class="btn" data-go${pv.gpu_busy ? " disabled" : ""}><b>${esc(label)}</b></button> <span data-res></span>`;
      slot.querySelector("[data-go]").addEventListener("click", async ev => {
        if (!confirm(`${label}?\n\nThis starts a GPU job:\n${pv.command}`)) return;
        ev.target.disabled = true;
        try {
          const j = await post("/api/jobs", {kind, args});
          slot.querySelector("[data-res]").innerHTML = `✅ started job <b>${esc(j.id)}</b> (${esc(j.status)}). Follow it on <a href="#/launch">Launch → jobs</a>.`;
        } catch (e) { slot.querySelector("[data-res]").textContent = "Refused: " + e.message; ev.target.disabled = false; }
      });
    }).catch(e => { slot.innerHTML = `<p style="color:var(--warn)">Cannot prepare: ${esc(e.message)}</p>`; });
  };
  host.querySelector("#hp-verify")?.addEventListener("click", () => {
    box.innerHTML = `<p>Re-solve <b>${esc(o.design_hash)}</b> from its run at verify fidelity (more frequencies, finer mesh).</p>`;
    launchBlock(box, "verify", {run: L.run_id, designs: o.design_hash}, "Launch verification");
  });
  const GOAL_TEXT = {refine: ["Refine it", "fine-tunes this exact shape with a CMA search"],
                     explore: ["Explore around it", "a diversity search (CMA-ME) that keeps shapes with different beam widths"],
                     bayes: ["Let the model propose", "creates a Bayesian study; you review its data and proposals before any solve"]};
  const openWizard = goal => {
    const defRange = goal === "explore" ? "0.25" : "0.15";
    box.innerHTML = `<div class="card" style="margin:6px 0">
      <p><b>${GOAL_TEXT[goal][0]}</b>: ${GOAL_TEXT[goal][1]}.</p>
      <h4 style="margin:.1em 0">1 · How far may the ${goal === "bayes" ? "model look" : "search wander"}?</h4>
      <label>Range around this horn <select data-range>${[["0.05", "very close (±5 % of the original range)"], ["0.1", "close (±10 %)"],
        ["0.15", "moderate (±15 %, recommended)"], ["0.25", "wide (±25 %)"], ["0.5", "very wide (±50 %)"]].map(([v, t]) =>
        `<option value="${v}"${v === defRange ? " selected" : ""}>${t}</option>`).join("")}</select></label>
      ${goal === "bayes" ? `<label>Model strategy <select data-policy><option value="turbo" selected>stay near the best horns (trust region, recommended)</option><option value="scalar">one model over the whole range</option></select></label>` : ""}
      <label${goal === "bayes" ? " hidden" : ""}>How many shapes to try <select data-budget>${[["60", "60 (quick look)"], ["120", "120 (recommended)"], ["200", "200 (thorough)"]].map(([v, t]) =>
        `<option value="${v}"${v === "120" ? " selected" : ""}>${t}</option>`).join("")}</select></label>
      <details><summary class="ex-help">advanced</summary>
        <label>Step size (CMA sigma0, share of each range) <input type="number" step="0.01" min="0.01" max="0.5" value="0.15" data-sigma></label>
        <label>Apply the standard size rules if the old brief predates them <input type="checkbox" checked data-size></label>
        <label>Target profile (optional JSON, hornlab-woofer-target-v1) <input type="file" accept=".json" data-profile></label>
        <span class="ex-help" data-profile-status role="status"></span></details>
      <p><button class="btn" data-prep><b>Prepare and check</b></button> <span class="muted">CPU only, about a second.</span></p>
      <div data-out></div></div>`;
    const card = box.querySelector(".card");
    let draft = null, profile = null, profileSeq = 0;
    const settings = () => ({key: o.key, gen: q.get("gen"), goal, policy: card.querySelector("[data-policy]")?.value || "turbo",
      range_frac: +card.querySelector("[data-range]").value,
      budget: +card.querySelector("[data-budget]").value, sigma0: +card.querySelector("[data-sigma]").value,
      apply_size_policy: card.querySelector("[data-size]").checked,
      ...(profile ? {brief_override: profile} : {})});
    const out = card.querySelector("[data-out]");
    const render = d => {
      draft = d;
      out.innerHTML = `<h4 style="margin:.6em 0 .1em">2 · Checks</h4>${checksHtml(d)}
        ${briefOverrideDiffHtml(d)}
        ${d.params.some(r => r.seed != null && r.lo != null) ? `<h4 style="margin:.6em 0 .1em">3 · Shape knobs</h4>${paramTableHtml(d)}
        <p><button class="btn" data-recheck>Re-check with my edits</button></p>` : ""}
        <details><summary class="ex-help">the new setup file (${esc(d.name)})</summary><pre style="max-height:260px;overflow:auto">${esc(d.yaml)}</pre></details>
        <h4 style="margin:.6em 0 .1em">4 · Save and launch</h4>
        <p><button class="btn" data-save${d.ok ? "" : " disabled"}><b>Save this setup</b></button>
          <span class="muted">${d.ok ? `writes examples/explorer/${esc(d.name)}.yaml and its brief (never overwrites)` : "fix the failed checks first"}</span></p>
        <div data-saved></div>`;
      out.querySelector("[data-recheck]")?.addEventListener("click", () => run({bounds: readOverrides(out, d)}));
      out.querySelector("[data-save]")?.addEventListener("click", async ev => {
        ev.target.disabled = true;
        const slot = out.querySelector("[data-saved]");
        try {
          const s = await post("/api/explorer/save-draft", {...settings(), bounds: readOverrides(out, d),
            ...(profile ? {draft_sha256: draft.yaml_sha256} : {})});
          slot.innerHTML = `<p>✅ Saved <code>${esc(s.saved)}</code> with its lineage note <code>${esc(s.lineage)}</code>. It also appears on the Launch page.</p>`;
          if (goal === "bayes") {
            const st = document.createElement("div"); slot.appendChild(st);
            st.innerHTML = `<p>Next: create the study. This gathers its training data (up to about a minute) and registers it; you then review its data, explanation and proposals in the study pages, and approve any solve there.</p>
              <button class="btn" data-study><b>Create the Bayesian study</b></button> <span data-sres></span>`;
            st.querySelector("[data-study]").addEventListener("click", async ev => {
              ev.target.disabled = true;
              try {
                const c = await post("/api/explorer/bayes-study", {saved: s.saved, policy: settings().policy});
                st.querySelector("[data-sres]").innerHTML = `✅ Study created. <a class="btn" href="${esc(c.href)}"><b>Open the study →</b></a>`;
              } catch (e) { st.querySelector("[data-sres]").textContent = "Not created: " + e.message; ev.target.disabled = false; }
            });
          } else {
            launchBlock(slot, "search", {config: s.saved, budget: settings().budget},
                        `Launch the ${settings().budget}-shape ${goal === "explore" ? "diversity " : ""}search`);
          }
        } catch (e) { slot.innerHTML = `<p style="color:var(--warn)">Not saved: ${esc(e.message)}</p>`; ev.target.disabled = false; }
      });
    };
    const run = async (extra = {}) => {
      out.innerHTML = `<p class="muted">Preparing…</p>`;
      const request = profileSeq;   // a profile chosen while this runs makes its draft stale
      try {
        const d = await post("/api/explorer/draft", {...settings(), ...extra});
        if (request === profileSeq) render(d);
      }
      catch (e) { out.innerHTML = `<p style="color:var(--warn)">Cannot prepare: ${esc(e.message)}</p>`; }
    };
    card.querySelector("[data-prep]").addEventListener("click", () => run());
    card.querySelector("[data-profile]").addEventListener("change", async ev => {
      const request = ++profileSeq, file = ev.target.files[0], status = card.querySelector("[data-profile-status]");
      const prep = card.querySelector("[data-prep]");
      profile = null; draft = null; out.innerHTML = ""; status.textContent = "";
      if (!file) { prep.disabled = false; return; }
      prep.disabled = true;
      try {
        const data = JSON.parse(await file.text());
        if (request !== profileSeq) return;
        if (!data || typeof data !== "object" || Array.isArray(data)) throw new Error("not a JSON object");
        profile = data; prep.disabled = false;
        status.textContent = `${file.name} will be applied. Prepare to see what changes.`;
      } catch (e) {
        if (request !== profileSeq) return;
        status.textContent = `${file.name} cannot be used: ${e.message}. Choose another file, or clear it.`;
      }
    });
  };
  for (const [id, g] of [["#hp-refine", "refine"], ["#hp-explore", "explore"], ["#hp-bayes", "bayes"]])
    host.querySelector(id)?.addEventListener("click", () => openWizard(g));
}


// ---------------------------------------------------------------- plain-language layer (P4)

// UI-only URL fields never reach the strict server query (it refuses unknown fields by design).
export function serverQuery(q) {
  const p = new URLSearchParams(q);
  for (const k of ["view", "horn", ...DI_UI_FIELDS]) p.delete(k);
  return p.toString();
}

function withParam(q, k, v) {
  const p = new URLSearchParams(q); p.set(k, v); p.delete("page");
  return "#/explorer?" + p.toString();
}

const SHORT_METHOD = m => !m ? "origin unknown"
  : m.startsWith("bo_study:") ? "Bayesian optimisation" : m.startsWith("study:") ? "optimisation study"
  : ({search_cma: "CMA search", search_cma_strict: "CMA search", cma_me: "diversity search", cma_mae: "diversity search",
      verification: "re-check"})[m] || m;

/** The facts a card adds to the angles: size, the vertical opening at the crossover, and anything the search asked about. */
function whyHtml(x) {
  const bits = [], g = x.home, d = x.dims_mm;
  if (d) bits.push(`<b>${fmt(d[0], 0)} × ${fmt(d[1], 0)} × ${fmt(d[2], 0)}</b> mm`);
  if (g?.v_900_deg != null) bits.push(`V ${g.v_900_deg >= 180 ? "180° or more" : fmt(g.v_900_deg, 0) + "°"} at 900 Hz`);
  const c = x.corridor;
  if (c && c.wfrac_band != null) bits.push(`inside your range over ${fmt(c.wfrac_band * 100, 0)} % of the band` +
                                           (c.worst_dev > 0.5 ? `, worst miss ${fmt(c.worst_dev, 0)}°` : ", never outside"));
  const f = x.features || {};
  if (f.loading_onset != null) bits.push(`driver well loaded from ${fmt(f.loading_onset, 0)} Hz`);
  if (f.di_band_slope != null) bits.push(`directivity ${f.di_band_slope > 1.5 ? "rises" : f.di_band_slope < -0.5 ? "falls" : "stays nearly constant"} across the band`);
  if (x.n_multilobe_h || x.n_multilobe_v) bits.push("side beams at some frequencies");
  return bits.join(" · ");
}

function cardsHtml(r, q, tray) {
  if (!r.rows.length) return r.counts.ranked ? `<p class="muted">Nothing on this page.</p>` : "";
  const target = goalWindow(r.query);
  return `<div class="ex-cards">${r.rows.map(x => `
    <article class="ex-card${tray.has(x.key) ? " ex-picked" : ""}" tabindex="0" data-href="${esc(hornHref(q, x.key))}" aria-label="${esc(`${x.rank == null ? "" : `number ${x.rank + 1}, `}${x.family || "horn"} ${x.design_hash}. ${holdText(x.home)}`)}">
      <div class="ex-card-media"><canvas class="ex-thumb" width="360" height="280" data-thumb="${esc(x.key)}" aria-hidden="true"></canvas>
        <div class="ex-card-beam" data-beam-for="${esc(x.key)}"></div></div>
      <div class="ex-card-body">
        <div class="ex-card-head">${x.rank == null ? "" : `<span class="ex-rank">#${x.rank + 1}</span>`}<a href="${esc(hornHref(q, x.key))}" data-run-name="${esc(x.run)}">${esc(x.run.replace(/^runs\//, ""))}</a>
          <span class="ex-pill" title="${x.tier === "verify" ? "re-solved at higher fidelity" : "a quick, coarser solve"}">${x.tier === "verify" ? "verified" : "screened"}</span></div>
        <div>${holdHtml(x.home, {window: target === HOME_WINDOW ? target : null})}</div>
        <p class="ex-card-line">${whyHtml(x) || "<span class='muted'>no summary values recorded</span>"}</p>
        ${x.why ? `<p class="ex-card-line" style="color:var(--warn)">${esc(x.why)}</p>` : ""}
        <div class="ex-card-foot"><span title="${esc(SHORT_METHOD(x.method))}">${esc(x.family || "typology unknown")} <span class="ex-hash">${esc(x.design_hash)}</span> · <span data-run-j="${esc(x.run)}">${Number.isFinite(x.native_j) ? `J ${fmt(x.native_j, 2)}` : "no J"}</span>${
          x.canonical_j != null ? ` · Home700 V11 J ${fmt(x.canonical_j, 2)}` : ""}</span>
          <label><input type="checkbox" data-tray="${esc(x.key)}"${tray.has(x.key) ? " checked" : ""}> compare</label></div>
      </div></article>`).join("")}</div>`;
}

/** Draw every horn's stored beamwidth on shared axes, and name the run each one came from. The list is
 *  already usable before this arrives; a horn without samples says so in its own frame. */
async function paintBeams(host, r, q) {
  const slots = [...host.querySelectorAll("[data-beam-for]")];
  if (!slots.length) return;
  const p = new URLSearchParams();
  for (const x of r.rows) p.append("key", x.key);
  if (q.get("gen")) p.set("gen", q.get("gen"));
  let d;
  try { d = await api("/api/explorer/curves?" + p); }
  catch (e) { for (const el of slots) if (el.isConnected) { el.textContent = "curve unavailable"; el.title = e.message; } return; }
  const curve = key => d.curves[key] ? {...d.curves[key], freqs_hz: d.grids[d.curves[key].grid]} : null;
  const home = Object.fromEntries(r.rows.map(x => [x.key, x.home]));
  const target = goalWindow(r.query), domain = beamDomain(r.rows.map(x => curve(x.key)), {window: target});
  for (const el of slots) {
    if (!el.isConnected) return;
    const key = el.dataset.beamFor, c = curve(key), spark = el.dataset.spark === "1";
    if (c) el.innerHTML = beamSvg(c, {domain, hold: home[key], window: target, spark, ...(spark ? {W: 130, H: 34} : {})});
    else { el.textContent = spark ? "–" : d.missing[key] || "no curve"; el.title = d.missing[key] || ""; }
  }
  for (const el of host.querySelectorAll("[data-run-name]")) {
    const run = d.runs?.[el.dataset.runName];
    if (run?.name) { el.textContent = run.name; el.title = `${el.dataset.runName.replace(/^runs\//, "")}${run.brief ? ` · brief ${run.brief}` : ""}${run.generator ? ` · generator ${run.generator}` : ""}`; }
  }
  for (const el of host.querySelectorAll("[data-run-j]")) {
    const run = d.runs?.[el.dataset.runJ];
    if (!run) continue;
    const id = run.fitness ? `fitness ${run.fitness}` : `v${run.objective_version}`;
    el.title = `Scored with ${id} for brief ${run.brief || "not recorded"}. Compare only with the same goal and version.`;
    if (/\d/.test(el.textContent)) el.insertAdjacentHTML("beforeend", ` <small>${esc(id)}</small>`);
  }
}

// ── Card pictures ────────────────────────────────────────────────────────────────────────────────
// A small software rasteriser, no WebGL: z-buffer, smooth normals split at 40° creases, two-sided
// shading and a depth cue that keeps the mouth bright and the throat dark. Rendered at about 2× the
// CSS box (so the browser's downscale smooths the edges) and cached, so each card costs one mesh request and one paint; wireCards() paints only cards
// near the viewport and reuses the mesh payload if the same horn is shown again.
const THUMB_W = 360, THUMB_H = 280;
const THUMB_CACHE_MAX = 300;
const _thumbCache = new Map();      // "gen|key" -> offscreen canvas
const _meshCache = new Map();       // "gen|key" -> /api/explorer/mesh payload
const _thumbPerf = { count: 0, totalMs: 0, maxMs: 0, lastMs: 0, hits: 0 };
if (typeof window !== "undefined") window.__explorerThumbPerf = _thumbPerf;

function thumbCachePut(key, canvas) {  if (!key) return;
  if (_thumbCache.size >= THUMB_CACHE_MAX) _thumbCache.delete(_thumbCache.keys().next().value);
  const copy = document.createElement("canvas");
  copy.width = canvas.width; copy.height = canvas.height;
  copy.getContext("2d").drawImage(canvas, 0, 0);
  _thumbCache.set(key, copy);
}

let _thumbScratch = null;
function thumbScratch(W, H, ctx) {
  if (!_thumbScratch || _thumbScratch.W !== W || _thumbScratch.H !== H) {
    _thumbScratch = {
      W, H,
      zbufO: new Float32Array(W * H),
      zbufI: new Float32Array(W * H),
      cls: new Uint8Array(W * H),
      img: ctx.createImageData(W, H),
    };
  }
  const s = _thumbScratch;
  s.zbufO.fill(-Infinity); s.zbufI.fill(-Infinity); s.cls.fill(0); s.img.data.fill(0);
  return s;
}

// Geometry scratch, reused across every card: allocating these per card produced a GC pause that
// showed up as an occasional 40-80 ms card. Sized well above the preview cap (6000 tris/quarter).
const MAXT = 30000, MAXV = 32000;
const _geom = {
  P: new Float32Array(MAXV * 3), D: new Float32Array(MAXV),
  fn: new Float32Array(MAXT * 3), cn: new Float32Array(MAXT * 9),
  vdeg: new Int32Array(MAXV + 2), voff: new Int32Array(MAXV), vadj: new Int32Array(MAXT * 3),
  fdeg: new Int32Array(MAXT + 2), foff: new Int32Array(MAXT), fadj: new Int32Array(MAXT * 3),
  oriented: new Uint8Array(MAXT), queue: new Int32Array(MAXT), members: new Int32Array(MAXT),
  innerFace: new Uint8Array(MAXT),
  pairKey: new Float64Array(MAXT), pairA: new Int32Array(MAXT), pairB: new Int32Array(MAXT),
  edgeFirst: new Map(), pairedKey: new Set(),
};
function geomScratch(nt, nv) {
  if (nt > MAXT || nv > MAXV) return null;
  const g = _geom;
  g.vdeg.fill(0, 0, nv + 1);
  g.fdeg.fill(0, 0, nt + 1);
  g.oriented.fill(0, 0, nt);
  g.innerFace.fill(0, 0, nt);
  g.edgeFirst.clear(); g.pairedKey.clear();
  return g;
}

// One tiny synthetic mesh warms the rasteriser's code paths, so the first real card does not pay the
// interpreter/JIT cost (that first-call spike is what pushed a card over budget).
let _thumbWarm = false;
function warmThumbs() {
  if (_thumbWarm) return;
  _thumbWarm = true;
  try {
    const c = document.createElement("canvas");
    if (!c.getContext("2d")) return;
    const NU = 28, NV = 18, verts = [], tris = [];
    for (let j = 0; j <= NV; j++) {
      const th = Math.PI * j / NV, st = Math.sin(th), ct = Math.cos(th);
      for (let i = 0; i <= NU; i++) {
        const ph = 2 * Math.PI * i / NU;
        verts.push(0.5 * st * Math.cos(ph), 0.5 * ct, 0.5 * st * Math.sin(ph));
      }
    }
    for (let j = 0; j < NV; j++) for (let i = 0; i < NU; i++) {
      const a = j * (NU + 1) + i, b = a + 1, c = a + NU + 1, d = c + 1;
      tris.push(a, b, d, a, d, c);
    }
    paintHorn(c, { verts, tris, quadrants: "1234" }, null);
  } catch { /* a thumbnail must never break the page */ }
}

export function paintHorn(canvas, m, cacheKey) {
  const t0 = (typeof performance !== "undefined" ? performance.now() : Date.now());
  const ctx = canvas.getContext("2d");
  if (!ctx) return false;
  const cached = cacheKey ? _thumbCache.get(cacheKey) : null;
  if (cached) {
    if (canvas.width !== cached.width || canvas.height !== cached.height) {
      canvas.width = cached.width; canvas.height = cached.height;
    }
    ctx.drawImage(cached, 0, 0);
    _thumbPerf.hits += 1; _thumbPerf.lastMs = 0;
    canvas.dataset.ms = "cached";
    return true;
  }
  const { verts, tris } = mirrorMesh(m.verts || [], m.tris || [], m.quadrants);
  const n = verts.length / 3, nt = Math.floor(tris.length / 3);
  if (!n || !nt) return false;
  const G = geomScratch(nt, n);
  if (!G) return false;

  // Camera basis: a 3/4 view from the mouth side (+z) so the bore, the lip and the throat read
  // clearly. right/up/forward are orthonormal; depth grows toward the camera.
  const yaw = 0.62, pitch = 0.34;
  const cy = Math.cos(yaw), sy = Math.sin(yaw), cp = Math.cos(pitch), sp = Math.sin(pitch);
  const rX = cy, rZ = -sy;                        // right
  const uX = -sy * sp, uY = cp, uZ = -cy * sp;    // up
  const fX = sy * cp, fY = sp, fZ = cy * cp;      // toward the camera
  const P = G.P, D = G.D;
  let x0 = Infinity, x1 = -Infinity, y0 = Infinity, y1 = -Infinity, z0m = Infinity, z1m = -Infinity;
  for (let i = 0; i < n; i++) {
    const vx = verts[3 * i], vy = verts[3 * i + 1], vz = verts[3 * i + 2];
    if (vz < z0m) z0m = vz; if (vz > z1m) z1m = vz;
    const X = rX * vx + rZ * vz;
    const Y = uX * vx + uY * vy + uZ * vz;
    P[3 * i] = X;
    P[3 * i + 1] = Y;
    P[3 * i + 2] = fX * vx + fY * vy + fZ * vz;    // view depth, larger = nearer
    if (X < x0) x0 = X; if (X > x1) x1 = X;
    if (Y < y0) y0 = Y; if (Y > y1) y1 = Y;
  }
  const dzSpan = (z1m - z0m) || 1;
  for (let i = 0; i < n; i++) D[i] = (verts[3 * i + 2] - z0m) / dzSpan;

  // Face normals, then per-corner normals: neighbouring faces are averaged only when they sit within
  // 40° of this face, so the mouth lip and the outer shell stay crisp while the bore reads smooth.
  // The stored mesh does not guarantee a consistent winding, so first make each connected surface
  // locally consistent (BFS across shared edges), then split at real creases.
  const fn = G.fn;
  for (let t = 0; t < nt; t++) {
    const a = 3 * tris[3 * t], b = 3 * tris[3 * t + 1], c = 3 * tris[3 * t + 2];
    const ux = P[b] - P[a], uy = P[b + 1] - P[a + 1], uz = P[b + 2] - P[a + 2];
    const wx = P[c] - P[a], wy = P[c + 1] - P[a + 1], wz = P[c + 2] - P[a + 2];
    let nx = uy * wz - uz * wy, ny = uz * wx - ux * wz, nz = ux * wy - uy * wx;
    const l = Math.sqrt(nx * nx + ny * ny + nz * nz) || 1;
    fn[3 * t] = nx / l; fn[3 * t + 1] = ny / l; fn[3 * t + 2] = nz / l;
  }
  // Shared edges: one Map of edge key -> first face, plus flat pair lists (no per-edge arrays).
  const edgeFirst = G.edgeFirst, pairedKey = G.pairedKey;
  const pairKey = G.pairKey, pairA = G.pairA, pairB = G.pairB;
  let np = 0;
  for (let t = 0; t < nt; t++) {
    const a = tris[3 * t], b = tris[3 * t + 1], c = tris[3 * t + 2];
    const e0 = a, e1 = b, e2 = c;
    for (let e = 0; e < 3; e++) {
      const u = e === 0 ? e0 : e === 1 ? e1 : e2;
      const v = e === 0 ? e1 : e === 1 ? e2 : e0;
      const key = u < v ? u * 4294967296 + v : v * 4294967296 + u;
      const f0 = edgeFirst.get(key);
      if (f0 === undefined) edgeFirst.set(key, t);
      else { pairKey[np] = key; pairA[np] = f0; pairB[np] = t; np++; pairedKey.add(key); }
    }
  }
  const fdeg = G.fdeg;
  for (let i = 0; i < np; i++) { fdeg[pairA[i] + 1]++; fdeg[pairB[i] + 1]++; }
  for (let i = 0; i < nt; i++) fdeg[i + 1] += fdeg[i];
  const fadj = G.fadj;
  const ffill = G.foff; ffill.set(fdeg.subarray(0, nt));
  for (let i = 0; i < np; i++) { fadj[ffill[pairA[i]]++] = pairB[i]; fadj[ffill[pairB[i]]++] = pairA[i]; }
  const oriented = G.oriented, queue = G.queue, members = G.members;
  for (let s = 0; s < nt; s++) {
    if (oriented[s]) continue;
    let nm = 0;
    oriented[s] = 1;
    let qh = 0, qt = 0; queue[qt++] = s;
    while (qh < qt) {
      const f = queue[qh++]; members[nm++] = f;
      for (let j = fdeg[f]; j < fdeg[f + 1]; j++) {
        const g = fadj[j];
        if (oriented[g]) continue;
        oriented[g] = 1;
        if (fn[3 * f] * fn[3 * g] + fn[3 * f + 1] * fn[3 * g + 1] + fn[3 * f + 2] * fn[3 * g + 2] < 0) {
          fn[3 * g] = -fn[3 * g]; fn[3 * g + 1] = -fn[3 * g + 1]; fn[3 * g + 2] = -fn[3 * g + 2];
        }
        queue[qt++] = g;
      }
    }
    // Orient the whole surface outward. The mesh is closed except at the mouth/back, so the signed
    // volume of the component is the reliable test (a known outward winding gives a positive sum).
    let vol = 0;
    for (let mi = 0; mi < nm; mi++) {
      const f = members[mi];
      const a = 3 * tris[3 * f], b = 3 * tris[3 * f + 1], c = 3 * tris[3 * f + 2];
      const ax = verts[a], ay = verts[a + 1], az = verts[a + 2];
      const bx = verts[b], by = verts[b + 1], bz = verts[b + 2];
      const cx = verts[c], cy = verts[c + 1], cz = verts[c + 2];
      vol += ax * (by * cz - bz * cy) + ay * (bz * cx - bx * cz) + az * (bx * cy - by * cx);
    }
    if (vol < 0) for (let mi = 0; mi < nm; mi++) {
      const f = members[mi];
      fn[3 * f] = -fn[3 * f]; fn[3 * f + 1] = -fn[3 * f + 1]; fn[3 * f + 2] = -fn[3 * f + 2];
    }
  }
  // Classify faces by which side of the wall they are: normals pointing away from the horn axis are
  // the outer shell, normals pointing toward it are the bore. The bore is tinted darker.
  const innerFace = G.innerFace;
  for (let t = 0; t < nt; t++) {
    const a = 3 * tris[3 * t], b = 3 * tris[3 * t + 1], c = 3 * tris[3 * t + 2];
    const cx = (verts[a] + verts[b] + verts[c]) / 3, cy = (verts[a + 1] + verts[b + 1] + verts[c + 1]) / 3;
    const rr = Math.sqrt(cx * cx + cy * cy) || 1, rx = cx / rr, ry = cy / rr;
    const vrx = rX * rx, vry = uX * rx + uY * ry, vrz = fX * rx + fY * ry;
    // An outer face that points away from the camera cannot be seen; one that claims to is a bore face
    // whose winding was lost in decimation, and painting it as shell put white speckles in the bore.
    innerFace[t] = (fn[3 * t] * vrx + fn[3 * t + 1] * vry + fn[3 * t + 2] * vrz) < -0.12 || fn[3 * t + 2] < 0 ? 1 : 0;
  }
  const vdeg = G.vdeg;
  for (let i = 0; i < tris.length; i++) vdeg[tris[i] + 1] += 1;
  for (let i = 0; i < n; i++) vdeg[i + 1] += vdeg[i];
  const vadj = G.vadj;
  const vfill = G.voff; vfill.set(vdeg.subarray(0, n));
  for (let t = 0; t < nt; t++) {
    vadj[vfill[tris[3 * t]]++] = t;
    vadj[vfill[tris[3 * t + 1]]++] = t;
    vadj[vfill[tris[3 * t + 2]]++] = t;
  }
  const CREASE = Math.cos(40 * Math.PI / 180);
  const cn = G.cn;
  for (let t = 0; t < nt; t++) {
    const fx = fn[3 * t], fy = fn[3 * t + 1], fz = fn[3 * t + 2];
    for (let k = 0; k < 3; k++) {
      const vi = tris[3 * t + k];
      let sx = 0, syy = 0, sz = 0;
      for (let j = vdeg[vi]; j < vdeg[vi + 1]; j++) {
        const f = vadj[j];
        const gx = fn[3 * f], gy = fn[3 * f + 1], gz = fn[3 * f + 2];
        if (gx * fx + gy * fy + gz * fz >= CREASE) { sx += gx; syy += gy; sz += gz; }
      }
      const l = Math.sqrt(sx * sx + syy * syy + sz * sz) || 1;
      const o = t * 9 + k * 3;
      cn[o] = sx / l; cn[o + 1] = syy / l; cn[o + 2] = sz / l;
    }
  }

  // Orthographic fit with a small margin; the backing store is supersampled by the CSS downscale.
  const W = THUMB_W, H = THUMB_H;
  if (canvas.width !== W || canvas.height !== H) { canvas.width = W; canvas.height = H; }
  const s = 0.9 * Math.min(W / ((x1 - x0) || 1), H / ((y1 - y0) || 1));
  const ox = W / 2 - s * (x0 + x1) / 2, oy = H / 2 + s * (y0 + y1) / 2;

  const s0 = thumbScratch(W, H, ctx);
  const zbufO = s0.zbufO, zbufI = s0.zbufI, cls = s0.cls;
  const img = s0.img;
  const out = img.data;
  const sx = [0, 0, 0], syv = [0, 0, 0], szv = [0, 0, 0], sd = [0, 0, 0];
  const nx3 = [0, 0, 0], ny3 = [0, 0, 0], nz3 = [0, 0, 0];
  const A = [0, 0, 0, 0, 0, 0], B = [0, 0, 0, 0, 0, 0];   // z, nx, ny, nz, dz, tint along the left/right edge
  const tint = [0, 0, 0];                                 // 0 = bore, 1 = outer shell
  const lerp = (v, ia, ib, t) => v[ia] + (v[ib] - v[ia]) * t;
  const attrs = (dst, ia, ib, t) => {
    dst[0] = lerp(szv, ia, ib, t);
    dst[1] = lerp(nx3, ia, ib, t);
    dst[2] = lerp(ny3, ia, ib, t);
    dst[3] = lerp(nz3, ia, ib, t);
    dst[4] = lerp(sd, ia, ib, t);
    dst[5] = lerp(tint, ia, ib, t);
  };
  // view-space light: upper front-left key (toward the camera), thin rim on grazing normals
  const LX = -0.45, LY = 0.55, LZ = 0.70;

  for (let t = 0; t < nt; t++) {
    for (let k = 0; k < 3; k++) {
      const vi = tris[3 * t + k], o = t * 9 + k * 3;
      sx[k] = ox + s * P[3 * vi];
      syv[k] = oy - s * P[3 * vi + 1];
      szv[k] = P[3 * vi + 2];
      sd[k] = D[vi];
      nx3[k] = cn[o]; ny3[k] = cn[o + 1]; nz3[k] = cn[o + 2];
      // Bore or shell, as a smooth amount rather than a per-face switch, so the lip rolls from one to
      // the other. What the camera sees faces it, which settles any winding the mesh got wrong.
      const vx = verts[3 * vi], vy = verts[3 * vi + 1], rr = Math.sqrt(vx * vx + vy * vy) || 1;
      const out1 = (cn[o] * rX * vx + cn[o + 1] * (uX * vx + uY * vy) + cn[o + 2] * (fX * vx + fY * vy)) / rr;
      tint[k] = Math.max(0, Math.min(1, ((cn[o + 2] < 0 ? -out1 : out1) + 0.35) / 0.45));
    }
    // A sliver left by decimation has no usable normal; its neighbours already cover its pixels.
    if (Math.abs((sx[1] - sx[0]) * (syv[2] - syv[0]) - (sx[2] - sx[0]) * (syv[1] - syv[0])) < 0.5) continue;
    let i0 = 0, i1 = 1, i2 = 2;
    if (syv[i0] > syv[i1]) { const q = i0; i0 = i1; i1 = q; }
    if (syv[i1] > syv[i2]) { const q = i1; i1 = i2; i2 = q; }
    if (syv[i0] > syv[i1]) { const q = i0; i0 = i1; i1 = q; }
    if (syv[i2] - syv[i0] < 0.05) continue;
    const yA = Math.max(0, Math.ceil(syv[i0] - 0.5));
    const yB = Math.min(H - 1, Math.floor(syv[i2] - 0.5));
    if (yB < yA) continue;
    const dy02 = syv[i2] - syv[i0], dy01 = syv[i1] - syv[i0], dy12 = syv[i2] - syv[i1];
    for (let y = yA; y <= yB; y++) {
      const yc = y + 0.5;
      const t02 = (yc - syv[i0]) / dy02;
      const x02 = sx[i0] + (sx[i2] - sx[i0]) * t02;
      let xl, xr;
      if (yc < syv[i1]) {
        const t01 = dy01 > 1e-9 ? (yc - syv[i0]) / dy01 : 0;
        xl = sx[i0] + (sx[i1] - sx[i0]) * t01;
        attrs(A, i0, i1, t01); attrs(B, i0, i2, t02);
        xr = x02;
      } else {
        const t12 = dy12 > 1e-9 ? (yc - syv[i1]) / dy12 : 0;
        xl = sx[i1] + (sx[i2] - sx[i1]) * t12;
        attrs(A, i1, i2, t12); attrs(B, i0, i2, t02);
        xr = x02;
      }
      if (xl > xr) {
        let q = xl; xl = xr; xr = q;
        for (let m = 0; m < 6; m++) { q = A[m]; A[m] = B[m]; B[m] = q; }
      }
      const xA = Math.max(0, Math.ceil(xl - 0.5));
      const xB = Math.min(W - 1, Math.floor(xr - 0.5));
      if (xB < xA || xr - xl < 1e-6) continue;
      const inv = 1 / (xr - xl), row = y * W;
      for (let x = xA; x <= xB; x++) {
        const u = (x + 0.5 - xl) * inv;
        const z = A[0] + (B[0] - A[0]) * u;
        const idx = row + x;
        const inner = innerFace[t];
        // Outer shell always paints over the bore: the two wall layers are only millimetres apart
        // on these solved meshes, so a plain z-buffer speckles where decimation makes them cross.
        if (inner) {
          if (cls[idx] === 2 || z <= zbufI[idx]) continue;
          zbufI[idx] = z; cls[idx] = 1;
        } else {
          if (z <= zbufO[idx]) continue;
          zbufO[idx] = z; cls[idx] = 2;
        }
        let nx = A[1] + (B[1] - A[1]) * u;
        let ny = A[2] + (B[2] - A[2]) * u;
        let nz = A[3] + (B[3] - A[3]) * u;
        const nl = Math.sqrt(nx * nx + ny * ny + nz * nz) || 1;
        nx /= nl; ny /= nl; nz /= nl;
        if (nz < 0) { nx = -nx; ny = -ny; nz = -nz; }     // two-sided shading
        const diff = Math.max(0, nx * LX + ny * LY + nz * LZ);
        const grav = 1 - Math.min(1, Math.abs(nz));
        const rim = grav * grav * grav * Math.max(0, nx * 0.85 + ny * 0.35) * 0.45;
        const dz = A[4] + (B[4] - A[4]) * u;
        const dzc = dz < 0 ? 0 : dz > 1 ? 1 : dz;
        const throat = 0.34 + 0.66 * dzc;
        let lit = (0.30 + 0.84 * diff + rim) * throat;
        if (lit > 1.30) lit = 1.30;
        const o = idx * 4, w = A[5] + (B[5] - A[5]) * u;
        out[o] = Math.min(255, (116 + 98 * w) * lit + 12 * (1 - w));
        out[o + 1] = Math.min(255, (124 + 96 * w) * lit + 13 * (1 - w));
        out[o + 2] = Math.min(255, (132 + 95 * w) * lit + 14 * (1 - w));
        out[o + 3] = 255;
      }
    }
  }
  // Close single-pixel gaps between triangles with the average of what surrounds them.
  for (let y = 1; y < H - 1; y++) for (let x = 1; x < W - 1; x++) {
    const o = (y * W + x) * 4;
    if (out[o + 3]) continue;
    let k = 0, r = 0, g = 0, b = 0;
    for (const d of [-W - 1, -W, -W + 1, -1, 1, W - 1, W, W + 1]) {
      const j = o + 4 * d;
      if (out[j + 3] === 255) { k++; r += out[j]; g += out[j + 1]; b += out[j + 2]; }
    }
    if (k >= 6) { out[o] = r / k; out[o + 1] = g / k; out[o + 2] = b / k; out[o + 3] = 254; }
  }
  ctx.clearRect(0, 0, W, H);
  ctx.putImageData(img, 0, 0);

  // Crisp open edges and the mouth lip: the stored mesh is closed (outer shell + bore), so the lip
  // is a fold rather than an open boundary. Stroking it defines the mouth; the bore stays dark.
  const seam = 1.5e-3;
  const zspan = (z1m - z0m) || 1;
  const cosFold = Math.cos(65 * Math.PI / 180);
  ctx.beginPath();
  const addEdge = key => {
    const u = Math.floor(key / 4294967296), v = key - u * 4294967296;
    const ux0 = verts[3 * u], uy0 = verts[3 * u + 1], vx0 = verts[3 * v], vy0 = verts[3 * v + 1];
    if ((Math.abs(ux0) < seam && Math.abs(vx0) < seam) || (Math.abs(uy0) < seam && Math.abs(vy0) < seam)) return;
    const x0p = ox + s * P[3 * u], y0p = oy - s * P[3 * u + 1];
    const x1p = ox + s * P[3 * v], y1p = oy - s * P[3 * v + 1];
    const mx = Math.round((x0p + x1p) / 2), my = Math.round((y0p + y1p) / 2);
    if (mx < 0 || mx >= W || my < 0 || my >= H) return;
    const md = (P[3 * u + 2] + P[3 * v + 2]) / 2;
    const cover = Math.max(zbufO[my * W + mx], zbufI[my * W + mx]);
    if (cover > -Infinity && md + 4e-3 < cover) return;     // hidden behind the near wall
    ctx.moveTo(x0p, y0p); ctx.lineTo(x1p, y1p);
  };
  for (const key of edgeFirst.keys()) if (!pairedKey.has(key)) addEdge(key);
  for (let i = 0; i < np; i++) {
    const key = pairKey[i];
    const u = Math.floor(key / 4294967296), v = key - u * 4294967296;
    if (verts[3 * u + 2] > z1m - 0.02 * zspan && verts[3 * v + 2] > z1m - 0.02 * zspan) {
      const f = pairA[i], g = pairB[i];
      if (fn[3 * f] * fn[3 * g] + fn[3 * f + 1] * fn[3 * g + 1] + fn[3 * f + 2] * fn[3 * g + 2] < cosFold) addEdge(key);
    }
  }
  ctx.strokeStyle = "rgba(24,30,36,0.50)";
  ctx.lineWidth = 1.1;
  ctx.lineJoin = "round";
  ctx.stroke();

  thumbCachePut(cacheKey, canvas);

  const ms = (typeof performance !== "undefined" ? performance.now() : Date.now()) - t0;
  _thumbPerf.count += 1; _thumbPerf.totalMs += ms; _thumbPerf.maxMs = Math.max(_thumbPerf.maxMs, ms);
  _thumbPerf.lastMs = ms;
  canvas.dataset.ms = ms.toFixed(1);
  return true;
}

function wireCards(right, q, revision) {
  const gen = q.get("gen");
  warmThumbs();
  const load = async cv => {
    if (cv.dataset.done) return;
    cv.dataset.done = "1";
    const key = cv.dataset.thumb;
    const cacheKey = `${gen || revision || ""}|${key}`;
    try {
      let m = _meshCache.get(cacheKey);
      if (!m) {
        const u = new URLSearchParams({key, tris: "1400"}); if (gen) u.set("gen", gen);
        m = await api("/api/explorer/mesh?" + u.toString());
        if (_meshCache.size >= THUMB_CACHE_MAX) _meshCache.delete(_meshCache.keys().next().value);
        _meshCache.set(cacheKey, m);
      }
      if (!cv.isConnected) return;
      let ok = false;
      try { ok = paintHorn(cv, m, cacheKey); } catch { ok = false; }
      if (!ok) cv.replaceWith(Object.assign(document.createElement("div"), {className: "ex-thumb ex-nothumb", textContent: "no picture"}));
    } catch (e) { if (cv.isConnected) cv.replaceWith(Object.assign(document.createElement("div"), {className: "ex-thumb ex-nothumb", textContent: meshFailureLabel(e), title: e.message || "Mesh request failed"})); }
  };
  const io = "IntersectionObserver" in window ? new IntersectionObserver(es => es.forEach(e => {
    if (e.isIntersecting) { io.unobserve(e.target); load(e.target); }
  }), {rootMargin: "200px"}) : null;
  for (const cv of right.querySelectorAll("canvas[data-thumb]")) io ? io.observe(cv) : load(cv);
  for (const card of right.querySelectorAll(".ex-card")) {
    card.addEventListener("click", ev => { if (!ev.target.closest("a,input,label")) location.hash = card.dataset.href; });
    card.addEventListener("keydown", ev => { if (ev.key === "Enter" && ev.target === card) location.hash = card.dataset.href; });
  }
}

// Guided start: three plain questions -> the same normalized query everyone else uses.
const G_SIZE = {small: ["Small", "fits 30 × 20 cm", {w_max: "300", h_max: "200"}],
                compact: ["Compact", "fits 50 × 30 cm", {w_max: "500", h_max: "300"}],
                medium: ["Medium", "fits 60 × 40 cm", {w_max: "600", h_max: "400"}],
                any: ["Any size", "", {}]};
const G_COV = {wide: ["Wide", "about 90° × 60°", {h_lo: "80", h_hi: "100", v_lo: "50", v_hi: "70"}],
               std: ["Standard", "about 90° × 50°", {h_lo: "80", h_hi: "100", v_lo: "40", v_hi: "60"}],
               narrow: ["Narrow", "about 60° × 40°", {h_lo: "50", h_hi: "70", v_lo: "30", v_hi: "50"}],
               any: ["Not important", "", {}]};
const G_GOAL = {even: ["Even coverage", "the beam stays inside the range across the band"],
                small: ["Smallest box", "as little volume as possible"],
                load: ["Strong low end", "the driver is well loaded from low frequencies"],
                narrowing: ["Gentle narrowing", "directivity rises smoothly with frequency"]};

function guidedQuery(size, cov, goal) {
  const p = new URLSearchParams();
  for (const [k, v] of Object.entries(G_SIZE[size][2])) p.set(k, v);
  const hasCov = cov !== "any";
  if (hasCov || goal === "narrowing") { p.set("band_lo", goal === "narrowing" ? "700" : "1000"); p.set("band_hi", "8000"); }
  if (hasCov) {
    for (const [k, v] of Object.entries(G_COV[cov][2])) p.set(k, v);
    p.set("width_basis", "main_lobe"); p.set("max_outside_db", "-6");
  }
  const prefs = [];
  if (hasCov) prefs.push(goal === "even" ? "corridor_wfrac:1:0.05:2" : "corridor_wfrac:1:0.1:1");
  if (goal === "even" && hasCov) prefs.push("corridor_mean_dev:0:5:1");
  if (goal === "small") prefs.push("box_volume_l:5:5:2");
  if (goal === "load") prefs.push("loading_onset_hz:500:200:2");
  if (goal === "narrowing") prefs.push("di_band_slope_db_per_dec:3:1:2:target", "outside_peak_db:-6:3:1");
  if (!prefs.length) prefs.push("box_volume_l:5:5:1");
  p.set("rank", "pref");
  for (const x of prefs) p.append("pref", x);
  p.set("view", "cards");
  return p;
}

function guidedHtml() {
  const group = (name, title, opts, def) => `<fieldset class="ex-guide-q"><legend>${title}</legend>${Object.entries(opts).map(([k, [lab, sub]]) =>
    `<label class="ex-chip"><input type="radio" name="${name}" value="${k}"${k === def ? " checked" : ""}><span><b>${esc(lab)}</b>${sub ? `<br><small>${esc(sub)}</small>` : ""}</span></label>`).join("")}</fieldset>`;
  return `<section class="card ex-guide" aria-label="guided search">
    <h3 style="margin:.1em 0 .4em">What are you looking for?</h3>
    <form id="ex-guide-form">
      ${group("g_size", "1 · How big may it be?", G_SIZE, "compact")}
      ${group("g_cov", "2 · How wide should the sound spread?", G_COV, "std")}
      ${group("g_goal", "3 · What matters most?", G_GOAL, "even")}
      <p><button class="btn" type="submit"><b>Show me horns</b></button>
        <span class="ex-help">Searches every horn already solved, by any method. Nothing is simulated.</span></p>
    </form></section>`;
}
