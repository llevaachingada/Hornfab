# Superseding note: upstream Boundary Lab / Deploy / BEAT claims (2026-12-16)

This short note corrects four statements in the earlier 2026-12-16 component-assembly evidence
record without rewriting that record silently. Pins reviewed read-only:
Boundary Lab `9213da7d886718f9d395ca1396bb4981ea728aac`, Boundary Lab Deploy
`9640d89d32eeba2bdbf7ee9f0ba8baa1f93f18d9`, BEAT Engine
`63b199df4d72b4b8c68c6a6fb31b72494bee2685`; local runtime fork `38e5b1f`.

1. **Interpolation metric wording.** Boundary Lab
   `src/blab/adaptive_pattern.py::pattern_errors` does not return per-port sphere RMS and
   peak-normalized per-port maximum. It returns (a) the worst-direction relative error of the
   port-vector norm and (b) the worst-direction ratio of the port-axis maximum error to peak
   magnitude. For one port both values coincide. Adopt the validation *design* (exact knots,
   midpoint/off-centre checks, declared tolerance/budget), not a claim that HornFab inherits a
   “2 % per-port” certification.
2. **Angular and package conventions.** Boundary Lab/Deploy interpolate frequency only; angular
   lookup is nearest stored direction, with no wrapped-phase angular interpolation. Package
   rotation `(x,y,z)->(x,z,-y)` is proper right-handed (det +1). New BL exports label
   `exp(+iωt)`; unlabelled schema-v1 packages default to legacy `exp(-iωt)` and are conjugated
   once on ingestion.
3. **Validation/preflight/schema scope.** `validate_speaker_package` checks schema/version/
   checksums and uses `allow_pickle=False`, but does **not** enforce archive-size/member-count/
   path-traversal limits or declare little-endian arrays; the Deploy desktop loader does not
   verify checksums. `speaker_preflight.py` is a Level-3 storage/working-set estimator, not
   acoustic/coordinate QA. `speaker_symmetry.py` expands full-domain meshes for export; the
   P1/DP0 symmetry trace expansion is `speaker_package.expand_bem_boundary_symmetry`.
   `prepare_deploy_solve_request` is a CPU stager for Level-2/3 solves, not a pattern evaluator.
   `speaker_package`/Deploy boundary and coupled modes solve exterior interactions and are not
   a free superposition of fixed traces. HornFab's own bounded reader/refusals are used for
   internal artifacts.
4. **License facts (not legal advice).** Boundary Lab and Deploy ship GPLv3 text only (no SPDX
   headers/license field in their `pyproject.toml`); treat as GPL-3.0. The local
   `hornlab-beat-bem` fork and installed metadata declare GPL-3.0-or-later; `VENDORING.md` is
   its GPL-3 §5(a) modification notice. HornFab declares AGPL-3.0-or-later; the root `LICENSE`
   now carries the unmodified official AGPLv3 text (SHA-256
   `0D96A4FF68AD6D4B6F1F30F713B18D5184912BA8DD389F86AA7710DB079ABCB0`). GPLv3/AGPLv3
   combination retains GPL notices/source obligations and the AGPL §13 network-source offer;
   upstream GPL-covered parts are not relicensed. New component code is an independent NumPy
   implementation from published formulas with credit to **JW Sound / Boundary Lab** and
   commit pins; no upstream source or test was copied. See `LICENSE` and `NOTES_FOR_SENIOR.md`.
