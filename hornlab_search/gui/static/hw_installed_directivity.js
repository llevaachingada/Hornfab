// hw_installed_directivity.js — hornlab-search GUI   AGPL-3.0-or-later
// Directivity of a solved speaker on the Installed page: H and V isobar maps, -6 dB width, 3D balloon.
// Data: POST /api/hw/installed-directivity (stored fields + crossover on the CPU; nothing is solved here).
import { chart, isobarMap } from "./charts.js";
import { initBalloon3d } from "./balloon.js";

const esc = s => String(s ?? "").replace(/[&<>"']/g, c => ({ "&": "&amp;", "<": "&lt;", ">": "&gt;", '"': "&quot;", "'": "&#39;" }[c]));
const fmtHz = v => v >= 1000 ? `${(v / 1000).toFixed(v >= 9950 ? 1 : 2)} kHz` : `${Math.round(v)} Hz`;

export function settingLabel(s) {
  const slopes = s.horn_slope === s.woofer_slope ? s.horn_slope : `horn ${s.horn_slope} / woofer ${s.woofer_slope}`;
  return `Solved for this speaker: ${s.name} (${slopes}, delay ${Number(s.delay_ms).toFixed(2)} ms, horn ${Number(s.horn_gain_db).toFixed(1)} dB${s.polarity < 0 ? ", woofer inverted" : ""})`;
}

export function directivityHtml() {
  return `<section class="hwi-card" id="hwi-directivity" style="margin-top:16px" aria-label="Directivity">
    <h3>Directivity of the complete speaker</h3>
    <div class="hwi-tabs" style="flex-wrap:wrap;gap:8px">
      <label>Speaker <select data-dir="slot"><option>A</option><option>B</option></select></label>
      <label>Crossover <select data-dir="setting" style="max-width:34em"><option value="">–</option></select></label>
      <label>Show <select data-dir="source"><option value="total">Horn + woofer</option><option value="horn">Horn only</option><option value="woofer">Woofer only</option></select></label>
    </div>
    <p class="hint" data-dir="note" role="status">Open a solved speaker to see its directivity.</p>
    <div data-dir="body" hidden>
      <div class="grid2">
        <div><h4>Horizontal</h4><svg data-dir="h" role="img" aria-label="Horizontal directivity map"></svg></div>
        <div><h4>Vertical (+ is up, towards the horn)</h4><svg data-dir="v" role="img" aria-label="Vertical directivity map"></svg></div>
      </div>
      <h4>Beam width at −6 dB (blue horizontal, orange vertical; gaps: never falls 6 dB)</h4>
      <svg data-dir="w" role="img" aria-label="Minus 6 dB beam width against frequency"></svg>
      <h4>Radiation in 3D</h4>
      <div class="hwi-cursor"><label>Frequency <input type="range" min="0" max="0" step="1" value="0" data-dir="freq" aria-label="3D frequency"></label>
        <span class="hwi-val" data-dir="freqval"></span></div>
      <div id="hwi-balloon" data-v3d style="height:440px"></div>
      <p class="mono hint" data-dir="hover" aria-live="polite"></p>
    </div></section>`;
}

/** host: the section above. getSlot(name) -> page slot. post(path, body, signal) -> JSON. */
export function mountDirectivity(host, { getSlot, post }) {
  const $ = k => host.querySelector(`[data-dir="${k}"]`);
  let controller = null, viewer = null, data = null, loadedRef = null, gen = 0, disposed = false;

  async function load({ keepSetting = true } = {}) {
    const slot = getSlot($("slot").value);
    if (!slot?.ref || !slot.detail?.ok) { $("body").hidden = true; $("note").textContent = `No solved speaker in slot ${$("slot").value}.`; loadedRef = null; return; }
    const setting = keepSetting && loadedRef === slot.ref ? $("setting").value : "";
    controller?.abort(); controller = new AbortController();
    const mine = ++gen;
    $("note").textContent = "Loading directivity…";
    try {
      const res = await post("/api/hw/installed-directivity", {
        ref: slot.ref, setting, source: $("source").value, point: slot.point,
        expected: { physical_identity: slot.detail.case.physical_identity, fields_sha256: slot.detail.case.fields_sha256 },
      }, controller.signal);
      if (disposed || mine !== gen) return;
      if (!res.ok) { $("body").hidden = true; $("note").textContent = res.refusal?.message || "This speaker could not be read."; return; }
      data = res; loadedRef = slot.ref;
      $("setting").innerHTML = res.settings.map(s => `<option value="${esc(s.name)}">${esc(settingLabel(s))}</option>`).join("")
        + `<option value="page">Filters set on this page</option>`;
      $("setting").value = res.setting;
      $("note").textContent = `Levels are relative to on-axis at each frequency. ${fmtHz(res.freqs_hz[0])} to ${fmtHz(res.freqs_hz[res.freqs_hz.length - 1])}, ${res.freqs_hz.length} solved frequencies, box and both drivers included.`;
      $("body").hidden = false;
      draw();
      await draw3d(mine);
    } catch (e) {
      if (e?.name === "AbortError" || disposed || mine !== gen) return;
      $("note").textContent = `Directivity failed to load: ${e.message || e}`;
    }
  }

  function draw() {
    if (!data) return;
    const f = data.freqs_hz, set = data.settings.find(s => s.name === data.setting);
    const opts = { H: 300, f0Label: "crossover", f0: data.setting === "page" ? getSlot($("slot").value)?.point?.xo_hz : set?.crossing_hz };
    isobarMap($("h"), data.horizontal_db, data.angles_deg, f, { ...opts, target: 80 });
    isobarMap($("v"), data.vertical_db, data.angles_deg, f, { ...opts, target: 50 });
    const line = (ys, color) => ({ pts: f.map((x, i) => [x, ys[i]]).filter(p => p[1] != null), color, w: 1.8 });
    chart($("w"), { xlog: true, xlim: [f[0], f[f.length - 1]], ylim: [0, 180], yticks: [0, 30, 50, 80, 120, 180],
      xticks: [200, 400, 800, 1000, 2000, 4000, 8000].filter(x => x >= f[0] && x <= f[f.length - 1] * 1.01),
      xlabel: "Hz", ylabel: "degrees", series: [line(data.width_h_deg, "#2b7fb8"), line(data.width_v_deg, "#d97b2b")],
      ariaLabel: "Minus 6 dB beam width, horizontal and vertical" });
  }

  async function draw3d(mine) {
    viewer?.dispose?.(); viewer = null;
    const box = host.querySelector("#hwi-balloon"), b = data.balloon;
    if (!b) { box.textContent = "This case stores no full sphere."; return; }
    const made = await initBalloon3d(box, b, { hover: t => { const el = $("hover"); if (el) el.textContent = t; } });
    if (disposed || mine !== gen) { made?.dispose?.(); return; }
    viewer = made;
    const r = $("freq"), prev = r.max === String(b.freqs_hz.length - 1) ? Number(r.value) : b.freqs_hz.reduce((m, x, i) => Math.abs(x - 1000) < Math.abs(b.freqs_hz[m] - 1000) ? i : m, 0);
    r.max = String(b.freqs_hz.length - 1); r.value = String(prev); setFreq();
  }
  function setFreq() {
    const i = Number($("freq").value), b = data?.balloon;
    if (!b) return;
    viewer?.setFreq?.(i);
    const up = b.max_above_axis_db[i];
    $("freqval").textContent = `${fmtHz(b.freqs_hz[i])}${up > 0.5 ? ` · loudest direction is ${up.toFixed(1)} dB above on-axis (drawn at 0 dB)` : ""}`;
  }

  $("slot").addEventListener("change", () => load({ keepSetting: false }));
  $("setting").addEventListener("change", () => load());
  $("source").addEventListener("change", () => load());
  $("freq").addEventListener("input", setFreq);
  const onResize = () => { if (data && !$("body").hidden) draw(); };
  window.addEventListener("resize", onResize);
  return {
    /** the page opened a speaker or re-ran its filters */
    slotChanged(name) {
      const sel = $("slot");
      if (name !== sel.value && !getSlot(sel.value)?.ref) sel.value = name;
      if (name !== sel.value) return;
      if (loadedRef !== getSlot(name)?.ref || $("setting").value === "page") load();
    },
    dispose() { disposed = true; controller?.abort(); viewer?.dispose?.(); window.removeEventListener("resize", onResize); },
  };
}
