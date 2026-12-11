# HELIOS senior study — read-only dissection for the HF-speed lane

2026-12-11 · B0 (read-only) · worktree `hf-research`, branch `research/hf-speed-2026-12-11`

## 0. Provenance, method, and what may be reused

**Source.** `third_party_readonly/helios`, shallow clone at commit
`3aff1b0c3467ba80b04a8bd584a4e543e071e53a` (2026-08-26, "Update README.md"), verified with
`git log -1`. I read all of the Python package (4,995 lines under `src/`, 2,075 under `tests/`),
`README.md`, `HANDOFF.md`, the three objective presets and `pyproject.toml`. I ran nothing from the
clone — no interpreter, no `pip`, no pytest, no import — and copied no code.

**Licence.** None is declared: `pyproject.toml` has no licence field or classifier and `README.md`
has none. The two-lane plan already records the licence as `null`
(`docs/plan/HORNFAB_HF_SPEED_TWO_LANE_PLAN_2026-12-11.md:64`) and HF18K lists HELIOS as not used
(`docs/plan/HORNFAB_HF18K_ACCELERATION_PLAN_2026-12-11.md:685-687`). Therefore this is an **ideas
only** study: no code, no formula transplanted as implementation, no dependency, and no promotion of
its naming or numbers to a HornFab construction identity. Exactly one sentence is quoted below, once,
because the wording is the lesson.

**Labels.** `[author-measured]` — a number the HELIOS author reports measuring on an RTX 5060 Ti
8 GB; I did not reproduce it. `[documented]` — a design claim in its docs/code without a number.
`[inferred]` — my derivation or judgement from cited numbers, with the arithmetic shown where it
matters. `[planned]` — a HornFab file named in this worktree's plan that does not exist yet.

Sections 1–7 are the evidence; **section 8 is the deliverable**.

---

## 1. Solver

**Scheme.** Linear acoustics in first-order velocity–pressure form on a staggered (Yee) grid,
leapfrog in time, second order in space, rigid walls only
(`src/helios/physics/fdtd_kernel.py:1-13`). Pressure at cell centres, velocity on faces, so `vx`
has shape `(nx+1, ny, nz)` and boundary faces are simply never updated (`fdtd_kernel.py:15-27`).
Two kernels, `_update_velocity` and `_update_pressure`, launch over the full domain each step
(`fdtd_kernel.py:655-706`). A rigid wall is a zero normal velocity imposed by zeroing the face
coefficient; the code notes that zeroing *pressure* instead would be a pressure-release boundary and
give the wrong answer (`fdtd_kernel.py:24-27`).

**Grid.** Uniform isotropic `dx` (`fdtd_kernel.py:78-86`), `dx = c/(f_max*ppw)` with `ppw = 10` and
`f_max = 8 kHz` in the presets (`simulate.py:236`, `presets/balanced.yaml:38-40`), i.e. 4.29 mm.
Domain sizing is mouth radius + 8 mm wall + 0.15 m free + 16 PML cells per open side
(`simulate.py:237-269`). The reference configuration in its docs is 336 x 224 x 224 = 16.9 M cells
at 3.57 mm (ppw 12) on a 1.2 x 0.8 x 0.8 m box `[author-measured]` (`README.md:146-148`, pinned at
`tests/test_m1_fdtd.py:52-59`); the production ppw-10 grid over the same box is 9.79 M cells
`[inferred: 16.9 M x (10/12)^3]`.

**CFL.** `cfl = 0.5` (`simulate.py:65`), hard-rejected at or above `1/sqrt(3)` (`fdtd_kernel.py:241-243`),
`dt = cfl*dx/c` (`:249`) — 6.25 us at 8 kHz, 6,400 steps for the 40 ms record `[inferred]`, matching
the documented full-record step count (`README.md:164-166`). The cut-cell small-cell floor is
**derived**: eliminating velocity gives spectral radius `2c^2 sum(alpha)/(beta dx^2)`, leapfrog needs
`dt^2 lambda < 4`, hence `beta >= (CFL^2/2) sum(alpha)` with a 1.1 safety factor
(`fdtd_kernel.py:355-386`, `411-415`). The sanity anchor makes it credible: a full cell has
`sum(alpha) = 6`, so the bound becomes `beta >= 1` exactly at the 3-D stability limit, i.e. the
ordinary CFL condition appears as a special case. Only violating cells are inflated, and the same
inflated `beta` enters the energy functional, so conservation survives (`fdtd_kernel.py:384-386`).

**Precision.** Fields are float32 on both backends (`fdtd_kernel.py:263-276`); the energy diagnostic
is accumulated in float64 regardless, so the drift reported is the solver's rather than the
diagnostic's (`fdtd_kernel.py:478-481`); the DFT upcasts before transforming (`simulate.py:121`).
Reported fp32 drift is 2.8e-6 % over 8,000 steps against a 0.1 % requirement `[author-measured]`
(`README.md:150`, `tests/test_m1_fdtd.py:328-354`). Two backends exist deliberately — Warp plus an
identical numpy path — so acceptance tests run without a GPU and the GPU kernels have an independent
check; they agree to 1e-4 relative (`HANDOFF.md:313-316`, `tests/test_m1_fdtd.py:117-129`).

**Cut-cell alpha/beta.** This is the most portable engineering result in the repo. Face open-area
fractions `alpha` alone throttle flux but leave the cell filling its whole volume — a porous
membrane rather than a wall at a sub-cell position. Boundary cells then respond too slowly, the
near-wall sound speed comes out low, and modes land tens of percent flat: the duct cross-mode came
out at 534 Hz against a 1005 Hz analytic value until the cell volume fraction `beta` was also
divided out of the pressure update `[author-measured]` (`HANDOFF.md:62-67`; scheme at
`fdtd_kernel.py:278-298`). Momentum carries no `alpha` on purpose: openness enters only as flux, and
a stale velocity on a sealed face is multiplied by zero before it can move mass
(`fdtd_kernel.py:665-672`). Two invariants are enforced inside `set_geometry` rather than in the
voxeliser, so that no later geometry source can reintroduce them (`fdtd_kernel.py:395-409`): no flux
into a zero-volume cell, and the stability floor applied after that invariant. The one documented
re-entry was `override_face_weights`, which bypasses the invariant deliberately for the driven
piston (`HANDOFF.md:75-81`, `fdtd_kernel.py:546-574`); the fix was a `mask`, without which the
override sealed the whole plane into an unintended infinite baffle (`fdtd_kernel.py:552-560`).

**Quarter symmetry.** A mirror plane in an acoustic field is a rigid wall and domain boundaries are
already rigid, so symmetry costs nothing except a placement choice: put the axis on the corner
(`simulate.py:24-30`, `HANDOFF.md:317-320`). Default `quarter` is 4x cheaper and is a flag because it
forbids asymmetric directivity. The PML slab count adapts — only sides that actually absorb are
counted when checking that the domain fits, so the two mirror faces do not force a larger domain
(`boundaries.py:140-149`). Consequence worth noting: with the axis on the corner the field is forced
symmetric about both mirror planes, so a quarter-symmetric search can vary H and V *widths* but not
their shapes `[inferred from the placement]`.

**CFS-PML.** Complex-frequency-shifted convolutional PML,
`s_x = kappa_x + sigma_x/(alpha_x + j w)`, evaluated with the Roden–Gedney recursion
(`boundaries.py:1-11`, `90-101`); 16 cells, polynomial order 3, `kappa_max = 1`,
`target_reflection = 1e-8` (`:46-63`), with `sigma_max` from the standard graded formula (`:76-87`).
It is applied as a *correction* inside the slabs so the hot interior kernel stays branch-free
(`:20-26`), and the auxiliary variables live only in the slabs — ~53 MB instead of ~408 MB on the
reference grid, which is what keeps 12 candidates resident on an 8 GB card instead of 7 (`:28-34`).
Measured -85 dB at normal incidence and -75 dB grazing against a -55 dB requirement
`[author-measured]` (`README.md:22`, `tests/test_m1_boundaries.py:184-213`). `alpha_max` defaults to
0: the pole is implemented and parameterised but made no measurable difference in either the normal
or the grazing test, so the default records the measurement rather than the intent
(`README.md:240-243`).

**Source.** A *hard* velocity source: the normal velocity on the throat aperture is overwritten, not
added, between the velocity and pressure updates — the only correct point, since before the velocity
update it is overwritten and after the pressure update it is a step late (`simulate.py:633-651`,
`fdtd_kernel.py:530-543`). That is right for a rigid piston and is what makes `Z = p/U` at that plane
the impedance a driver would see. The aperture is the sub-cell ramp clipped to cells whose
downstream neighbour is fluid, because the ramp does not stop cleanly at `r_throat` and was
re-creating the zero-volume drain (`simulate.py:321-347`). Waveform: Gaussian with
`w = 1/(pi f_max)` centred at `4w`, -8.7 dB at `f_max` (`simulate.py:208-211`,
`fdtd_kernel.py:184-198`), and `excitation_f_max = 9 kHz` for an 8 kHz band (`simulate.py:73`). A
soft pressure source exists for box-mode work because a hard source would act as a rigid obstacle
and shift the modes (`fdtd_kernel.py:596-600`).

**Early stop.** `decay_stop_db = 60`, checked every 256 steps against the peak of `sum(p^2)` since
the start (`simulate.py:78-79`, `595-604`). Caveat: the M4 winner never triggers it and runs the
whole record `[author-measured]` (`README.md:164-166`) — early stop is a bonus for fast-decaying
seeds, not a budgetable speedup for resonant shapes.

**Recording and DFT.** All probes are gathered **on the device** into one flat index list — throat
aperture, 24 section polar grids, the two mouth shells, one axis point (`simulate.py:461-497`). The
host path moved 11.6 MB per step to extract 19 KB; the device gather cut the step loop from 3.02 ms
to 0.679 ms (**4.45x**), pinned bit-identical by a `sampling="both"` mode and
`test_device_and_host_probe_sampling_are_identical` `[author-measured]` (`HANDOFF.md:336-346`,
`tests/test_m1_fdtd.py:144-181`). Spectra use a **direct DFT sum at 48 log-spaced frequencies**
rather than FFT-plus-interpolation, because interpolation error would sit on top of the 1.5 dB
tolerance (`simulate.py:112-124`). Group delay is the analytic derivative
`tau = -Im(P'/P)` with `P' = sum(-j t_n) p_n exp(-j w t_n)`: with ~530 Hz spacing near 8 kHz the
phase advances about 5 rad between neighbours, and beyond pi a wrap cannot be told from a real
change, so `np.unwrap` returned nonsense silently — a good horn showed 1 ms of spread and a term
worth 98 % of J (`simulate.py:142-167`, `HANDOFF.md:49-55`).

**Impedance.** `Z = p/(u*S_throat)` with area-averaged throat pressure and the prescribed piston
velocity **evaluated at its own half-step-shifted sample times**; without that the phase is off by
`w dt/2` — 8 degrees at 8 kHz, small in magnitude but enough to corrupt the resistive part
(`simulate.py:126-136`). Normalised resistance divides by `rho c/S_throat` (`:138-140`). A
`cap_mouth` option seals the mouth so the exact closed-form `-j(rho c/S) cot(kL)` validates the whole
chain with no modelling assumption anywhere (`simulate.py:290-301`) — the strongest single check in
the project (`HANDOFF.md:99-107`).
---

## 2. Geometry

**Parameterisation.** A Fourier-by-Bezier product basis,
`r(z, theta) = sum_m sum_n a_mn B_n(z/L) cos(m theta)`, azimuthal modes `{0, 2, 4, 6}`, Bernstein
degree 10: **44 coefficients plus length = 45 CMA dimensions** (`geometry/param.py:4-14`, `45-46`,
`119-122`; pinned by `tests/test_m2_geometry.py:58-64`). Sine terms are dropped by the mirror planes;
`m = 0` is the axisymmetric area profile, `m >= 2` the non-axisymmetric deformation. Axisymmetry is
deliberately *not* imposed, and asymmetric deformation is presented as the most likely source of a
genuinely new result (`param.py:16-18`) `[documented]`.

**Hard constraints by projection, not penalty.** Every genome the optimiser proposes is mapped onto
the feasible set before it is simulated, so no evaluation is spent on an invalid shape and the
optimiser never sees a discontinuous cliff (`param.py:20-24`). The order is load-bearing and needs no
iteration (`param.py:217-276`):

1. **Throat.** `B_0(0) = 1` and every other basis function vanishes at `z = 0`, so pinning
   `r(0, theta) = r_throat` for all theta is exactly `a[0,0] = r_throat` and `a[m,0] = 0`.
2. **Monotonicity.** Non-monotonic ducts trap energy. A Bezier is monotone if its control
   differences are, so it suffices that `d[0,n] >= sum_{m != 0} |d[m,n]|` for every `n` — sufficient
   rather than necessary, but exact and cheap.
3. **Upper bound**, by scaling all control differences uniformly, which preserves throat and
   monotonicity.
4. **Lower bound**, by scaling only the `m != 0` coefficients: the monotonicity condition is
   homogeneous in them and they do not enter `a[0,n]`, so steps 2 and 3 cannot be broken.

`is_feasible` deliberately re-implements the check numerically instead of calling `project`, because
a projection that fails silently is exactly the bug class it exists to catch (`param.py:278-295`).
Tests pin idempotence, a no-op on feasible genomes, and survival of `m != 0` content in >40 of 50
random cases (`tests/test_m2_geometry.py:111-153`).

**What a global basis cannot represent.** A tractrix has a vertical tangent at the mouth and no
finite polynomial has one: this basis fits it to 0.28 % rms but ~3 % in the last 8 % of the length,
and raising the degree helps briefly then reverses as the least-squares goes ill-conditioned
`[author-measured]` (`HANDOFF.md:417-420`; bound in `tests/test_m2_geometry.py:195-224`). Exponential
and conical are exact to machine precision (`tests/test_m2_geometry.py:87-93`, `173-191`). That is
the honest price of a global smooth basis: excellent where the model matches it, biased exactly where
the mouth leaves the horn.

**Voxeliser.** The wall is a thin-shell SDF — intersection of half-spaces, a `max` over the
individual fields — not a bore through a solid block, so the exterior is fluid and the mouth radiates
unflanged; that consistency is what makes the Tier 1 comparison meaningful
(`geometry/voxelize.py:140-174`). The radial offset is divided by `sqrt(1 + (dr/dz)^2)`, without
which a steeply flaring mouth would carry sub-cell weights wrong by tens of percent precisely where
the wave leaves (`voxelize.py:152-157`). Sub-cell fractions are the linear smeared Heaviside
`alpha = clip(0.5 + phi/dx, 0, 1)` (`voxelize.py:130-132`), sampled at cell centres for `beta` and at
face centres for each `alpha`.

**Cost history — the most instructive number in the repo.** The module docstring always claimed
separability, but the dense per-cell path was what ran: 5.85 s of a 5.95 s setup, almost entirely in
the `t**n` powers of `bernstein_basis`, larger than the GPU solve it fed `[author-measured]`
(`voxelize.py:22-38`, `README.md:168-172`). Implementing the separated path — basis once per axial
station, cosines once per transverse point, outer-product accumulation
(`voxelize.py:188-227`) — took it to 0.45 s `[author-measured]` (`HANDOFF.md:348-355`), about 13x,
with a per-candidate total near 2.5 s (0.45 voxelise, 1.9 simulate, 0.2 score). The dense function
is kept as the reference and a test pins the two **bit-identical** on the cell field and all three
face fields (`tests/test_m2_geometry.py:265-305`): the correct way to make a 13x win safe.

**Voxeliser quality.** Sub-cell weighting cuts the spurious higher-order-mode floor by 8.6 dB against
the 10 dB asked for, leaving the floor near -26 dB `[author-measured]` (`README.md:104-112`;
`tests/test_m2_geometry.py:335-377`, asserting >= 8.0 dB and < -22 dB). The diagnosis is specific and
credible: a linear smeared Heaviside is a first-order estimate of a cell's fluid fraction and is
biased for curved walls, so the next step is exact polyhedral clipping — a change to `voxelize.py`
alone, since the solver already accepts fractional `alpha` and `beta` (`HANDOFF.md:159-170`).

**One more geometry lesson, quoted once.** The horn body's axial extent is a boundary like any
other, so the SDF smears it over one cell; with the body starting exactly at the throat, that smear
landed on the plane carrying the piston and partially opened every cell in it, venting the bore.
Whether it happened depended on where the cell centre fell relative to `z = 0`, and here is the
sentence I am allowed to quote (`HANDOFF.md:88-91`): "If you ever see an 'erratic resolution effect',
suspect grid alignment before suspecting resolution." The two fixes are `DuctPlacement.back_extension`
(continue the body behind the plate, which is physically just the material the driver bolts to) and
snapping `z_throat` to an exact cell face (`voxelize.py:52-81`, `simulate.py:263-269`).

---

## 3. Far field

**Method.** Exterior Kirchhoff–Helmholtz over a surface enclosing the mouth, propagated analytically
instead of growing the FDTD domain, because the volume would grow as `r^3` for information that lives
on a surface (`physics/farfield.py:1-6`). In the far field `R -> r - u.y` and the integral collapses
to one directional sum, `p = (1/4pi) int_S [j k (n.u) p - dp/dn] exp(+j k u.y) dS`, evaluated by a
single `einsum` over area weights (`farfield.py:36-76`). Both `p` and `dp/dn` are required: pressure
alone cannot separate an outgoing wave from an incoming one and yields a spurious backward lobe
(`farfield.py:17-21`). The normal derivative comes from two nested shells two cells apart, differenced
(`simulate.py:399-457`), costing no extra field storage.

**Sampling density.** `n_polar = 12`, `n_az = 8` over one octant: **96 points per shell, 192 probes**,
at 7.5 deg polar and 11.25 deg azimuth spacing, with element areas carrying a factor 4 for the
quadrant and a factor 2 described as the lower hemisphere by symmetry (`simulate.py:422-450`). The
shell radius is `max(1.1*mouth_r, 0.7*max_r)`, capped two cells inside the PML (`:411-420`).

**Forward-hemisphere limitation, and a contradiction inside the code.** Only the forward hemisphere
is sampled (`cos(polar) >= 0` about the mouth axis) and the missing half is replaced by a factor of
two that assumes mirror symmetry about the mouth plane. A horn is not mirror-symmetric about that
plane — the body and the flare are on one side — so this is not the closed-surface integral that
`farfield.py:8` and `simulate.py:403-410` describe `[inferred from the weights]`. Three consequences:

- rear radiation is never computed, so a rear lobe or a mouth-plane asymmetry is invisible to every
  scored term;
- DI is referenced to the sampled hemisphere's `sin(theta)`-weighted mean rather than the sphere
  (`farfield.py:89-105`), so the presets' `di_target: 10 dB` is calibrated against a half-space
  measure `[inferred]`;
- quadrature accuracy is untested at any frequency: there is **no analytic far-field test in the
  suite** (no pulsating sphere, monopole or piston reference anywhere under `tests/`). The near field
  on the shell has angular scale ~`lambda/R`; with `R ~ 0.2 m`, `kR ~ 29` at 8 kHz gives ~12 deg
  against 7.5 deg spacing (marginal) and `kR ~ 66` at 18 kHz gives ~5.4 deg, i.e. under-sampled
  `[inferred]`. The fixed shell does not survive an 18 kHz transplant unchanged.

**Consumers.** `polar_response` normalises to the on-axis sample. `beamwidth` returns the full
included -6 dB angle by interpolation and returns `2*90 = 180 deg` if the pattern never reaches -6 dB
inside 90 deg (`farfield.py:79-131`), so beamwidth saturates and there is no data outside +-90 deg.
`pattern_flip` differentiates that saturating quantity against log-frequency
(`objective/terms.py:153-165`), which is why its docstring insists on an interpolated crossing rather
than a snapped one (`farfield.py:110-116`).

---

## 4. Scoring

**Form.** A target-and-sigma objective, `J = sum_k w_k ((f_k - t_k)/sigma_k)^2`, with
`one_sided in {none, above, below}` returning exactly zero on the good side, and a non-finite metric
returning 1e6 — an unevaluable candidate must not rank as good (`objective/terms.py:44-76`). Weights,
targets and sigmas live only in YAML, never in code, and the file's 16-hex sha256 travels into
`genome.yaml` so a design is traceable to the exact objective (`assemble.py:79-115`). Spectral terms
are weighted by a log-Gaussian at 3 kHz with 2.2 octaves, normalised to unit mean so sigmas stay
comparable to unweighted ones (`terms.py:79-90`).

**Every term, with the `balanced` preset's numbers** (`presets/balanced.yaml:50-133`; metrics
assembled at `assemble.py:214-234`):

| term | metric | target | sigma | w | side | group |
|---|---|---:|---:|---:|---|---|
| `p0_mean` | mean over sections and f of `P_0` | 1.0 | 0.05 | 10.0 | none | physics |
| `p0_frequency_variance` | `Var_f[P_0]` averaged over sections | 0.0 | 0.02 | 4.0 | none | physics |
| `throat_resistance_mean` | perceptual mean of normalised Re Z | 1.0 | 0.15 | 5.0 | none | physics |
| `throat_resistance_ripple` | weighted sd of normalised Re Z | 0.0 | 0.08 | 6.0 | none | physics |
| `throat_resistance_min` | band minimum of Re Z | 0.7 | 0.15 | 3.0 | above | physics |
| `directivity_error` | weighted rms of DI(f) about a flat target | 0.0 | 1.5 dB | 4.0 | none | physics |
| `pattern_flip` | mean positive beamwidth narrowing per octave | 0.0 | 0.35 rad/oct | 3.0 | below | physics |
| `polar_smoothness` | mean absolute second polar derivative inside coverage | 0.0 | 40 dB/rad^2 | 2.0 | none | physics |
| `group_delay_std` | weighted sd of group delay, 700 Hz–8 kHz | 0.0 | 200 us | 5.0 | none | physics |
| `stored_energy_15ms` | energy at +15 ms relative to peak, dB | -35.0 | 2.5 dB | 4.0 | below | physics |
| `mfg_curvature` | max axial wall curvature, 1/m | 40.0 | 15.0 | 1.0 | below | mfg |
| `mfg_draft_angle` | min draft for a two-part mould, deg | 3.0 | 0.5 | 2.0 | above | mfg |
| `mfg_mouth_area` | mouth area, m^2 | 0.12 | 0.015 | 2.0 | below | mfg |
| `mfg_length` | length, m | 0.50 | 0.10 | 1.0 | below | mfg |
| `mfg_mass` | shell mass, kg | 6.0 | 2.0 | 1.0 | below | mfg |

Definitions are hand-testable one-liners: `P_0` is `|int p dA|^2/(A int |p|^2 dA)` per section and
frequency (`simulate.py:180-205`); ripple is weighted *above* the mean deliberately, on the argument
that ripple is uneven loading, uneven loading is uneven excursion, and uneven excursion is distortion
that varies with the note (`terms.py:124-134`); `pattern_flip` implements the spec's parenthetical
description rather than its `dDI/df` wording, because the two disagree and the parenthetical is the
physically meaningful one (`terms.py:153-160`); `stored_energy_15ms` is the cheap cumulative-decay
stand-in for a CSD waterfall, with the waterfall left to the report and the scalar to the optimiser
(`terms.py:203-222`); `draft_angle_min` is the smallest angle between the outward normal and the pull
direction for a split on `x = 0` (`terms.py:241-265`). The other presets are arguments about weights,
not different terms: `constant_directivity` moves `directivity_error` 4 -> 14 and `pattern_flip`
3 -> 10 and cuts `p0_mean` 10 -> 8 (`presets/constant_directivity.yaml:38-111`); `f1_character`
moves `p0_mean` to 18 and `group_delay_std` to sigma 150 us / weight 9 while dropping
`directivity_error` to 1.5 (`presets/f1_character.yaml:38-112`).

**Held-out metrics** are computed on every evaluation, logged, never scored, and described as the main
QA signal for the project (`assemble.py:15-17`, `240-256`): `offaxis_{30,45,60}_smoothness_db`
(rms first difference of that angle's curve), `p0_between_sections` (every other section, i.e. the
ones the mean skips), `mouth_plane_uniformity` (sd of the polar at the top frequency),
`p0_worst_frequency`, `throat_resistance_max`. Note what they are made of: all five derive from the
same single-plane polar and the same section samples the objective already reads.

**`scored_regression` — the guard born from a failure** (`cmaes.py:285-327`). The baseline is
`_first_populated(state, "metrics")` and the endpoint is the final generation; a term is flagged when
its relative change exceeds 10 % in the bad direction, and the direction comes **from the spec's
`one_sided`** when a spec is supplied (`:316-323`) — explicitly because name-based guessing misses
cases like `mfg_draft_angle`, where a fall from 1.04 to 0.011 deg is the most damaging event in the
run. A non-empty result is not an accusation: trading is the purpose of a weighted objective, but each
trade should be inspected.

**`dominant_term`** returns `(name, share)` when one term exceeds 40 % of J (`cmaes.py:330-341`); the
rationale is that when one term carries 55 % of J the objective has effectively become that term.

**`_first_populated`** (`cmaes.py:267-282`) returns the earliest generation whose dict is non-empty,
excluding the last entry. It exists because generation 1's best is routinely a *screened* candidate
with no metrics, so baselining against its empty dict made both regression checks return `{}`
vacuously — reported as no regressions while a 13 dB stored-energy trade went unmentioned. An empty
result has to mean that nothing degraded, not that nothing was compared.

**`held_out_regression`** is the older sibling (5 % relative tolerance, `cmaes.py:235-264`). Its
direction inference is weaker than `scored_regression`'s: bigger-is-better is decided by a `p0_` name
prefix, with no spec, so a future held-out metric whose name misleads is silently mis-signed
`[inferred]`.

**Two measurement-design weaknesses** `[inferred from code]`:

1. **One plane.** `_polar_geometry` builds 19 directions at 0–90 deg as
   `[sin(theta), 0, cos(theta)]` (`assemble.py:156-161`) — the x-z plane only. Every directivity term
   and every polar-derived held-out metric is blind to the other plane, even though the basis allows
   `m != 0` shapes whose planes differ. A design can improve its scored directivity while its other
   plane degrades, and no held-out metric sees it.
2. **Saturation.** Beamwidth clamps at 180 deg when the pattern never reaches -6 dB inside 90 deg
   (`farfield.py:117-131`), so `pattern_flip` can be differentiating a constant.
---

## 5. Optimiser

**CMA settings** (`optimize/cmaes.py:51-59`): population 24, `sigma0 = 0.15` of the parameter range,
max 1,000 generations, 8 h wall clock, seeded, `restart_after_stagnant = 25`, checkpoint every
generation. The vector is normalised per coordinate before CMA sees it — radii by `r_max - r_min`,
length by `max_length - min_length` — so that one sigma means the same physical distance in every
direction and the length coordinate is not explored a hundred times more coarsely than the shape
coefficients (`cmaes.py:77-88`). The seed is the best analytic flare (exponential, mouth at
`0.6*r_max`, mid-range length); this is deliberate, so that the acceptance test compares against the
best analytic family directly rather than against wherever random initialisation happened to land
(`cmaes.py:62-74`).

**pycma options, and what is deliberately absent** (`cmaes.py:117-134`): `popsize`, `seed + 1`
(pycma rejects 0), `verbose -9`, `tolfun = tolfunhist = tolx = 0`, `tolflatfitness = 25`,
`tolstagnation = 0`. `maxiter` is **not** passed, for two measured reasons: it survives pickling, so a
resumed run would stop immediately on the old limit; and pycma's default convergence criteria fire on
the plateaus that screened candidates create early, ending an overnight job in its first minutes. The
loop owns termination.

**Restart rule** (`cmaes.py:182-190`): after 25 generations without a new best, a fresh
`CMAEvolutionStrategy` is built at the current `best_x` with the *same* `sigma0` and full population,
seeded `seed + 1 + generation`. This re-explores the incumbent's basin; it is not IPOP/BIPOP
population growth. HornFab's own CMA does mirror pycma's schedule including BIPOP
(`hornlab_search/search/cma.py:496-543`), so this is a simpler policy, not a missing capability.

**Precision of the record.** The checkpoint is a pickle of state plus the pickled ES, written
tmp -> fsync -> `os.replace`, on the reasoning that the failure it exists to survive is a crash and a
half-written checkpoint is worse than none (`checkpoint.py:1-9`, `54-63`). `genome.yaml` is written at
the end with coefficients at fixed 9-decimal precision so two designs stay diffable, together with
every identity that regenerates the design: objective hash, git sha, solver version, seed,
generation, evaluations, score (`checkpoint.py:90-122`).

**Projection is part of the map, and is applied twice.** `evaluate()` projects first thing
(`assemble.py:173`), and the incumbent is projected again before rendering and before writing
`genome.yaml` (`cmaes.py:170-175`, `201-206`). The second projection exists because the first
overnight run's PNGs drew the *raw* CMA vector — unfixed throats, over-length bodies — that no solver
ever saw; the picture must show the shape that earned the score `[documented]`
(`HANDOFF.md:267-270`). Projection is idempotent by test, so doing it twice changes nothing
(`tests/test_m2_geometry.py:123-131`).

**Webster pre-filter (its Tier 1).** `evaluate()` runs a plane-wave transfer-matrix screen before the
GPU unless disabled (`assemble.py:177-198`). The TMM chains the radiation-loaded mouth impedance back
to the throat with `Z' = Zc (Z cosh(gl) + Zc sinh(gl))/(Zc cosh(gl) + Z sinh(gl))`, 200 segments,
vectorised over a batch (`webster.py:259-374`); it estimates the exponential-flare cutoff by
least-squares fitting `u = sqrt(1 - (fc/f)^2)` over its well-conditioned band (`webster.py:389-432`)
and rejects on cutoff above the band, ripple above 0.60, or minimum normalised resistance below 0.05
— thresholds chosen loosely, since the screen exists to kill the obviously broken rather than to do
the optimiser's job (`webster.py:452-500`). Rejection is **graded**, `1e4*(1 + excess)` with excess
summing cutoff ratio, ripple overshoot and resistance shortfall (`assemble.py:184-198`); see
section 7 for why a constant value was fatal.

**Evaluations per hour, three measured anchors** `[author-measured]`:

| run | wall | evals | per eval | per hour |
|---|---|---|---|---|
| probe (pop 12, 14 gens) | 13 min | 168 | 4.6 s | 775 (`README.md:59`) |
| overnight (pop 24) | 8 h | 2,808 | ~10 s | ~351 (`HANDOFF.md:241-243`, `277-282`) |
| after the voxeliser fix, fast-decaying seed | — | — | 2.5 s | 1,250 (`HANDOFF.md:353-355`) |

The third row is not the run rate: resonant shapes use the whole record and 2.5 s is the fast-decaying
seed, so 8 h is about 2,800 evaluations rather than 10,000 (`HANDOFF.md:279-282`).

---

## 6. Validation evidence, and what is missing

Every row is a closed-form or discrete-exact reference, not a tolerance chosen to pass.

| Check | Result | Source |
|---|---|---|
| TMM vs exact infinite-exponential-horn impedance | exact-form agreement | `tests/test_m0_webster.py:191-217` |
| TMM stepped-tube convergence **order** | second order (pins the endpoint-area bug) | `tests/test_m0_webster.py:219-240` |
| TMM cutoff estimate | within 2 % of `m c/4 pi` | `:241-262` |
| FDTD box modes vs the **exact discrete** eigenfrequencies | < 0.1 % (not merely < 1 % of continuum) | `tests/test_m1_fdtd.py:261-279` |
| Duct first cross-mode | 0.09 % vs 2 % asked; < 2 % still at `a/dx = 16.7` | `tests/test_m1_boundaries.py:101-116` |
| Sub-cell vs staircasing on the same mode | sub-cell error < 0.5x naive | `:118-128` |
| CFS-PML reflection | -85 dB normal, -75 dB grazing vs -55 dB asked | `:184-213` |
| fp32 energy drift over 8,000 steps | 2.8e-6 % vs 0.1 % asked | `tests/test_m1_fdtd.py:328-354` |
| Anechoic-duct `rho c/S` (whole measurement chain) | < 0.05 dB asserted, 0.02 dB reported at ppw 8/10/14 | `tests/test_m1_tmm_agreement.py:100-121` |
| FDTD vs TMM above 1.5 kHz | max < 3 dB and rms < 1.5 dB asserted; 2.5 / 1.2 reported | `:127-138` |
| FDTD domain-size independence | < 0.2 dB across a 9x volume range | `:166-176` |
| Record-length independence | < 0.1 dB, 60 ms vs 200 ms | `:181-189` |
| Throat plane sealed after `back_extension` | open-cell count at throat within 5 % of mid-duct | `:194-211` |
| Basis exactness, tractrix bound, SDF bit-identity, voxel area | see section 2 | `tests/test_m2_geometry.py:87-103`, `195-224`, `265-328` |
| Ordinal ranking of three shapes | exponential < conical < pipe, and the pipe's top term must be *loading* | `tests/test_m3_m4_m5.py:193-218` |
| Guard mechanics | synthetic histories only | `:328-342`, `:455-515` |
| M5 harness (import, ka scaling, gating, 2/3 dB verdict) | synthesised FRD data only | `:395-452` |

The low-band limitation is pinned as a **range** (`5.0 < worst_lo < 15.0 dB`,
`tests/test_m1_tmm_agreement.py:144-160`) with the stated intent that an improvement fails the test
and tightens the bound. That pattern is worth copying (section 8).

**What is missing — each gap is load-bearing for how much this repo proves.**

1. **No independent solver.** There is no BEM, FEM or other second method anywhere. Every number is
   closed-form or self-consistency. The TMM is independent of the FDTD only as a different
   discretisation of the *same* 1-D assumptions; where they agree, the 3-D model has reduced to the
   1-D one; where they disagree (below 1.5 kHz) the disagreement is real and unadjudicated. **A BEM
   cross-check is the one experiment that would settle it, and it is absent.**
2. **No measurement.** M5's harness is built and tested against synthesised data; the physical half
   needs a printed horn, a turntable and a mic (`validate/measured.py:1-19`, `README.md:114-124`). Its
   author says nothing above is validated until that happens (`HANDOFF.md:388-391`), which is the
   correct reading.
3. **No analytic far-field test** at any frequency, in either hemisphere (section 3).
4. **One plane only.** No H and V; the second plane does not exist in the scoring (section 4).
5. **No grid-convergence test in the suite.** The ppw 10/14/20 check that caught failure 7.1 was a
   one-off manual run on one winner (`HANDOFF.md:249-256`); nothing pins it, so the next run has to
   remember.
6. **The guards are tested against the history shape they were written for.** Both regression checks
   and `dominant_term` run on fabricated histories or a fabricated `Evaluation`
   (`tests/test_m3_m4_m5.py:328-342`, `455-515`); no test asserts that a real run's log fires them.
7. **Two recorded shortfalls stand**: M2 at 8.6 dB against 10 dB asked, and Tier 1 wrong by 5–15 dB
   below 1.5 kHz.

**What is proven, and transfers.** The measurement chain (piston drive, area-averaged pressure,
staggered-time deconvolution, plane-wave propagation) is exact to 0.02–0.05 dB on an anechoic duct;
the PML does not truncate the mouth near field (0.00 dB across a 9x volume change); cut-cell weighting
buys 8.6 dB of spurious-mode floor; and the throat-seal regression now checks the geometry the solver
*actually got* rather than the geometry that was requested. These are claims about numerical hygiene,
not about horn design, which is exactly why they transfer.

---

## 7. The two documented failures, with the numbers

### 7.1 Grid exploitation

Run `runs/overnight_01`, sha `ae1a6a4`, **8 h, 2,808 evaluations, population 24** `[author-measured]`
(`HANDOFF.md:241-243`). J improved 251.1 -> 242.4 over the seed, a 6-fluted body with a quasi-square
mouth. Held-out metrics degraded and draft collapsed, so the run already failed its stated criteria.
The decisive measurement is the grid check on the winner (`HANDOFF.md:249-256`):

| ppw | winner J | seed J |
|---:|---:|---:|
| 10 (production) | 242.4 | 251.1 |
| 14 | 305.1 | 248.7 |
| 20 | 303.8 | 247.8 |

The seed is converged; the winner loses about 62 points of J on refinement and is then stable. The
term-level diff localises it to exactly two terms (`HANDOFF.md:257-265`): `throat_resistance_min`
4.3 -> 36.6, where the apparently improved worst-case loading of 0.52 is 0.18 again on a fine grid,
the same as the seed; and `stored_energy_15ms` 0 -> 26.6, where coarse-grid dispersion damps the late
ring and hides stored energy. Everything else is grid-stable, including the whole purity family
(0.917 against the seed's 0.903 at every resolution) — so the fluted mid-body genuinely purifies the
wavefront and the artefact is sharp low-frequency resonance placement, not wall texture. Two side
findings: the per-improvement PNGs drew the raw CMA vector (fixed), and the 3-degree draft target is
unachievable by construction, since any surface of revolution has zero draft at the mould parting
line, so the seed's 1.04 deg was theta-grid discretisation.

### 7.2 Objective gaming (the run that passed and should not have)

14 generations, **168 evaluations, 13 min**, J 495 -> 305 (-38 %), **no held-out metric degraded** —
the acceptance criterion met literally, and the winning horn worse `[author-measured]`
(`README.md:57-102`, `HANDOFF.md:172-239`). Where the gain came from:

| term | seed | best | delta |
|---|---:|---:|---:|
| `group_delay_std` | 271.3 | 66.9 | -204.5 |
| `throat_resistance_min` | 36.1 | 22.6 | -13.6 |
| `directivity_error` | 101.1 | 98.5 | -2.6 |
| `p0_mean` | 36.9 | 53.5 | +16.5 |
| `throat_resistance_ripple` | 29.6 | 35.3 | +5.7 |
| `mfg_draft_angle` | 3.8 | 8.9 | +5.1 |
| `mfg_mouth_area` | 0.0 | 2.1 | +2.1 |

`group_delay_std` was 55 % of J at the seed because its sigma was 30 us while the seed *measures*
267 us — several times tighter than any horn achieves. The optimiser behaved rationally: it halved
group delay and paid with plane-wave purity, throat ripple, polar smoothness, mouth area over its cap,
and a draft angle that collapsed from 1.04 deg to 0.011 deg, which is unmouldable. The held-out
mechanism has a structural blind spot — it catches exploitation of something *nobody measured*, not a
trade among *measured* terms that the weights permit but the designer never intended. Every term in
that trade is scored, so the held-out set never moves.

**Retune, all from measurement** (`presets/balanced.yaml:1-22`): `group_delay_std` sigma 30 -> 200 us
(inside the measured 150–250 us of real horns, so the seed now contributes about 9 instead of 396);
draft angle, mouth area and stored energy became steep walls (draft sigma 1.0 -> 0.5 deg and weight
1 -> 2; mouth area sigma 0.03 -> 0.015 m^2 and weight 1 -> 2; stored energy sigma 5 -> 2.5 dB).
Validated by two 168-evaluation probes `[author-measured]` (`HANDOFF.md:211-224`): with the walls
half-up, J went 251 -> 217 and the gain was bought correctly (`P_0` 0.903 -> 0.936, draft
1.04 -> 1.41 deg), but the run paid a 13 dB breach of the stored-energy cap (-41 -> -22 dB); with
every wall up, J went 251 -> 250, i.e. flat. The flatness is the success condition: the 38 %
improvement had been bought with properties nobody intended to trade away.

**One more defect, inside the guard itself** (`HANDOFF.md:226-232`): the first version of
`scored_regression` baselined against generation 1's best, which is routinely a screened candidate
with an empty metrics dict, so the check returned `{}` vacuously and missed that 13 dB trade.
`_first_populated` is the fix, and a test pins the exact history shape
(`tests/test_m3_m4_m5.py:496-515`).
---

## 8. Lessons for HornFab, ranked by value/cost

Ranking is value to this lane's decisions divided by implementation cost. Labels:
**ADOPT-IDEA** (worth implementing, as an idea rather than code) · **ALREADY-HAVE** (an equivalent
exists; no change, or a doc/name fix only) · **NOT-APPLICABLE** (the mechanism does not transfer).

| # | Lesson | Label | Value | Cost | HornFab file it would touch |
|---|---|---|---|---|---|
| 1 | Per-run gaming guards: dominant-term share, first→last scored regression, held-out drift | ADOPT-IDEA (A1, in flight) | high | low | `tools/hf/objective_guards.py`; reuse `tools/analysis/term_balance.py` |
| 2 | Re-solve every *incumbent* at resolved fidelity before it ranks; diff **per term** | ADOPT-IDEA (Lane A) | high | low | `hornlab_search/search/hf_extension.py`, `hornlab_search/metrics/hf_report.py` |
| 3 | Build the held-out set from metrics we compute but do not score | ADOPT-IDEA | high | low | `hornlab_search/metrics/hf_report.py`, `tools/hf/objective_guards.py` |
| 4 | Graded, not flat, infeasibility; never terminate on a rejection plateau | ALREADY-HAVE (verify configs) | med-high | very low | `hornlab_search/objective/terms.py:101-115`, `hornlab_search/search/cma.py:55-75` |
| 5 | Webster TMM pre-screen | NOT-APPLICABLE as-is; ADOPT-IDEA as an offline load screen | medium | medium | new `tools/hf/tmm_load_screen.py`; `hornlab_search/metrics/loading.py` |
| 6 | Hard constraints by projection, soft by walls | ALREADY-HAVE (different mechanism) | — | none | `hornlab_search/design/generators/*_family.py` (`validate_search_config`) |
| 7 | Bernstein x cos(m theta) parameterisation | NOT-APPLICABLE (would be a new construction identity) | low | very high | — (`design/generators/` + typology dossier) |
| 8 | Far-field sampling must scale with frequency and needs an analytic check | ADOPT-IDEA (Lane B) | high for B | low | `tools/fdtd/far_field.py`, `tools/fdtd/kirchhoff_box.py` |
| 9 | Never move the whole field to the host for probes; pin plumbing with exact equality | NOT-APPLICABLE for BEM; ADOPT-IDEA for B | high for B | low | `tools/fdtd/kwave_run.py` |
| 10 | Voxelisation cost scales with cells, not surface — measure it separately | ADOPT-IDEA (Lane B) | medium | very low | `tools/fdtd/voxelize.py` |
| 11 | Work scales as `ppw^4`; PPW, not the engine, sets FDTD cost | ADOPT-IDEA (Lane B) | high for B | none (arithmetic) | `docs/evidence/hf_speed_2026-12-11/laneB/REPORT.md` |
| 12 | Pin known limitations as numeric ranges that fail when they improve | ADOPT-IDEA (evidence discipline) | medium | very low | HF module tests; typed states in `hf_report.py` |
| 13 | Quarter symmetry is free; PML slabs only on non-mirror faces | ALREADY-HAVE (BEM quadrants) | — | none | — |
| 14 | Atomic checkpoint, loop-owned termination, no `maxiter`, cma plateau criteria disabled | ALREADY-HAVE | — | none | `hornlab_search/search/cma.py:662-681`, `rundir.write_json_atomic` |
| 15 | Scale-model (1:4) physical validation for 18 kHz | ADOPT-IDEA (future, not this lane) | high later | medium | new evidence doc (needs a print, not code) |

### 8.1 The guards (Lane A WP-A1) — adopt, but reuse what exists

HELIOS's two failures are one failure seen twice: **a term whose sigma came from intent rather than
measurement, on a scoring surface the optimiser can see and the designer cannot**. Its guards are the
minimum response — a 40 % dominance threshold, a 10 % first→last scored regression with the direction
taken from the spec, and a baseline that skips metric-free generations. Two of the three are direct
support for A1 as written in the plan
(`docs/plan/HORNFAB_HF_SPEED_TWO_LANE_PLAN_2026-12-11.md:112-115`).

One finding changes A1's implementation, not its scope. **`tools/analysis/term_balance.py` already
computes per-term share of J per brief, with objective-version-aware weighted keys** — v1–v3 rows
store already-weighted contributions while v4+ store `term/tolerance`, and the tool handles both
(`tools/analysis/term_balance.py:1-60`). A1 should call that share logic instead of writing a second
one, or the two will drift on version semantics. A1's genuine additions are therefore the *threshold*
(per run, > 40 %), the first→last regression, and the held-out drift. Input is
`runs/<id>/search.ndjson`, whose rows already carry `objective`, `terms` and `ok`/`error`
(`hornlab_search/search/evaluate.py:686`, `728-738`).

Second finding: **which family counts as held out depends on the brief's fitness**, and the audit must
key off it. With `search.fitness: home_w1_v1` the W1 components are the optimised quantity and the
stored v11 J (`terms["J_v11"]`) is the independent signal; with the default fitness the reverse
(`hornlab_search/search/home_fitness.py:1-24`, `AGENTS.md:33-38`). An audit that assumes one direction
will report no regressions on half the cohorts — the same vacuous-empty-dict bug in a new costume.

### 8.2 Incumbent grid convergence, and why the rough pass needs its own version

The lesson is precisely shaped for Lane A. The seed was converged, the *winner* lost 62 of 242 points
on refinement, and the loss localised to two terms (`HANDOFF.md:249-265`). HELIOS's
remedy was to verify each new incumbent at ppw 14 before accepting it — about 4x on improvements only,
a few percent of a run — or to optimise at ppw 12–14 outright (`HANDOFF.md:276-282`).

Gate R is the cohort-level version of this: rank correlation between rough and resolved `F_hf`, at
least 0.85 Spearman, and at least 4 of the resolved top 5 inside the rough top 10
(`docs/plan/HORNFAB_HF18K_ACCELERATION_PLAN_2026-12-11.md:672-677`). But Gate R is pre-registered over
a fixed cohort; it does not protect a live campaign promoting new incumbents on rough fidelity. The
missing rule, stated as a rule: **any design promoted on `rough_full_epw4` must be re-solved at the
resolved profile before it enters a ranking, an archive or a render, and the re-solve must publish the
per-term delta, not only `ΔF_hf`.** HELIOS's failure would have passed a total-J tolerance of a few
percent and been obvious immediately in `throat_resistance_min` and `stored_energy_15ms`. Files:
`hornlab_search/search/hf_extension.py` (resolved re-solve), `hornlab_search/metrics/hf_report.py`
(a `rough_vs_resolved` per-term block inside `hf_report_v1`), and the promotion path in
`hornlab_search/search/evaluate.py`. Cost is one extra solve per promotion — the same arithmetic
HELIOS measured as a few percent of a run.

### 8.3 Projection versus penalty — already solved, differently, and correctly

HELIOS removes hard-constraint violations by projection so that no evaluation is wasted and the
optimiser never meets a cliff (`geometry/param.py:20-24`, `217-276`). HornFab should not be changed to
work that way. Our families are **constructive** (the generator emits a valid horn), and invalid
*configurations* are refused at validation time: `validate_search_config` rejects dormant dimensions,
clipping, overlapping windows, a non-landscape shape box, and a height bound that intersects the
driver exit (`hornlab_search/design/generators/rolled_family.py:284-330`). Between constructive
validity and the refusal/resample policy in CMA, the no-wasted-evaluation and no-cliff properties
already hold, by a mechanism that also preserves the generator digest — which a projection layer
outside the generator would not.

Two sub-ideas are still worth taking. First, HELIOS checks its projection with an **independent**
numerical test (`param.py:278-295`), because a projection that fails silently is exactly our
silent-killer class; any future family that clamps should do the same. Second, its projection is
idempotent and order-justified, each step preserving the invariants of the earlier ones; that is the
shape to implement and to test if a clamp is ever added (`tests/test_m2_geometry.py:111-153` is the
template: random genomes become feasible, projection is a no-op on feasible ones, and the
non-axisymmetric content survives).

### 8.4 Webster pre-filter — not as implemented, and probably not yet at all

HELIOS gets a millisecond CPU screen in front of a ~10 s GPU solve, and it fires: in the first probe
run, generation 1's best was a rejected candidate scoring 10183.7, i.e. `1e4 x (1 + 0.018)`, which is
why the graded penalty matters (`tests/test_m3_m4_m5.py:504-512`, `assemble.py:184-198`). The appeal
is real — milliseconds against ~60 s.

Three reasons it does not port directly, in order of strength:

1. **It cannot see what we score.** The screen is a 1-D area-profile transmission line; v11's
   weighted set is `cov_profile`, `constancy`, `cd_lw`, `cd_di_std`, `cd_nacc`, `offaxis_smooth`,
   `rip`, `flat`, `dislope` (`docs/knowledge/SCORING_REFERENCE.md:22-32`, `171-197`). All but the last
   three are two-plane or 3-D. A 1-D screen can only speak to `load`, which HF18K already says
   (`docs/plan/HORNFAB_HF18K_ACCELERATION_PLAN_2026-12-11.md:724-725`).
2. **The one quantity it can speak to sits where the model is worst.** Its validated range is a few
   dB above 1.5 kHz and 5–15 dB wrong below (`tests/test_m1_tmm_agreement.py:127-160`), while Home's
   LOAD band starts at **900 Hz** (`hornlab_search/search/home_fitness.py:37`). A screen that wrong at
   900–1500 Hz cannot police a `z_min` of 0.5 there.
3. **Our refusals are already cheap.** Envelope, geometry and DOF refusals fire before any solve, so a
   TMM would add a new failure mode (screen says no, BEM would have said yes) with no measured refusal
   rate to justify it.

The narrow transferable idea is offline: we already store `z_throat` on solved responses, so a 1-D
load model can be validated **against our own BEM** on existing runs at zero GPU cost, and adopted only
if it predicts `Re z_throat` across 900–5600 Hz well enough to be a useful filter. Cheap study, clear
adoption bar, no HELIOS code.

### 8.5 Parameterisation — do not port the basis; do port the two warnings

A global `Bernstein x cos(m theta)` basis with 44 coefficients is a construction identity, not a tuning
knob. Introducing it would be a new generator family, a new implementation digest, and a
`hornlab-typology-research` dossier (`AGENTS.md:122-130`), and it would have to earn its place against
roughly 25 purpose-built families that encode things a single smooth series cannot (throat turn,
rim/beak, roll-back, lame shells, sculpted mid-body). Two warnings from HELIOS's record still apply to
any future family work:

- **A global basis is biased exactly where the horn leaves.** 0.28 % rms overall but about 3 % in the
  last 8 % of a tractrix, with higher degree reversing as the least-squares goes ill-conditioned
  (`HANDOFF.md:417-420`). Mouth geometry is where our `cov` and `cd` terms are most sensitive.
- **Separability is worth 13x — and `grid.py` is digest-hashed.** If any family evaluates a basis
  per-voxel or per-point, the separate-then-pin-bit-identical pattern (`voxelize.py:188-227`,
  `tests/test_m2_geometry.py:265-305`) is the safe template; but `design/generators/grid.py` is hashed
  into replay identity and an edit orphans saved recipes unless
  `tools/geometry/rows_bb_replay_parity.py --write-allowlist` re-proves parity (`AGENTS.md:168-175`).
  Check before touching.

### 8.6 The held-out set — the sharpest transferable lesson

HELIOS's blind spot was not a missing held-out set; it had five metrics. The blind spot was that all
five derived from the same single plane and the same sections the objective already read, so a trade
among scored terms moved none of them (`assemble.py:240-256`). The general rule: **a held-out metric is
only informative if it is computed on a surface the objective does not read.**

We already compute the right raw material and do not score it. `cd_omega_2pi` and `cd_status_code` are
report-only (`SCORING_REFERENCE.md:185-194`); diagonal 45/135 beamwidths exist as a module
(`hornlab_search/metrics/diagonal.py:1-7`); the CEA-2034 listening-window and sound-power DI subset
exists (`hornlab_search/metrics/spinorama.py:1-9`). Concretely: score H and hold out **V and the
diagonals**; score the v11 weighted set and hold out the report-only CD fields plus the CEA-2034 LW
residual. Then a `cov_v_weight: 0.5`-style asymmetry cannot be exploited invisibly, and the owner's
one-constant-angle rule gains an independent witness in both planes (`AGENTS.md:23-31`). The report
should carry the held-out block beside the scored block, as HELIOS's HTML report does
(`report/__init__.py:8-10`, `197`).

### 8.7 Shorter notes

- **Graded penalties.** HELIOS measured that a constant rejection score produces a plateau with no
  gradient and stalls CMA-ES before it finds the feasible region (`HANDOFF.md:122-125`). We already
  have a graded penalty (`objective/terms.py:101-115`, capped so an infeasible design cannot poison
  the covariance) and `resample_strict` (`search/cma.py:65-75`). Action is a config audit: confirm no
  HF or Home brief resolves to `infeasible_penalty: flat`, and give any new HF failure kind
  (`hf_band_refused_dof`) a graded value rather than a constant.
- **Far-field sampling (Lane B).** HELIOS's fixed 96-point hemisphere is marginal at 8 kHz and
  under-sampled at 18 kHz (section 3). Lane B's Kirchhoff **box** is grid-sampled at one cell, which
  is the right choice, but the far-field step must be checked against an analytic pulsating sphere **at
  the top frequency**, not only at `ka <= 3`. F-1 as written says 18 kHz equivalent; hold it there.
- **Plumbing changes need exact-equality tests (Lane B).** The 4.45x device-gather win was pinned by
  reading both paths from the same field in the same run and asserting `array_equal`
  (`HANDOFF.md:342-346`). Any faster way of reading the box in `tools/fdtd/kwave_run.py` should be
  pinned the same way, or it is a physics change wearing a plumbing label.
- **Voxelisation and VRAM (Lane B).** Voxelisation scales with cells (f^3), not surface: 5.85 s once,
  0.45 s now, and at 18 kHz the same box is 5.1 s of CPU again `[inferred]`. Record voxelise / solve /
  far-field separately in F-4, or a CPU regression hides inside a passing GPU budget. Batching is
  bandwidth-capped and buys launch overhead and tail-fill only (`HANDOFF.md:357-364`); do not budget
  it as a speedup.
- **Evidence discipline.** Shortfalls are recorded as numbers — 8.6 dB, not roughly meets
  (`HANDOFF.md:434-437`) — and known limitations are pinned as ranges that fail when they improve
  (`tests/test_m1_tmm_agreement.py:144-160`). The HF report should carry typed states
  (`hf_band_refused_dof`, `seam_status: not_assessable`, `cd_status_code: 1`) rather than NaN.
- **Scale-model validation (future).** A 1:4 print of a 500 Hz–8 kHz design is measured at 2–32 kHz
  with a 4 ms quasi-anechoic gate and a cheap mic (`validate/measured.py:10-19`). For the 18 kHz
  question this is the only physical validation path that fits an ordinary room. Not this lane; worth
  one line in the HF18K follow-up list.

---

## 9. Throughput at 8 kHz scaled to 18 kHz `[inferred]`

All of this is arithmetic on HELIOS's reported measurements plus one geometric fact: a fixed physical
box, a fixed record duration and a fixed ppw. No new measurement was made.

**Scaling laws.** At fixed box, record and ppw: cells scale as `f^3` (because `dx ∝ 1/f` in all three
dimensions), steps as `f` (because `dt ∝ dx`), so **work scales as `f^4`** and **memory as `f^3`**. At
fixed box and frequency, work also scales as `ppw^4`.

**8 kHz baseline** (ppw 10, `dx = 4.29 mm`, quarter box 1.2 x 0.8 x 0.8 m, 40 ms):

| quantity | value | derivation |
|---|---|---|
| cells | 9.79 M | 16.9 M at ppw 12 x (10/12)^3 |
| `dt` | 6.25 us | `0.5 x 4.2875e-3 / 343` |
| steps | 6,400 | 40 ms / dt, matches the documented full record |
| cell-steps | 6.27e10 | cells x steps |
| measured simulate wall | 4.35 s | `README.md:147-148` |
| implied rate | **14.4 G cell-steps/s** | 6.27e10 / 4.35 s |

**18 kHz, same box, same ppw 10** (`dx = 1.906 mm`):

| quantity | 40 ms record | 25 ms record (Lane B's choice) |
|---|---|---|
| cells | 111.5 M (x11.39) | 111.5 M |
| `dt` | 2.78 us | 2.78 us |
| steps | 14,400 (x2.25) | 9,000 |
| cell-steps | 1.61e12 | 1.00e12 |
| solve at 14.4 G/s (implied) | **111 s** | **70 s** |
| solve at 6.24 G/s (stated) | 257 s | 161 s |
| VRAM at ~28 B/cell | **2.9 GiB** (5.0 GiB at ppw 12) | same |
| CPU voxelise | **5.1 s** (0.45 s x 11.39) | same |

Headline: **a naive HELIOS transplant to 18 kHz costs about 26x per candidate (70–110 s), and one
candidate no longer leaves room for twelve concurrent ones** — 5 GiB of an 8 GB card, so 1–2
concurrent instead of 12.

**Lane B's box is a different regime, which is why the plan's 5 s estimate is credible.** The planned
quarter box is 146 x 104 x 185 = 2.81 M cells at 1.9 mm, `dt = 3.2 us`, 25 ms = 7,812 steps, i.e.
2.19e10 cell-steps (`docs/plan/HORNFAB_HF18K_ACCELERATION_PLAN_2026-12-11.md:657-661`):

| rate assumed | solve time |
|---|---|
| 14.4 G/s (HELIOS's implied rate) | **1.5 s** |
| 6.24 G/s (HELIOS's stated rate) | 3.5 s |
| 4.4 G/s (the plan's 0.7 x HELIOS figure) | 5.0 s |

Ratio to the HELIOS-clone box: `(111.5/2.81) x (14,400/7,812) = 39.7 x 1.84 =` **73x**. The box, not
the engine, dominates: HELIOS's reference grid was sized for a 0.7 m-diameter mouth, ours is ~0.39 m,
and 2.4x less linear extent is 13.7x less volume.

**Comparison with the routes we already cost** (`docs/plan/HORNFAB_HF18K_ACCELERATION_PLAN_2026-12-11.md:646-654`):

| route | s per candidate | relative to rough BEM (20–35 s) |
|---|---:|---:|
| legacy ≤ 8 kHz, EPW 8 | ~60 | — |
| rough full-band BEM, EPW 4 | 20–35 | 1x (reference) |
| resolved full band | 115–180 | 3–9x |
| FDTD 18 kHz, HELIOS-sized box, ppw 10 | **70–111** | **2–5.5x slower** |
| FDTD 18 kHz, Lane B box, ppw 10 | **1.5–5** | **0.04–0.25x** |

Consequences, as inferences:

1. **F-4 is dominated by box size and ppw, not by the engine.** A 146 x 104 x 185 box at ppw 10 can
   plausibly clear the ≤ 0.5x-rough-BEM rule; a HELIOS-faithful 1.2 x 0.8 x 0.8 m box cannot at any
   ppw that would still pass F-1. B-1 should publish box dimensions and ppw beside every timing.
2. **The PPW ladder in F-4 carries 16–40x of leverage**: relative to ppw 10, ppw 8 is 0.41x, ppw 6 is
   0.13x, ppw 4 is 0.026x (work ∝ `ppw^4`). Cost and accuracy must therefore be quoted at the *same*
   ppw, or the gate compares two different experiments.
3. **Early termination is not budgetable at HF.** HELIOS's winner never triggered its -60 dB stop and
   ran the full record (`README.md:164-166`); an 18 kHz horn is more resonant still.
4. **A 25 ms record supports an HF-only claim, not a low-band one.** HELIOS needed 40 ms because its
   cutoff was 339 Hz; 25 ms resolves down to roughly 1 kHz. Any row reporting 250 Hz–1 kHz behaviour
   from a 25 ms record must say so — the fidelity identity rules already forbid implying otherwise
   (`docs/plan/HORNFAB_HF18K_ACCELERATION_PLAN_2026-12-11.md:131-143`).

---

## 10. Contradictions, gaps, and what this study did not do

**Contradictions found in HELIOS (reported, not resolved).**

1. **Throughput definition.** The stated kernel rate is 6.24 G cell-updates/s (`README.md:147`), but
   its own 4.35 s simulate time over `9.79 M x 6,400 = 6.27e10` cell-steps implies 14.4 G/s. The two
   constants are not on the same definition. Consequence: any comparison must re-measure, which is what
   Lane B's F-4 does; do not import either constant into a HornFab budget.
2. **Per-candidate time.** `HANDOFF.md:353-355` says 2.5 s and extrapolates to 10,000 evaluations per
   8 h; `HANDOFF.md:277-282` says realistic candidates take ~10 s and give 2,800. Both are in the same
   document; the second is the run rate.
3. **Test counts drift** between `README.md:31` (103 tests, 83 fast in ~45 s) and `HANDOFF.md:7`
   (105 tests, 85 fast in ~30 s). Cosmetic, but it dates one file relative to the other.
4. **Far-field closed-surface language versus forward-hemisphere weights** (section 3): the docs
   describe a closed-surface Kirchhoff integral; the code samples one hemisphere and doubles it.
5. **Guard asymmetry.** `scored_regression` takes its direction from the spec; `held_out_regression`
   guesses from a name prefix (`cmaes.py:257` versus `316-323`). The weaker one is the older one.
6. **Draft angle is still scored** in all three presets at weight 2 / sigma 0.5 deg, although the docs
   record that it is unachievable by construction for a surface of revolution and that it should
   become an undercut metric or be demoted to report-only (`HANDOFF.md:270-274`). A term known to be
   mis-specified remains in the objective; its post-retune wall only bounds the failure.
7. **`pattern_flip`** implements one of two contradictory descriptions of the same spec item, and says
   so (`terms.py:153-160`). Not a bug, but a live sign that the spec text was ambiguous.

**Unavailable or full-text gaps.**

- **The source spec is not in the clone.** `webster.py` was implemented from quoted equations in a
  spec document that its author never located (`HANDOFF.md:398-402`), so the mouth-termination and
  wall-loss coefficients are engineering choices, not derivable parameters — and the wall-loss
  coefficient is deliberately about 18x the physical thermoviscous value (`webster.py:284-302`,
  `README.md:245-248`). I therefore cannot check the Tier 1 derivations against a primary source, and
  neither could its author. This is a real full-text gap, not a search failure.
- **No licence text exists to cite.** There is nothing to read for terms, so this study assumes the
  most restrictive reading (no reuse) and the plan already does the same.
- **No external literature was consulted** for this note. That is in scope for B0 as written (the
  clone only); any cross-check of HELIOS's choices against the FDTD/k-Wave literature belongs in
  Lane B's B1/B5 evidence, not here.

**What I did not do.** I did not execute anything from the clone, did not import it, did not reproduce
any number, and did not modify any file except this one. I did not evaluate k-Wave, PFFDTD or any
other engine, and I make no claim about whether Lane B's FDTD spike passes F-1..F-4 — only about what
the arithmetic in section 9 implies for its budget.

**Highest-value conclusion, in one line.** The two things worth taking are *per-term verification of
incumbents promoted on a coarse fidelity* (section 8.2) and *a held-out set that reads a different
plane than the objective* (section 8.6); the two things worth refusing are *a Webster pre-screen as a
scoring substitute* (8.4) and *the global spectral basis* (8.5); and the one thing that must be
re-measured rather than inherited is the FDTD cost of an 18 kHz solve at a given box and ppw (9).
