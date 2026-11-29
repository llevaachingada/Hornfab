# Directional geometry decisions

## Track A geometry

Keep E6 as the strong-sculpt visual candidate beside RX4 and RX5. Its core preserves the longitudinal side-wall crests, a 0.650-r₀ H waist at about 31.9 mm and a rounded free-standing return. Use E6_short for an independent termination contrast. It shares every emitted inner-core coordinate with E6 and has a smaller exterior envelope. The original E5 and E6 differ in core size.

The E6 no-lobe and no-pinch controls freeze the resolved R law and change only the named mechanism. Their resulting aperture contours vary. At the true join, removed lobes change area by +0.126%, and removed pinch changes it by +0.984%. These arms retain the full-depth shape differences. A strictly fixed aperture would need additional compensation and its own identity.

RX4/RX7/RX8/RX9 share the emitted inner core through station 140 with different exterior envelopes. RX5 versus RX4 has an 8.58 mm maximum common-depth radial difference and 6.95% smaller area at the join despite a matched waist. RX2_q_only isolates the q coefficient at fixed R and shows a 12.4% area shift at the join. The new RX12 controls retain the source and sizing coefficients while removing the slot or holding the baseline diagonal law. [Local comparison results](../../../runs/directional_sculpt_v3_comparisons_2026-11-28/comparison.json)

## Source transition

R4_entry and R5_entry use the old resolved 36 mm recipes after removing unused independent-return settings inherited by the native lane. The transition matches radius, slope and curvature to a local interpolant of the native branch at 9 mm. The analytic entrance is 2° in every row. Emitted first-station secants span 1.85–2.03°. Native downstream coordinates are identical to R3 for the corresponding orientation, including the rollback. The H/V rotations match numerically and the dense waist is 0.359 r₀ at 37.48 mm for both. The fitted source-cap angle is recorded separately.

R0, R1 and R2 used a 2° automatic source-cap input. The saved R0 and R1 first-wall-station secants differ from that number, and R2 retains its directional native wall tangent. A cap setting is insufficient to certify a matched interface. The R0/R1 FAV examples remain historical context across different geometry routes. [Source and mesh audit](VERIFICATION.md)

## Seam trial and release implications

The separate continuous-return trial solves the roll-on intersection in parameter space, uses the actual post-stretch tangent and signed curvature at the seam, and replaces the nearest mirrored lobe image with a smooth periodic sum. On the E6 recipe the 72° pre-stretch join maps to 68.58–74.52° after stretch. The trial meshed. Discrete one-sided estimates still depend strongly on stencil length. The four-station maximum curvature difference was 0.0228 mm⁻¹ versus 0.0145 mm⁻¹ on the frozen E6 core. Keep the trial distinct from E6 and its matched controls while investigating station spacing, full-surface normals and the fitted mesh. [Trial record](../../../runs/directional_sculpt_continuous_return_2026-11-28_r1/case.json)

The current controls preserve the saved E6 core and historical slot map. Very small slot-depth curvature on the emitted and fitted surfaces, complete shell clearance, fitted B-spline fidelity and angular/mesh convergence remain open. The comparison tool measures signed radial residuals, area-normalized residuals and section areas on the common depth ending at the true join.
