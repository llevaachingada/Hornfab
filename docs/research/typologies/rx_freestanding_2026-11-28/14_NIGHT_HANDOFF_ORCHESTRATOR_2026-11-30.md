# Night handoff for a local orchestrator agent: R-OSSE v2 directivity + compact home horn (2026-11-30, 19:30 EST)

Owner of this file: the senior directional-program agent (this session). Successor: a **local orchestrator agent**
running the GPU queue through the night with small optimization runs, exploratory batches, parameter tweaks and
circle-backs, and keeping a written trail. Read this file top to bottom before acting. It expands
[13_PROGRAM_STATE_2026-11-30.md](13_PROGRAM_STATE_2026-11-30.md) (the running ledger, sections 5-9); where they
disagree, the newer timestamp in 13 wins for facts, this file wins for the plan and the decision rules.

You have room to think. The work packages below are directions with evidence and decision rules, not a script. You
are expected to read results, form hypotheses, choose the next small experiment, and write down why. What you may
not do is invent a research basis, change frozen contracts, or spend GPU on large campaigns without the gates here.

---

## 0. Kickoff prompt (paste into the local orchestrator)

> You are the night orchestrator for the HornFab directional program. Canonical checkout
> `C:/Users/hunte/Hrns/hornlab-search`; interpreter `.venv\Scripts\python.exe`. Read, in order: `AGENTS.md`,
> `docs/knowledge/SIZE_POLICY.md`, `docs/research/typologies/rx_freestanding_2026-11-28/14_NIGHT_HANDOFF_ORCHESTRATOR_2026-11-30.md`
> (this file), then sections 5-9 of `13_PROGRAM_STATE_2026-11-30.md`. Keep the single GPU fed with SMALL jobs
> (single evaluations, one-factor batches of <= 12, CMA <= 40 valid) through the detached night queue, one GPU solve
> at a time, `HORNLAB_GPU_LOCK=refuse`. After each night finishes: read results, plot isobars/beamwidth, compare with
> the matched reference, write a dated finding into doc 13 section 10 (create it), decide the next batch with the
> decision rules in section 6 of the handoff, dry-run it, launch it. Never commit, push, edit the production
> scorer, briefs already used by runs, frozen family files, `.venv`, or another agent's files. Never kill julia or a
> runner you did not start. Stop and leave a note for the owner if a STOP condition in section 6 fires.

---

## 1. Authority and hard rules

| Allowed without asking | NOT allowed (stop, write a note for the owner) |
|---|---|
| Single-eval / one-factor batches (<= 12 jobs) on the families and briefs listed in section 3 | Any CMA > 40 valid, any BO campaign, any new brief or brief edit, any brief other than those in section 3 |
| CMA runs of <= 40 valid **when a decision rule in section 6 authorizes it** (at most 3 CMA runs per night in total) | Editing `objective/*`, `metrics/*`, the v11 scorer, `FREQ_GRIDS`, gate thresholds after seeing data |
| CPU replay, isobars, term audits, HF exports, field/axis probes, ledgers | Editing existing family files or their digests (`sculpted_rosse_meridians_v1`, `sculpted_rosse_dir_v2/v2f/v2p`, V2-V5, `directional_parent_v1`) - add a NEW family version instead, with tests and a registry line, only per section 5 W5 |
| Writing new config YAMLs (new names; never overwrite a config that has run) | Overwriting/deleting `runs/`, `scratch/`, evidence dirs, superseded configs (owner may delete) |
| Appending jobs to a running night file (live reload is supported; job ids never repeat) | Git operations of any kind (only the parent integrator commits) |
| Widening a search bound **only to the kernel's own validity floor/ceiling** after a bound-pin watchdog stop, with `pin_ignore` for that one knob | Loosening any validity guard, tolerance or the 1.10x size ceiling; removing a refusal; `--size-policy-exception` text that claims an approval not recorded in section 1.1 |

### 1.1 Recorded owner decisions you rely on (2026-11-30)
- Product size is a soft cost, never a refusal (AGENTS.md + `docs/knowledge/SIZE_POLICY.md`). size5 cost
  `((u-1)/0.05)^2`. **Owner-approved exception: hard ceiling 1.10x instead of 1.30x** for the home hi-fi briefs
  (owner 16:47 "way too large for home hi-fi", 17:19 "retain ... 1.10x hard guard", 17:23 same). Pass it as
  `--size-policy-exception "owner-approved 2026-11-30: ..."` (command jobs) or `size_policy_exception:` (search jobs);
  copy the exact strings already in `runs/nights/rd2c_home400B_2026-11-30.yaml` / `fav010_mrn_2026-11-30.yaml`.
- Compact home target (owner 17:23): two-way, 10-12 in woofer below the horn; preferred box **400 x 340 x 250 mm**
  (W x H x D). Experimental briefs A (80x50, V 40-60 from 1500 Hz) and B (80x60, V 50-70 from 1250 Hz). B chosen for
  the limited campaign (section 2.3). Standalone 50 deg V at 1 kHz is NOT the goal.
- FAV-010 is the **large acoustic reference** (567 x 436 x 416 mm). Never force it into the compact box, never alter
  its recipe. The owner explicitly asked (18:29) to remove its midrange narrowing: that work runs on the 80x50
  size5 brief (600 x 480 x 480) where FAV-010 fits.
- Do not pool V2/V3/V4/V5 or v1/v2/v2f/v2p rows as identical observations; separate identities, replay only.
- Production scorer v11 is frozen. A per-plane DI/NACC onset fix is a PROPOSAL only (section 5 W6).

### 1.2 Machine rules (AGENTS.md)
One GPU solve at a time, machine-wide. Detached queue only (`tools/night_queue/launch_detached.ps1` +
`queue.ps1`), chained with `-WaitPid <controller> -WaitMatch <night-name>`. Never `taskkill` julia; never kill a runner
you did not start; never `/T`. The runner does GPU hygiene. Interpreter `.venv\Scripts\python.exe` only.

---

## 2. Where things stand (19:30 EST)

### 2.1 Live queue
| order | night | content | controller |
|---|---|---|---|
| 1 | `fav010_mrn_2026-11-30` (RUNNING, 31 jobs, ~2 min each) | FAV-010 midrange-narrowing variants: v2 one-factor `mrn01-12`, v2f mouth finish `mrnf02-12`, v2p per-plane lip `mrnp01-08` | 70316 |
| 2 | `rd2c_home400B_cma2_2026-11-30` (waits on 70316) | compact CMA `rd2c_B_cma_s98`, **v2p**, 40 valid, seed = s97 best `a85476587cc4`, `g_exponent` low bound 2 (kernel floor), `pin_ignore: [g_exponent]` | 29412 |
| held | `rd2_fav010_2026-11-30` (`pause: true`) | oversized FAV-010 v2 campaign, superseded - do not start | - |

Status: `.venv\Scripts\python.exe tools/night_status.py`; logs `runs/nights/queue_*.log`, `runs/nights/<night>/summary.jsonl`,
per-job logs `runs/nights/<night>/<job>.log`.

### 2.2 FAV-010 midrange narrowing (80x50 size5 brief; FAV-010 native J 4.073, run `runs/20261130T211356Z-screen-2a9be1`, hash `29362ea758c4`)
H/V -6 dB beamwidth (deg) at 643 / 828 / 1065 / 1370 / 1763 / 2269 / 2573 / 2919 Hz:

| design | change | J (native) | H | V |
|---|---|---|---|---|
| FAV-010 | reference | 4.073 | 81 64 63 79 78 83 79 80 | 98 78 59 49 44 57 54 52 |
| mrn05 | q 4.5 (later mouth-dominated flare) | **4.057** | 82 67 67 77 76 78 75 75 | 99 80 61 52 49 51 49 48 |
| mrn07 | apex_shift 0.80 | 4.076 | 84 70 72 83 83 81 81 80 | 99 81 64 55 52 53 54 54 |
| mrn03 | angle_h 40.5 | 4.075 | 82 65 69 82 82 87 84 84 | 100 80 59 49 44 57 54 50 |
| mrn09 | apex_radius 0.40 | 4.137 | 82 68 76 86 88 87 84 84 | 99 79 60 54 59 60 57 55 |
| mrn10 | tmax 0.93 | 4.204 | 80 63 62 78 76 83 79 80 | 98 78 58 49 42 58 54 50 |
| mrn06 | q 6 | 4.294 | 83 68 67 76 74 76 72 73 | 100 81 63 54 50 48 45 45 |
| mrn04 | angle_h 43 | 4.328 | 83 65 75 85 87 90 89 88 | 101 81 59 48 44 57 53 49 |
| mrn01 | width 520 | 4.392 | 87 68 61 76 77 84 81 80 | 101 80 60 49 43 58 56 52 |
| mrn08 | apex_shift 0.75 | 4.491 | **89 77 82 86** 84 80 81 79 | 102 88 75 62 53 52 54 55 |
| mrn02 | width 480 | 4.853 | 93 73 60 69 77 80 83 80 | 104 81 61 48 42 57 57 54 |

Reading so far (mechanism, not a verdict): the 0.8-1.1 kHz H dip is the classic CD-horn midrange narrowing just above
the mouth intercept (mouth 567 mm already exceeds Keele's ~454 mm for 80 deg at 700 Hz). An **earlier rollback**
(apex_shift down) acts like Keele's secondary mouth flare and removes it (mrn08), but uniformly it also widens V below
~1.3 kHz, which the 80x50 brief charges. A later mouth-dominated flare (q up) removes the V pinch/rebound at 1.7-2.3
kHz. Narrowing the mouth only moves the dip up. Hence `v2p` (H-only early rollback) and `v2f` (staggered rim) are
queued. 828 Hz has lambda 414 mm ~ horn depth: keep the rim/return diffraction hypothesis open (W3).

### 2.3 Compact home brief B (`room_landscape_80x60_700_hf1440_v11cd_home400B`, box 400 x 340 x 250)
- CPU replay of 3329 stored home700 responses under A and B (no solve): rank agreement 0.999; nothing stored is both
  compact and good (all in-box rows are E6/BLD lineage, J_ac >= 6.85). Evidence `docs/evidence/compact_home_2026-11-30/`.
- B chosen: DI match at crossover (12 in piston -6 dB width at 1.2 kHz ~ 68 deg, 10 in ~ 84 deg), smaller onset-to-XO
  gap, smaller onset-blind DI penalty.
- Night 1 (4 FAV-010 descendants + 16 Sobol): best native J 7.375 (Sobol k02, 338x276x238).
- CMA s97: 31 valid, native **J 6.443** (`a85476587cc4`, 382 x 324 mm, u 0.965, size cost 0; run
  `runs/20261130T230033Z-screen-f3f406`), watchdog stop at `g_exponent` low bound 3. Beamwidth (same freqs as 2.2, from
  250 Hz in the file): H dips to 71 at 1.37 kHz then 77-83; V 89 / 73 / 59 at 1.07 / 1.37 / 1.76 kHz, 58-63 above
  (B corridor 50-70 from 1250 Hz -> V is ~3 deg too wide at the onset).
- Gap to FAV-010 is mostly physics (mouth ~0.6x area): loading 1.7-2.5 vs 1.14, dislope, cd_di_std, flatness,
  off-axis smoothness. Part of it is a scoring bias (2.4).

### 2.4 Scoring audit (frozen v11; read compact rows with this in mind)
`cov_profile` honours the V onset with `cov_below_f0: one_sided`. `cd_di_std` and `cd_nacc` use the CD band 700-8000 Hz;
`dislope`, `di_roughness` use f >= f0_hz (700). So V widening between 700 Hz and the V onset is still charged.
Counterfactual (`tools/analysis/v_onset_term_audit.py`): large stored designs median 0.14-0.15 J; **compact designs
median 0.57 J, up to ~2 J**. This biases the optimizer toward bigger mouths. Not fixed (scorer frozen) -> W6.

### 2.5 HF verification (V4 E6 lane, 4-12 kHz gate 2, done)
`docs/evidence/directional_campaign_2026-11-30/hf_gate_v4_sweep.txt`: 2 CANDIDATE (`48c97d108a59` = V4 s55 best,
`4a10d495da36`), 13 fail (mostly G2: no >= +2 deg H widening at 5.3-7.5 kHz vs E6; 5 also G3/G4). The E6 throat lane
is deprioritized; its HF candidates stay recorded.

### 2.6 Known pitfalls (cost us time today)
- RESOLVED 20:30: the "replay parity" gap was a CONFIG bug, not replay: configs with an inline `brief:` are loaded as
  already merged, so top-level `target`/`weights` win. Writers must copy target/weights/objective/grid together with the
  brief (fixed in `rosse_dir_v2_config.py`; guard `tests/test_inline_brief_target_consistency.py`). Compact rows before
  20:30 (home400B night 1, s97, s98, xc01/02) were scored on the 80x50 V target; their TRUE B scores are in
  `docs/evidence/compact_home_2026-11-30/truebrief_B/` (ranking unchanged). Any new config: assert target == brief.target.
- `compact_replay.py` measures size itself from mesh bbox; replay's own `size_utilization` is the original run's box.
  `osse_rollback` rows have no bbox -> size unmeasured (never assume 0).
- The mesh is ~3 mm deeper than the generator grid (k05 refused post-mesh at 276.1 > 275). Pre-select with a margin.
- Strict resume refuses a budget smaller than the cumulative cap (s55 resume). Use a new seed/config instead.
- The admission guard refuses 1.10x briefs without the exception string; dry-run catches it (`--dry-run`).
- The directional HF gate's axis probe takes minutes per case: run it in the background, no short timeouts.
- In Git Bash, `ps -W` does not show command lines; use PowerShell `Get-CimInstance Win32_Process`.

---

## 3. Families, briefs and references you may use tonight

| family (generator `rows.type`) | what it is | knobs | identity notes |
|---|---|---|---|
| `sculpted_rosse_dir_v2` | R-OSSE meridian kernel (`geometry/_sculpted_rosse_v1.surface`) with 11 physical knobs; FAV-010 seed reproduces exactly | `g_height_mm g_width_mm g_angle_{h,v,d}_deg g_exponent g_k g_q g_tmax g_apex_radius g_apex_shift` | width/height knobs = realized outer W/H (rolled lip included, <= 0.2 mm); depth not a knob (apex radius rho -0.69, diag angle -0.45, apex shift +0.35) |
| `sculpted_rosse_dir_v2p` | v2 + per-plane lip | + `g_apex_shift_v g_apex_radius_v` (H = base knobs, 45 deg = mean) | equal H/V = v2 exactly |
| `sculpted_rosse_dir_v2f` | v2 + kernel mouth Finish | + `g_h_setback_mm g_v_projection_mm g_roundover_mm g_finish_start` | zero finish = v2 (2.4e-4 mm); positive roundover refused (secondary turn) - use <= 0 |
| `sculpted_rosse_meridians_v1` | FAV-008/010 archived bodies | R or K knob sets | reference only; never edit |
| `directional_throat_v2..v5`, `directional_parent_v1` | E6/BLD throat lane | see docs 08-12 | deprioritized; HF candidates recorded |

Config writers: `tools/geometry/rosse_dir_v2_config.py` (`--brief --bound KEY=LO:HI --set KEY=V`),
`tools/geometry/rosse_dir_v2f_config.py`, space filling `tools/geometry/sobol_seed_configs.py` (generator refusals
recorded; it does NOT apply the brief's hard ceiling - pre-filter u <= 1.10 with a 3 mm depth margin, see
`home400B/sobol/selection.json` for the pattern). v2p configs: copy a v2 config, set `rows.type`, add the two `_v`
knobs and bounds (see `fav010_mrn_p/*.yaml`).

| brief file (`examples/briefs/cd_v11_2026-11-20/`) | use |
|---|---|
| `room_landscape_80x50_700_hf1440_v11cd_size5_2026-11-30.yaml` (600x480x480, 1.10x) | FAV-010 large-reference work (W1-W3) |
| `room_landscape_80x60_700_hf1440_v11cd_home400B_2026-11-30.yaml` | compact work (W4); primary |
| `room_landscape_80x50_700_hf1440_v11cd_home400A_2026-11-30.yaml` | compact, CPU replay of B rows only (never a GPU run unless the owner asks) |
| `..._compact450_2026-11-30.yaml` | superseded, never run |

Reference rows (native J, never re-solve just because a brief changed): FAV-010 4.073 (80x50); FAV-010 v2p mrnp01 3.907 (80x50,
midrange narrowing removed); compact s98 best 0af34bfddc64 true-B J_total 5.671 (night 3 control re-evaluates it natively under B).

---

## 4. Research basis (what you must ground decisions in)

Read the cited repo notes before proposing a new mechanism; quote them in your findings. Web sources are already
summarized in the repo; re-read them there.

1. **Keele 1975, "What's so sacred about exponential horns?" (AES 1038)** and **Kolbrek 2008, "Horn Theory"
   (audioXpress)** - summarized in `docs/research/typologies/RETURNED_LIP_CD_BACKBONE_WEB_REPORT_2026-11-25.md` and
   `HORN_WHITEPAPERS_2026-11-15.md`. Mouth size rule `X = 25,400 / (theta * f)` mm (scoped to sphere-segment CD horns;
   a guide, not a limit, for OS/R-OSSE). **Midrange narrowing** (beamwidth dips to 40-50 % near the intercept) and its
   fix: a **secondary mouth flare** (last ~1/3 at ~2x angle) that reduces the effective source size in that band.
   Independent H/V: aspect ~ theta_H/theta_V, intercept ratio ~ (theta_H/theta_V)^2.
2. **Henricksen & Ureda 1978, Manta-Ray (JAES 26(9))** - non-radial walls avoid waistbanding; tall non-radial mouth;
   mouth flare (abstract/snippets only; paywalled - say so when citing).
3. **Geddes (OS waveguides, US 7068805; diyAudio "Geddes on Waveguides")** - pattern narrows briefly before widening
   because of mouth diffraction (single-slit); mouth flare/roundover ~lambda/4 (rule of thumb) to lambda/2 at the
   lowest controlled frequency; the mouth treatment is outside the OS equations.
4. **Batik R-OSSE / ATH** - rollback terminates into free air and lowers edge diffraction; k sets the DI slope trend;
   extended rollback (> 180 deg) increases LF off-axis ripple (sound wraps around). Repo: `docs/knowledge/typologies/osse_ath.md`,
   `rolled.md`, `sculpted_rosse_crowe.md`.
5. **AudioHorn RX / X-Shape** - free-standing rounded termination as an explicit design factor; diagonal profile design
   matters; vendor claims are hypotheses. Repo: `02_AUDIOHORN_RX_AND_CROSS_WAVEFRONT_RESEARCH.md`,
   `03_FIELD_DIAGNOSTICS_AND_EXPERIMENT_MATRIX.md` (section 3: termination as a factor, return radius anchors 20-50 mm,
   matched pre-return core), `04_SOURCE_REGISTER.md`.
6. **CD backbone / rolled-lip evidence (2026-11-25)** - `docs/evidence/cd_backbone_2026-11-25/README.md`,
   `docs/evidence/cd_variants_2026-11-25/README.md`, `docs/knowledge/typologies/cd_backbone.md`: waistbands move with
   body/throat length rather than vanish; conical bodies trade HF width against a 2-4 kHz waistband and loading.
7. **Two-way system logic** - the horn's V pattern near crossover meets the woofer's beaming; match DI at the crossover
   rather than maximizing standalone V control (piston -6 dB width ~ 2 asin(1.6/ka)). Cabinet diffraction and the
   summed field are separate questions (`02_...` section on cabinet; owner wants horn first).
8. **Size policy and scoring** - `docs/knowledge/SIZE_POLICY.md`, `docs/knowledge/SCORING_REFERENCE.md`,
   `docs/knowledge/README.md` (read the relevant family card before acoustic decisions; CLAUDE.md requires it).

Principle: every batch you launch must name (a) the mechanism it tests, (b) the source in this list, (c) the observable
that would confirm or refute it (a beamwidth band, a term, loading), and (d) the matched control row.

---

## 5. Work packages (directions; you choose the order within the rules)

### W1 - FAV-010 midrange narrowing: finish, read, circle back (highest priority, 80x50 size5 brief)
1. When `fav010_mrn` finishes: tabulate all 30 rows like 2.2 (`tools/analysis/isobar_compare.py` for plots; the inline
   beamwidth snippet in doc 13 section 9 for tables). Classify each by: H min over 0.7-1.2 kHz, V at 1.07/1.37 kHz, V
   pinch-rebound (max 2-2.7 kHz minus min 1.4-2.0 kHz), J and its terms (load, cov_profile, cd_*, offaxis_smooth).
2. Hypotheses to settle with those rows: (a) H-only early rollback (v2p) keeps the H fix without the V widening;
   (b) a staggered rim (v2f setback) attacks the 828 Hz dip that apex shift alone leaves at ~70 deg; (c) q 4.5 and
   apex 0.80 effects are additive (mrnp04/07, mrnf09-12).
3. Circle back with a **small CMA (<= 30 valid) on a reduced subspace** only if a variant beats FAV-010 by >= 0.05 J
   native AND keeps H >= 72 deg over 0.8-1.1 kHz: search only `g_apex_shift, g_apex_shift_v, g_apex_radius,
   g_apex_radius_v, g_q, g_angle_h_deg` (+ the 2 most useful finish knobs if v2f wins) by fixing the other bounds
   (`search: false`, lo = hi = seed), seed = best variant, sigma 0.15. This is the "tweak and circle back" loop.
4. If nothing beats FAV-010 on J but the waistband is gone, that is still a result: report the J trade-off term by term
   (likely V below 1.3 kHz on the 80x50 brief) and replay the best rows under brief B on CPU (the compact target
   tolerates wide V below 1250 Hz).

### W2 - Mouth-diffraction diagnostics (CPU, no new physics claims without fields)
- For FAV-010, mrn08 and the best v2p/v2f row: compare H polars at 828 Hz (level at 30/40/50/60 deg; see doc 13 sec 9).
- Optional, only if traces exist for those runs: `hornlab_search/solve/traces.py::field_from_traces` exterior field
  plane at 828 Hz, per `03_FIELD_DIAGNOSTICS...` P0 (validate against stored p_h first; report the error). If traces are
  not saved, record "not available" - do not re-solve just for pictures tonight.

### W3 - Termination / rim (RX-style) branch
- v2f knobs map to RX doc 03 section 3: H setback (non-planar rim), V projection, roundover (concave only), finish start.
  If any v2f row helps, run a second one-factor batch around it (setback 10/50, finish_start 0.68/0.84, V projection
  10/30). Keep the pre-return core identical (only finish knobs move) - that is the matched-termination comparison
  doc 03 asks for.
- Remember R-OSSE caution: more wrap is not monotonically better (LF off-axis ripple). Watch `offaxis_smooth`, `rip`.

### W4 - Compact home horn (brief B) - the product track
1. Monitor `rd2c_B_cma_s98` (v2p, 40 valid). Decision rules in section 6. Plot its best vs s97 best vs FAV-010.
2. Transfer W1 learnings: if H-only early rollback or q 4.5 helped FAV-010, test the same deltas on the compact best
   as a one-factor batch (<= 8) before any further CMA.
3. Targets to report for every compact candidate (owner request): measured W x H x D (mesh), J_acoustic and size cost
   separately, lfp20/lfp50 loading, H/V beamwidth curves, V control onset (first f above which V stays 50-70),
   H waistband, V pinch-rebound, offaxis_smooth. Prefer the smaller design when J_ac is within 0.1.
4. Do not let the optimizer solve directivity by size: if the CMA best sits at u > 1.0 with size cost < its J gain,
   report it but also report the best u <= 1.0 row.
5. A-brief check: replay the B rows under A on CPU (`compact_replay.py --source-brief room_landscape_80x60_700_hf1440_v11cd_home400B`).

### W5 - Typology exploration (small, grounded; one at a time; stop after one batch if nothing promising)
Candidates with a research basis and existing generators. Check the family card first.
- **OSSE "ext throat" (`home_ext_throat_v11_open`, best stored J 3.10 at 708 x 475 x 408 - the strongest 80x50 family)**:
  can its generator be bounded to the compact box? If its config exposes mouth W/H/length, write a compact Sobol (16)
  under brief B. Card: `docs/knowledge/typologies/osse_ath.md`. Ask: is its strength the throat extension (loading)?
  If so, the transferable idea for v2 is a throat extension (the R-OSSE layout supports `throatExtAngle`/ext length in
  `profile_formulas`, NOT exposed in v2) -> a new family version `sculpted_rosse_dir_v2x` would be W5b, only with tests
  (exact-reproduction test at zero extension, registry line, digest), CPU probe first.
- **CD backbone rolled keeper** (`docs/evidence/cd_backbone_2026-11-25/`, `cd_backbone.md`): passed its six rules on two
  bodies; check whether a compact instance exists before proposing anything.
- **Crowe-X / FAV-001** (H-major everywhere): the V5 constriction cannot apply (doc 12 section 7). Not tonight.
- **Klangfilm/Lame, biradial, multicell**: research notes only (`klangfilm_lame.md`, `biradial.md`, `multicell.md`);
  no GPU tonight unless a compact instance already exists and the card supports the 700 Hz brief.

### W6 - Scoring: onset-aware DI/NACC proposal (CPU, no scorer edit)
Write `docs/research/typologies/rx_freestanding_2026-11-28/15_PROPOSAL_ONSET_AWARE_CD_TERMS.md`: the audit numbers
(2.4), the exact code locations (`objective/scalar_v9.py` `_objective_v9` score mask; `scalar_v11.py` cd terms via
`metrics/cd.py:cd_metrics` band), a proposed versioned objective (v12 or a v11 brief flag) that masks V-plane DI
contributions below the V onset (Molloy-type correction as in the audit, or V-pair exclusion for NACC), and a replay
plan proving byte-identity when the flag is off. Owner approval required before any implementation.

### W7 - Validation ladder for anything you call a candidate
1. Native screen J (EPW8 rear 1.5; validated for V4 in `runs/dt_A4_calib_2026-11-30/README.md`) - **not yet
   validated for v2-family meshes**: before calling a v2/v2p/v2f row a candidate, run a 2-rung mesh check (screen vs a
   finer mesh) on FAV-010 and the top 2 rows (single evals; compare J, H/V widths at 0.8-2.3 kHz; drift must be << the
   effect you claim, e.g. < 0.03 J and < 2 deg). Use the existing calibration tools (`tools/analysis/dt_calibration_compare.py`)
   pattern; do not invent new tolerances - cite the frozen variable-mesh criteria used in that README.
2. HF (4-12 kHz): route via `tools/geometry/dt_hf_export.py` is built for the E6 lane bank; extend it only by a new
   tool/flag (it currently takes the E6 bank mesh config) - otherwise record "HF unknown" (never pass/fail).
3. Size: mesh bbox, not generator numbers.
4. Replicate: re-solve the final candidate once only if a mesh/solver change happened; otherwise do not repeat solves.

### W8 - Infrastructure debt (CPU, small)
- Trace the replay `target_changed` false positive (compare the run's stored `target` with `load_brief_context(...).target`
  field by field; write the diff into doc 13). Do NOT patch `objective/replay.py` (frozen path) - report.
- `compact_replay.py`: make the V-onset corridor per brief (it uses 50-70 for both A and B; label is explicit).
- `dt_campaign_ledger.py`: add the v2/v2p/v2f families and the home400B / size5 rows so the ledger covers tonight.

---

## 6. Orchestrator loop and decision rules

Cadence: check every ~20-30 min (or on night completion). Never leave the GPU idle > 15 min when a rule authorizes work.

1. **Read** `summary.jsonl` of the finished night; for each row: exit code, native J, run dir, design hash.
   Refusals: classify (`invalid_geometry`, `invalid_envelope` post-mesh, resource). A refusal is data, not an error.
2. **Compare** with the matched reference (FAV-010 4.073 for 80x50 work; s97 best 6.443 / s98 best for B work).
3. **Write** a dated finding into doc 13 section 10 (mechanism, numbers, next step). Plots into
   `docs/evidence/fav010_mrn_2026-11-30/` or `docs/evidence/compact_home_2026-11-30/`.
4. **Decide** the next batch:
   - one-factor batch (<= 12 single evals) whenever a mechanism is ambiguous;
   - CMA (<= 40 valid, <= 30 for reduced subspaces) only when: the seed beats its reference by >= 0.05 J (80x50) or
     >= 0.3 J (compact), OR a one-factor batch identified a clear direction on >= 2 knobs;
   - a **second** CMA on the same task only if the first improved native J by >= 0.3 J (compact) / >= 0.05 J (FAV-010)
     or found a distinct region (different realized W/H/D or beamwidth signature);
   - max 3 CMA runs total tonight.
5. **Watchdog stops**: bound-pin -> widen only to the kernel floor/ceiling (kernel limits: exponent [2,10], k [0.5,10],
   q [1,10], tmax [0.8,1], apex shift [0.5,0.99], apex radius [0.05,2], opening angle [5,75] deg, finish start
   [0.5,0.93]) with `pin_ignore` for that knob only; never widen W/H/D bounds past 1.10x of the brief box. Stall /
   no-gain stops -> do not resume; record and move on. Refusal rate > 50 % -> inspect refusals on CPU before more GPU.
6. **Dry-run** every night file (`tools/run_campaign_night.py --night <file> --dry-run`), confirm the GPU lane is idle
   (PowerShell process check for `run_campaign_night|queue.ps1|julia`), then launch detached (chain with `-WaitPid`).
7. **STOP and leave a note for the owner** if: a result contradicts the mechanism story in a way you cannot explain
   with one more batch; a guard/policy refuses something you think should run; any job hits a resource failure twice;
   the queue would need a CMA beyond the limits; you are tempted to edit a frozen file.

Vocabulary: `candidate` only after W7 step 1; otherwise "best so far", "hold", "refuted", "inconclusive".

---

## 7. Suggested night plan (adapt; write down deviations)

1. (now -> ~20:30) `fav010_mrn` finishes. W1 steps 1-2 on CPU, while `rd2c_B_cma_s98` runs.
2. If v2p/v2f helps: W1.3 reduced-subspace CMA on FAV-010 (<= 30 valid) chained after s98.
3. When s98 finishes: W4.1-2; one-factor transfer batch on the compact best (<= 8).
4. Fill GPU gaps with W3 termination batches (<= 12) or W7.1 mesh checks (single evals).
5. CPU throughout: W6 proposal, W8 debt, W5 OSSE ext-throat feasibility read.
6. Before dawn: update doc 13 section 10 summary table (best rows per task, beamwidth, size, loading, what was refuted),
   leave the queue empty or with one clearly described job, and write a 10-line morning summary at the top of
   section 10 for the owner.

---

## 8. Open questions for the owner (do not decide them yourself)
- Adopt an onset-aware DI/NACC objective version (W6)? It changes rankings of compact horns.
- Crossover frequency and woofer (10 vs 12 in) to fix the V onset target; cabinet modelling (horn + cabinet field) after the horn converges?
- Is FAV-010 the reference to beat for the product, or should a compact B design become the product line?
- HF verification route for the R-OSSE family (extend `dt_hf_export.py` vs new tool).

## 9. File index for this session (none committed)
Families: `hornlab_search/design/generators/{_directional_throat_v5,directional_throat_v5_family,directional_parent_family,
directional_throat_v5g_family,sculpted_rosse_dir_v2_family,sculpted_rosse_dir_v2f_family,sculpted_rosse_dir_v2p_family}.py`
(+ `family_registry._added`). Tools: `tools/analysis/{throat_res_arm,dt_calibration_compare,dt_campaign_ledger,metric_bo_loro,
isobar_compare,compact_replay,compact_ab_compare,v_onset_term_audit}.py`, `tools/geometry/{sobol_seed_configs,
directional_throat_v5_config,dt_hf_export,rosse_dir_v2_config,rosse_dir_v2f_config}.py`. Tests:
`tests/test_{directional_throat_v5,bo_config_pool,sculpted_rosse_dir_v2}.py` (+ registry tuple). Briefs: size5, compact450
(superseded), home400A, home400B under `examples/briefs/cd_v11_2026-11-20/`. Configs: `examples/typologies/directivity_rosse_v2_2026-11-30/`
(`home400B/`, `fav010_mrn/`, `fav010_mrn_f/`, `fav010_mrn_p/`; `size5/`, `size5_home/`, top-level `rd2_*` superseded/held).
Evidence: `docs/evidence/{directivity_review_2026-11-30,compact_home_2026-11-30,directional_campaign_2026-11-30}/`.
On commit (integrator): INDEX/CODE_MAP lines, CONTINUITY/ISSUES entries (replay target_changed, mesh +3 mm depth, onset-blind
CD terms), family cards (`osse_ath.md`/`sculpted_rosse_crowe.md` + a v2 family note).
