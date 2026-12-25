// how_sure.js — what kind of number a speaker page shows, said the same way on every speaker page.
//
// The speaker pages mix textbook estimates, separate solves and joint solves. Each used its own words for that
// (screen, preview, installed, verified, calibrated), so the same badge could mean more on one page than on another.
const esc = s => String(s ?? "").replace(/[&<>"']/g, c => ({ "&": "&amp;", "<": "&lt;", ">": "&gt;", '"': "&quot;", "'": "&#39;" }[c]));

/** In order of how much of the real speaker is in the number. */
export const STEPS = Object.freeze([
  { id: "estimate", name: "Estimate", says: "Datasheet numbers and textbook formulas. Horn, woofer and box were not solved together." },
  { id: "apart", name: "Solved apart", says: "Horn and box were each solved alone, then added. What one does to the other's sound is missing." },
  { id: "together", name: "Solved together", says: "Horn, woofer and box in one solve, with ideal drivers. Real drivers, the crossover parts and the room are not in it." },
  { id: "drivers", name: "With real drivers", says: "The joint solve, scaled by measurements of the actual drivers." },
  { id: "measured", name: "Measured", says: "A microphone in front of the built speaker." }]);

/** The five steps on one line, with the page's own lit. An unknown step shows none lit and says so. */
export function howSureHtml(id) {
  const at = STEPS.findIndex(s => s.id === id), now = STEPS[at];
  const label = now ? `${now.name}, step ${at + 1} of ${STEPS.length}. ${now.says}` : "How these numbers were made is not recorded.";
  return `<div class="sure" role="img" aria-label="How sure: ${esc(label)}" title="${esc(label)}"><span class="sure-q">How sure?</span>${STEPS.map((s, i) =>
    `<span class="sure-step${i < at ? " done" : ""}${i === at ? " now" : ""}" title="${esc(`${s.name}: ${s.says}`)}">${esc(s.name)}</span>`).join("")}</div>`;
}
