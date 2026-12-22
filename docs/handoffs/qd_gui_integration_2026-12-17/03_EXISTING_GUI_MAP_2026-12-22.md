# Existing GUI, CMA-ME, Design Intelligence and the QD selection seam — factual map

*Recorded 2026-12-22. This is the evidence map that precedes the design in
[01_DESIGN.md](01_DESIGN.md) and the execution order in [00_RUNBOOK.md](00_RUNBOOK.md):
what the GUI already does, where CMA-ME connects, how Design Intelligence is wired,
and how a stored horn is turned into further work — so the QD integration reuses
seams instead of inventing parallel ones. Verified by three read-only mapping lanes
against the canonical checkout; line numbers were true when read — re-find by symbol
name if they have moved. No code changed by this map; QD v2 GUI integration itself
remains unbuilt (see §7).*

---

## 0. The one-paragraph mental model

HornFab's GUI is a **read-first browser over already-solved horns** with narrow,
gated exits into new work. There are **four different things all casually called
"archive/atlas/elites"**, and conflating them is the main design risk:

1. **CMA-ME runtime archive** — per-run quality-diversity cells produced *during*
   a search (`archive.json`, `archive_heatmap.json` under a run dir).
2. **Explorer snapshot / live index** — the cross-run catalogue of every solved
   occurrence, queried by the Horn Explorer (`#/explorer`).
3. **DI observed atlas + recipe neighborhoods** — curated, identity-pinned
   groupings over the Explorer snapshot (`/api/explorer/di/atlas`, `/neighborhoods`).
4. **QD v2 portfolios** — an offline, read-only selection *sidecar* over a frozen
   census of the live index (26-row portfolios × 3, committed evidence under
   `docs/evidence/qd_archive_elites_2026-12-16/`). **Nothing in the GUI reads QD v2 yet.**

Plus two legacy surfaces that are *not* any of the above: **Elites** (`#/elites`,
gate-audit CSVs) and **Compare** (`#/compare`, two whole runs).

---

## 1. CMA-ME: the existing connectors

### 1.1 Runtime path (configuration → files on disk)

| Stage | Where |
|---|---|
| Algorithm gate | `hornlab_search/config.py:47` `SEARCH_ALGORITHMS = ("cma", "cma_me")`, validated `:1802-1803` |
| Descriptors | `config.py:56` `QD_DESCRIPTORS`: legacy `mean_bw_h_deg/v_deg` (0–180°) **or** W1 `w1_h_mean_deg/v_deg` (H 75–85 / V 45–55); semantics `:50-55` |
| `search.qd` schema | `config.py:1007-1090` — all four of `descriptor_h/descriptor_v/bins_h/bins_v` required, bins 2–64, no defaults, unknown keys refused; optional `maes:{learning_rate 0.01–0.1, j_threshold}`; required iff `cma_me` (`:1815-1822`) |
| Dispatch | `search/cma.py:676-680` → `search/cma_me.py:651 search(cfg, run_dir, mode, resume, …)` |
| Archive identity | `cma_me.py:350-365` → `cma-me-archive-v3` (legacy) or `cma-me-archive-v4-w1`; mixed descriptor pairs refused `:1052-1058` |
| Descriptor computation | `cma_me.py:193` `_mean_in_band`, `:248` `_w1_admission`, `:298` `descriptor_admission`, `:320` `descriptor_values` |
| Files written | `archive.json` (`:987`, full cells incl. `eval_no`), `archive_heatmap.json` (`:992-1000`, the pinned GUI contract `{bins,ranges,descriptors,cells[]}`), `archive_learning.json` (`:1013`, MAES diagnostic), `qd/strict_state.json`, `qd/pending_batch.json`; `run.json.qd` carries protocol/coverage/descriptor meanings (`:1043-1123`) |
| Refresh | every 25 evals (`ARCHIVE_REFRESH_EVALS :148`), always at finish; integrity refusal preserves the prior atlas (`:1019-1024`) |

### 1.2 What the GUI already shows of CMA-ME

- **Route:** `GET /api/archive/<run>` (`gui/server.py:680-681`) → `gui/data.py:1668-1692
  run_archive` — reads **only** `archive_heatmap.json`; `archive.json` is never parsed
  by the GUI.
- **View:** `#/run/<id>/archive` (`gui/static/app.js:307`), renderer `viewRunArchive`
  (`app.js:2443-2600`) with provenance caption from `run.json.qd`
  (`qdProvenanceCaption app.js:2768-2786`: algorithm, descriptor meanings, coverage, evals).
- **Link gating:** QD atlas link appears iff `archive_heatmap.json` exists (`data.py:1392`).
- **Launchpad connector (important):** the GUI "Explore around it…" flow already emits
  `cma_me` + `search.qd` configs — `explorer/launchpad.py:51 QD_DEFAULT`, `:243-251`,
  route `server.py:1046`. So the GUI can *create* a CMA-ME search from a stored horn
  today; it cannot *browse* CMA-ME cells as selectable portfolio members.
- **CLI/files only, no route:** `archive.json` cell `eval_no`s, `archive_learning.json`,
  `qd/strict_state.json`, W1 `descriptor_admission`, `tools/analysis/qd_compare.py`,
  `tools/atlas/build_atlas.py` (see `docs/TOOLS.md:238,266`).

### 1.3 The missing conversion

QD v2's `read_expanded_census` (`qd_portfolio_v2.py:134-217`) reads
**`runs/explorer/live.db`** (`occurrences ⨝ tiers`, read-only) — **not** run archives.
A CMA-ME run contributes its *solved occurrences* to the census, never its
cells/descriptors/coverage. The only shared identity across all three worlds is
**`design_hash`** (+ run) — see `qd_selection.py:31-33 stable_key = (design_hash, key,
run)`, where `key` is the Explorer artifact key, not a CMA-ME bin. Repo-wide, consumers
of `archive_heatmap.json` are exactly: the writer, `data.py:1392,1680,5535`.
**There is no runtime-archive → census-row conversion anywhere.**

---

## 2. The GUI chassis (what any new view must plug into)

### 2.1 Server

- Entry: `hornlab-search gui` / `python -m hornlab_search.gui` (`gui/__main__.py`);
  stdlib `ThreadingHTTPServer` on `127.0.0.1:8765`, serves `gui/static/` + JSON API
  (`gui/server.py`; `App` holds root/runs/system_store/JobManager/FieldBridge/Explorer
  snapshot+live warmup).
- Single-flight GET coalescing; `Host` validation; every POST requires
  `application/json`; **never solves in-process** — JobManager launches only
  allow-listed jobs.
- **Generation pinning is the core contract:** every Explorer route accepts `?gen=`;
  a pinned unknown generation is a hard 404 (no silent fallback, `server.py:388-395`);
  unpinned = live view if ready else published snapshot (`runs/explorer/CURRENT`).

### 2.2 Frontend

- `gui/static/index.html` left nav: Results (Home, Overview, Runs, Speakers,
  Campaigns, **Explorer**, **Elites**, **Compare**, Analysis, Acoustic fields),
  Start work, Bayes, Horn+Woofer, System, Glossary. Three.js importmap, no build step.
- `app.js`: hash router (`ROUTES`, `#/explorer?…`, `#/run/<id>`, `#/elites`,
  `#/compare`), `api()`/`post()` helpers, 3D scenes disposed on route change.
- `explorer.js` — Explorer list + horn page; `explorer_di.js` — render-only DI layer;
  `charts.js`, `view3d.js`, `glossary.js` reusable; `app.css` theme.

### 2.3 Explorer list page layout (`#/explorer`, `explorer.js:838-872`)

Header → **source banner** (Live results vs Published archive + build date + switch,
`:188-229`) → live strip counts when live (`scorable/band_short/duplicate/refused/…`,
`:756-799`) → two columns: **left** = "Help me choose a horn" guided form (`:250-275`)
(default goal Home two-way 80×50) + full filter form (`formHtml :297-362`: presets,
size limits + `size_basis`, band corridor, distance/source_motion/load onset, evidence
measured|all, cohort `all|v11_ledger`, tier, grade, family, method checkboxes, dedup,
`one_per`, ranking `rank=sort|pref` plus trade-off axes) + reset; **right** = result
summary, Pictures/Table toggle (`view=cards|table`), relaxations card ("Nothing was
widened for you…", `:674-678`), **atlas controls** (DI observed atlas, `:632-634`,
only when `show=ranked` and not live), **compare tray**, cards (`:1752-1764`) or compact
table (`:698`), pager (default 50, max 200), "More views and details" (counts, funnel,
by-method/family, scatter).

Cards show rank, family, tier pill (screened/verified), method words, plain-language
`whyHtml` (H/V angle ± wobble, mouth cm, corridor fit, loading onset, DI slope, lobes),
score (`native_j`, `canonical_j`) only when `exact_complete`, **View horn** button +
**compare checkbox**.

The client **pins the answering generation back into the URL** (`:911-917`) so later
pages/detail/export never silently cross a rebuild; stale `live-*` pins are stripped
(`:829-833`). Unknown query fields are refused server-side (`explorer/query.py:101`);
missing data is presented as *unknown/excluded counts and pills*, never as zero
(`explorer.js:649-688,710`). No-result relaxations are computed server-side
(`query.py:924 _relaxations`).

### 2.4 The horn page (`#/explorer?horn=<key>`, `viewHorn explorer.js:1360-1505`)

Tabs **Overview | Improve | History** (DI, §3). Overview in order: header (family,
dims, hash, screened/verified pill, method) → 3D stored-mesh view
(`/api/explorer/mesh?key=`, decimated ≤6000 tris, quadrants mirroring disclosed,
"Solved surface only, not a printed shell", `data.py:1775-1808`) + "At a glance"
(`glanceHtml :1131-1158`) → isobar maps (rect/globe/full-globe, `:1405-1414`) →
coverage curve → DI/loading/Z charts → wall cross-section → shape parameters →
"Where it came from" → **"What next?"** (`nextHtml :1564`) → "Open in the full analysis".

The browser detail drawer opens **inline under the results** (no modal):
click/Enter/scatter-dot → `open(key)` → `/api/explorer/obs` → `detailHtml :502-539`
(family·hash·tier·method·grade·exclusion, `physical_id_conflict`/`metric_scalars_vary`
badges, size W×H×D with `dims_source` + scope + "unknown — <reason>" fallback, ledger
briefs with canonical J, "Native stored J… not comparable across briefs", response
features, f_load/DI slope/mean DI, "Descended from" lineage or "parent not in this
snapshot", artifact key, physical_id/solver, metrics.json sha256, duplicate/response-
variant links, "Same geometry elsewhere", study attempts with `model prediction (not
measured)` labels). **Not rendered anywhere in Explorer rows: `objective_version`/
`score_id`** (only a DI goal chip when a goal resolves, `explorer_di.js:128-129`);
per-row `band_support` status exists server-side (`query.py:487-524`) but the table
shows only the corridor triple or `cr.status`.

### 2.5 Selection today = one ephemeral tray

The **only** selection mechanism is a session-scoped compare tray: checkboxes
`data-tray` (table ⊕ column, card "compare" label, ATLAS cells/recipe cards),
max 6 keys (`saveTray …slice(0,6)` `:738`), `sessionStorage["hornlab.explorer.tray"]`,
overlay-curves + table view (`:922-940`). Known hazards a designer must fix or route
around: tray values carry **no generation** (re-fetched under the *current* pin;
failures reported as "could not be loaded from this index", `:929-934`); there is no
pin/bookmark/per-horn URL state beyond `?horn=`; no cross-session shortlist object;
no Explorer→Compare handoff (Compare picks two *runs*, warns on scoring comparability,
`app.js:8095-8146`).

**Elites** (`#/elites`) is separate: gate-audit CSVs (`data.py:5548-5567`), filters
Brief/Typology/mode/favorites, cards with hash[:8] prefix matching, J, gate chips,
"Open run →" and "Use in system →" (`#/hw/new?design=…&run=…`, `app.js:6003-6041`).
It is another identity space (hash-prefix, best-cell-per-run) — do not merge its
semantics with Explorer keys. Corridor/cohort columns can mix distances (warned,
`explorer.js:695,715`); Elites pools across gate-audit CSVs by design hash by design.

---

## 3. Design Intelligence in the GUI (the closest existing pattern for QD)

### 3.1 Entry and layout

Single hash route `#/explorer?horn=<key>&gen=<g>`; `tab=improve|history` query params
select the DI tab (`explorer.js:1389`, `explorer_di.js:95-100` ARIA tablist;
`diNavigate :904` rewrites the hash). `hornHref` (`explorer.js:496`) preserves
`gen`/goal and strips `tab/inv/pr`. On a **live** generation Improve/History refuse
to run — "use the published archive" + switch (`explorer_di.js:930-934`): DI is
published-generation-only, by design.

**Improve tab** (`explorer_di.js:980-985`) top-to-bottom: goal bar (goal-kind selector
+ chips, `goalBarHtml :142`; explicit-goal form `goalFormHtml :184`) → diagnosis
summary + status pill (`statusPill :88`, `DI_STATUS :8-19`) → geometry-capability
tri-state ok/refused/not_computed (`geometryCapabilityHtml :248`) → two-column:
finding cards (`findingHtml :341`, one selected, "Other checks (n)" details) | curve
chart (`diCurveSvg :409` or aux DI/loading from `explorer.js:466 auxSvg`) + "Show
numbers" table (`numbersTableHtml :471`) → investigation cards (`investigationsHtml
:566`; wording `DI_TYPE :27`, `DI_AUTHORITY :47`, precedent grades P1–P4 `DI_GRADE :33`,
feasibility/route `DI_ROUTE :42`, rank key) with buttons **Earlier experiments (n) /
Preview geometry / Draft experiment plan / Save as experiment draft / Verify this
horn…** (`:546-552`) — each gated by `inv.actions.X === true` **and** the capability
flag (`:502-506`) → results tray `[data-di-result]` → "Advanced geometry tools"
details (preview-options form + authority compute, `:976-977`). **History tab**
(`historyHtml :806`): lineage reverse/forward for the pinned observation only.
DI tabs mount **no 3D**; charts reuse `charts.js` — no new chart library.

### 3.2 Backend route map (`gui/server.py:415-419,1028-1031` → `design_intelligence/http.py`)

Dispatch: GET `/api/explorer/di/*` → `DIH.get(root, EX.load_snapshot(root,
generation=pinned), parts[2:], q)` — **always a published generation**, no live rows;
POST → `DIH.post(root, parts[2:], body)` loads its own pin.

| Route | Handler | Shape / notes |
|---|---|---|
| GET `atlas`, `atlas-members` | `http.py:118-120` → `atlas.py:59` | `di-observed-atlas-v1` (`atlas.py:192-202`): `atlas_id`, mode physical\|beamwidth, axes, `counts{ranked,plotted,missing_dimensions,outside_display,unmeasured_excluded,outside_cohort,occupied_cells,unobserved_cells}`, `cells[]`; members `di-atlas-members-v1`. Requires exact `gen` (`:111-113`), `show=ranked`, step ∈ {25,50,100,200}. **Identity token** recomputed from `{generation, content_identity, query, axes, step, cohort, band}` and re-checked on member fetch (`atlas.py:130-134`) — the pattern to copy for any selection that must not drift between grid and detail. |
| GET `neighborhoods`, `neighborhood-members` | `http.py:121-123` → `neighborhoods.py:67` | `horn-explorer-recipe-cards-v1`, `POLICY="recorded-recipe-card-v1"`, `status:"experimental"`, basis `identical_recorded_recipe\|singleton`. **"No approximate geometry suppression"** (`:1-5`); identity is recorded-recipe digest only. |
| GET `capabilities` | `http.py:129-130` → `service.py:113-128` | `di-capabilities-v1`: goals, 8 rules (R-*), routes (`exact_parent_refine`, `changed_child_run`, `changed_child_preview_only`, `s8_hybrid_card:false`), index `{status,generation,manifest_digest}`, research_index retrieval `status:"not_validated", recall_at_5:0.1714`, `plan_post`, `preview_post`, `draft_from_plan:false` |
| GET `improve` | `http.py:131-134` → `service.py:133` | `{goal, diagnosis, investigations{items,omitted}, geometry_capability, authority{status,needed}, experiment_setup_check:true}`; needs `key` |
| GET `precedents` | `http.py:135-146` → `service.py:219` | needs `inv`, or `finding`+`op`; else `unknown_investigation` |
| GET `history` | `http.py:147-149` → `service.py:249` | `di-history-v1` for the pinned observation |
| GET `model-readiness` | `http.py:124-127` | exact query `{gen}` and `gen == snap.generation` else `bad_value` |
| POST `plan` | `http.py:220-241` → `service.py:258` | body `{key,inv,goal?,doses?≤8,include_remesh_arm?}`; pure, returns `di-plan-v1`; unknown inv + `authority.needed` → `authority_not_computed` (`service.py:268-271`) |
| POST `authority` | `http.py:242-247` | exact `{gen,key}`; computes knob doses in memory |
| POST `experiment-check` | `http.py:248-257` → `explorer/launchpad.build_experiment` → `experiment_setup.py:218` | exact `{gen,key,plan}`; returns arms with `checks`, `yaml`, `approval_digest`, `ready_to_save`; **scratch only, no writes** |
| POST `experiment-save` | `http.py:258-267` → `experiment_setup.py:322` | exact `{gen,key,plan,approve_digest}`. **Approval-digest gate**: `:325` digest must equal rebuilt arm bytes (`stale_plan`), `:327` `ready_to_save` else `unsupported_route`, `:333` refuses existing output. Meshes each arm CPU-only (`mesh_failed` on timeout, `:314`) |
| POST `preview` / `preview-options` | `http.py:268-285` | `{gen,key,op,dose}` / `{gen,key}`; extra fields → `unknown_field`; `di-preview-v1`, canonical descriptor diff only |

Validation is strict (`http.py:155-186`: 64 KB body cap, ≤512-char strings,
≤64-item lists, depth 12, all numbers finite). Typed errors: `DI_ERROR_CODES`
(`contracts.py:72-76`: `unknown_field,bad_value,nonfinite,too_large,unknown_key,
unknown_goal,unknown_investigation,unknown_operator,stale_plan,path_outside_root,
unsupported_route`, plus `authority_not_computed`/`mesh_failed` raised in service/
experiment_setup) → HTTP 400 `DIError` (`contracts.py:79-84`, mapped
`server.py:1306-1307,1342-1343`); unknown route → `FileNotFoundError` → 404
(`http.py:150,286`). **Missing data is never an error**: typed status inside 200
(`http.py:6`; `service.py:41-46` index `status:"missing"` with `build_command`;
geometry capability tri-state `service.py:184-202`). **Refusals**: nothing solves or
launches (`http.py:8`); no approximate/fuzzy grouping anywhere; live generations
refused upstream. Known cosmetic drift: `refs.py:30` goal kinds
`("historical","selection","explicit")` vs `contracts.py:59` `"historical_brief"` —
behaviour follows `refs`.

### 3.3 The DI user workflow (the template for "select → improve")

1. **Open obs** — results → "View horn" → `#/explorer?horn=<key>&gen=<g>`; `viewHorn`
   GETs `/api/explorer/obs` (`explorer.js:1375`); missing gen → 404 banner with
   "Open current index" recovery (`explorer_di.js:898-902`).
2. **DI tab** — click **Improve** → `#…&tab=improve`; `mountDI` fetches
   `capabilities` + `improve` in parallel, cached (`explorer_di.js:958-961`, 8-entry
   Map `:870-873`, `AbortController` + seq guard `:909-912`, `cancelDI` on hashchange
   `:864-869`). Unresolved historical goal auto-switches to `goal=selection|explicit`
   (`:964-967`) and re-navigates.
3. **Precedent / evidence** — **Earlier experiments (n)** → `GET di/precedents`
   (`:1226-1228`) → `precedentsHtml :578`; "Add to compare" honours the 6-horn tray
   (`:1143-1154`).
4. **Plan** — **Draft experiment plan** → `POST di/plan` with `goal`+`inv`,
   `preserveText=true` so numbers are not re-serialized (`:894-895,1074-1080`); render
   `planHtml :728`: *"Draft: nothing runs from this page"*, arms table
   (baseline_stored / same_route_control / treatment / remesh_noise), measurement,
   acceptance, budget, provenance, Download/Copy.
5. **Edit doses** — `planEditorHtml :689` only for `knob:` operators with a verified
   feasible step; submit validates 1–4 distinct finite non-zero doses (`:1091-1096`)
   then re-`POST di/plan`; refusal keeps the previous validated draft (`:1110-1115`).
6. **Check** — **Check experiment configurations** → `POST di/experiment-check`
   (`:1194-1206`) → `setupCheckHtml :715` with `approval_digest` and per-arm pass/fail + YAML.
7. **Save** — **Save experiment configurations** (only when `ready_to_save`) →
   confirm() → `POST di/experiment-save` with the digest (`:1175-1192`); success text
   *"Saved <manifest>. Nothing was launched."* Files land under `examples/explorer/` only.

Known dead spot: `draft_from_plan:false` (`service.py:127`) makes the
"Save as experiment draft" button (`explorer_di.js:550`) dead code today; the live
path is check→save. Atlas/neighborhoods controls are wired in the results page
(`explorer.js:957,1015,1035,1048`) but have **no dedicated tab** — a QD view would be
the first full-page consumer.

---

## 4. Explore → select → further-work: every existing exit from a stored horn

| Action | UI control | Endpoint / gate | Output | Launches? |
|---|---|---|---|---|
| **Verify this horn…** | "What next?" (`explorer.js:1570,1614-1617`) | `/api/preview` shows exact command + GPU-busy warning, then confirm() → `POST /api/jobs {kind:"verify", args:{run, designs:<design_hash>}}` (`:1596-1613`, `server.py:1204-1234`, `gui/jobs.py:27,355-376`) | new verify tier under the run | **YES**, GPU job |
| **Refine it… / Explore around it…** | wizard (`:1574-1576,1712`) | `POST /api/explorer/draft` (CPU checks) → `POST /api/explorer/save-draft` (with `draft_sha256`) → `POST /api/jobs {kind:"search", args:{config:<saved>, budget}}` (`:1663,1678,1688`) | `examples/explorer/<name>.yaml` + `.brief.yaml` + `.explorer.json` (`launchpad.py:38,448-492`; never overwrites `:470-472`) | **YES** after save + confirm |
| **Let the model propose…** (Bayes) | wizard (`:1576,1629,1666-1676`) | draft → save-draft → `POST /api/explorer/bayes-study {saved, policy}` → `study_spec`+`study_data` (CPU cohort prepare ~30 s) → `create_study` with deterministic idempotency key (`server.py:1032-1045`, `launchpad.py:495-543`; requires lineage sidecar + sha match + `goal=="bayes"` `:506-519`) | study registry + `runs/…cohort/<stem>-<sha12>/offline_scores.json`; href `#/bayes/study/<id>/overview` | **NO solve**; solves stay behind study pages |
| **DI "Improve" plan** | finding cards → plan (§3.3) | `POST /api/explorer/di/plan`, `/di/preview`, `/di/experiment-check`, `/di/experiment-save {approve_digest}` | arm drafts under `examples/explorer/`, manifest | **NO** — *"Draft: nothing runs from this page … This object cannot launch anything"* (`explorer_di.js:758-760,798-799`) |
| **Try with a woofer →** | `#/hw/quick?horn=<key>` (`explorer.js:1571`) | `hw_quick` data (no solve; **drops the `gen` pin** — `hw_quick.js:80,92,109`) | JSON download | **NO** |
| **Elites → Use in system →** | `#/hw/new?design=<hash>&run=<id>` (`app.js:6019-6024`) | hw_new draft/save | system spec | **NO** |
| Export manifest / Study proposals | "More views" (`explorer.js:704,720-721,1073-1078`) | `/api/explorer/manifest`, `/api/explorer/proposals` | JSON download / proposals table | **NO**; published generation only |

**Explicitly not launched from Explorer:** any bayes-study solve, DI experiment arm,
campaign/BO study solve, or anything from the live generation (verify/refine/DI/export
blocked there with "use the published archive" — `explorer.js:1572-1573`,
`explorer_di.js:930-935`). Drafts are configs-only under `examples/explorer`; job
launch is always a separate confirm through JobManager.

### Identity shown / hidden / pooling risks

- **Shown:** `key` (Artifact), `design_hash`, tier, method, grade, generation
  (source strip + "snapshot <gen>"), `physical_id` + solver sha[:10],
  `metrics_sha256`, size + `dims_source` + size scope, canonical brief J with
  `exact_complete` status, native J with "not comparable" caveat, ledger
  grid/DI source/backend, dup/response-variant links, same-geometry elsewhere,
  lineage parent + generation.
- **Hidden in Explorer:** `objective_version`/`score_id` never rendered (see §2.4);
  `content_identity` returned by meta/detail (`query.py:1208,1261`) but surfaced only
  inside DI plan provenance (`explorer_di.js:790`). Per-row `band_support`
  status/reason computed (`query.py:487-524`) but the table shows only the corridor
  triple or `cr.status` (`explorer.js:667`).
- **Pooling risks:** tray keys carry no generation (see §2.5); corridor/cohort
  columns can mix distances (warned, `explorer.js:695,715`) and "Run J" is shown per
  row while only a footnote says versions must match (`:690`); `evidence=all` can list
  rows without metrics. `#/hw/quick?horn=` drops `gen` (§4 table).

---

## 5. QD v2 today (the thing to be integrated — facts, not proposals)

Offline, read-only CPU sidecar in `hornlab_search/design_intelligence/qd_acoustics.py`,
`qd_geometry.py`, `qd_selection.py`, `qd_portfolio.py` (v1), `qd_portfolio_v2.py`
(corrective wave). It reads solved observations, computes evidence, selects portfolios,
writes manifests. It never calls the solver.

### 5.1 Frozen inputs and outputs

Scratch machine data (local, git-ignored): `scratch/qd_archive_2026-12-16_v2/` —
`policy.json`; `CENSUS.json` pinned at **live.db revision 3491** (content_sha
`a5b484519879c4aafddfed590f6154d22d04bb12fca8447d5d6b8424c5b1a719`, ledger sha
`60151334…`, row digest `6fd780b9…`, 40,087 rows, 63 contexts, 14 qualified);
`raw_screen.jsonl.gz` (2,909 acoustic-qualified rows); `descriptors.jsonl.gz` (2,932;
2,858 ok); three portfolios × **26 rows**, 4 slots intentionally unfilled
(`acoustic_performance`, `diverse_mechanisms`, `compact_loading_woofer_ready`);
`portfolios_v2.json`, `nearest_competitors_v2.csv`, `mechanism_attention_variants.json`,
`acoustic_leaderboard.{csv,json}`, `sensitivity_consensus.json` (27 variants, 9
consensus ≥70%, 45 policy-sensitive ≤30%), `common_band_validation.json`,
`raw_replay_parity_v2.json`, `rejected_controls_<portfolio>.jsonl.gz`,
`VERIFICATION_PROPOSAL.json` (**proposed, NOT AUTHORIZED**: 12 stratified targets + 3
anchors, 15 solves, ~9.355 GPU-min lower bound); `atlas/` images
(`00_overview_v2.png`, per-portfolio sheets, per-key `*_iso/front` renders —
rendered from the manifests by `tools/render/render_views.py` in vizenv + matplotlib/PIL
composition; images are scratch-only, evidence records their hashes).

Committed evidence: `docs/evidence/qd_archive_elites_2026-12-16/` (`V2_REPORT.md`,
`V2_RUNLOG.md`, `V2_IMPLEMENTATION_PLAN.md`, `GEOMETRY_CALIBRATION_V2.md`,
`VERIFICATION_PROPOSAL.md`, `V2_portfolio_*.json/.csv`, `V2_nearest_competitors.csv`,
`V2_acoustic_leaderboard.*`, `MANIFEST.json` — 483 file hashes; v1 preserved alongside).

### 5.2 Portfolio JSON shape (top-level and per row)

Top level: `schema:"qd-portfolio-v2"`, `portfolio`, `description`, `policy_id`,
`policy_sha256`, `selection_spec` (mode, variant, regret band, require_loading,
lineage cap fraction), `global_lineage_cap_fraction`, `global_lineage_counts`,
`soft_cap_count`, `selected_count` (26 each), `contexts` (context_id →
`{cap, selected, pool, ordered_candidates, lineage_counts, mechanism_counts}`),
`selected` (ordered rows).

Per selected row (the fields a detail drawer/card would need): identity/context
(`display_index`, `context_id`, `rank_in_context`, `context_cap`,
`acoustic_leaderboard_rank_in_context`); source identity (`design_hash`, `key`
e.g. `runs/<run>/designs/<hash>`, `run`, `profile`, `grid`, `tier`, `distance_m`,
driver/source exit radius+angle); provenance/mechanism (`family`, `brief_name`,
`objective_version`, `native_j`, `n_dof`, `response_digest`, `record_sha256`,
`conv_key`, `size_scope`, `symmetry`, `span`, `construction_label`, `parent_id`,
`recipe_type`, `lineage_broad`, `mechanism_class`, `acoustic_behavior`); evidence
(`evidence_tier`, `confidence`, `metrics_source`); `quality` (H/V mean, RMS, window
miss, HF excursion/min, loading min Re, off-axis max dB, DI mean, islands max,
width/height/depth); `geometry` (mouth/terminal metrics, rollback, route);
`loading_700_1000`/`loading_800_1100`; `common_band` (secondary 18-bin view, may be
unavailable); `selection_rationale`/`selection_reason_code`,
`is_acoustic_leaderboard_modified:false`; `nearest_competitors`
(`nearest_geometric_excluded`, `nearest_quality_excluded` with key/hash/context/
distance/status/veto reasons); `missing_evidence` (e.g. `hf_16k_not_verified…`,
`dense_loading_missing_sparse_n1`, `installed_system_woofer_crossover_not_verified`,
`historical_18_bin_grid_uncertainty_common_band_secondary`,
`geometry_policy_provisional_G2_blocked`, …); `cvt_vector`; raw replay fields
(`raw_replay_status`, `raw_replay_home_status`, `raw_replay_parity`, `response_sha256`).

### 5.3 Semantics the UI must not violate

- Three separate portfolios, 26 rows each, 4 declared slots intentionally unfilled:
  `acoustic_performance` (quality-first per context, no lineage weighting; median
  worst RMS 2.34°, 22 FAV-010/4 FAV-008, 3 mechanisms); `diverse_mechanisms`
  (mechanism/lineage-aware, 2° regret band, global soft 30% lineage cap; 9 mechanisms;
  FAV-010 11/26 = 42%, median worst RMS 3.69°); `compact_loading_woofer_ready`
  (compact/loading preference, 30% cap; median width 499 mm, median worst RMS 4.25°,
  loading sparse).
- The acoustic leaderboard is separate and unchanged; diversity selections never
  rewrite native J/F/L or the acoustic ranking.
- **Contexts are incompatible for acoustic ranking**: key includes profile, grid,
  tier, distance, exit radius, conv key, scope. There is no cross-context pooled score.
  Note `context_id` (`qd_portfolio_v2.py:103-110`) carries **no `score_id`, objective
  version or brief hash** — a GUI selector must join score identity from the
  snapshot/replay via `(run, design_hash)`, never from the census row.
- Common-band view is secondary only; some rows unavailable.
- Soft lineage attention: 20/30/40% caps all stop at FAV-010 11/26 (42%);
  unrestricted 17/26 (65%); structural floor documented.
- All selected rows provisional 8 kHz; loading sparse (most 1–2 bins, one dense
  6-bin row); installed-system evidence missing; geometry calibration G2
  provisional/blocked (no human labels); verification proposal not authorized.

### 5.4 QD v2 source entry points

`qd_portfolio_v2.py`: `corrective_policy()`, `classify_profile/lineage/mechanism`,
`acoustic_behavior`, `read_expanded_census`, `load_v2_pools`,
`select_quality_first`, `select_mechanism_hierarchical`, `order_context_candidates`,
`merge_context_orders`, `build_portfolios_v2`, `mechanism_attention_variants`,
`acoustic_leaderboard`, `sensitivity_consensus`, `common_band_validation`,
`replay_portfolios_v2`, `verification_proposal`. **No `main()`/`__main__` in v2** —
pipeline entry is `scratch/run_v2_pipeline.py` etc. Helpers: `qd_selection`
(`preference_key`, `quality_summary`, `fit_cvt`, `evaluate_selection`, `jaccard`),
`qd_geometry` (`geometry_distance`, `acoustic_veto`, `record_descriptor`,
`DISTANCE_POLICIES`), `qd_acoustics` (`indexed_metrics`, `common_band_w1`,
`raw_measure_common_band`, `replay_raw`). Tests: `tests/test_di_qd_portfolio.py`
(36 passed at last run; DI/geometry focused tests 17 passed). Committed as
`1e6cca65` on `task/rev55-sci-2026-12-11`. v1 CLI (`qd_portfolio.py:993-1037`)
`census|raw-screen|descriptors|select|replay|niches|all` preserved.

**Does not exist yet:** no `/api/qd*` routes; no QD HTTP dispatcher comparable to
`design_intelligence/http.py`; no static JS/CSS or hash route for QD portfolios; no
navigation entry in `index.html`; no GUI fixtures/browser tests for QD views; no
QD-specific job kind (QD is read-only selection over existing solves); no mapping
from QD census revision 3491 to a published Explorer generation beyond
`key`/`design_hash`/`run`; atlas images not web-servable (scratch-only, hash-pinned
in evidence).

---

## 6. Reusable seams (ranked by direct applicability to a QD view)

1. **`mountDI` controller pattern** (`explorer_di.js:864-961`): seq guard + abort +
   8-entry cache + `cancelDI` on hashchange; `diFetch :883-896` with `preserveText`
   variant for byte-exact payload echo (needed for digests). Copy this, not ad-hoc fetch.
2. **All state in the hash** (`diNavigate :904`, `diHref :80`) with `?gen=` snapshot
   pinning and the `missingExplorerGeneration` 404 → "Open current index" recovery
   (`:898-902`).
3. **Typed missing-data-in-200**: `index_state` `status:"missing"` + `build_command`;
   `geometry_capability.status` tri-state (`service.py:184-202`) — the shape for QD
   `missing_evidence` / unavailable `common_band` rows; never a 500 for absent data.
4. **Action gating = `inv.actions.X` ∧ capability flag** (`explorer_di.js:502-506`) —
   a QD card copies the same double gate (`plan_post`, `preview_post`,
   `draft_from_plan:false` precedent keeps dead buttons hidden).
5. **Identity token re-check** between grid and detail (`atlas.py:130-134`,
   `neighborhoods.py:150-151`) — adopt for portfolio→horn navigation so a row shown
   in a portfolio can never silently resolve to a different snapshot's horn.
6. **Approval-digest save flow** (plan→check→save in §3.3; writes only under
   `examples/explorer/`, explicit "nothing was launched" copy) for any
   portfolio→draft handoff; launchpad draft→save-draft→jobs (§4) for the actual launch.
7. **Bounded member paging** (`PAGE_SIZE=20`, `has_more`) in atlas/neighborhoods members.
8. **Backend joins already present:** `data._elite_run_info` (`data.py:5496-5545`,
   heatmap-cell-by-`design_hash` join), `query.run_query(_rank_consumer=…)`
   (`query.py:1013-1045`), `band_support` (`query.py:487`), `launchpad.QD_DEFAULT`
   emission (`launchpad.py:51,243-251`), `/api/explorer/mesh` + `view3d.js` for
   QD atlas-sheet replacement, `tools/render/render_views.py` for server-side thumbnails.

---

## 7. Gaps and open design questions

**Missing entirely** (verified by grep — zero hits in `gui/static/**` for
`portfolio|nearest_competitor|missing_evidence|selection_rationale`):

1. **A portfolio object** — no nameable, URL-addressable, cross-session N-row
   selection (today: 6-key ephemeral tray, generation-less keys, `explorer.js:736-738`).
2. **Per-row rationale surface** — context/display-index/rank-in-context/
   `selection_rationale` have no column or card anywhere; explainability exists only
   for single-horn DI *improvement* plans.
3. **Nearest competitors** — no "what it beat in its cell" affordance (data exists in
   `nearest_competitors_v2.csv` + per-row JSON).
4. **`missing_evidence` as first-class UI** — Explorer shows per-row unknowns in list
   counts only; portfolio-level "what we don't know about these 26" is unrepresented.
5. **Cross-generation identity view** — `?gen=` pins one world at a time; no
   same-`key`/`design_hash` diff across generations. QD census rev 3491 vs published
   generation mapping is undefined.
6. **Context caps in UI** — cohort filtering exists; portfolio context grouping/caps do not.
7. **Selection export/approval** — no manifest export, no `approve_digest`-style gate
   for "promote selection to further work"; nearest precedents are DI experiment-save
   and launchpad draft→save-draft.
8. **Routes/DTOs/fixtures** — no QD dispatcher, no strict-DTO contract (cf.
   `contracts.py`), no browser/API tests. Only archive-reader tests exist
   (`tests/test_gui.py:542,551,569`); `tests/test_gui_views_elites.py` covers
   gate-audit CSVs, not archive cells.

**Decisions the design must make explicitly (with the constraint that forces each):**

- *Where does QD live?* Explorer tab next to atlas/neighborhoods (which already lack
  a dedicated tab — `explorer.js:957,1015,1035,1048`), new hash route, or inside
  Elites? Each inherits different identity semantics (snapshot keys vs hash-prefix
  vs live.db rows). This is taken up in [01_DESIGN.md](01_DESIGN.md).
- *Which database does it read?* `live.db` read-only vs a separately published QD
  artifact — and who publishes/authorizes it. Live-generation DI is refused by design
  (`server.py:416-417`); confirm QD inherits that, given its census is a frozen
  live.db export. No sanctioned route exists for either today.
- *How is score identity shown?* QD rows carry no `score_id`; Explorer rows don't
  render `objective_version`/`score_id` either (open question whether deliberate or
  unplumbed — `_row_public query.py:657-672`; nothing in the snapshot payload exposes
  it per observation). A selector must join identity from snapshot/replay and refuse
  cross-version/cross-context ranking (`SCORING_REFERENCE.md:56-68`, `exact_complete`
  only, `band_support` is a refusal not a zero — `query.py:487`, `atlas.py:145-148`).
- *CMA-ME cells displayable together?* v3 vs v4-w1 protocols must not be pooled;
  whether indexing cells into Explorer occurrences is acceptable (it would change
  generation/content identity — needs an ADR, `explorer/build.py:46`). Today cells
  and census rows are unconvertible; the design must not imply they are one list.
- *Tray first?* Gen-scoping the compare tray (`gen|key`) is arguably a prerequisite
  fix regardless of QD (`explorer.js:736-738,929-934`). Related: `#/hw/quick?horn=`
  drops the `gen` pin (`explorer.js:1571`) — is cross-generation resolution by key
  considered safe there by design?
- *Atlas images:* serve scratch assets (hash-pinned) vs render on demand via the
  existing mesh endpoint — note evidence copies contain hashes, not images.

**Constraints to design within (owner rules, `AGENTS.md`):** one constant beam angle
per plane (H 75–85/V 45–55 for 80×50, ~5° RMS soft reference, H/V equal weight,
report each plane's angle and wobble); source/score/fidelity identities never pooled
(never pool J/F/L across objective versions, 2 m vs 10 m, grids, source exits,
profiles); no 16 kHz claim without stored support; no whole-loudspeaker claim from a
freestanding horn; product size is a soft preference, not a refusal; missing data
typed and visible, never zero; Explorer GET routes read-only and generation-pinned
(no descriptor builds/raw BEM/heavy clustering in GET; cached/pinned manifests;
stable ordering/pagination; no unsafe path traversal; no live `CURRENT` overwrite);
drafts under `examples/explorer` only, never auto-launch; QD read-only sidecar — no
solver import in GET, no GPU/queue/objective changes; one GPU solve at a time,
machine-wide. Owner-facing evidence must include explicit missingness (16 kHz absent,
loading sparse, installed-system evidence missing, 42% lineage structural floor).

---

## 8. Entry-point index (for the next agent's first hour)

| Need | Go to |
|---|---|
| Run the GUI | `hornlab-search gui` (127.0.0.1:8765) |
| Explorer list / horn page / DI tabs | `#/explorer`, `#/explorer?horn=<key>&gen=<g>&tab=improve` |
| CMA-ME archive view | `#/run/<id>/archive` → `GET /api/archive/<run>` (`data.py:1668-1692`) |
| Reference implementations to copy | `explorer_di.js` (mountDI/diFetch/gating), `design_intelligence/http.py`+`contracts.py` (DTO/typed errors), `atlas.py` (identity token, member paging), `explorer/launchpad.py` (draft→save→jobs), `explorer/experiment_setup.py` (approval digest) |
| QD v2 data (committed) | `docs/evidence/qd_archive_elites_2026-12-16/` (`V2_REPORT.md`, `V2_portfolio_*.json/csv`, `V2_nearest_competitors.csv`, `MANIFEST.json`) |
| QD v2 code | `hornlab_search/design_intelligence/qd_portfolio_v2.py` (`build_portfolios_v2`, no CLI main), `qd_selection.py`, `qd_geometry.py`, `qd_acoustics.py`; tests `tests/test_di_qd_portfolio.py` |
| CMA-ME code | `hornlab_search/search/cma_me.py`, `config.py:47,56,1007-1090` |
| Scoring identity rules | `docs/knowledge/SCORING_REFERENCE.md` §1; `explorer/query.py` (`band_support`, `_rank_consumer`, generation pin) |
| Downstream design + runbook | [00_RUNBOOK.md](00_RUNBOOK.md), [01_DESIGN.md](01_DESIGN.md), [02_BRIEFS.md](02_BRIEFS.md) in this folder |

*Provenance: §§1–4, 6–7 verified by three read-only lanes (CMA-ME connectors, DI GUI
map, explore→select→improve map) with path:line evidence; §5 carried from the QD v2
handoff context. Files touched by the mapping: none.*
