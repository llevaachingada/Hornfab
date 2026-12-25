// horn_picker.js — one way to say "this horn" on every speaker page: one line when a horn is picked, a search window
// when it is not. The window lists any solved horn (GET /api/hw/horns): the starred ones, then the steadiest, or
// whatever is typed. Every number is the server's; a value that was not solved is a dash with its reason on hover.
import { holdPlaneHtml } from "./beam.js";
import { mark } from "./jump.js";

const esc = s => String(s ?? "").replace(/[&<>"']/g, c => ({ "&": "&amp;", "<": "&lt;", ">": "&gt;", '"': "&quot;", "'": "&#39;" }[c]));
const num = v => typeof v === "number" && Number.isFinite(v);
const HINT = "Try part of a run or brief name, a run id, the first 4+ characters of a design code, or FAV-009.";

/** A horn's own page. */
export const hornHref = (key, gen = "") => `#/explorer?${new URLSearchParams(gen ? { horn: key, gen } : { horn: key })}`;
/** Its run and code, as the speaker routes ask for them. A run in a subfolder is written with "~" in the app's addresses. */
export const hornParts = key => {
  const m = /^runs\/(.+)\/designs\/([0-9a-f]+)$/.exec(String(key || ""));
  return m ? { run: m[1].replaceAll("/", "~"), design: m[2] } : { run: "", design: "" };
};
/** Why a page that asks for "this run's folder" cannot use a horn. Runs inside another folder are not opened there. */
export const nestedWhy = r => hornParts(r.key).run.includes("~") ? "its run is inside another folder, which this page can't open" : "";
const sizeText = d => d?.length === 3 ? d.map(v => Math.round(v)).join(" × ") : "–";
const day = key => /\/(\d{4})(\d\d)(\d\d)T/.exec(key || "")?.slice(1).join("-") || "";
const swingText = v => num(v) ? `${v.toFixed(1)} dB` : "–";
const kind = r => ({ verify: "verified", screen: "screened" })[r.tier] || r.tier || "";

/** The window's rows. `why(row)` is the reason a horn cannot be used on this page, or "". */
export function hornRowsHtml(data, text, { why = () => "", current = "" } = {}) {
  if (!data) return "";
  const q = data.query || "";
  const row = r => {
    const no = why(r);
    return `<div class="hpk-row${no ? " off" : ""}${r.key === current ? " is-current" : ""}" role="option" aria-selected="false" data-key="${esc(r.key)}"${no ? ` aria-disabled="true" title="${esc(no)}"` : ""}>
      <span class="hpk-name"><b>${mark(r.name || r.design_hash, q)}</b> <span class="mono">${mark(r.design_hash, q)}</span><small>${r.favorite ? `★ ${mark(r.favorite, q)} · ` : ""}${esc([r.family, day(r.key), kind(r)].filter(Boolean).join(" · "))}${no ? ` · <span class="warn-text">${esc(no)}</span>` : ""}</small></span>
      <span class="hpk-n">${sizeText(r.dims_mm)}</span><span>${holdPlaneHtml(r.home, "h", { letter: false })}</span><span>${holdPlaneHtml(r.home, "v", { letter: false })}</span>
      <span class="hpk-n" title="${num(r.load_swing_db) ? "Largest fall of throat resistance after a peak, 700 Hz to 8 kHz" : "No throat load stored for this solve"}">${swingText(r.load_swing_db)}</span></div>`;
  };
  const groups = data.groups.map(g => `<div role="group" aria-label="${esc(g.label)}"><div class="jump-label">${esc(g.label)}${g.total > g.rows.length ? ` <span>${g.rows.length} of ${g.total}</span>` : ""}</div>${g.rows.map(row).join("")}</div>`).join("");
  const missing = (data.unavailable || []).map(u => `${u.label} (${u.reason})`);
  return (groups || `<p class="jump-note">${q.length === 1 ? "Type one more character." : `No solved horn matches “${esc(String(text || "").trim())}”. ${HINT}`}</p>`)
    + (missing.length ? `<p class="jump-note warn-text">Not searched: ${esc(missing.join("; "))}</p>` : "");
}

/** The line a page shows for the horn it is on. `lost` is what was asked for when the index does not hold it. */
export function pickedHtml(r, { gen = "", lost = "", loading = false } = {}) {
  const change = `<button type="button" class="btn btn-sm${r || loading ? "" : " primary"}" data-pick-horn>${r ? "Change horn" : "Pick a horn"}</button>`;
  if (loading) return `<div class="horn-strip" role="status"><span class="muted">Looking up the horn…</span>${change}</div>`;
  if (!r) return `<div class="horn-strip" role="status"><span class="${lost ? "warn-text" : "muted"}">${lost ? esc(lost) : "No horn picked yet."}</span>${change}</div>`;
  return `<div class="horn-strip"><span class="hs-name"><a href="${esc(hornHref(r.key, gen))}" title="Open this horn's page"><b>${esc(r.name || r.family || "horn")}</b></a> <span class="mono">${esc(r.design_hash)}</span></span>
    <span class="hs-fact" title="Width × height × depth">${sizeText(r.dims_mm)}${r.dims_mm?.length === 3 ? " mm" : ""}</span>${holdPlaneHtml(r.home, "h")}${holdPlaneHtml(r.home, "v")}
    ${num(r.load_swing_db) ? `<span class="hs-fact" title="Largest fall of throat resistance after a peak, 700 Hz to 8 kHz">load swing ${swingText(r.load_swing_db)}</span>` : ""}
    <span class="pill" title="${r.tier === "verify" ? "Solved at verification fidelity" : "Solved once at screening fidelity: quick and coarser"}">${esc(kind(r))}</span>${change}</div>`;
}

async function getJson(url) {
  const r = await fetch(url), body = await r.json().catch(() => ({}));
  if (!r.ok || body.error) throw new Error(body.error || `HTTP ${r.status}`);
  return body;
}

/** Open the search window. One dialog for the life of the page; picking or closing hands focus back. */
export function openHornPicker({ gen = "", current = "", why = () => "", onPick }) {
  document.getElementById("horn-picker")?.remove();
  const box = document.createElement("dialog"), back = document.activeElement;
  box.id = "horn-picker"; box.className = "finder"; box.setAttribute("aria-label", "Pick a horn");
  box.innerHTML = `<input type="text" class="finder-q" placeholder="Find a horn by name, brief, code or favorite" autocomplete="off" spellcheck="false" role="combobox" aria-expanded="true" aria-controls="hpk-list" aria-label="Find a horn">
    <div class="hpk-row hpk-head" aria-hidden="true"><span>Horn</span><span class="hpk-n">W × H × D, mm</span><span>Horizontal</span><span>Vertical</span><span class="hpk-n">Load swing</span></div>
    <div id="hpk-list" class="finder-list" role="listbox" aria-label="Solved horns"></div>
    <div class="jump-foot"><span data-state role="status"></span><span><kbd>↑</kbd> <kbd>↓</kbd> move <kbd>Enter</kbd> pick <kbd>Esc</kbd> close</span></div>`;
  document.body.append(box);
  const input = box.querySelector("input"), list = box.querySelector("#hpk-list"), state = box.querySelector("[data-state]");
  let data = null, seq = 0, timer = null, at = 0;
  const options = () => [...list.querySelectorAll('[role="option"]:not([aria-disabled])')];
  const select = i => {
    const all = options(); if (!all.length) return;
    at = (i + all.length) % all.length;
    all.forEach((a, k) => { a.setAttribute("aria-selected", String(k === at)); if (k === at) a.id = "hpk-on"; else a.removeAttribute("id"); });
    input.setAttribute("aria-activedescendant", "hpk-on");
    all[at].scrollIntoView({ block: "nearest" });
  };
  const search = async () => {
    const mine = ++seq, q = input.value.trim();
    state.textContent = "Searching…";
    try {
      const got = await getJson(`/api/hw/horns?${new URLSearchParams(gen ? { q, gen } : { q })}`);
      if (mine !== seq) return;                                 // a later keystroke already asked again
      data = got; state.textContent = ""; list.innerHTML = hornRowsHtml(data, q, { why, current }); select(0);
    } catch (e) { if (mine === seq) { state.textContent = ""; list.innerHTML = `<p class="jump-note warn-text">${esc(e.message)}</p>`; } }
  };
  const pick = el => {
    const r = el && data?.groups.flatMap(g => g.rows).find(x => x.key === el.dataset.key);
    if (r && !why(r)) { box.close(); onPick(r); }
  };
  input.addEventListener("input", () => { clearTimeout(timer); timer = setTimeout(search, 140); });
  input.addEventListener("keydown", e => {
    if (e.key === "ArrowDown" || e.key === "ArrowUp") { e.preventDefault(); select(at + (e.key === "ArrowDown" ? 1 : -1)); }
    if (e.key === "Enter") { e.preventDefault(); pick(options()[at]); }
  });
  list.addEventListener("click", e => pick(e.target.closest('[role="option"]')));
  box.addEventListener("click", e => { if (e.target === box) box.close(); });
  const gone = () => box.close();
  window.addEventListener("hashchange", gone);
  box.addEventListener("close", () => { clearTimeout(timer); seq++; window.removeEventListener("hashchange", gone); box.remove(); if (back?.isConnected) back.focus(); });
  box.showModal(); input.focus(); search();
}

/** A page's horn line. `horn` is a key or a design code; `onPick(row)` runs when another horn is chosen.
 *  Resolves to `{ row, set }` once the horn is known, or known to be missing. */
export async function mountHornPicker(host, { horn = "", gen = "", why, onPick = () => {} } = {}) {
  const api = { row: null, set: null };
  const paint = opts => {
    host.innerHTML = pickedHtml(api.row, { gen, ...opts });
    host.querySelector("[data-pick-horn]").addEventListener("click", () => openHornPicker({ gen, current: api.row?.key, why, onPick: r => { api.set(r); onPick(r); } }));
  };
  api.set = row => { api.row = row; paint(); host.querySelector("[data-pick-horn]")?.focus(); };
  paint({ loading: !!horn });
  if (horn) {
    try { api.row = (await getJson(`/api/hw/horns?${new URLSearchParams(gen ? { horn, gen } : { horn })}`)).horn; paint(); }
    catch (e) { paint({ lost: `${horn.split("/").pop()}: ${e.message.replace(/^not found: /, "")}` }); }
  }
  return api;
}
