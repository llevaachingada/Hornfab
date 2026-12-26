// "Open in Boundary Lab": the button and the line under it that says what came back. Same two pieces on the run page and
// the horn page. The line asks the server only while it is on screen, and only once a horn has been sent or solved there.

const esc = s => String(s).replace(/[&<>"']/g, c => ({ "&": "&amp;", "<": "&lt;", ">": "&gt;", '"': "&quot;", "'": "&#39;" }[c]));
const notes = new Map();                                   // "run|horn" -> the last thing the button said
const keyOf = el => `${el.dataset.blRun}|${el.dataset.blHorn}`;
const at = (run, horn) => `data-bl-run="${esc(run)}" data-bl-horn="${esc(horn)}"`;

export const blButtonHtml = (run, horn) => `<button type="button" class="btn-sm" data-bl-send ${at(run, horn)}
      title="Draw this exact horn in Boundary Lab. Change it and solve it there; the score comes back here">Open in Boundary Lab</button>`;

export const blLineHtml = (run, horn) => `<div class="bl-line" data-bl-line ${at(run, horn)} role="status" hidden></div>`;

const deg = x => (x == null ? "not measured" : `${x.toFixed(0)}°`);

/** One solve that came back, in a sentence. A score is only set against the stored one when both saw the same test. */
export function resultHtml(r) {
  const was = (r.fair ? r.parent.same_points : null) ?? r.parent.score, gap = r.score == null || was == null ? null : r.score - was;
  const against = gap == null ? "" : !r.fair ? `, not the same test as the stored ${was.toFixed(2)}`
    : Math.abs(gap) < 0.005 ? ", same as the stored horn" : `, ${Math.abs(gap).toFixed(2)} ${gap < 0 ? "better" : "worse"} than the stored ${was.toFixed(2)}`;
  const what = `${r.edited ? "Your changed version" : "This horn"}${r.alone ? "" : ", with the other parts around it"}`;
  const said = (r.score == null ? esc(r.refused || "No score.") : `<b>${r.score.toFixed(2)}</b>${against}.`)
    + (r.width_deg ? ` ${deg(r.width_deg[0])} wide, ${deg(r.width_deg[1])} high.` : "");
  return `<li><span>${what}: ${said}</span> <a href="#/run/${encodeURIComponent(r.run)}">Open it →</a>${
    r.notes?.length ? `<small>${r.notes.map(esc).join(" ")}</small>` : ""}</li>`;
}

export function lineHtml(state, run, horn, note = "") {
  const mine = state.results.filter(r => r.parent.run === run && r.parent.design === horn).slice(-4).reverse();
  if (!note && !mine.length) return "";
  return `<b>Boundary Lab</b> <span class="${state.open ? "ok" : "muted"}">${state.open ? "open" : "closed"}</span>${
    note ? ` <span>${esc(note)}</span>` : ""}${mine.length ? `<ul>${mine.map(resultHtml).join("")}</ul>` : ""}`;
}

async function refresh() {
  const lines = [...document.querySelectorAll("[data-bl-line]")];
  if (!lines.length || document.hidden) return;
  let state;
  try { state = await (await fetch("/api/boundary-lab")).json(); } catch { return; }
  if (!state?.results) return;
  for (const line of lines) {
    const html = lineHtml(state, line.dataset.blRun, line.dataset.blHorn, notes.get(keyOf(line)));
    if (line.dataset.drawn !== html) { line.innerHTML = html; line.dataset.drawn = html; }
    line.hidden = !html;
  }
}

async function send(button) {
  const say = text => { notes.set(keyOf(button), text); refresh(); };
  button.disabled = true;
  try {
    const r = await fetch("/api/boundary-lab/send", { method: "POST", headers: { "Content-Type": "application/json" },
      body: JSON.stringify({ run: button.dataset.blRun, design: button.dataset.blHorn }) });
    const j = await r.json();
    say(j.note || j.error || `error ${r.status}`);
  } catch { say("The HornFab app did not answer. Is it still running?"); }
  button.disabled = false;
}

if (typeof document !== "undefined" && document.addEventListener && typeof addEventListener === "function") {
  document.addEventListener("click", e => { const b = e.target.closest?.("[data-bl-send]"); if (b) send(b); });
  addEventListener("hashchange", () => setTimeout(refresh, 600));
  setTimeout(refresh, 900).unref?.();                      // unref exists only outside a browser: tests must be able to end
  setInterval(refresh, 2000).unref?.();
}
