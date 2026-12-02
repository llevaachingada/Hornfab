# HF16K WP2 - versioned v4 construction and the three diagonal policies (2026-12-01)

Senior D-1/Q2, 2026-12-01: a new experimental family with controlled diagonal contraction comparing D-1 / a 67.5 deg
V-side protection policy / physical-validity-only, plus a versioned downstream V-plane/area/aspect construction with
free, partial and full area compensation; historical families untouched.

## What was built

| item | path | contract |
|---|---|---|
| kernel v4 | `hornlab_search/design/generators/_directional_sculpt_v4.py` | SCHEMA `directional-sculpt-v4-downstream`; imports v2, never edits it |
| family | `hornlab_search/design/generators/directional_parent_v4_family.py` | KIND `directional_parent_v4`, SCHEMA `directional-parent-family-v4`, no search knobs |
| registration | `family_registry._added()` + the four pinned lists in `tests/test_family_registry_and_directional_throat.py` (appended) | dispatch only; no digest covers the list |
| builder | `tools/geometry/trackb_configs.py --kernel v4` | `--diag-policy`, `--dv-down`, `--h-down`, `--down-z`, `--down-width`, `--down-pow`, `--cv` |
| tests | `tests/test_directional_parent_v4.py` (9) | parity, policies, compensation, brackets, validation |

**Neutral parity is exact.** With no `downstream` block, `v4.build_rows` returns arrays identical to `v2.build_rows`
(test: element-wise `array_equal` on every row), and the v4 family returns inner/outer points identical to the v1
family with the same spec. Nothing about p65/p60/c2 or any historical digest changes.

## The two additions

1. **Downstream window (Q2).** On each forward meridian, after the v2 profile and slot:
   `r += (v_amp_mm sin^p psi + h_amp_mm cos^p psi) * 64 s^3 (1-s)^3`, `s` the normalised position inside
   `[z_c - w/2, z_c + w/2]`. The window is C2 with vanishing value/derivative at both ends, so the source plane, entry
   and join/return are untouched; `v_amp` opens V downstream, `h_amp` (normally negative) is the diagonal contraction.
2. **Area compensation with a bracketed inverse map.** The section area at `z_c` is quadratic in `h_amp`
   (the window is additive at fixed z), so `solve_h_amp` solves it exactly, refines once with a Newton step on the
   *realised* constant-z section, and **refuses** with `AreaTargetUnreachable` when no root lies in the declared
   interval. `verify_compensation` rebuilds the rows and checks the realised ratio; the builder refuses a config whose
   compensation does not verify. Measured: cv 1.0 realised ratio 1.0000002, cv 0.5 1.0456 against targets 1.0 / 1.0456,
   residual < 0.002 mm^2 of a ~6600 mm^2 section.

## D-1 policy comparison - a build-time result, not a solve

`guard_error(psi, radii, policy)` is the single guard the family applies; policies differ only in the threshold
(`d1_45`: psi >= 45 deg, `v_protect_675`: psi >= 67.5 deg, `physical_only`: none). Unit-tested per policy.

**Result: on this construction no buildable geometry distinguishes the policies.** Probed (builder, CPU, mesh-level):
p75 / p85 / neutral bodies, windows -12 to -26 mm, widths 20-36 mm, powers 2-4:

| case | d1_45 | v_protect_675 | physical_only |
|---|---|---|---|
| -12 mm, w 30, pow 4 (p75) | builds | builds | builds |
| -19 mm, w 32-36, pow 4 (p75) | builds | builds | builds |
| -20 mm, w 30, pow 4 (p75) | clearance 7.38 mm < 8 | clearance | clearance |
| -20 mm, w 20, pow 4 (neutral body) | **reverse V-side flare** | clearance 2.37 mm < 8 | clearance |
| -20 mm, w 24, pow 4 (neutral body) | clearance 4.69 mm < 8 | clearance | clearance |
| -26 mm, w 26, pow 4 (neutral) | **reverse flare** | clearance 3.15 mm < 8 | clearance |

The pattern is exact: **every window steep enough to reverse the diagonal also closes the 3 mm shell + 2 mm clearance**.
Shallower windows clear the mesh but never trip the 45 deg guard, so all three policies accept them identically. D-1 is
therefore **not** the binding constraint on this construction - the shell is. Consequences:

- The senior's D-1 comparison cannot be settled by flipping the policy; it needs a construction change (locally thinner
  wall, an outer shell that follows a contraction, or a larger nominal body) before the policies can disagree in a
  buildable geometry.
- No solve was spent on identical-geometry policy twins (they would be the same horn).

## Limits
- The window is a radial construction, not a wall-angle law: it changes the local wall slope implicitly. It does not
  model a tangent constraint at the window edges (only C2 in value/slope/curvature of the radial offset).
- Area compensation is defined at one station (`z_c`); it does not enforce an area *profile*. That is deliberate (Q2:
  area preservation is not universally optimal).
- No acoustic model here. The WP3 arms test the construction acoustically.
