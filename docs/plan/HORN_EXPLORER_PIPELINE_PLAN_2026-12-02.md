# Horn Explorer: discovery → analysis → new search pipeline, and plain-language UX (plan)

> **Finished, kept as history.** Status checked 2026-12-26: [register](../handoffs/README.md).

**Status (2026-12-02, later):** P0-P5 implemented and verified (P5: child -> parent lineage; parent -> descendants list still open). See section 6.
Original status: plan, 2026-12-02. Builds on the Explorer v2 + features-v1 + 3D preview
([ADR](HORN_EXPLORER_ADR_2026-12-01.md) sections 10–11). Nothing here is implemented yet.
Grounded in the live code listed under "Existing parts" — every step reuses one of them.

## 1. Where things stand (verified 2026-12-02)

| Need | Exists today | Gap |
|---|---|---|
| Open a found horn in the full analysis view | Explorer detail panel; run pages `#/run/<id>` (3D, balloon, evolution, verify) | "Open run →" builds ids with `/`, but run ids use `~` for nested folders (`night~arm~run`): broken for ~1,300 nested observations and for verify tiers (`X/verify` lands on the verify table, not the horn). Study package folders (`runs/study-*`) are deliberately hidden from run pages (`RUN_TREE_SKIP_PREFIX`); their designs live in mirrored run folders. Run pages cannot deep-link one design (no `?design=`). |
| Re-solve one horn at higher fidelity | `verify --run <dir> --designs <hash>` job (`gui/jobs.py`, WP7) | No button from the Explorer. |
| Start a CMA search from one horn | Configs carry `seed_params` + `bounds {lo, hi, search}`; Launch/Compose run a saved config; `/api/preview` shows the exact command; GPU-busy refusal | Nothing turns a horn into a config: `search.warm_start` seeds from the *best of whole runs*, not a chosen design; `save-bounds` edits shared typology configs in place. |
| Start a Bayesian study from one horn | Study registry + create/child/queue APIs (`#/bayes/studies`) | No eligibility check or hand-off from a horn; BO needs ≥100 solved rows of the same family/encoding (memory: "BoTorch needs data"). |
| Non-technical use | Presets, plain captions, funnel, relaxations, 3D | Still dense: jargon (corridor, wfrac, ASF, main lobe), a long form, a table not a gallery, no "why this horn" sentence, ~25 s first load after a server start. |

## 2. Target workflow (owner's words → screens)

1. **Find** — "What are you looking for?" three plain questions (how big, what coverage, what
   matters most) → results as cards with a 3D thumbnail and one sentence each. Advanced form stays
   one click away.
2. **Understand** — click a card → **Horn page** (`#/explorer?horn=<key>`): big 3D, coverage
   curves with the requested range shaded, directivity and loading, dimensions, where it came from,
   evidence quality in plain words, and honest "not measured" states.
3. **Decide next step** — a "What next?" panel with recommendations computed from the evidence:
   *Verify it* (if screen-only) · *Refine it* (local CMA around it) · *Explore around it*
   (CMA-ME diversity) · *Let the model propose* (Bayesian, only when the family has enough data).
4. **Set up the run** — a short wizard: goal → parameters (start value = this horn, editable
   range per knob with the hard limits shown, freeze toggles) → target/brief and size policy →
   budget with a time estimate → review (diff vs the source config, all checks, exact command).
5. **Launch** — one explicit button; job appears in the existing jobs view. Nothing launches
   implicitly; GPU-busy and size-policy refusals are shown in plain words.
6. **Come back** — when the run finishes and the Explorer refreshes, its horns show
   "descended from <horn>" and the parent horn lists its descendants.

## 3. Work packages (dependency order)

### P0 — fix the bridge to the analysis view (small, do first)
- Resolve each observation to an addressable run id with `~` separators (reuse
  `gui/data.py::_direct_run_path` semantics); verify tiers link to the parent run with
  `tier=verify`; study-package keys link to their mirrored run folder (already known via the
  Explorer's identical-response links) and to `#/bayes/study/<id>/horns`.
- Where no run page can show the horn (depth > 3, unmirrored), say so and keep the Horn page.
- Accept: every ranked observation in the real snapshot gets a working link or an explicit
  "only viewable here"; tested on screen, verify, nested-night and study keys.

### P1 — Horn page (Explorer-owned; no shared-route edit)
- `#/explorer?horn=<key>` renders a full-width page from existing endpoints: 3D (current preview,
  larger, plus "open full 3D"), H/V curves + main-lobe overlay, DI/loading, balloon/polar via the
  existing `/api/design/<run>/<hash>?tier=` and balloon endpoints, the parameter table from the
  stored `design.json`, provenance (method, study, run, brief), evidence badges in plain words
  ("screened at 18 frequencies, 2 m", "verified", "derived values may be from an older metric").
- Shareable URL, pinned generation, back button returns to the result list.
- Accept: loads < 1.5 s warm; every panel has an explicit missing state; screenshot at 390/1440 px.

### P2 — "Start a new search from this horn" (launchpad)
- Backend `explorer/launchpad.py` (Explorer-owned):
  1. **Draft**: copy the run's own `config.yaml` snapshot (historical, resolved — never the current
     YAML by name), set `seed_params` = the horn's stored `design.json` params, keep the family and
     brief, propose bounds = seed ± a declared fraction of the source bounds, clipped to
     `design/params.py::bounds_for` hard limits; carry the source `bounds.search` flags.
  2. **Validate (CPU only, no solve)**: `load_config`; the seed gate must reproduce the horn's own
     `design_hash` from the drafted `seed_params` (proves "this exact horn" is the starting point);
     mesh-size dry check; `search/campaign_size_policy.py --config` (mandatory size policy);
     objective version/brief identity shown; warm-start compatibility rules reused, not re-invented.
  3. **Save** only on an explicit click, to a new folder `examples/explorer/` (so it appears in
     Launch/Compose via `list_configs`), plus a sidecar `<name>.explorer.json` recording the parent
     observation key, generation and metrics digest (lineage; no new config keys).
  4. **Preview + launch** through the existing `/api/preview` and `/api/jobs` (`search` kind):
     exact command, GPU-busy refusal, queue position.
- UI wizard as in section 2 step 4; parameter table shows seed value, suggested range, hard
  limits, a "freeze" toggle, and a sentence per knob from the parameter catalog.
- Defaults to decide once (owner-delegated unless you object): local refinement range ±15 % of each
  source span around the seed; `sigma0` 0.15 of the normalized box; budget presets 60/120/200
  evaluations with time estimates from that family's recorded `seconds` per eval.
- Accept: on 3 real horns (OSSE, FREEFORM, a Bayesian-study horn) the draft passes every check and
  the seed gate reproduces the design hash; a deliberately bad bound is refused with a plain reason;
  no file written until Save; no job until Launch.

### P3 — Verify / explore-around / Bayesian hand-offs
- **Verify it**: one button → existing `verify --run <run> --designs <hash>` job (GPU, explicit).
- **Explore around it**: same launchpad with `search.algorithm` CMA-ME and the existing QD block
  (descriptor semantics unchanged); offered only for families CMA-ME already supports.
- **Let the model propose (Bayesian)**: eligibility check — same family and encoding with ≥100
  measured rows in the Explorer — else a plain "not enough data yet; refine with CMA first".
  When eligible, create a study through the existing studies API with the drafted config; the
  horn's measured observation is linked as an existing observation, never re-counted; proposals
  stay in the study pages. Investigation step first: confirm the create payload and the policy
  list (`bo/policy.py`), then implement.
- Accept: a launched verify/search/study appears in the jobs/study views; after it finishes and
  the Explorer rebuilds, descendants link back to the parent horn.

### P4 — plain-language UX pass (non-technical users)
- Guided "Find a horn" (3 questions, sliders with units and pictures of H/V coverage), presets as
  "Common goals", advanced controls folded.
- Results as a gallery: 3D thumbnail (lazy, top 12; a cached static PNG per horn if WebGL is too
  heavy), dimensions, one "why" sentence generated from the actual numbers, method badge in words
  ("found by Bayesian optimisation"), evidence badge ("checked at verify fidelity").
- Rename for humans with the precise term in a tooltip: corridor → "coverage range",
  wfrac_band → "share of the band inside the range", ASF R → "match score (lower is better)",
  main lobe → "main beam width", detached lobe → "side beam".
- Inline help linking the existing `#/glossary`; empty states that suggest the next action.
- Keyboard and contrast check (existing `design:accessibility-review` skill), 390 px layout.
- Investigate the ~25 s first request after a server start (Explorer snapshot loads in 1.7 s;
  the rest is server-wide startup) and show progress text meanwhile.
- Accept: a scripted usability walk ("find a horn under 50×30 cm that covers 90×50 from 1 kHz,
  look at it, start a refinement") completes without touching the advanced form; screenshots.

### P5 — operations
- Integrator commits each package (Explorer files only; stage only the Explorer hunks of
  `gui/server.py`), tests + evidence per package, CONTINUITY/ISSUES lines proposed in NOTES.
- Lineage refresh: archive adapter reads the `examples/explorer/*.explorer.json` sidecar via each
  run's recorded `config_path` to attach "descended from".

## 4. Guardrails (unchanged, restated for this pipeline)
- Nothing solves, meshes for a solve, or queues GPU work without the explicit Launch click; the
  existing GPU lock and one-GPU-at-a-time rule apply.
- Drafts start from the run's historical config snapshot; the brief/objective identity is shown,
  never silently swapped; new v11+ searches follow `SIZE_POLICY.md` (soft size, validated).
- No new config keys; lineage lives in an Explorer sidecar. Saved drafts never overwrite an
  existing config.
- A launch suggestion is evidence-based (screen-only → verify first) but never automatic.

## 5. Owner decisions (defaults proposed; I proceed with these unless told otherwise)
1. New writable folder `examples/explorer/` for drafted configs. Default: yes.
2. Local-refinement defaults (±15 % range, sigma0 0.15, budgets 60/120/200). Default: yes.
3. Bayesian hand-off threshold ≥100 measured rows of the same family/encoding. Default: yes.
4. Who may press Launch: the GUI user (owner) only; agents never press it. Default: yes.

## 6. Implementation status (2026-12-02)

| Package | State | Evidence |
|---|---|---|
| P0 links | done: `query.run_links` (``~`` run ids, verify -> parent run + `tier=verify`, identical-response mirror fallback, study links); 49,202 / 49,222 observations resolve, 20 canary study horns nested 5 deep get an explicit note. The run's 3D tab shows the run's BEST design, so no 3D link is offered. | tests `test_run_links_*` |
| P1 Horn page | done: `#/explorer?horn=<key>`; big 3D, plain "At a glance" sentences from real numbers, coverage curves + main lobe, H/V isobar maps (rainbow 3 dB bands), DI/loading, parameter table, provenance, links. 0.43 s to fully loaded. | `06_horn_page_top.jpg`, `07_horn_page_isobars.jpg` |
| P2 launchpad | done: `explorer/launchpad.py` + `POST /api/explorer/{draft,save-draft}` + wizard; seed gate reproduces the horn's design hash; size policy checked (standard size rules applied to the draft's own brief copy when a v11+ brief predates them); saves `examples/explorer/<name>.yaml` + `.explorer.json` lineage, never overwrites; Launch = existing `/api/preview` + `/api/jobs` after a confirm. Catalog hard limits used only when every typology of the family agrees (OSSE knobs are mostly undocumented: "none recorded"). | tests `test_draft_*`, `test_save_*`; `08_launchpad_saved_preview.jpg` (test file deleted afterwards; Launch never pressed) |
| P3 | done: "What next?" offers Verify / Refine (CMA) / Explore around (CMA-ME; the source run's own `qd` block, else the recorded 16x16 mean-beam-width cells; seed evaluated first, emitters start at it) / Let the model propose (Bayesian `turbo` or `scalar` only; >= 100 measured horns of the family; saves the setup + an explicit brief file, then creates a `bo-study-v1.1` DRAFT via the existing study service with a deterministic idempotency key; data/proposals/solves stay behind the study pages' gates). Verified against the real study builder: `_read_task` resolves our config and brief, not its silent default. Sweep of 135 real horns: all CMA / CMA-ME / Bayesian-study / R-OSSE / ICW groups pass; refusals with plain reasons for special-purpose lanes (directional sculpt, ATH reference, fixed candidate), frozen single-config verification runs, and horns whose knobs cannot be rebuilt exactly. Fixed on the way: generator configs now start from `design.json generator.knobs`; saved files are byte-exact (CRLF broke the lineage hash on Windows). | `12_whatnext_plain_refusal.jpg`, `launchpad_sweep.json`; junit 182/0/0/0 |
| P4 | done: guided start (3 plain questions -> the same normalized query), picture cards as the default view (static 2D-canvas horn render from a 1,500-triangle mesh, lazy; no WebGL) with a generated "why it fits" sentence, plain summary line, plain form labels with the precise term as tooltip, expert material under "More views and details", keyboard (Tab to a card, Enter opens), phone layout puts results first with no overflow, server warms the snapshot at start (first Explorer request 11.4 s -> 1.0 s on a fresh server). Found and fixed: UI-only URL fields were sent to the strict query API (400). Remaining: the app's own ~9 s startup before any page asks for data and the slow `/api/lanes` (8.6 s) are outside the Explorer. | `09_guided_start.jpg`, `10_picture_cards.jpg`, `11_guided_phone.jpg`; junit 176/0/0/0 |
| P5 | done (child -> parent): `launchpad.lineage()` reads the run's recorded `config_path`, accepts only `examples/explorer/*.yaml` with a valid sidecar, flags an edited setup; shown as "Descended from" on the detail panel and horn page (`obs` route `lineage` field), 0.6 ms/horn. Open: parent page listing its descendants (needs a reverse index at build). | `test_lineage_links_a_child_run_back_to_its_parent_horn`; explorer+GUI set 183 passed |
