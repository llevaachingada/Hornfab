---
id: KH-044
short_title: The 36 mm interface's first radial HOM cuts on at 11.62 kHz, and the WP16 drive puts 94.8 percent of its zero-mean energy into it
status: unreviewed
kind: physical_principle
statement: >
  For a rigid circular duct the radial eigenfunctions are J0(j r/R) with J0'(j) = 0 (j a zero of J1) and cut-on
  f = j c / (2 pi R). At the HF16K 36 mm interface (R = 18 mm, c = 343 m/s) the first radial higher-order mode (0,1) has
  j = 3.831706 and cut-on 11 620.7 Hz; the next (0,2) cuts on at 21 276.8 Hz, outside the 4-16 kHz band. The WP16 drive
  profile v(r) = 1 + a J0(2.405 r/R) projects onto this basis with 94.76 % of its zero-mean energy in (0,1) and 3.98 %
  in (0,2), and its plane coefficient is 1 + m with m = 2 J1(2.405)/2.405 = 0.431755.
scope:
  families: [rx_inspired_continuous_v1, directional_parent_v1, directional_parent_v4]
  sources: []
  mounting: [free_standing_rolled_return]
  band_hz: [0, 21000]
  units: "Hz, mm, dimensionless"
  conditions: ["rigid circular duct, R = 18 mm, c = 343 m/s, axisymmetric source"]
does_not_apply_when:
  families: []
  contexts:
    - "a different throat radius: cut-on scales as 1/R"
    - "elliptical sections: the circular value is only a bound between the two axes"
    - "a measured driver wavefront: use the measured profile, not the WP16 shape"
evidence:
  - relation: supports
    ref: "docs/evidence/hf16k_wp4_radial_basis_2026-12-02/README.md"
    locator: "sec. 1-2; modal_basis.json"
    note: "[measured-here, numerical projection]"
  - relation: supports
    ref: "docs/knowledge/claims/KH-030_wp2a_m_belongs_to_source_disc.md"
    locator: "m = 0.432403 fitted"
    note: "closed form 0.431755 derived here"
review: {by: inherited, on: 2026-12-02, level: not_independently_checked}
code_anchors:
  - {path: docs/evidence/hf16k_wp4_radial_basis_2026-12-02/modal_basis.py, symbol: project}
supersedes: []
---
Consequences. (1) The ">= 11.6 kHz is excitation-limited" program rule is now derived from the interface radius, not an
empirical cut. (2) A wider radial bracket would be inert below 16 kHz - (0,2) is cut off - so the single-mode bracket is
the complete radial model at this radius. (3) The bracket's a01 is a model coordinate defined by
p = p0 + (a01/0.6967) g; the physical (0,1)/plane amplitude ratio at alpha = +1 is 0.196, so a01 must not be read as a
measured power share. (4) Angular (2,1) is symmetry-allowed (cut-on 9.26 kHz at R = 18) but the pinned solver's source
is axisymmetric, so it cannot be driven without a fork change - a blocker, not a config.
