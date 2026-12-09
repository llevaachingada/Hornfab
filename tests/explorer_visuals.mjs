// Card-picture renderer contract (Explorer visuals, 2026-12-08).
//
// No browser is installed for tests; this drives the REAL paintHorn() from explorer.js against a
// tiny DOM/canvas stub. It proves the renderer:
//   * paints a closed mesh into the 2D backing store (some pixels opaque),
//   * is genuinely shaded (several grey levels, not one flat facet colour),
//   * caches by key (a second paint of the same horn blits, it does not re-rasterise),
//   * refuses an empty mesh instead of throwing.
// It is intentionally about the renderer only: chart wiring is covered by the browser captures in
// docs/evidence/explorer_visuals_2026-12-08/.

import assert from "node:assert/strict";
import { pathToFileURL, fileURLToPath } from "node:url";

class Ctx {
  constructor() {
    this.drawn = 0; this.strokes = 0; this.img = null;
    this.fillStyle = ""; this.strokeStyle = ""; this.lineWidth = 1; this.lineJoin = "";
  }
  createImageData(w, h) { return { width: w, height: h, data: new Uint8ClampedArray(w * h * 4) }; }
  putImageData(img) { this.img = img; }
  clearRect() {}
  drawImage() { this.drawn += 1; }
  beginPath() {}
  moveTo() {}
  lineTo() {}
  stroke() { this.strokes += 1; }
}
class Canvas {
  constructor() { this.width = 320; this.height = 200; this.dataset = {}; this._ctx = new Ctx(); }
  getContext(kind) { return kind === "2d" ? this._ctx : null; }
}

const documentStub = {
  documentElement: { appendChild() {}, getAttribute: () => null, setAttribute() {}, hasAttribute: () => false },
  head: { appendChild() {} },
  body: { appendChild() {} },
  createElement(tag) { return String(tag).toLowerCase() === "canvas" ? new Canvas() : { dataset: {}, style: {} }; },
  createElementNS() { return { setAttribute() {}, appendChild() {}, style: {} }; },
  querySelector() { return null; },
  querySelectorAll() { return []; },
  getElementById() { return null; },
  addEventListener() {},
};
globalThis.document = documentStub;
globalThis.window = { addEventListener() {}, removeEventListener() {}, matchMedia: () => ({ matches: false, addEventListener() {}, removeEventListener() {} }) };
globalThis.location = { hash: "" };
globalThis.history = { pushState() {}, replaceState() {} };
globalThis.localStorage = { getItem: () => null, setItem() {}, removeItem() {} };
globalThis.IntersectionObserver = class { observe() {} unobserve() {} disconnect() {} };

const moduleUrl = relative => pathToFileURL(fileURLToPath(new URL(relative, import.meta.url))).href;
const E = await import(moduleUrl("../hornlab_search/gui/static/explorer.js"));

// A unit cube, consistently wound, as a stand-in for a solved horn surface.
const verts = [
  -0.5, -0.5, -0.5, 0.5, -0.5, -0.5, 0.5, 0.5, -0.5, -0.5, 0.5, -0.5,
  -0.5, -0.5, 0.5, 0.5, -0.5, 0.5, 0.5, 0.5, 0.5, -0.5, 0.5, 0.5,
];
const tris = [
  0, 3, 2, 0, 2, 1,   // back
  4, 5, 6, 4, 6, 7,   // front
  0, 4, 7, 0, 7, 3,   // left
  1, 2, 6, 1, 6, 5,   // right
  0, 1, 5, 0, 5, 4,   // bottom
  3, 7, 6, 3, 6, 2,   // top
];
const mesh = { verts, tris, quadrants: "1234" };

// 1. Paints, at the documented internal size, with opaque pixels.
const cv = new Canvas();
assert.equal(E.paintHorn(cv, mesh, "unit-cube"), true, "paintHorn must paint a closed mesh");
const img = cv._ctx.img;
assert.ok(img, "the renderer must write an ImageData");
const W = img.width, H = img.height;
assert.ok(W >= 360 && H >= 220, "backing store should be supersampled, got " + W + "x" + H);

let opaque = 0;
const levels = new Set();
for (let i = 0; i < W * H; i++) {
  if (img.data[i * 4 + 3] === 255) {
    opaque += 1;
    levels.add((img.data[i * 4] << 16) | (img.data[i * 4 + 1] << 8) | img.data[i * 4 + 2]);
  }
}
assert.ok(opaque > W * H * 0.05, "the horn should cover a meaningful part of the card, got " + opaque + " px");
assert.ok(levels.size >= 8, "shading must produce several grey levels, got " + levels.size);

// 2. A second paint of the same key is a cache blit, not a re-raster.
const cv2 = new Canvas();
assert.equal(E.paintHorn(cv2, mesh, "unit-cube"), true);
assert.equal(cv2._ctx.drawn, 1, "cache hit should drawImage once");
assert.equal(cv2._ctx.img, null, "cache hit must not re-rasterise an ImageData");

// 3. An empty mesh is refused, not thrown.
assert.equal(E.paintHorn(new Canvas(), { verts: [], tris: [] }, "empty"), false);
assert.equal(E.paintHorn(new Canvas(), { verts, tris: [0, 1, 2] }, "degenerate-ok"), true);

console.log("explorer_visuals: paintHorn OK (" + W + "x" + H + ", " + opaque + " px, " + levels.size + " grey levels)");
