// favorites.js — the owner's stars (docs/favorites/FAVORITES.yaml), the same on a run's page and on a horn's own page.
//
// A star belongs to one horn. A run's page shows its best design, so a star on another horn of that run is named as
// such and never reads as a star on the one shown. Every write goes through POST /api/favorites, which needs a note.
import { hornLink } from "./run_page.js";

const esc = s => String(s ?? "").replace(/[&<>"']/g, c => ({"&": "&amp;", "<": "&lt;", ">": "&gt;", '"': "&quot;", "'": "&#39;"}[c]));

/** Pure: this run's active stars, split by the horn they name. `mine` is the star on the horn shown (or an entry that
 *  names only the run); `others` are stars on other horns of the run, which the horn shown does not own. */
export function favoritesOfRun(favs, runId, bestHash) {
  const list = (favs && Array.isArray(favs.favorites) && favs.favorites) || [], byId = id => list.find(f => f.id === id);
  const all = [...((favs && favs.by_run && favs.by_run[runId]) || []), bestHash && favs && favs.by_hash && favs.by_hash[bestHash]].filter(Boolean).map(byId).filter(Boolean);
  const here = [...new Set(all)], mine = here.find(f => bestHash && f.design_hash === bestHash) || here.find(f => !f.design_hash) || null;
  return { mine, others: here.filter(f => f !== mine && f.design_hash) };
}

/** Fill `slot` with the star of one horn and wire its form. `picked` says the horn is not simply the run's best score,
 *  so the entry must name it. */
export async function wireFavoriteStar(slot, runId, hash, { picked = false } = {}) {
  if (!slot) return;
  let favs;
  try {
    const r = await fetch("/api/favorites");
    if (!r.ok) throw new Error(String(r.status));
    favs = await r.json();
  } catch (e) { if (slot.isConnected) slot.innerHTML = `<span class="muted" style="font-size:0.78rem">favorites unavailable: ${esc(e.message)}</span>`; return; }
  if (!slot.isConnected) return;
  const { mine, others } = favoritesOfRun(favs, runId, hash), fav = picked && mine && !mine.design_hash ? null : mine;
  const also = others.map(f => `<a class="fav-other" href="${esc(hornLink(runId, f.design_hash))}" title="${esc(f.title || "")} — ${esc(f.owner_note || "")}">★ ${esc(f.id)} is another horn of this run (${esc(String(f.design_hash).slice(0, 12))}) →</a>`).join("");
  const err = favs.error ? `<div class="warn-text" style="font-size:0.78rem">FAVORITES.yaml: ${esc(favs.error)}</div>` : "";
  if (fav) {
    slot.innerHTML = `${err}<div class="fav-row">
        <span class="fav-badge on" title="Starred in ${esc(favs.path)}">★ ${esc(fav.id)}</span>
        <span class="fav-title">${esc(fav.title || "")}</span>
        <button class="btn-sm" id="fav-unstar" title="Retires the entry (status: retired); the registry never deletes">Un-star…</button>${also}
      </div>
      ${fav.owner_note ? `<blockquote class="fav-note">${esc(fav.owner_note)}</blockquote>` : ""}
      <div class="fav-form" id="fav-form" hidden>
        <label for="fav-note-in">Why remove the star? (saved as <code>retired_note</code>)</label>
        <textarea id="fav-note-in" rows="2"></textarea>
        <div class="fav-actions"><button class="btn-sm primary" id="fav-save">Retire ${esc(fav.id)}</button>
          <button class="btn-sm" id="fav-cancel">Cancel</button><span class="hint" id="fav-msg" role="status"></span></div>
      </div>`;
  } else {
    slot.innerHTML = `${err}<div class="fav-row">
        <button class="fav-badge" id="fav-star" title="Add ${picked ? "this horn" : "this run's best design"} to ${esc(favs.path)}">☆ Star this horn</button>${also}
      </div>
      <div class="fav-form" id="fav-form" hidden>
        <label for="fav-note-in">Owner note — why this horn? (saved as <code>owner_note</code>)</label>
        <textarea id="fav-note-in" rows="3" placeholder="e.g. best directivity plots I've seen; H and V clearly distinct"></textarea>
        <label for="fav-title-in">Title (optional)</label>
        <input id="fav-title-in" type="text" placeholder="defaults to config name + design hash">
        <div class="fav-actions"><button class="btn-sm primary" id="fav-save">Star ${esc(hash || "best design")}</button>
          <button class="btn-sm" id="fav-cancel">Cancel</button><span class="hint" id="fav-msg" role="status"></span></div>
      </div>`;
  }
  const form = slot.querySelector("#fav-form");
  slot.querySelector(fav ? "#fav-unstar" : "#fav-star").addEventListener("click", () => { form.hidden = false; slot.querySelector("#fav-note-in").focus(); });
  slot.querySelector("#fav-cancel").addEventListener("click", () => { form.hidden = true; });
  slot.querySelector("#fav-save").addEventListener("click", async () => {
    const msg = slot.querySelector("#fav-msg"), note = slot.querySelector("#fav-note-in").value.trim();
    if (!note) { msg.textContent = "A note is required."; return; }
    msg.textContent = "Saving…";
    const body = fav ? { action: "retire", id: fav.id, note }
      : { action: "star", run_id: runId, owner_note: note, title: slot.querySelector("#fav-title-in")?.value.trim() || "", ...(picked ? { design_hash: hash } : {}) };
    let r;
    try {
      const sent = await fetch("/api/favorites", { method: "POST", headers: { "Content-Type": "application/json" }, body: JSON.stringify(body) });
      r = await sent.json();
    } catch { r = { error: "The server did not answer. Nothing was saved." }; }
    if (r?.ok) wireFavoriteStar(slot, runId, hash, { picked });
    else msg.textContent = r?.error || "Save failed.";
  });
}
