# Lane A API handoff — calibration scenarios (2026-12-01 correction)

Owner: Lane A (`hornlab_search/system/calibration.py`). Additive only: no frozen contract, existing
schema or historical record changed (the pre-existing replay record still hashes `bb27f1ffcc8193c9`).
A GUI reads this vocabulary from the module (`cal.CALIBRATION_SCENARIOS`, `cal.scenario_spec`), never
re-spelled.

## 1. Scenario vocabulary (`cal.CALIBRATION_SCENARIOS`)

| token | a record? | `kind` | `quality` | coherent sum | `spl_policy` | absolute SPL |
|---|---|---|---|---|---|---|
| `RAW` | no | – | – | **refused** | `NONE` | never |
| `GEOMETRY_NORMALIZED` | yes | `user_complex` | `APPROXIMATION` | yes | `RELATIVE_ONLY` | never |
| `SYNTHETIC_DRIVER_SCENARIO` | yes | `driver_informed` | `APPROXIMATION`/`DRIVER_INFORMED` | yes | `RELATIVE_ONLY` | never |
| `REAL_DRIVER_INFORMED` | yes | `driver_informed`/`user_complex` | `DRIVER_INFORMED`/`MEASURED` | yes | `PER_VOLT_NOT_PER_WATT` | per 1 V RMS only |
| `MEASURED_VALIDATED` | yes | `driver_informed`/`user_complex` | `MEASURED` | yes | `PER_VOLT_VALIDATED` | per 1 V RMS only |
| `UNSPECIFIED` | yes | any | any | yes (legacy) | `RELATIVE_ONLY` | never |

`UNSPECIFIED` is what `cal.scenario_of(record)` reports for a record whose `scenario` key is absent
(every pre-2026-12-01 record); it is never written into a record. Tokens are normalised (uppercase,
case-insensitive input) before hashing, so `"geometry_normalized"` and `"GEOMETRY_NORMALIZED"` are one identity.

## 2. `ScenarioSpec.to_dict()` — the descriptor to render

`scenario`, `kinds[]`, `qualities[]`, `sums_channels` (bool), `spl_policy`, `allows_absolute_spl`
(bool), `label` (short heading), `display` (one sentence), `must_not_display[]` (never render),
`requirements[]` (`declared_coefficient`, `driver_transfer_source_synthetic`,
`driver_transfer_source_real`, `validation_evidence`). `RAW` example (exactly
`cal.scenario_spec("RAW").to_dict()`):

```json
{"scenario": "RAW", "kinds": [], "qualities": [], "sums_channels": false, "spl_policy": "NONE", "allows_absolute_spl": false, "label": "Raw stored fields (mixed per-input basis)", "display": "Uncalibrated per-channel fields exactly as stored; one channel is Pa per 1 m/s, the other Pa per its declared voltage reference. No sum exists.", "must_not_display": ["a summed total response", "any absolute SPL", "any crossover level difference or ranking"], "requirements": []}
```

## 3. `CalibrationRecord.to_dict()` payload

Existing keys are unchanged: `kind`, `channels`, `frequencies_hz`, `reference_v_rms` (always `1.0`),
`polarity` (+1/-1), `time_convention` (`"exp(+jomega_t)"`), `validity_band_hz`, `quality`,
`provenance`, `identities`, `assumptions`, `interpolation`. The only new key is **`scenario`**; it is
**omitted** for a legacy record — send a stored payload back unchanged or the `calibration_id` moves.
Units: pressure `Pa` RMS phasor; `transfer_re/im` = Pa per `input_unit`; `freq_hz` Hz; `delay_ms` ms
(positive = lag, negative phase; optional, `null` when absent); `gain_db` dB (optional). `reference_v_rms = 1.0`
means per **1 V RMS**: a 2.83 V display reference lives in `assumptions["display_reference_v"]` and never in arithmetic.

`GEOMETRY_NORMALIZED` (from `cal.unit_normalized_record`; one declared constant coefficient):

```json
{"kind": "user_complex", "scenario": "GEOMETRY_NORMALIZED", "quality": "APPROXIMATION", "reference_v_rms": 1.0,
 "polarity": 1, "time_convention": "exp(+jomega_t)", "validity_band_hz": [500.0, 2000.0], "interpolation": "exact",
 "frequencies_hz": [500.0, 1000.0, 2000.0],
 "channels": {"excitation:horn": {"input_unit": "normal_velocity_mps", "output_unit": "Pa", "target_per_input": "V_rms",
   "freq_hz": [500.0, 1000.0, 2000.0], "transfer_re": [0.5, 0.5, 0.5], "transfer_im": [0.0, 0.0, 0.0], "delay_ms": 0.0, "gain_db": 0.0},
  "excitation:woofer": {"input_unit": "V_rms", "output_unit": "Pa", "target_per_input": "V_rms",
   "freq_hz": [500.0, 1000.0, 2000.0], "transfer_re": [0.5, 0.5, 0.5], "transfer_im": [0.0, 0.0, 0.0], "delay_ms": 0.0, "gain_db": 0.0}},
 "assumptions": {"declared_coefficient": {"excitation:horn": {"re": 0.5, "im": 0.0, "magnitude": 0.5, "phase_deg": 0.0, "description": "unit test coefficient"},
   "excitation:woofer": {"re": 0.5, "im": 0.0, "magnitude": 0.5, "phase_deg": 0.0, "description": "unit test coefficient"}},
  "normalization": "unit-normalized to V_rms by one declared complex coefficient per channel", "absolute_spl": "NOT CLAIMED: geometry/unit sandbox"},
 "provenance": {"method": "declared unit-normalized complex coefficient (geometry sandbox)"},
 "identities": {"case_id": "case-1", "project_id": "proj-1", "solve_id": "solve-1", "source_geometry_hash": "geom-1", "domain_id": "observation:horizontal-polar"}}
```

`SYNTHETIC_DRIVER_SCENARIO` (the 2026-11-30 demo state; conditional relative prediction):

```json
{"kind": "driver_informed", "scenario": "SYNTHETIC_DRIVER_SCENARIO", "quality": "APPROXIMATION", "reference_v_rms": 1.0, "polarity": 1, "time_convention": "exp(+jomega_t)", "validity_band_hz": [500.0, 2000.0], "interpolation": "exact", "frequencies_hz": [500.0, 1000.0, 2000.0], "channels": {"excitation:horn": {"input_unit": "normal_velocity_mps", "output_unit": "Pa", "target_per_input": "V_rms", "freq_hz": [500.0, 1000.0, 2000.0], "transfer_re": [0.5, 0.5, 0.5], "transfer_im": [0.0, 0.0, 0.0]}, "excitation:woofer": {"input_unit": "V_rms", "output_unit": "Pa", "target_per_input": "V_rms", "freq_hz": [500.0, 1000.0, 2000.0], "transfer_re": [0.35336, 0.35336, 0.35336], "transfer_im": [0.0, 0.0, 0.0]}}, "assumptions": {"delay_ms": 0.0, "gain_db": 0.0}, "provenance": {"driver_transfer_source": "synthetic", "impedance_provenance": "standalone_isolated_horn", "display_reference_v": 2.83}, "identities": {"case_id": "case-1", "project_id": "proj-1", "solve_id": "solve-1", "source_geometry_hash": "geom-1", "domain_id": "observation:horizontal-polar"}}
```

`REAL_DRIVER_INFORMED` (same channel block as above; `quality` and `provenance` differ):

```json
{"kind": "driver_informed", "scenario": "REAL_DRIVER_INFORMED", "quality": "DRIVER_INFORMED", "reference_v_rms": 1.0, "polarity": 1, "time_convention": "exp(+jomega_t)", "validity_band_hz": [500.0, 2000.0], "interpolation": "exact", "frequencies_hz": [500.0, 1000.0, 2000.0], "channels": {"excitation:horn": {"input_unit": "normal_velocity_mps", "output_unit": "Pa", "target_per_input": "V_rms", "freq_hz": [500.0, 1000.0, 2000.0], "transfer_re": [0.5, 0.5, 0.5], "transfer_im": [0.0, 0.0, 0.0]}, "excitation:woofer": {"input_unit": "V_rms", "output_unit": "Pa", "target_per_input": "V_rms", "freq_hz": [500.0, 1000.0, 2000.0], "transfer_re": [0.35336, 0.35336, 0.35336], "transfer_im": [0.0, 0.0, 0.0]}}, "assumptions": {"delay_ms": 0.0, "gain_db": 0.0}, "provenance": {"driver_transfer_source": "measured", "impedance_provenance": "measured_in_situ", "display_reference_v": 2.83}, "identities": {"case_id": "case-1", "project_id": "proj-1", "solve_id": "solve-1", "source_geometry_hash": "geom-1", "domain_id": "observation:horizontal-polar"}}
```

`MEASURED_VALIDATED` (requires `provenance.validation.method`; `quality` must be `MEASURED`):

```json
{"kind": "driver_informed", "scenario": "MEASURED_VALIDATED", "quality": "MEASURED", "reference_v_rms": 1.0, "polarity": 1, "time_convention": "exp(+jomega_t)", "validity_band_hz": [500.0, 2000.0], "interpolation": "exact", "frequencies_hz": [500.0, 1000.0, 2000.0], "channels": {"excitation:horn": {"input_unit": "normal_velocity_mps", "output_unit": "Pa", "target_per_input": "V_rms", "freq_hz": [500.0, 1000.0, 2000.0], "transfer_re": [0.5, 0.5, 0.5], "transfer_im": [0.0, 0.0, 0.0]}, "excitation:woofer": {"input_unit": "V_rms", "output_unit": "Pa", "target_per_input": "V_rms", "freq_hz": [500.0, 1000.0, 2000.0], "transfer_re": [0.35336, 0.35336, 0.35336], "transfer_im": [0.0, 0.0, 0.0]}}, "assumptions": {"delay_ms": 0.0, "gain_db": 0.0}, "provenance": {"driver_transfer_source": "measured", "impedance_provenance": "measured_in_situ", "display_reference_v": 2.83, "validation": {"method": "dual-channel measurement"}}, "identities": {"case_id": "case-1", "project_id": "proj-1", "solve_id": "solve-1", "source_geometry_hash": "geom-1", "domain_id": "observation:horizontal-polar"}}
```

`driver_transfer_source: "synthetic"` under a real token is refused, as is `quality: "MEASURED"`
without `validation` — the module raises `CALIBRATION_SCENARIO_DRIVER_TRANSFER_UNDECLARED` /
`CALIBRATION_SCENARIO_VALIDATION_MISSING` at load time, so a GUI never sees such a record.

## 4. Keys `apply_calibration` adds to `physics_provenance["calibration"]`

`scenario` (`UNSPECIFIED` for legacy), `scenario_label`, `scenario_spl_policy`,
`absolute_spl_allowed` (bool), plus the unchanged `calibration_id`, `quality`, `validity_band_hz`,
`reference_v_rms`, `polarity`, `time_convention`, `assumptions`, `identities`, `input_basis`,
`target_per_input`, `interpolation`. Nothing is added to `data_quality`; read the provenance block.

## 5. `cal.scenario_sensitivity(response, record, bands_hz=..., envelope=...)` payload

Top level: `scenario`, `scenario_label`, `scenario_spl_policy`, `absolute_spl` (**always** `false`), `watt_equivalent` (`false`), `claim` (`"CONDITIONAL_ON_SCENARIO_ENVELOPE"`), `stable_claim` (`null`),
`calibration_id`, `identities`, `excitation`, `observation_index`, `envelope` (`gain_db`, `delay_ms`,
`corners`), `bands_hz`, `bands[]`, `worst_band_hz`, `max_residual_level_spread_db`,
`max_residual_phase_spread_deg`, `max_level_spread_db`, `levels` (`unit`, `absolute_spl: false`),
`drive_reference` (`reference_v_rms`, `display_reference_v`, `unit`, `watt_equivalent: false`,
`note`), `notes[]`. Per band: `band_hz`, `samples`, `level_spread_db`, `residual_level_spread_db`,
`phase_spread_deg`, `residual_phase_spread_deg`, `absorbable_gain_db`, `level_max_corner` /
`level_min_corner` (`gain_db`, `delay_ms`, `frequency_hz`). Units: dB **relative to each band's own
mean**, and degrees; `residual_*` is the part no gain or single time alignment absorbs.

## 6. Installed-asset identity check

`cal.require_installed_asset_matches(impedance_source=..., response=..., installed_identity=...)` →
`{"verdict": "MATCHED", "checked_keys": [...], "matched": {...}, "compared": {...}, "impedance_source": {...}, "installed_identity": {...}}`. Refusal tokens:
`CALIBRATION_INSTALLED_ASSET_MISMATCH` (a comparable key disagrees) and
`CALIBRATION_INSTALLED_ASSET_UNVERIFIED` (nothing comparable — a fixed path is not a match).

## 7. What a GUI must NOT display

* Never a summed total, crossover ranking or level difference for `RAW`.
* Never absolute SPL, dB/W, "sensitivity", "efficiency", "1 W", a measured level match or a
  validated claim for `GEOMETRY_NORMALIZED`, `SYNTHETIC_DRIVER_SCENARIO` or `UNSPECIFIED`.
* Never label per-1 V RMS numbers as 1 W: 2.83 V RMS is 1 W only across a resistive 8 ohm load.
* Never call a number "stable": say "conditional on the declared scenario envelope".
* Never upgrade `quality` from a scenario token, and never show `MEASURED_VALIDATED` without a
  `provenance.validation.method` actually present; never recompute a `calibration_id` — read it from
  the payload or `cal.calibration_id`.
