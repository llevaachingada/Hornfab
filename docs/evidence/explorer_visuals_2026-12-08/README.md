# Explorer visuals — 2026-12-08

Owner request: the card pictures and the isobar maps were terrible. This folder holds the evidence
for the fix. This lane changed only `hornlab_search/gui/static/explorer.js`; `charts.js`, `app.js` and the
Python server were not touched.

## What changed

### 1. Card pictures (`paintHorn`)
Replaced the painter's-algorithm / flat per-facet renderer with a small software rasteriser:

- orthographic 3/4 view from the mouth side;
- per-pixel z-buffer (two layers: outer shell wins over the bore so the thin, decimated wall cannot
  speckle), smooth normals with a 40° crease split, and a winding-consistency pass plus signed-volume
  orientation before shading;
- the bore is tinted dark and the throat darkens with depth; the mouth lip is stroked so the opening
  is defined;
- rendered at 420 × 263 into the card canvas and cached per horn; a warmer mesh runs once so the first
  card does not pay the JIT cost; only cards near the viewport are painted (IntersectionObserver,
  unchanged policy) and the mesh payload is cached for re-renders.

No WebGL and no `OffscreenCanvas`; a plain detached `<canvas>` is used for the cache copy, with an
availability check.

### 2. Isobars
The blocky SVG cell grid was removed. The Explorer now renders the run page's `isobarMap()` from
`charts.js` (the same call shape as `app.js`): rainbow 3 dB bands, hairline contour every 3 dB, the
−6 dB beamwidth edge heavier, hover readout, and shared `isobarLegendHtml()`. Rectangular, Globe and
Full globe views share one toggle; the full globe is enabled only when a stored balloon exists. The
caption states the number of solved frequencies and the solved band (e.g. 12 frequencies, 500 Hz to
5.5 kHz).

### 3. Other run-page charts
From the same single design payload (`/api/design/<run>/<hash>`), added the run page's best-horn
figures where the stored data supports them: on-axis response, directivity index (with its source
stated: full-sphere or cuts estimate), throat impedance (resistance + reactance), wall cross-section
(true-aspect split view), and the exact stored score terms (raw J units; other row values sit behind
a disclosure). The existing Explorer beamwidth-vs-selection chart is kept and is not duplicated.
The 3D balloon is a click-through button to the run page's balloon view; nothing 3D is loaded on
this page for it.

Horns whose folders the run pages cannot address keep the old snapshot-curve fallback: the
full-sphere DI and throat-loading chart from the observation curves is shown, and the sections that
need the design payload say so instead of disappearing.

### 4. Speed
- Isobars draw as soon as the one design payload arrives.
- Response/DI/impedance/wall/terms draw when their section scrolls near the viewport
  (IntersectionObserver, 300 px margin).
- The balloon is click-only.
- One design request per horn feeds every chart; cards use one small mesh request each.

## Screenshots

All in this folder, captured with Edge headless (Chromium) over CDP at 1440 and 390 CSS px, 1× DPR.

| file | horn |
|---|---|
| `screened_1440_light.png`, `screened_390_light.png`, `screened_1440_dark.png`, `screened_390_dark.png` | screened CMA horn `8443a5763be5` (12 solved frequencies) |
| `verified_1440_light.png`, `verified_390_light.png`, `verified_1440_dark.png`, `verified_390_dark.png` | verified Freeform horn `59f57bc457cb` (25 solved frequencies) |
| `study_1440_light.png`, `study_390_light.png`, `study_1440_dark.png`, `study_390_dark.png` | study (Bayesian scalar) horn `04afad1c2269` (18 solved frequencies) |
| `cards_1440_light.png`, `cards_1440_dark.png`, `cards_390_light.png`, `cards_390_dark.png` | card pictures on the results grid |
| `run_page_unchanged.png` | `#/run/20261013T053716Z-screen-d627d9` after the change (its own three isobars intact) |

Raw run reports: `report_horn_pages.json`, `report_cards.json` (per-page chart counts, widths, marks,
console/exception capture).

Static check: `node tests/explorer_visuals.mjs` drives the real `paintHorn()` against a canvas stub
(420×263, 46,516 opaque pixels, 143 grey levels, cache hit is a blit, empty mesh refused).
`node tests/explorer_improve.mjs` still passes.

All 12 horn pages reported: 2 isobar maps, 6 chart SVGs, 7 score-term rows, no horizontal overflow
(390 px page width measured 390). No JavaScript exceptions. The only console entry is the
pre-existing `favicon.ico` 404 from `index.html` (present before this change; not in the files this
lane owns).

## Measured timings

Machine was shared with other lanes, so wall-clock numbers are noisy; medians are the useful figure.

**Before / after page load** (`performance.now()` at the moment the page reached the condition; this
includes the server query and one design payload, which dominate):

| page | before (HEAD explorer.js) | after |
|---|---|---|
| results list, 50 cards present | 6,595 / 7,806 ms | 5,797 / 6,878 ms |
| horn page, isobars on screen | 1,972 / 2,345 ms | 1,185 / 2,205 ms |

The list time is dominated by the snapshot query over 65,891 observations, not by drawing. The new
version is not slower; the isobars now render as a canvas-backed map instead of hundreds of SVG cells.

**Card paint** — controlled bench (same mesh, cache off, 20 paints × 3 runs):
median **10.2 / 8.0 / 8.0 ms**, p90 14.7 / 8.6 / 8.6 ms, max 14.9 / 9.8 / 10.4 ms.

In-page paints while scrolling the real grid (1440 px, 12 cards per run): median 9.5 / 11.7 ms.
A few wall-clock samples under load reached 60–110 ms (GC/scheduler on a busy machine); those are
page-level pauses, not the renderer. The 390 px runs only had 3 cards in view, so their median
(25.6–28.9 ms) is a small-sample startup figure and is not a steady-state number.

## What was not verified
- Real high-DPI displays (captures used DPR 1), Firefox/Safari, and WebGL on a real GPU (headless
  Chromium used SwiftShader for the existing 3D view).
- The 3D card viewer's own surface speckles are a `view3d.js` trait and were not in scope.
- The preview mesh is a server-side cluster decimation; a few white rim speckles remain on some
  cards at 480 px backing size. They are much reduced by the two-layer z-buffer but not zero.
- The `<25 ms` figure is the render bench, not every wall-clock sample on a busy machine.
