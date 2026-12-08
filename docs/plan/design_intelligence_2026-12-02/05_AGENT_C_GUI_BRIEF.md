# 05 - Agent C brief: Improve and History on the existing horn page

## Paste this prompt to start Agent C

```text
You are Agent C of the HornFab Design Intelligence lane, working in the canonical checkout
C:/Users/hunte/Hrns/hornlab-search (no worktree, no git commands that change anything).
Read, in this order and no more: AGENTS.md; docs/plan/design_intelligence_2026-12-02/README.md;
01_ARCHITECTURE_AND_CONTRACTS.md sections 1, 3, 4, 5, 6; 02_SCIENCE_RULEBOOK.md section 0 and the code lists in
section 1 (vocabulary only); this brief (05_AGENT_C_GUI_BRIEF.md); then hornlab_search/gui/static/explorer.js in
full and tests/gui_hw_lifecycle.mjs with tests/test_gui_hw_lifecycle.py (the DOM-stub test pattern to copy).
You own ONLY: hornlab_search/gui/static/explorer.js, tests/explorer_improve.mjs, tests/test_explorer_improve_gui.py,
and screenshots/logs under docs/evidence/design_intelligence_<date>/browser/. Styles go into explorer.js's own
injected CSS string (STYLE_ID "explorer-style"); do not edit app.css, app.js, index.html or server.py.
The Overview tab must behave exactly as the horn page does today. No acoustic maths in JavaScript: render server
numbers only. Never show a button whose action the capabilities endpoint or the item's `actions` flags do not
allow. Never write "healthy", "good", "fix", "best" or a confidence percentage. Never start a job from DI code;
the existing Verify and Launchpad flows stay the only launch paths.
Phase DI3a: build and test the render functions against tests/data/di/contract_examples/*.json (no server).
Phase DI3b: when the parent gives you a port and generation, wire the live API and do the browser validation.
Stop and report after DI3a and at the end, with real test output and screenshots.
```

## 1. What exists today (preserve it)

`viewHorn(root, q)` in `explorer.js` renders, in order: back link; header (family, size, design hash, tier and method
pills); 3D view (`load3d`) and "At a glance" (`glanceHtml`); Coverage card (`curveSvg` + H/V isobar maps from
`L.design_api`); Directivity and loading (`auxSvg`); Shape parameters; Where it came from (with
`d.lineage` "Descended from"); What next? (`nextHtml`, `wireNext`: Verify, Refine, Explore, Model); Open in the full
analysis. The compare tray lives in `sessionStorage` key `hornlab.explorer.tray` (max 6). The URL whitelist
`FIELDS` drops any unknown parameter at `viewExplorer` entry; `serverQuery` strips `view` and `horn` before calling
the strict query API.

## 2. Information architecture

```
#/explorer?<search params>&horn=KEY&gen=GEN&tab=overview|improve|history&goal=historical|selection|explicit
           &g_band_lo=&g_band_hi=&g_h_lo=&g_h_hi=&g_v_lo=&g_v_hi=&g_max_gap_oct=&g_width_basis=
           &g_load_threshold=&g_di_slope=&g_di_slope_tol=&inv=INV-xxxx&pr=PR-xxxx
```

- Add every new name to `FIELDS`; strip all of them in `serverQuery` and in the "Back to results" link.
- Tab default `overview`. Goal default `historical` if the capabilities and the improve response resolve it, else
  `selection` when the URL has search corridor fields, else the custom form opens.
- `hornHref(q, key)` for links to other horns keeps search params, `gen`, `goal` and `g_*`; drops `tab`, `inv`, `pr`.
- Tab switches and goal changes write the hash (so back and forward restore them). To avoid refetching on every
  tab switch, keep a module-level cache `Map` (max 8 entries) of obs detail and DI payloads keyed by
  `gen|key|goal-fields`.
- Generation: send `gen` when present. For links built from DI responses, pin `observation.generation` from the
  response so a precedent link cannot drift to a newer index.

## 3. Wireframes

### Desktop (>= 1100 px)

```
← Back to results
FREEFORM horn · 587 × 450 × 264 mm                                   ★ owner favourite (if starred)
4140768780f0 · [verified] [re-check]
[ Overview ] [ Improve ] [ History ]                                  ← role=tablist
────────────────────────────────────────────────────────────────────────────────────────────
GOAL BAR
 Judging against:  (•) What this horn was optimised for   ( ) My search filters   ( ) Custom…
 [700–8000 Hz] [H 70–90° total] [V 40–60° total] [10 m] [objective v11] [main-lobe width] [gaps ≤ 0.5 oct]
 These are the targets of its own search brief (room_landscape_80x50_700_hf1440_v11cd). Not a new requirement.
SUMMARY
 ◆ 2 observed  ? 1 not enough data  – 2 not part of this goal   ·  7 of 9 checks ran  [What was checked ▾]
 Caveats: Screened only (coarser solve) · Finite radius 10 m, not far-field validated · Evidence search: advisory
┌ FINDINGS (3fr) ───────────────────────────────┐┌ CHART (2fr, sticky) ────────────────────────┐
│ ◆ Observed in the simulation                  ││  coverage vs frequency (H and V)            │
│ Vertical coverage narrower than target        ││  corridor shaded per plane                  │
│ 6.3–9.5 kHz · top of band                     ││  selected finding band highlighted          │
│ worst −6.4°, mean −3.1° · 3 of 3 bins         ││  censored bins drawn hollow                 │
│ main-lobe width · support: gaps ≤ 0.33 oct    ││  [Show numbers]  (table of the bins)        │
│ [Show on chart] [Possible causes ▸]           ││                                             │
│  Possible causes (hypotheses, not results)    ││  DI / Re(z) mini chart when the selected    │
│  • Wall angle in this plane — applies         ││  finding is DI or loading                   │
│    for: osse_ath card · reviewed              │└─────────────────────────────────────────────┘
│    against: KH-009 · not yet reviewed         │
│  • Screen mesh accuracy — unknown             │
│ ? Not enough data · Throat loading …          │
│ – Not part of this goal · DI slope            │
└───────────────────────────────────────────────┘
WHAT TO INVESTIGATE  (ordered by evidence, precedents, authority, route, contrary evidence, cost; no score)
┌ 1 · Verify first ────────────────────────────────────────────────────────────────────────┐
│ The findings sit at the top of the band and this horn was only screened.                  │
│ [Verify this horn…]  (opens the existing Verify flow in the Overview tab's What next?)    │
└───────────────────────────────────────────────────────────────────────────────────────────┘
┌ 2 · Change one existing knob: V wall angle (g_a_v_deg) ──────────────────────────────────┐
│ Addresses: vertical narrow 6.3–9.5 kHz                                                     │
│ Evidence: applies (1 reviewed) · Earlier experiments: 3 same-search pairs (2 toward, 1 away)│
│ Moves the wall: active, 42 mm RMS over its full range · Legal step: +0.20 / −0.15 of range │
│ Proposed doses: −1.5°, +1.5° (two-sided: no sign is assumed)                               │
│ Watch for: H width 2–4 kHz may change                                                       │
│ Order key: evidence 2 · same-search pair · active · run route · 1 against · 4 solves       │
│ [Earlier experiments (6) ▸] [Preview geometry] [Draft experiment plan]                     │
└───────────────────────────────────────────────────────────────────────────────────────────┘
 Not offered (2) ▸  g_k: does not move the wall here (0.02 mm) · edit:termination_split: preview only…
```

### Mobile (< 760 px)

```
← Back
FREEFORM horn · 587×450×264 mm
[Overview][Improve][History]   ← horizontally scrollable
Judging against ▾ (select)  + chips wrap
◆2 ?1 –2 · 7/9 checks  [details ▾]
Finding card (collapsed; tap to expand)
  → chart appears directly under the expanded finding
Investigation cards (full width; buttons stacked, ≥ 44 px tall)
Plan opens as a full-width section with its heading focused; [Close] at top and bottom
Tables become stacked rows with data-label captions
```

### History tab

```
Came from
  • A search started from horn 4140768780f0's page (setup examples/explorer/…yaml; edited after saving) [Open]
  • Warm start from 2 earlier runs (3 designs) [list ▸]
Searches started from this horn
  run · method · horns · best horn · setup · setup edited?
Same shape, other solves
  • Verify-fidelity solve of the same design [Open]
  • 3 identical copies (same solve) [show ▸]
  • Different solver version, different curves [Open]
Experiments this horn is part of
  • directional campaign 2026-11-30 · role control · experiment E6 [evidence]
Index built 2026-12-03 10:00 for this index generation.
(If not built:) History beyond "Came from" needs the companion index for this generation.
Build it once (CPU only): .venv\Scripts\python.exe -m hornlab_search.design_intelligence build-index --gen GEN
```

## 4. Render functions (export the pure ones for the node test)

| Function | Input | Output notes |
|---|---|---|
| `diTabsHtml(active)` | tab id | `role=tablist`; buttons `role=tab`, `aria-selected`, `aria-controls`, roving `tabindex` |
| `goalBarHtml(goal, caps, q)` | GoalRef, capabilities, URL | radio group; disabled option shows its reason; chips from GoalRef fields only |
| `goalFormHtml(q)` | URL | custom requirement form with total-angle labels, Hz, octaves; `[Apply]` writes the hash |
| `summaryHtml(diag)` | diagnosis | counts by status, `checks_run / checks_possible`, skipped list in a details element, caveats |
| `findingHtml(f, selected)` | Finding | status pill, title from the code table (section 6), numbers with units, support line, method line |
| `hypothesesHtml(hs)` | hypotheses | grouped applies / unknown / does-not-apply (collapsed); evidence chips |
| `evidenceChipHtml(e)` | evidence item | `KH-042 · supports · not yet reviewed`; title attribute holds the locator; link only when a route exists |
| `diCurveSvg(c, goal, finding)` | curve payload, GoalRef, selected finding | wraps or extends `curveSvg`: corridor per plane from the goal (profile arrays), highlighted band, hollow markers for censored bins; `aria-label` summarises the finding |
| `numbersTableHtml(finding)` | Finding | bins table: f, value, lo, hi, state |
| `investigationHtml(inv, caps)` | investigation | type label, addresses, evidence, precedents counts, authority, feasibility, doses, trade-offs, rank key, buttons from `actions` and `caps` |
| `omittedHtml(list)` | omitted operators | details element |
| `precedentsHtml(set)` | PrecedentSet | table: grade label, relation, parent → child links, what changed, compatibility ticks with text, outcome in band, direction; negative rows shown, not hidden; "Add both to compare" uses the tray (refuse above 6 with a message) |
| `geometryDiffHtml(preview)` | DI4 preview | H and V meridian overlay SVG (parent solid, child dashed), descriptor delta table, banner "Geometry preview only: not the mesh, not an acoustic result" |
| `planHtml(plan)` | InterventionPlan | hypothesis, arms table, held constant, measurement, acceptance, fidelity, budget, unknowns, provenance digests, `[Download plan (JSON)]`, `[Copy summary]`; banner "Draft: nothing runs from this page" |
| `historyHtml(h)` | History | sections as in the wireframe; index-missing state |
| `statusPill(status)` | status | icon + text; never colour alone |

Reuse rather than copy: `esc`, `fmt`, `api`, `post`, `hornHref`, `curveSvg`/`auxSvg` internals, `loadTray`/`saveTray`,
`isobarSvg` (for a precedent child's maps on demand), `checksHtml` style.

## 5. Behaviour

- **Lazy loading.** Improve fetches `/api/explorer/di/capabilities` once per generation and `/di/improve` on first
  open. Precedents load when "Earlier experiments" is expanded. Plan loads on "Draft experiment plan" (POST
  `/di/plan`). Preview (DI4) loads only on click.
- **Latest-request guard.** A module counter `_diSeq` increments on every navigation; each async block captures its
  value and returns early if it changed or the host is disconnected. Use an `AbortController` per panel; abort on
  `hashchange`.
- **Finding selection.** Clicking a finding (or `Show on chart`) sets `selected` in memory and redraws the chart;
  keyboard: Enter or Space on the finding header.
- **Verify first.** The button switches to the Overview tab and triggers the existing `#hp-verify` handler (no second
  implementation). If the horn has no run id, the button is absent and the text says why.
- **Plan download.** Preserve the original API response bytes in the JSON `Blob`; filename
  `plan-<first 12 of plan_digest>.json`. The copy control uses the same response text. JSON
  reserialization in the browser can change numeric tokens that contribute to the digest.
- **Stale generation.** A 404 for `gen` shows a banner: "This index generation is no longer available. Open the
  current index" with a link that removes `gen` (never switch silently).
- **Errors.** Show the server's message text; never a stack; keep the rest of the page usable.
- **Research advisory.** If capabilities say `research_index` is not ok, or the blind benchmark has not passed (parent
  sets a flag in capabilities later), show "Evidence search is advisory" in the caveats line.

## 6. Fixed wording

| Thing | Text |
|---|---|
| `observed` | Observed in the simulation |
| `not_observed` | Not seen in the checked range |
| `incomplete` | Not enough data |
| `unsupported` | Can't check |
| `conflict` | Conflicting data |
| `not_applicable` | Not part of this goal |
| report `no_supported_findings` | Nothing we could check shows a problem against this goal. This is not a certificate: {checks_run} of {checks_possible} checks ran. |
| report `insufficient_evidence` | We can't diagnose this horn against this goal: {reason}. |
| `COV_H_NARROW` / `_WIDE` | Horizontal coverage narrower / wider than target, {lo}-{hi} |
| `COV_V_NARROW` / `_WIDE` | Vertical coverage narrower / wider than target, {lo}-{hi} |
| `LOBE_DETACHED_H` / `_V` | Detached side lobe above −6 dB in the horizontal / vertical cut, {lo}-{hi} |
| `WIDTH_BASIS_DIVERGENCE` | Older width numbers include a side lobe here ({lo}-{hi}); main-lobe width is narrower |
| `DI_SLOPE_OFF_TARGET` | DI slope differs from the goal's target |
| `DI_ROUGHNESS_OVER_TOL` | DI is rougher than the goal's tolerance |
| `LOAD_DEFICIT` | Throat loading below {threshold} in {lo}-{hi} |
| `LOAD_ONSET_LATE` | Throat loading starts above your limit |
| `REZ_RIPPLE` | Ripple in throat loading (a symptom; the cause is not known) |
| `SIZE_OVER_ENVELOPE` | Larger than the goal's size envelope (a trade-off, not a defect) |
| hypotheses heading | Possible causes (hypotheses, not results) |
| investigation heading | What to investigate |
| precedents heading | Earlier experiments like this |
| plan heading | Experiment plan (draft: nothing runs from this page) |
| `verify_first` | Verify first |
| `collect_data` | Get the missing data |
| `registered_knob` | Change one existing knob |
| `record_edit_preview` | Shape edit (preview only) |
| `cross_family_seed` | Try another family's construction |
| `two_parent_hybrid` | Combine two horns (experiment card) |
| `no_supported_action` | Nothing supported to try |
| P1 / P2 / P3 / P4 | controlled experiment / same-search pair (one knob moved) / similar horn / analogy from another family |
| directions | moved toward the target / moved away / mixed / too small to tell / not measured |
| routes | can start a refine search from this horn / can run a changed copy / preview only (cannot be solved safely yet) / no supported way to build it |

Forbidden anywhere: healthy, good, fix, best, guaranteed, optimal, confidence percentages.

## 7. Accessibility, theme and layout

- Tabs follow the WAI-ARIA tabs pattern (Left/Right/Home/End move focus; Enter or Space activates). After a tab
  switch, focus the panel's heading (`tabindex="-1"`).
- One `aria-live="polite"` region per panel for loading and result announcements.
- Every chart has `role="img"` and an `aria-label` naming the selected finding; "Show numbers" gives the table.
- Status is icon + text. Colours only from CSS variables already defined (`--warn`, `--good`, `--muted`, `--accent`,
  `--rule`, `--cat-1..3`), which have light and dark values in `app.css`. Check contrast in both themes.
- Breakpoints: >= 1100 two columns (3fr / 2fr, chart `position: sticky; top: 8px`); 760-1099 one column with the chart
  after the summary; < 760 one column, chart under the expanded finding, tables stacked, buttons >= 44 px.
- No horizontal page scroll at 390 px (browser_check verifies `scrollWidth <= clientWidth`).
- All new classes start with `di-`.

## 8. Tests

1. `tests/explorer_improve.mjs`: copy the DOM-stub approach of `tests/gui_hw_lifecycle.mjs` (production modules are
   not modified for the test). Load every file in `tests/data/di/contract_examples/` and render through the exported
   functions. Assert: each status pill text from section 6; no forbidden word; each button present only when its flag
   is true; `serverQuery` output contains none of the UI-only names; `hornHref` drops `tab`, `inv`, `pr`; negative
   precedents appear; plan view shows every arm and "nothing runs".
2. `tests/test_explorer_improve_gui.py`: runs the node harness the same way `tests/test_gui_hw_lifecycle.py` does
   (same marker and node discovery). Also asserts that every new URL name is in `FIELDS`.
3. `node --check hornlab_search/gui/static/explorer.js`.
4. Existing regression: `tests/test_explorer.py` and any GUI test that loads `explorer.js` (find them with
   `rg -l "explorer.js" tests`).

## 9. Browser validation (DI3b)

On the parent's private server (port from D-12; never 8765):

1. `tools/gui/browser_check.py` with routes for three pilots × `tab=improve` and `tab=history`, at its widths and
   both themes. Paste its summary output.
2. Manual pass in the in-app browser at 390×844 and 1440×900, light and dark, collecting console messages after each
   step. Screenshots to `browser/` named `NN_<what>_<width>_<theme>.png`:

| # | Screenshot |
|---|---|
| 01 | Overview with the tab bar (1440, light) |
| 02 | Improve: findings and highlighted chart |
| 03 | Hypotheses expanded with evidence chips |
| 04 | Investigations with order keys and the omitted list |
| 05 | Earlier experiments with a negative or inconclusive row |
| 06 | Plan view |
| 07 | History tab with descendants or the index-missing state |
| 08 | A legacy-only or unresolved-goal horn (insufficient evidence) |
| 09 | A non-CD horn: planes "Not part of this goal" |
| 10 | 390 px Improve (light) |
| 11 | 390 px plan (dark) |
| 12 | 1440 Improve (dark) |
| 13 | Stale generation banner (use a removed or fake generation id) |
| 14 | Race: open horn A, immediately horn B; B's findings shown, never A's |

3. Keyboard-only walk: Tab into the tab bar, switch tabs with arrows, expand a finding, open precedents, draft a plan,
   close it; record that focus is always visible.
4. Open 12-20 pilot horns from `pilot_set.json` and record per horn: status shown, time to Improve rendered, console
   errors (must be none), anything wrong.

## 10. Steps and checkpoints

1. Read the files listed in the prompt; write down where in `viewHorn` the tab split goes.
2. Tabs and URL plumbing with Overview unchanged; node test proves the Overview markup is the same set of section
   headings as before.
3. Improve and History render functions against contract examples; node tests pass. **Checkpoint DI3a**.
4. Wire live API (parent gives port and GEN); latest-request guard; stale-generation banner.
5. Browser validation and screenshots. **Final report** with test output, browser_check output, screenshot list and
   the per-pilot table.

## Acceptance for Agent C (gate G3 contributions)

- Overview tab unchanged in content and behaviour; What next? still launches only through existing flows.
- Improve and History usable at 390 and 1440 in both themes with no console errors and no horizontal scroll.
- No stale detail after fast navigation; back and forward restore tab and goal.
- No dead or fake controls; every action is capability-gated.
- Fixed wording used; forbidden words absent.
