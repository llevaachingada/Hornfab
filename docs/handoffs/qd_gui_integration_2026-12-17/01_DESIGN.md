# QD v2 shortlists in the HornFab GUI: findings, architecture, UX

*2026-12-17. Companion to [00_RUNBOOK.md](00_RUNBOOK.md) (what to run, in what order) and
[02_BRIEFS.md](02_BRIEFS.md) (paste-ready subagent briefs). This file is the design: why, what and
how it looks. Source research: the expanded handoff pasted by the owner on 2026-12-17 (summarised in
§1). Screens: `scratch/gui_qd_screens_2026-12-17/shots/` (git-ignored; index in `SHOTLIST.md` beside
it), captured headless at the owner's desktop geometry: 2560×1600 panel at 125 % Windows scaling, so
2048 CSS px wide, device pixel ratio 1.25, PNGs 2560 px wide.*

---

## 1. What we are integrating (one paragraph per world)

The GUI already has four things people call an "archive". Keep them apart in the UI and the code.

| World | What it is | Identity | GUI today |
|---|---|---|---|
| CMA-ME runtime archive | per-run QD cells written during a search (`archive_heatmap.json`) | run + descriptor bin (protocol v3 or v4-w1) | `#/run/<id>/archive` heatmap, hover only |
| Explorer snapshot / live index | every solved occurrence | `?gen=` generation + artifact `key` | `#/explorer`, horn page `?horn=` |
| DI observed atlas, recipe cards | groupings over a published snapshot | generation + identity token | Explorer "Discover observed designs" |
| **QD v2 portfolios (new)** | three 26-row shortlists picked offline from a frozen census of live.db revision 3491 | release + portfolio + `display_index`; joins to Explorer by `key` / `design_hash` / `run` | **nothing** |

QD v2 is read-only evidence in `docs/evidence/qd_archive_elites_2026-12-16/`
(`V2_portfolio_{acoustic_performance,diverse_mechanisms,compact_loading_woofer_ready}.json`,
`V2_nearest_competitors.csv`, `V2_CENSUS.json`, `MANIFEST.json`, `V2_VERIFICATION_PROPOSAL.json`).
Each portfolio JSON has `schema: qd-portfolio-v2`, `policy_id`, `contexts{<context_id>: {cap, pool,
ordered_candidates, selected, lineage_counts, mechanism_counts}}`, `selected[]` (26 rows) and caps.
Each selected row carries (verified 2026-12-17): `key, run, design_hash, family, construction_label,
mechanism_class, lineage_broad, context_id, display_index, rank_in_context,
acoustic_leaderboard_rank_in_context, native_j, objective_version, brief_name, evidence_tier,
confidence, quality{h/v mean+rms, di_mean_db, depth, size, loading, hf_* (null at 8 kHz)},
geometry{}, common_band{status, w1_h{bin_freqs_hz, bin_widths_deg, mean, rms, …}, w1_v{…}},
loading_700_1000, loading_800_1100, missing_evidence[] (codes), selection_rationale,
selection_reason_code, nearest_competitors{nearest_geometric_excluded[…]}, raw_replay_parity,
is_acoustic_leaderboard_modified`. Note: rows **do** carry `objective_version` (the handoff said
they did not; the cohort key still omits it).

### 1.1 Facts measured today that change the design

1. **63 unique horns across the three portfolios; only 46 are in the published Explorer generation**
   (`20261211T140811Z-95790024b1`, built 2026-12-11). All 63 are in the live index (revision 3806).
   In "diverse mechanisms", 22 of 26 are published; its **#1 pick (`…/0e53d881a4a2`) is live-only**.
2. Because Improve, Refine, Verify and export refuse the live generation, a live-only pick dead-ends:
   horn page → Improve → "Check this horn in the published archive" → not found (shots `08_horn_live`,
   `08b_horn_live_improve`). The design must show this before the click, not after.
3. The published snapshot is six days older than the QD census. **Publishing a new snapshot** (CPU,
   `python -m hornlab_search.explorer build`) is the cheapest fix for (1)–(2). It is an owner decision
   (O2 in the runbook); the UI must work with or without it.
4. CMA-ME heatmap cells carry `design_hash` (`{design_hash, h_center, v_center, objective}`), so a
   cell can link to its Explorer horn `runs/<run>/designs/<hash>`. They still must not be merged with
   portfolio rows.

---

## 2. What the screenshots show (native 2048-CSS-px analysis)

Each finding has an ID used by the hardening backlog (§7) and the briefs.

**Global**
- G1 No global "which data am I looking at" indicator. Only the Explorer list shows
  "Published archive · 12/11/2026" vs "Live results"; horn pages and Improve do not (shots 05, 08).
- G2 Home (`01_home`) teaches the search workflow (brief → families → run → results) only. There is
  no "start from what is already solved" path, and the "Best horn per brief" cards do not link to the
  Explorer.
- G3 Score identity is handled well on Runs (`13_runs`: J-version chips plus an amber "this view
  mixes score identities" banner) and Elites (`J 1.975 v4`), but **not in the Explorer**: cards show
  bare "Run J 2.169", and the first 50 published results mix J from 0.59 to 11.76 across goals
  (`03_explorer_pub_full`). Only a footnote warns.

**Explorer list** (`02`, `03`, `03*`, `04*`)
- E1 Monoculture: the first 50 results are all FREEFORM / CMA search with near-identical shapes.
  This is the strongest argument for a diversity-aware shortlist, and the UI has nowhere to say "show
  me variety".
- E2 The left column holds about 330 px of controls above about 700 px of empty space at this width.
  The DI atlas block sits above the results and takes about 200 px even when unused.
- E3 Compare tray (`04_tray_retry`, `04b_tray_compare_retry_full`): it renders a 1,800 × 700 px chart
  that pushes results down. All horns share one colour per plane (H blue, V orange) and differ only by
  dash style. There is no target-corridor shading, rows show only hashes, rows have no View-horn link
  or per-row remove, the "Home700 V11 J" column is all "—", and there is no save. The tray is also
  generation-less (the handoff's §2.5 hazard).
- E4 "Show atlas" was still "Reading pinned ranked archive…" after 5 s (`03d_atlas_retry`). Measure
  it before changing anything.
- E6 Table view (`26_table_view`): the "Home700 V11 J" column is "—" on every visible row and the
  "Why (binding term bold)" column is cut off at the right edge at 2048 px. Hide or collapse a
  column that is unknown for the whole page (with one line saying why), and let the table scroll
  horizontally instead of clipping.
- E5 Thumbnails below row 3 are blank in full-page captures. This is lazy loading
  (`IntersectionObserver`, `explorer.js:2177`), **not a bug**. Do not "fix" it.

**Horn page** (`05_horn_pub_*`, `06*`, `07*`, `08*`)
- H1 The header changes between tabs: Overview shows "FREEFORM horn · 479 × 317 × 275 mm" plus pills,
  while Improve and History show only "FREEFORM horn" with no size, pills or source.
- H2 The Coverage chart (Overview) has no target-corridor shading, but the Improve tab's copy of the
  same curves does (blue/orange bands). Its axis labels render at about 40 px because the SVG scales
  with width. It is the owner's primary judging plot (memory: *owner judges by directivity plots*).
- H3 In the isobar block, the **horizontal panel is squashed**: about 140 px tall with microscopic
  tick labels, beside a full-size vertical panel (`05_horn_pub_overview`, `09`). The run page draws
  three equal panels correctly (`12b_run_overview`), so reuse that layout.
- H4 The score-terms bars draw a minimum-width stub for 0.000 (Loading, Penalty), which reads as
  "small but non-zero".
- H5 "Shape parameters" shows only "grid **5 keys**" with no values.
- H6 History tab (`07`) is four "No … recorded" lines. QD knows this horn's lineage (`FAV-010`), its
  mechanism and the near-duplicates it beat; none of that appears.
- H7 "What next?" (`05_horn_pub_s3`) is clear (Verify, Try with a woofer, Refine, Explore, Let the
  model propose) but has no "Add to shortlist" and no "Compare". "Try with a woofer" drops `gen`.
- H8 The 3D view shows white speckle on the surface with "ridges: on" (`05`, `08`). This may be
  SwiftShader in headless Chrome. **Verify in a real GPU browser before touching `view3d.js`.**
- H9 The live horn page has no "live only, not in published" notice until Improve is opened (`08`).

**Other surfaces**
- R1 CMA-ME QD atlas (`12_run_archive`): the grid uses about 30 % of the width. Cells are hover-only
  (no click to the horn), and there is no target window (for example 75–85° × 45–55°) drawn on the
  descriptor plane.
- R2 Run page (`12b`): good pattern (identity pills `J v4`, `CMA-ME`, next-step command, tab "QD
  atlas"). Reuse its isobar layout and identity pills.
- R3 Elites (`10_elites`): 24 near-identical OSSE cards, "Open run →" and "Use in system →", but no
  link to the Explorer horn page.
- R4 Compare (`11_compare`): runs only, a mostly empty page. There is no way to compare horns from the
  tray or a shortlist.
- R6 Quick two-way (`18_hw_quick_from_horn`) preselects the horn correctly, but its beamwidth chart
  has no legend (solid and dashed cyan, orange), and the compression driver defaults to HF1440
  (memory: *driver choice is open*). This is out of scope for this plan; it is listed as a follow-up.
- R5 Speakers (`14_speakers`) ranks 200 Hz–8 kHz "full" solves and 300 Hz–4 kHz solves in one list.
  **Check comparability** (same scorer/band?) before changing it; if they differ, group or flag them
  like Runs does.

---

## 3. Design decisions (each with the constraint that forces it)

| # | Decision | Why |
|---|---|---|
| D1 | QD portfolios appear as **"Shortlists"**, a new Results nav item after Explorer, route `#/shortlists…`. They are not an Explorer tab and not inside Elites. | The Explorer page is already crowded (E2). Elites is gate-audit hash-prefix identity, while QD is release + key identity. A shortlist is the user's mental object ("a short list of horns worth more work"). |
| D2 | One **shortlist** concept with two sources: **curated** (QD release, read-only) and **mine** (saved by the user from the tray, a horn page or a curated list). | One UI, one export, one hand-off path. Fixes the "no cross-session selection object" gap. |
| D3 | QD data is served from a **release**: a `QD_RELEASE.json` index committed next to the evidence it lists, sha256-checked at load. GET never computes portfolios. | GET routes must be read-only and cheap. The evidence is already committed; the release only names and pins it. |
| D4 | Every portfolio member is **resolved against an Explorer generation** (default = published CURRENT; `?gen=` may pin another, including the live view). The status is one of `published`, `live_only`, `absent` or `drifted` (design_hash or metrics identity differs). | Facts 1–3. The user must see whether design tools will work **before** clicking. Unknown pinned generation → 404, like every Explorer route. |
| D5 | Member → horn navigation carries `&from=qd:<release>/<portfolio>/<idx>` and an identity token; the horn page re-checks it and shows "From shortlist: …" with a back link. A token mismatch is a typed error, never a silent re-resolution. | Copies the DI atlas identity-token pattern (`atlas.py:130-134`). |
| D6 | **No pooled rank, ever.** Members are grouped by context, and each card says "#k in its group". J is shown with its `objective_version` and the note "comparable only inside this group". | Owner scoring identity rules; no cross-context pooling. |
| D7 | **Missing evidence is first-class.** Each portfolio header has a "What we don't know about these N horns" bar chart; each card has gap pills; unknown codes are shown raw, never dropped. "Provisional 8 kHz" and the owner's 12.7 kHz angle gate appear on every curated view. | Missing data is typed and visible, never zero; memory: *angle must hold to 12.7 kHz*; *gates guide, not block*. |
| D8 | CMA-ME cells stay a separate world. Hardening only: click a cell → side panel → "Open this horn" via `runs/<run>/designs/<hash>`. | Different protocols (v3, v4-w1); no ADR to index cells as occurrences. |
| D9 | The compare tray becomes generation-scoped (`{gen,key}`), gains a legend, colours and corridor shading, moves into a collapsible bottom dock, and gets "Save as shortlist". | E3; it is a prerequisite regardless of QD. |
| D10 | No new launch paths. Shortlists hand off to existing per-horn flows (Verify, Refine, Explore, Model study, Try with a woofer) and to **export**. Batch actions are draft or command-preview only, and for the QD release they stay off: `V2_VERIFICATION_PROPOSAL` is **NOT AUTHORIZED**. | Drafts only under `examples/explorer`; launches only through the JobManager confirm; QD is a read-only sidecar. |
| D11 | User shortlists live in `runs/explorer/shortlists/<id>.json` (git-ignored local data) and are written by one POST route with optimistic concurrency (`expected_sha256`). Delete moves the file to `.trash/`. | Cross-session and agent-readable, with no browser-only state. Reversible. |
| D12 | Wording: "pick", "shortlist", "in its group", "provisional". Never "best overall", "winner", "top N" for curated lists. | Owner: diversity never rewrites the acoustic leaderboard. |

---

## 4. Architecture

```
docs/evidence/qd_archive_elites_2026-12-16/
  V2_portfolio_*.json, V2_nearest_competitors.csv, V2_CENSUS.json, MANIFEST.json   (exists, read-only)
  QD_RELEASE.json            <- NEW, written once by tools/qd/build_release.py, committed

hornlab_search/design_intelligence/
  qd_release.py   NEW  load + sha-verify releases, parse portfolios, decode rationale/gap codes,
                       resolve members against an Explorer snapshot or live view, build DTOs (pure)
  qd_http.py      NEW  GET dispatcher for /api/qd/* (strict query validation, typed errors)
hornlab_search/explorer/
  shortlists.py   NEW  user shortlist storage: validate, load, save (expected_sha256), trash
hornlab_search/gui/server.py   EDIT  route head=="qd" -> qd_http.get ; head=="shortlists" -> shortlists (GET/POST)
hornlab_search/gui/static/
  tray.js         NEW  generation-scoped compare tray (extracted from explorer.js) + dock UI
  shortlists.js   NEW  #/shortlists index, curated portfolio view, my-shortlist view, member drawer
  explorer.js     EDIT tray via tray.js; "QD pick" badges; horn page source chip, shortlist box,
                       history additions, add-to-shortlist; gen carried to hw/quick; H1–H7 fixes
  charts.js       EDIT corridor shading helper reused by Overview coverage; font clamp (H2)
  app.js          EDIT routes, nav, Home card; CMA-ME cell panel (R1); Elites → Explorer link (R3);
                       Compare "horns" entry (R4)
  index.html      EDIT nav item "Shortlists"; load tray.js/shortlists.js modules
  app.css         EDIT classes in §6.4 contract
  glossary.js     EDIT new terms (§6.5)
tools/qd/build_release.py      NEW  CLI: package existing evidence into QD_RELEASE.json (no recompute)
tools/gui/cdp_shot.mjs         NEW  (copied from scratch) headless screenshot driver for verification
tests/ (see 02_BRIEFS)         NEW  python + node harness tests and a mini release fixture
```

### 4.1 Release index `QD_RELEASE.json` (schema `qd-release-v1`)

```json
{
  "schema": "qd-release-v1",
  "release_id": "qd-v2-2026-12-16",
  "status": "published",
  "policy_id": "qd-portfolio-policy-2026-12-16-v2",
  "policy_sha256": "<from V2_portfolios.json>",
  "census": {"source": "runs/explorer/live.db", "live_revision": 3491,
             "content_sha256": "<from V2_CENSUS.json>", "rows": 40087, "contexts": 63, "qualified_contexts": 14},
  "evidence_ceiling": {"max_freq_hz": 8000, "tier": "provisional_8k", "owner_hf_gate_hz": 12700},
  "portfolios": [
    {"id": "acoustic_performance", "title": "Best acoustics in each group",
     "file": "V2_portfolio_acoustic_performance.json", "sha256": "…"},
    {"id": "diverse_mechanisms", "title": "Different ways to get there",
     "file": "V2_portfolio_diverse_mechanisms.json", "sha256": "…"},
    {"id": "compact_loading_woofer_ready", "title": "Compact, well loaded, woofer-ready",
     "file": "V2_portfolio_compact_loading_woofer_ready.json", "sha256": "…"}],
  "competitors": {"file": "V2_nearest_competitors.csv", "sha256": "…"},
  "manifest": {"file": "MANIFEST.json", "sha256": "…"},
  "authorizations": {"verification_proposal": "not_authorized", "batch_drafts": false},
  "built_utc": "…", "builder": "tools/qd/build_release.py"
}
```
Values marked "from …" are copied by the builder from the named file. If a field is absent there,
write `null` and list it under `"missing": [...]`; never invent a value. Titles are UI copy (owner
may rename; O1). Discovery: the server globs `docs/evidence/*/QD_RELEASE.json`, and only that root
is allowed. `current` = the newest `built_utc` with `status: "published"`.

### 4.2 Routes (all GET read-only; no solver/mesher import; ValueError subclass → 400, FileNotFoundError → 404)

| Route | Returns | Notes |
|---|---|---|
| `GET /api/qd/releases` | `qd-releases-v1`: `{releases:[{release_id, built_utc, policy_id, census, evidence_ceiling, portfolios:[{id,title,selected_count,unfilled_count}], integrity:"ok"\|"mismatch", authorizations}], current}` | None found → **200** `{status:"missing", build_command:".venv\\Scripts\\python.exe tools/qd/build_release.py …"}`. A sha mismatch → `integrity:"mismatch"`, portfolios refused. |
| `GET /api/qd/portfolio?release=&id=&gen=` | `qd-portfolio-view-v1` (§4.3) | `gen` omitted → published CURRENT. Unknown pinned gen → 404 (same rule as Explorer). Unknown query field → 400. |
| `GET /api/qd/member?release=&portfolio=&idx=&gen=&token=` | full row + `competitors[]` each resolved + `missing_evidence_text[]` | `token` mismatch → 400 `stale_identity`. |
| `GET /api/qd/membership?gen=&keys=k1,k2,…` (≤ 200 keys) | `{<key>: [{release, portfolio, title, display_index, rank_in_context, context_label}]}` | Feeds Explorer "QD pick" badges and the horn-page shortlist box. Same for user shortlists (`source:"mine"`). |
| `GET /api/qd/export?release=&id=&fmt=csv\|json` | file download with identity columns (release, policy sha, census revision, key, design_hash, run, objective_version, brief, context_id, resolution status, gen) | No stripping of gap codes. |
| `GET /api/shortlists` / `GET /api/shortlists/<id>?gen=` | list / detail with each member resolved | |
| `POST /api/shortlists/save` | `{id?, title, note?, members:[{gen,key,design_hash,run,source,note?}], expected_sha256?}` → saved doc | ≤ 200 members, title ≤ 120 chars, 64 KB body; `expected_sha256` mismatch → 409-style typed `stale_shortlist` (400 if 409 is not supported by the server mapper). |
| `POST /api/shortlists/delete` | `{id, expected_sha256}` | moves to `runs/explorer/shortlists/.trash/<id>-<utc>.json` |

### 4.3 `qd-portfolio-view-v1` (what the page renders; nothing computed client-side)

```
{schema, release_id, portfolio_id, title, description(plain), policy_id, census_revision,
 generation:{gen, kind:"published"|"live", built_utc},
 caps:{global_lineage_cap_fraction, soft_cap_count, note},
 evidence_gaps:[{code, text, count, of}],            # sorted by count desc; unknown codes text = code
 unfilled:[{context_id, context_label, reason}],     # e.g. pool 4, 0 ordered candidates
 contexts:[{context_id, context_label, profile, distance_m, exit_radius_mm, tier, scope,
            pool, ordered_candidates, cap, selected, members:[display_index…]}],
 members:[{display_index, rank_in_context, context_id, key, design_hash, run, family,
           construction_label, mechanism_class, mechanism_label, lineage_broad,
           summary:{h_mean_deg,h_rms_deg,v_mean_deg,v_rms_deg,di_mean_db,mouth_w_mm,mouth_h_mm,depth_mm},
           score:{native_j, objective_version, brief_name, scope_note:"comparable only inside this group"},
           evidence:{tier, confidence, gaps:[code…]},
           curve:{status, reason, h:{freqs_hz,widths_deg}, v:{freqs_hz,widths_deg}, target:{h:[lo,hi], v:[lo,hi]}},
           why:{text, reason_code},                       # decoded selection_rationale
           competitors_count,
           resolution:{status:"published"|"live_only"|"absent"|"drifted", gen, identity_basis,
                       horn_href, tools_available:bool, tools_reason}}],
 identity_token}
```
`context_label` is parsed from `context_id` (`80x50|<grid>|screen|d10.0|x18.0|c<conv>|<scope>`) into
plain words, for example "80 × 50 target · screen solve · 10 m · 36 mm driver exit · free-standing".
`target` comes from the brief corridor when the brief is resolvable (via the existing brief loader);
otherwise it is `null` and the chart draws no band and says why. Do not hard-code 75–85/45–55.

### 4.4 Identity and resolution rules (the part that must not drift)

- Resolution key: exact `key`; then check `design_hash` equality. Compare the metrics identity
  (Explorer "metrics" sha shown on the horn page) with the row's `response_sha256` or `record_sha256`
  **only if** the lane proves they are the same digest kind. Otherwise `identity_basis:
  "key+design_hash"` and say so in the drawer. Never compare different digest kinds.
- `tools_available` = `status == "published"` and the generation is published (DI and refine
  contract). `tools_reason` is plain words, for example "Solved after the last published snapshot
  (11 Dec). Publishing a new snapshot makes Improve and Refine available."
- `identity_token` = sha256 of `{release_id, portfolio sha256, gen, member keys in order}`;
  `/member` recomputes it.

---

## 5. User workflows (semi-technical user)

**W1 Start from a curated shortlist** (new primary path)
Home card "Start from a shortlist" → `#/shortlists` → choose "Different ways to get there" →
the header shows 26 picks in 6 of 8 groups, provisional 8 kHz, and "what we don't know" → scan group
"80 × 50 · 36 mm exit" → card #1 shows its H/V beamwidth sparkline inside the shaded target bands
plus the "Live only: Improve after next snapshot" chip → open the drawer: why picked, what it beat,
gaps → **View horn** (published picks) → Improve / Try with a woofer / Refine → or "+ My
shortlist".

**W2 Build my own shortlist from the Explorer**
Explorer → tick compare on cards (tray dock shows "3 · Compare · Save") → Compare (legend, colours,
corridor bands) → "Save as shortlist…" (title) → `#/shortlists/mine/<id>` → export CSV/JSON for an
agent or open each horn.

**W3 From a horn to its context**
Horn page → "Shortlists" box: "Pick #1 in *Different ways to get there* (group 80 × 50 · 36 mm)
→ why" and "In my shortlist *wrap candidates*" → History tab: lineage FAV-010, mechanism, nearest
competitors it was chosen over (with links).

**W4 From a CMA-ME search to the horn**
Run → QD atlas → click a cell → side panel (descriptor centre, J with version, hash) → "Open this
horn" (Explorer, published if present, else live with a notice) → W3.

**W5 Hand-off to further work** (no new launchers)
Shortlist page → per-member buttons reuse existing flows. Batch area: "Export manifest" (always),
"Copy verify commands" (My shortlists only; shows exact `hornlab-search verify …` lines, nothing
runs), "Draft verification batch" (hidden for the QD release: "verification proposal not
authorized"; capability flag `batch_drafts:false`).

**W6 Stale data honesty**
Any shortlist page pinned to an older generation shows the source chip "Resolved against Published
11 Dec · live index has newer solves" and a "Re-resolve against live view" link (`gen=live-…`),
with tools disabled there and the reason given.

---

## 6. Visual spec (2048 CSS px wide is the design width; must also work at 1280)

### 6.1 `#/shortlists` index
- Title "Shortlists" and subtitle "Small sets of solved horns worth more work. Curated lists come from
  the QD release; yours are the ones you saved."
- Source chip row (G1 component): `Published · 11 Dec 2026` / `Live · rev 3806`.
- **Curated** (3 cards in one row): title, one-line description, "26 picks · 6 of 8 groups · 2 open slots" (computed: Σcap − selected;
  never hard-coded), gap mini-bar (top 3 gaps), availability "22 of 26 have design tools", button "Open".
- Release footer line: "Release qd-v2-2026-12-16 · census rev 3491 (16 Dec) · policy …v2 ·
  provisional 8 kHz · verification proposal not authorized".
- **Mine**: table (title, members, updated, generations spanned, actions Open, Export, Delete…).
  Empty state: "Tick *compare* on Explorer cards, then *Save as shortlist*."
- **Which list do I want?** collapsible explainer covering Explorer results, Shortlists, Elites,
  DI atlas and CMA-ME atlas, one sentence each.

### 6.2 Curated portfolio page `#/shortlists/qd/<portfolio>?release=&gen=&ctx=&view=cards|table&sel=<idx>`
- Header: title + description; pills `26 picks` `6 of 8 groups` `provisional · 8 kHz` `owner angle gate
  12.7 kHz: unknown`; source chip; Export menu.
- Banner (info, not alarm): "These are shortlists for more work, not a ranking. Scores are compared
  only inside each group."
- **What we don't know** bar list (§4.3 `evidence_gaps`): label in plain words, bar `n/26`.
- Portfolio switcher: segmented control over the three portfolios (keeps `gen`, resets `ctx`/`sel`).
- Layout at ≥ 1600 CSS px: a left rail (260 px) lists groups (context label, `selected/cap`,
  `pool`), plus "All groups"; the main area is a 4-column card grid grouped under group headers.
  Below 1600 px the rail becomes a select.
- **Card** (≈ 380 × 330 px):
  1. Top line: `#1 in group` · family · mechanism label · lineage chip `FAV-010`.
  2. **Beamwidth sparkline**, 340 × 90: H (blue) and V (orange) −6 dB widths vs log-frequency
     from `curve`, with target bands shaded in the same hues at 15 % opacity and an x-axis
     ending at the evidence ceiling (8 kHz) followed by a hatched "not measured to 12.7 kHz"
     stub. If `curve.status != valid`, show a grey box with the reason.
  3. `H 76° ±1.8 · V 51° ±1.9 · 47 × 31 × 28 cm · DI 11.9 dB`.
  4. `J 0.600 · v11 · home_two_way_80x50…` (muted) + ⓘ "comparable only inside this group".
  5. Gap pills (max 3 + "+4"), with an amber outline for owner-gate items (HF > 8 kHz) and grey
     for others.
  6. Availability chip: green "Design tools available" / amber "Live only" / red "Not found in
     this generation" / red "Changed since selection".
  7. Actions: **View horn** · `+ Shortlist` · `compare` checkbox (tray).
- Unfilled slots render as dashed placeholder cards inside their group: "No pick: only 4 horns in
  this group, none passed the rules".
- **Member drawer** (inline under the card's row, full width, like the Explorer detail):
  - "Why it was picked": decoded rationale, for example "First pick for its mechanism (sculpted
    R-OSSE v2p · rollback · monotone · landscape). Within 2.0° of the best in this group. Lineage
    FAV-010 is held to 30 % of the list."
  - "What it was chosen over": table (horn, distance, status in words such as "too similar to a
    pick" or "acoustically vetoed: <reasons>", View).
  - "What we don't know": full gap list.
  - "Directivity": large H/V beamwidth chart with target bands + "Open full isobars on the horn
    page".
  - "Numbers": collapsible key/value table (all summary, loading bands, replay parity).
  - "Identity": release, policy sha (short), census rev, key, design hash, objective version,
    brief, resolution basis.
- Table view: one row per member grouped by context; columns: group, #, family, mechanism,
  lineage, H, V, DI, size, J (version), gaps (count), availability, actions.

### 6.3 Changes to existing pages (by finding ID)
- Explorer cards: `QD pick` badge (teal outline) when `/api/qd/membership` lists the key; tooltip
  names the portfolio and group. J line → `J 2.169 · v11` (G3); page banner when the visible page
  mixes objective versions (copy the Runs banner wording pattern).
- Explorer results summary: when ≥ 80 % of the visible page shares one family and one method, show
  "Most of these look alike. See *Different ways to get there* →" (E1). It is a link, not a filter.
- Tray dock (E3, D9): fixed bottom bar 56 px: `Compare (3)` · thumbnails or hash chips with ×
  · `Open compare` · `Save as shortlist…` · `Clear`. Compare view opens as an overlay panel (85 %
  viewport height) with a per-horn colour legend (Okabe–Ito), solid = H and dashed = V,
  corridor shading, a horn table whose names link to horn pages, and a generation column (warning
  chip if mixed).
- Horn page: unified header across tabs (H1) with the source chip and "From shortlist …" back link
  when `from=` is present; "Shortlists" box under "At a glance"; Coverage chart corridor bands
  plus font clamp (H2); isobar panels equal size (H3); zero bars drawn empty (H4); Shape
  parameters shows values or hides behind details (H5); History adds "Shortlists", "Lineage
  (QD)", "Chosen over" (H6); What next adds "+ Shortlist" and "Compare", and "Try with a woofer"
  keeps `gen` (H7); live-only notice under the header (H9).
- CMA-ME atlas (R1): grid max 60 % width; right panel shows the clicked cell (centre, J + version,
  hash) and "Open this horn"; when the run's brief has a coverage corridor, draw it as a dashed
  rectangle on the descriptor plane, **only** when descriptors are mean beamwidths in degrees.
- Elites (R3): "Open in Explorer →" when `/api/explorer/obs?key=runs/<run>/designs/<hash>` resolves
  (hash-prefix rows that do not resolve to one exact key get no link).
- Compare (R4): top tabs "Two runs" | "Horns (from tray or a shortlist)"; the second reuses the tray
  compare panel.
- Home (G2): add card "Start from what is already solved" with three links (Explorer, Shortlists,
  Speakers); best-horn cards link to Explorer filtered by brief where a filter exists.

### 6.3a Gap-code dictionary (server-side, `qd_release.GAP_TEXT`; all 10 codes present on 2026-12-17)

| Code | Plain words | Owner-gate styling |
|---|---|---|
| `hf_12p7_16k_not_measured_max_8.0k` | Angle above 8 kHz not measured (owner gate needs 12.7 kHz) | gate |
| `hf_16k_not_verified_max_8.0k` | 16 kHz not verified (solved to 8 kHz) | gate |
| `screen_tier_only_no_verify_solve` | Quick screen solve only, not verified | gate |
| `installed_system_woofer_crossover_not_verified` | Not yet tried with a woofer and crossover | normal |
| `dense_loading_missing_sparse_n1` / `_n2` | Driver loading checked at only 1 / 2 frequencies | normal |
| `geometry_policy_provisional_G2_blocked` | Shape-similarity rule is provisional | normal |
| `human_redundant_distinct_pair_labels_missing` | "Too similar" judgements not yet checked by a person | normal |
| `historical_18_bin_grid_uncertainty_common_band_secondary` | Old 18-frequency grid: common-band curve is approximate | normal |
| `80x60_proposed_research_view_not_registered` | 80 × 60 view is a research proposal, not a registered target | normal |
| *any other* | the raw code, marked "(unrecognised)" | normal |

Counts per portfolio today: 26/26 for the first five rows except screen-only (25/26); loading n2 14,
n1 11; 18-bin 11; 80 × 60 4. Two members per portfolio have `common_band.status = unsupported`
(the card shows the reason instead of a curve).

### 6.4 CSS class contract (Lane C implements in `app.css`; other lanes only use these names)
`.src-chip`, `.src-chip--published`, `.src-chip--live`, `.src-chip--stale` · `.id-chip` (score
identity "J … · v11") · `.qd-badge` · `.gap-pill`, `.gap-pill--gate` · `.avail-chip--ok|--live|--absent|--drift`
· `.sl-card`, `.sl-card--empty`, `.sl-grid`, `.sl-rail`, `.sl-drawer` · `.gap-bars` · `.spark` ·
`.tray-dock`, `.tray-panel`, `.tray-legend` · `.from-banner`. Colours reuse existing theme variables;
H blue / V orange keep the current chart hues; legend colours use Okabe–Ito.

### 6.5 Glossary entries (glossary.js)
The glossary already uses "shortlist" for "a set kept for more work, not a result" (`glossary.js:76,88`),
which matches this design; keep that meaning.
Shortlist; Curated shortlist (QD release); Group (context); Pick #k in group; Mechanism; Lineage;
Lineage cap; Regret band; Nearest competitor; Provisional (8 kHz screen); Published archive vs live
index; Source chip; Identity token (developer note only).

---

## 7. Hardening backlog (prioritised; each is a task in 02_BRIEFS)

| ID | Item | Prio | Lane |
|---|---|---|---|
| E3/D9 | Generation-scoped tray + dock + legend + save | P1 | D1 |
| G3 | Score-identity chip on Explorer cards + mixed-identity banner | P1 | D2 |
| H9/G1 | Source chip everywhere; live-only notice on horn page | P1 | D2 |
| H1 | Unified horn header across tabs | P2 | D2 |
| H2 | Coverage corridor bands + font clamp | P1 (owner's main plot) | D2 |
| H3 | Equal isobar panels on horn page | P1 | D2 |
| H4 | Zero score bars drawn empty | P3 | D2 |
| H5 | Shape parameters values | P3 | D2 |
| H6 | History: shortlists, lineage, chosen-over | P2 | D2 |
| H7 | What next: + Shortlist, Compare; keep gen to hw/quick | P1 | D2 |
| E1 | "Most of these look alike" link | P2 | D2 |
| R1 | CMA-ME cell panel + Open horn + corridor rectangle | P2 | E |
| R3 | Elites → Explorer link | P3 | E |
| R4 | Compare horns tab | P3 | E |
| R5 | Speakers band comparability check (report first; change only if mixed) | P2 (check) | E |
| G2 | Home "start from solved" card | P2 | C |
| E4 | Measure atlas latency; add progress copy if > 3 s | P3 | E |
| E6 | Table view: collapse all-unknown columns; horizontal scroll, no clipping | P2 | D2 |
| R6 | Quick two-way legend; driver default follows the user's last choice | P3 | follow-up (not in this plan; `hw_quick.js` unowned) |
| H8 | 3D speckle: verify on real GPU first, else drop | P4 | V (verify only) |

---

## 8. Owner decisions (defaults are chosen so work can proceed; record any override)

| ID | Question | Default |
|---|---|---|
| O1 | Name: "Shortlists" (and the three titles in §4.1)? | Yes |
| O2 | Publish a new Explorer snapshot so 17 more curated horns get design tools? (CPU; `python -m hornlab_search.explorer build`; check `--help` first) | **Not run by agents.** The UI shows the live-only state; the runbook prints the command for the owner. |
| O3 | Store user shortlists under `runs/explorer/shortlists/`? | Yes |
| O4 | Batch verification drafts for the QD release | Off (proposal not authorized) |
| O5 | Speakers list mixing 200–8k and 300–4k solves | Report only until owner rules |

## 9. Risks and how the design contains them

- *Wrong horn behind a pick* → key + design_hash resolution, identity token, `drifted` status.
- *Users read curated order as quality order* → group headers, "in its group", no pooled index,
  banner, and the leaderboard is separate and unchanged.
- *Live-only dead ends* → resolution status shown before clicking; O2 command surfaced.
- *Scope creep into recomputing portfolios* → the release builder only packages; a recompute CLI
  (`run_v2_pipeline` promotion) is a separate follow-up, out of scope here.
- *Explorer row schema changes* (adding `objective_version` to rows) → additive field only; if a
  test pins row keys, update the pin with the new field, never loosen it (hard rule 7).
