// tray.js — the horns picked for comparison. Pick on any page (Explorer, a run, a horn), compare in one place.
//
// One list for the whole app, kept in this browser so a reload or a second tab keeps it. Any control that carries
// `data-tray-key` toggles its horn; the bar at the foot of the page always shows what is picked. Each horn keeps its
// colour slot until it leaves, so removing one never repaints the others.
const KEY = "hornlab.tray", CHANGED = "hornlab:tray";
export const TRAY_MAX = 6;
/** One colour per horn, in the palette's validated order. */
export const TRAY_COLORS = ["--cat-1", "--cat-2", "--cat-3", "--cat-4", "--cat-5", "--cat-7"];

const esc = s => String(s ?? "").replace(/[&<>"']/g, c => ({"&": "&amp;", "<": "&lt;", ">": "&gt;", '"': "&quot;", "'": "&#39;"}[c]));
let memory = [];                                     // used when the browser blocks storage

export function trayItems() {
  let raw = memory;
  try { const s = localStorage.getItem(KEY); raw = s == null ? memory : JSON.parse(s); } catch { /* blocked or damaged: this tab's own list */ }
  return Array.isArray(raw) ? raw.filter(x => x && typeof x.key === "string" && x.key).slice(0, TRAY_MAX) : [];
}

function save(items) {
  memory = items;
  try { localStorage.setItem(KEY, JSON.stringify(items)); } catch { /* storage blocked: the list lives as long as this tab */ }
  if (typeof document !== "undefined") document.dispatchEvent(new CustomEvent(CHANGED));
}

/** A horn's short name when its page did not give one: the end of its key is its design hash. */
export const hornName = key => String(key).split("/").pop();
export const trayHas = key => trayItems().some(x => x.key === key);

const freeSlot = used => TRAY_COLORS.findIndex((_, i) => !used.has(i));

/** Add a horn. Returns "" when it is in the list afterwards, else the reason it is not. */
export function trayAdd(key, label = "") {
  const items = trayItems();
  if (!key || items.some(x => x.key === key)) return "";
  if (items.length >= TRAY_MAX) return `Compare holds ${TRAY_MAX} horns. Remove one first.`;
  save([...items, { key, label: label || hornName(key), slot: freeSlot(new Set(items.map(x => x.slot))) }]);
  return "";
}
export function trayRemove(key) { save(trayItems().filter(x => x.key !== key)); }
export function trayClear() { save([]); }

/** Colour slot per key: the tray's own where it has one, else the first free. Never the same colour twice. */
export function slotsFor(keys) {
  const mine = new Map(trayItems().map(x => [x.key, x.slot])), out = new Map(), used = new Set();
  for (const k of keys) { const s = mine.get(k); if (TRAY_COLORS[s] && !used.has(s)) { out.set(k, s); used.add(s); } }
  for (const k of keys) if (!out.has(k)) { const s = freeSlot(used); out.set(k, s < 0 ? 0 : s); used.add(s); }
  return out;
}

/** The page that shows these horns side by side. The horns are in the address, so it can be bookmarked or sent. */
export function compareHref(keys = trayItems().map(x => x.key), gen = "") {
  const p = new URLSearchParams(keys.map(k => ["cmp", k]));
  if (gen) p.set("gen", gen);
  return "#/explorer?" + p;
}

/** A toggle for one horn. `small` is the bare + used in dense tables. */
export function trayButtonHtml(key, label = "", { small = false } = {}) {
  const on = trayHas(key);
  return `<button type="button" class="tray-btn${small ? " tray-sm" : " btn-sm"}" data-tray-key="${esc(key)}" data-tray-label="${esc(label)}"${small ? ` data-tray-small` : ""} aria-pressed="${on}" title="${on ? "Remove from Compare" : "Add to Compare"}" aria-label="${esc(`Compare ${label || hornName(key)}`)}">${btnText(on, small)}</button>`;
}
const btnText = (on, small) => small ? (on ? "✓" : "+") : on ? "✓ In Compare" : "+ Compare";

/** The bar's content. "" when nothing is picked, or on the comparison itself, which already lists its horns. */
export function dockHtml(items = trayItems(), hash = "") {
  if (!items.length || /[?&]cmp=/.test(hash)) return "";
  return `<b>Compare</b>${items.map(x => `<span class="tray-chip"><i style="background:var(${TRAY_COLORS[x.slot] || TRAY_COLORS[0]})"></i><a href="#/explorer?horn=${encodeURIComponent(x.key)}" title="${esc(x.key)}">${esc(x.label)}</a><button type="button" data-untray="${esc(x.key)}" aria-label="Remove ${esc(x.label)} from Compare">×</button></span>`).join("")}
    ${items.length > 1 ? `<a class="btn btn-sm primary" href="${esc(compareHref(items.map(x => x.key)))}">Compare ${items.length} horns →</a>` : `<span class="muted">Pick another to compare</span>`}
    <button type="button" class="btn-sm" data-tray-clear>Clear</button><span class="muted" role="status" data-tray-note></span>`;
}

/** Wire the bar once for the life of the app: one listener serves every page's toggles. */
export function mountTrayDock(host) {
  if (!host || host._tray) return;
  host._tray = true;
  let note = "";
  const paint = () => {
    host.innerHTML = dockHtml(trayItems(), location.hash);
    host.hidden = !host.innerHTML;
    if (note && !host.hidden) host.querySelector("[data-tray-note]").textContent = note;
    note = "";
    const picked = new Set(trayItems().map(x => x.key));
    for (const el of document.querySelectorAll("[data-tray-key]")) {
      const on = picked.has(el.dataset.trayKey);
      if (el.type === "checkbox") el.checked = on;
      else { el.setAttribute("aria-pressed", String(on)); el.textContent = btnText(on, "traySmall" in el.dataset); el.title = on ? "Remove from Compare" : "Add to Compare"; }
      el.closest("[data-tray-card]")?.classList.toggle("ex-picked", on);
    }
  };
  document.addEventListener("click", ev => {
    const t = ev.target.closest?.("[data-tray-key], [data-untray], [data-tray-clear]");
    if (!t) return;
    if ("trayClear" in t.dataset) { trayClear(); return; }
    if (t.dataset.untray) { trayRemove(t.dataset.untray); return; }
    const key = t.dataset.trayKey;
    if (trayHas(key)) trayRemove(key);
    else { note = trayAdd(key, t.dataset.trayLabel); if (note) paint(); }
  });
  document.addEventListener(CHANGED, paint);
  window.addEventListener("storage", ev => { if (ev.key === KEY) paint(); });
  window.addEventListener("hashchange", paint);
  paint();
}
