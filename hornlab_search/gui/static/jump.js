// The search box over the whole app (Ctrl+K or "/"): pages from the menu itself, everything else from /api/jump.
const esc = s => String(s ?? "").replace(/[&<>"']/g, c => ({ "&": "&amp;", "<": "&lt;", ">": "&gt;", '"': "&quot;", "'": "&#39;" }[c]));
const HINT = "Part of a run name, a run id, the first 4+ characters of a design code, or FAV-009.";

/** Menu links whose name, group or description holds every typed word; those that start with it come first. */
export function matchPages(pages, text) {
  const q = String(text || "").trim().toLowerCase();
  const words = q.split(/\s+/).filter(Boolean);
  return pages.filter(p => words.every(w => `${p.title} ${p.group} ${p.sub}`.toLowerCase().includes(w)))
    .sort((a, b) => b.title.toLowerCase().startsWith(q) - a.title.toLowerCase().startsWith(q));
}

/** Escaped text with the typed words marked. */
export function mark(text, query) {
  const words = String(query || "").trim().split(/\s+/).filter(w => w.length > 1)
    .map(w => w.replace(/[.*+?^${}()|[\]\\]/g, "\\$&"));
  if (!words.length) return esc(text);
  return String(text).split(new RegExp(`(${words.join("|")})`, "ig"))
    .map((part, i) => i % 2 ? `<mark>${esc(part)}</mark>` : esc(part)).join("");
}

/** The result list: one flat run of options under group headings. `data` is /api/jump, null while it loads. */
export function resultsHtml(pages, data, text) {
  const q = String(text || "").trim();
  const row = (it, query) => `<a class="jump-row${it.href ? "" : " off"}" role="option" aria-selected="false"${
    it.href ? ` href="${esc(it.href)}"` : ' aria-disabled="true"'}><span class="jump-title">${mark(it.title, query)}</span><span class="jump-sub">${
    it.badge ? `<span class="jump-badge">${esc(it.badge)}</span>` : ""}${mark(it.sub || "", query)}</span></a>`;
  const group = (label, total, items, query) => `<div class="jump-group" role="group" aria-label="${esc(label)}"><div class="jump-label">${esc(label)}${
    total > items.length ? ` <span>${items.length} of ${total}, newest first</span>` : ""}</div>${items.map(it => row(it, query)).join("")}</div>`;
  const parts = [];
  if (pages.length) parts.push(group("Pages", pages.length, q ? pages.slice(0, 6) : [], q));
  for (const g of (data && data.groups) || []) parts.push(group(g.label, g.total, g.items, data.query));
  const shown = parts.filter(h => h.includes("jump-row"));
  const missing = ((data && data.unavailable) || []).map(u => `${u.label} (${u.reason})`);
  return (shown.join("") || (data ? `<p class="jump-note">Nothing matches “${esc(q)}”. ${HINT}</p>` : ""))
    + (missing.length ? `<p class="jump-note warn-text">Not searched: ${esc(missing.join("; "))}</p>` : "");
}

/** Wire the box: the menu button, Ctrl+K and "/". One dialog for the life of the page. */
export function mountJump({ api }) {
  const open = document.getElementById("btn-jump");
  if (!open || document.getElementById("jump")) return;
  const pages = [...document.querySelectorAll("#app-nav ul a")].map(a => ({
    title: a.textContent.trim(), href: a.getAttribute("href"), sub: a.title,
    group: (() => { let li = a.parentElement; while (li && !li.classList.contains("nav-group-label")) li = li.previousElementSibling; return li ? li.textContent : ""; })() }));
  const box = document.createElement("dialog");
  box.id = "jump"; box.setAttribute("aria-label", "Find");
  box.innerHTML = `<input type="text" id="jump-q" placeholder="Find a run, horn, favorite, speaker or page" autocomplete="off" spellcheck="false" role="combobox" aria-expanded="true" aria-controls="jump-list" aria-label="Find">
    <div id="jump-list" role="listbox" aria-label="Results"></div>
    <div class="jump-foot"><span id="jump-state" role="status"></span><span><kbd>↑</kbd> <kbd>↓</kbd> move <kbd>Enter</kbd> open <kbd>Esc</kbd> close</span></div>`;
  document.body.append(box);
  const input = box.querySelector("#jump-q"), list = box.querySelector("#jump-list"), state = box.querySelector("#jump-state");
  let data = null, seq = 0, timer = null, at = 0;

  const options = () => [...list.querySelectorAll("a[href]")];
  const select = i => {
    const all = options(); if (!all.length) return;
    at = (i + all.length) % all.length;
    all.forEach((a, k) => { a.setAttribute("aria-selected", k === at); if (k === at) a.id = "jump-on"; else a.removeAttribute("id"); });
    input.setAttribute("aria-activedescendant", "jump-on");
    all[at].scrollIntoView({ block: "nearest" });
  };
  const paint = () => { list.innerHTML = resultsHtml(matchPages(pages, input.value), data, input.value); select(0); };
  const search = async () => {
    const mine = ++seq, q = input.value.trim();
    state.textContent = "Searching…";
    try {
      const got = await api(`/api/jump?q=${encodeURIComponent(q)}`);
      if (mine !== seq) return;                       // a later keystroke already asked again
      data = got; state.textContent = ""; paint();
    } catch (e) {
      if (mine === seq) state.textContent = `Search failed: ${e.message}`;
    }
  };
  const show = () => {
    if (box.open) return;
    data = null; input.value = ""; list.innerHTML = "";
    box.showModal(); input.focus(); search();
  };
  open.addEventListener("click", show);
  input.addEventListener("input", () => { clearTimeout(timer); if (data) paint(); timer = setTimeout(search, 120); });
  input.addEventListener("keydown", e => {
    if (e.key === "ArrowDown" || e.key === "ArrowUp") { e.preventDefault(); select(at + (e.key === "ArrowDown" ? 1 : -1)); }
    if (e.key === "Enter") { e.preventDefault(); options()[at]?.click(); }
  });
  box.addEventListener("click", e => { if (e.target === box || e.target.closest("a[href]")) box.close(); });
  document.addEventListener("keydown", e => {
    const typing = /^(input|textarea|select)$/i.test(e.target.tagName || "") || e.target.isContentEditable;
    if ((e.key.toLowerCase() === "k" && (e.ctrlKey || e.metaKey)) || (e.key === "/" && !typing && !e.ctrlKey && !e.metaKey && !e.altKey)) {
      e.preventDefault(); show();
    }
  });
}
