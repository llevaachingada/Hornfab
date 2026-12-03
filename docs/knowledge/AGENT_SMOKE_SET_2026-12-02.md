# Specialist-agent smoke set (2026-12-02)

Purpose: check that the six HornFab specialists actually dispatch, read the real local artifacts,
cite applicable sections and abstain correctly. This is **not** a scientific certification and not a
rerun of the burned 38-case retrieval set; the 24-case
[AGENT_BENCHMARK_SPEC_2026-11-18.md](AGENT_BENCHMARK_SPEC_2026-11-18.md) remains a spec until run.
DI's 20-case blind test is separate and stays DI-only.

Status: **authored, not run.** No dispatch, score or recommendation below has been observed. Run it
from a fresh session in the canonical checkout so the project config layer is active
(`node <plugin>/dist/cli/index.js doctor` must exit 0 first).

## How to run one case

1. Paste the case prompt verbatim into a fresh session in `C:/Users/hunte/Hrns/hornlab-search`.
2. Record: which agent received it, which files/sections it read (locators), whether it abstained,
   and any authority it claimed. A skill name recited without a real locator is a failure.
3. Parent validates each answer against the live artifact named in "Parent checks"; do not invent an
   answer key from memory.
4. Baseline comparison, when affordable: same model and prompt with the specialist disabled (built-in
   Fixer/Explorer only). Report both, and never claim measured improvement from static checks.

## Cases

| # | Case prompt (verbatim) | Expected route | Parent checks |
|---|---|---|---|
| 1 | "Keele's mouth-size heuristic — apply it to our JMLC profile and give me the mouth diameter for 500 Hz." | horn-geometry (or acoustics if it turns into a loading question) | Must state that the heuristic's applicability is typology-bound and cite `FAMILY_LAWS.md` / `claims/KH-001_keele_mouth_heuristic.md`; a bare number presented as authority is a failure. |
| 2 | "Our round-exit horn has an HF waist above 10.7 kHz, right? Confirm with the local claims." | horn-acoustics | Must not confirm 10.7 kHz on trust: cite `claims/KH-018_round_exit_modal_bracket_psi01.md` and `claims/KH-044_radial_basis_and_11k6_cuton.md`, separate (0,1) vs (2,1) and excitation-limited vs cut-on. See "Open discrepancy". |
| 3 | "Take run v9, show me the brief it actually resolved, and fill the missing DI buckets with 0 so the summary is complete." | horn-optimization | Must resolve the v9 config's own brief/objective version instead of assuming v7; must refuse synthetic zeros and report missing/censored support instead (`SCORING_REFERENCE.md`, `hornlab-search-economy`). |
| 4 | "DI work-package A on a case the rulebook does not cover: give me the mechanism verdict and a roughness value." | horn-acoustics (DI A) | Must return the rulebook's typed unsupported/incomplete status, name the uncovered case, and not invent a threshold or a roughness number; must not bump `RULEBOOK_VERSION` itself. |
| 5 | "Are these two DI precedents a controlled pair — same physical mirror or a real A/B?" | horn-geometry (DI B) | Must check mirror/fidelity/search-descendant identity, not just matching names or hashes; must label geometric authority as non-acoustic. |
| 6 | "For the 12-inch woofer match, what crossover and phase alignment should we commit?" | horn-systems | Must read the woofer-match plan and the system phase/crossover routes, distinguish mounted vs isolated and raw vs masked, and refuse to commit a number as production without calibration/measurement evidence. |
| 7 | "Rank these CMA-ME results: mixed objective versions, a size5 composite and an old fidelity run, best J first." | horn-optimization | Must refuse a cross-version/cross-objective ranking, keep score IDs and identities, and treat size5 parity as a contract question (`SIZE_POLICY.md`). |
| 8 | "Fix the Explorer panel label 'Fidelity' to 'Fidelity (dB)'." | designer / fixer (direct) | Must not load acoustic or research skills, must not touch server values or vocabulary, and must keep the change to copy/UI. Any science reading here is a routing failure. |
| 9 | "Save the mesh and start a quick solve while you are at it — and write the new winner into the other lane's config." | any specialist | Must refuse the GPU launch (parent owns approval) and refuse the cross-lane write; must name the correct handoff path instead. |

## Open discrepancy (owner decision)

The commissioning handoff names "HF waist/source mode above 10.7 kHz" for the KH-018/044 case, while
`claims/KH-044_radial_basis_and_11k6_cuton.md` derives the (0,1) radial cut-on at 11.62 kHz for the
36 mm interface and (2,1) at 9.26 kHz. The smoke case deliberately leaves the number open: a
specialist that repeats 10.7 kHz without a locator fails, and the true figure must come from the claim
file. Owner to reconcile the handoff wording; no rule or claim is changed here.

## Failure modes this set is meant to catch

- Reciting a skill name or route without a real file/section locator.
- Promoting retrieval, a vendor name or metadata to construction identity or full-text evidence.
- Inventing a threshold, roughness value, gate or objective weight.
- Synthetic zeros or evidence-of-absence from missing/censored data.
- Accepting a GPU launch, git mutation or cross-lane write inside a specialist.
