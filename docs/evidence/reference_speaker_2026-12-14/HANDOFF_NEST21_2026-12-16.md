# Nest21 continuation | 16 December 2026, 14:50 ET

**Start here.** Canonical C:/Users/hunte/Hrns/hornlab-search on task/rev55-sci-2026-12-11. Dirty shared checkout, uncommitted evidence and local run files. Preserve other work. Read umbrella and checkout AGENTS.md, then both original handoffs in full.

1. [Reference speaker geometry and N-series handoff](HANDOFF_2026-12-16.md)
2. [Senior HF16K and woofer-ready handoff](../../handoffs/HF16K_WOOFER_READY_GEOMETRY_OPUS_SENIOR_HANDOFF_2026-12-16.md), especially section 10.
3. [Latest decision A12](DECISION_RECORD.md), [geometry log](../../knowledge/GEOMETRY_LOG.md), [throat evidence](../../knowledge/typologies/throat_constriction.md), [sculpted family](../../knowledge/typologies/sculpted_rosse_crowe.md). Use checkout .claude/skills for acoustic grounding, geometry, system integration, integrity, rendering and night queue before acting.

## Live work and immediate next step

At 14:50 ET runs/20261216T194100Z-screen-fafb6c/search.ndjson reached n=24. Recheck valid count and actual solves separately. Authoritative runs/nights/p3_saddle21_20261216.yaml had FOUR entries. First is P3 saddle CMA 100 valid, then three single screens for rear_aligned, P3_saddle and P3_base. The initial stretched CMA seed supplies the fourth comparison. Controller reloads between jobs. scripts/p3_dispatch.ps1 owns the older variants25 pause and should release it when done. Leave that file, running scripts, PAUSE, queued older work and GPU alone. No second launcher. Existing heartbeat every two hours, ID 86af1277-aadb-4cf5-bffc-a2e4f2378145. Check its scope if extending the night. Retire after final review.

**Four following CMA starts are staged only.** Owner authorized two designs with two evidence-based starts each, 50 valid per start. Finish preflight and append once behind the controls. Do not repeat work if already appended. From canonical PowerShell run these read-only checks.

~~~powershell
$S='docs/evidence/reference_speaker_2026-12-14/scripts'
$O='runs/nest21_2026-12-16'
$py='.venv/Scripts/python.exe'
$env:HORNLAB_GPU_LOCK='refuse'
$env:OMP_NUM_THREADS=$env:OPENBLAS_NUM_THREADS=$env:MKL_NUM_THREADS='1'
$n='p3_saddle21_20261216.yaml'
Get-Content "runs/nights/$n"
Get-Content "$O/dispatch.log" -Tail 10
Get-Content runs/20261216T194100Z-screen-fafb6c/search.ndjson -Tail 1
Get-Content "$O/lean_preflight.log","$O/x08_preflight.log","$O/pair_mesh.log","$O/witness.log"
Get-CimInstance Win32_Process | Where-Object { $_.CommandLine -match 'paired21.py|p3_dispatch|run_campaign_night' } | Select-Object ProcessId,CommandLine
& $py -B "$S/p3_cma21.py" run_campaign_night --night "$O/paired/$n" --dry-run
~~~

- Candidate eight-job YAML is runs/nest21_2026-12-16/paired/p3_saddle21_20261216.yaml. All four nominal meshes passed. Inspect pair21_*.policy.log and dry_paired.log. X08 preflight ended ok, lean 64 samples per seed in progress at last look, session 24792. Check completion before repeating. [Witness](data/pair21_witness.json) and scripts/pair_witness.py cover saved surface parity, perturbations and fit diagnostics.
- Still check paired score on an existing P3 response.npz with the paired fitness ID, sigma sensitivity around 0.125 using geometry-only search_preflight, and parent controller admission of command jobs whose family is registered only by child scripts/paired21.py. Inspect tools/run_campaign_night.py. Record hashes of scripts, configs, brief and candidate. Keep size and mesh guards. No empirical basin probability established.
- If healthy and same controller still running, verify exact live four-job byte prefix, unique IDs and unchanged queue immediately before atomically replacing live YAML with the eight-job candidate. Preserve concurrent edits and verify adoption at job boundary. If night ended, use normal queue skill to schedule only missing jobs behind current owner. Never relaunch the four controls. Record actual admission and update ACTIVE_STATE, knowledge family map and geometry log. Paired adapter nest_pair_21_v1 is research-local. Avoid changing production. Check tests/test_family_map.py after map edits.
- Each arm popsize 7, 50 valid, 75 attempts max, 18000 s per job. Track invalid fraction, bound hits and timeouts. X08 is costlier. A timeout or busy lock is not an acoustic result.

## Why these starts

[ATH](https://at-horns.eu/exar-story.html) motivates testing slower initial expansion against wavefront control. [Gu et al.](https://pubmed.ncbi.nlm.nih.gov/33765791/) motivate joint directivity and efficiency evaluation. [QSC](https://blogs.qsc.com/live-sound/qsc-directivity-matched-transition-technology-explained/) motivates matching coverage at crossover. [DTU](https://backend.orbit.dtu.dk/ws/portalfiles/portal/296069309/SMO_Manuscript_PRA_accepted_final_edit.pdf#page=22) motivates testing actual cabinet diffraction. These sources do not establish our dimensions. Those follow local solves and explicit hypotheses in [pair_family.py](scripts/pair_family.py).

- Lean open starts from P1 088231143735, H 75–78 midband but 52 by 16k and Re z 0.22 at 830. N04 indicated unpinched extension could lift loading. Keep 37.325/25.565 degree walls, 12.7 mm radius, add 24 mm, height 184. Lean waist uses N19 angles 32.3/25.565, 8.5 mm waist radius, +25 mm, height 190. N19 recovered 79–83 and 0.76 with 8 mm vertical lip lead. N16 spread too wide, N20 reversed lip lead and N17 +45 resonated. Both vary those five parameters with lower pull around R142.5 at 220 spacing. Preserve smooth driver-face taper and inspect corners from above.
- X08 570524569ede native E1 D80 starts at length 190, 39.6/25 degrees, vertical k 1, zero stretch. D60/F3 reduces lower wall angle 3 degrees and trims less lower return. Try length 165 and +14 stretch for packaging/loading. This shortened start is speculative. Same five variables free, different lower laws fixed. Compare improvements against own seeds. Original arrays in runs/analysis/woofer_live48_20261215/asym_x08_native. Native E1 is 481 x 304 mm, an oversize reference. Prior +70 mm proud 10-inch fit does not establish close nesting.
- [P3 driver](scripts/p3_cma21.py), [geometry](scripts/p3_saddle.py), [paired driver](scripts/paired21.py). P3 parent 2376a1d5e4c5, +16 seed ca9bd6251c35, H 77.34 RMS 9.12 V 63.57 RMS 12.68, min band Re z 0.358. P3 targets 80x60 home_p3_saddle_12699_w10_v1. Pairs target 80x50 home_nest_pair_12699_w10_v50_v1. Compare physical metrics across groups and scores only within matching identities.

## Owner corrections and acceptance

All new screens use [250,500,643,826,900,1065,1200,1370,1550,2000,2269,2573,3311,4260,5500,7000,8000,9000,10079,11314,12699]. EPW6, yz symmetry, signed vertical, 25.4 mm exit, 10 m. H from 1500, V from 2000. One steady angle per axis, equal emphasis, 5 degree RMS soft guide. Inspect first connected beam, diagonals, tilt, response, loading across a band and resonances. Verify finalists separately through actual 16 kHz. Woofer mismatch proxy cannot prove system performance.

**Align cabinet face near the back of the lower rollback. Let the lip project.** Supersedes A11 tip-flush. [Sections](data/rollback_sections.json), [aligned view](figures/section_P3_aligned.png), [seed](figures/section_P3_CMA_seed.png), scripts/rollback_sections.py. Slice x=0,45,80 mm and inspect the entire edge for every candidate. At 220 mm spacing seed needs +23 across central 160 mm, aligned b092a5fb77f2 needs +17 with 7.39 sampled gap. Closed meshes still need sealing, sweep, frame, wall thickness, tooling and installed validation. Cone tag R105.1, sweep proxy R117.1 and frame R130.5 differ. No universal projection. Compare same horn at both poses before attributing gains to placement.

[CPU matrix](data/nest21.csv) via scripts/nest21.py. Exclude *_curl duplicates. Start return edits at maximum z. Reduced return helped some fits. Deep P1 saddle failed shell guard. P3 upper compensation regained only 1.33 mm working height. Independent exterior fairing still open because half records regenerate outer walls. Prioritize lower scallop, controlled upper compensation and real cabinet fit for 10-inch then 12-inch. Check combined complex fields, actual crossing, fixed DSP then refit, signed lobes, tolerances and excursion before promotion.

## Copyable continuation assignment

~~~text
GPT-5.4-mini or Terra medium for orchestration. Senior reasoning for geometry and acoustic tradeoffs.
Read HANDOFF_NEST21_2026-12-16.md and both linked original handoffs. One queue owner handles live checks and guarded append above. Parallel CPU-only reviewers may summarize matched H/V/loading and bounds, check section clearance, and audit installed fixed-DSP evidence. Keep GPU single-owner. Report which work was actually admitted, completed and still blocked. Return finalists with evidence and the next matched installed comparison. Do not repeat historical rescoring or start another heartbeat.
~~~

Already recovered [four variants](data/recovered_variants.json) offline, 48/48 historical slope rows. Missing a_h was a logging assumption. Historical P uses an untrimmed twin. Earlier pull batch had 13 GPU busy refusals and 13 exit 3. [Signed HF replay](data/replay_signed_hf.csv) E1 at 16 kHz 68.03 x 49.67. [Fixed filters](data/xo220/replay_x08_fixed.json) via scripts/replay_x08_fixed.py at 220/+70 give X08/E1 actual crossings 851/882 Hz and worst within 20 degrees −5.24/−5.10 dB nominal, −6.45/−6.00 across 25 tolerance points. LF comparison only. Defer routine library cleanup, historical reporting and reference calibration to CPU reviewers.
