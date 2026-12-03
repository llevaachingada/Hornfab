"""DI0: write one canonical example JSON per DTO schema, produced by its own builder."""
import json
from pathlib import Path

from hornlab_search.design_intelligence import contracts as C

OUT = Path("tests/data/di/contract_examples")
OUT.mkdir(parents=True, exist_ok=True)

obs = {
    "schema": "di-observation-ref-v1",
    "generation": "20261202T041828Z-9eea76d0b9",
    "snapshot_content_identity": "9eea76d0b9769b02d471a91d964735d87329b42cc86f97774539b5f6470de81c",
    "key": "runs/20261120T185832Z-verify-e5de4a/designs/4140768780f0",
    "run": "runs/20261120T185832Z-verify-e5de4a",
    "tier": "verify", "family": "FREEFORM", "method": "verification",
    "design_hash": "4140768780f0", "physical_id": "8b1e6f2ca04d9e57",
    "metrics_sha256": "2f6c8ab1d4e09f77", "response_sha256": None, "dup_of": None,
    "resolved_from": None, "physical_id_conflict": False,
    "conventions": {"conv_key": "04050540f2f7", "distance_m": 10.0, "source_motion": "normal",
                    "z_throat_convention": "exp(-i*omega*t); z = Z_specific/(rho*c)",
                    "balloon_layout": "theta-major"},
    "feature_status": "ok",
}
goal = {
    "schema": "di-goal-ref-v1", "kind": "historical_brief", "status": "resolved",
    "source": {"run_config": "runs/20261120T185832Z-verify-e5de4a/config.yaml",
               "config_sha256": "c41d559e2b8a0f33", "brief_name": "room_landscape_80x50_700_hf1440_v11cd",
               "brief_sha256": "aa19d2b7c3e48f60", "objective_version": 11,
               "scoring_view": "targets.scoring_view.build_scoring_view"},
    "band_hz": [700.0, 8000.0],
    "coverage": {"plane_h": {"mode": "corridor", "anchors": [[700, 80, 70, 90], [8000, 80, 70, 90]],
                             "basis": "total_angle"},
                 "plane_v": {"mode": "corridor", "anchors": [[700, 50, 40, 60], [8000, 50, 40, 60]],
                             "basis": "total_angle"},
                 "onset_hz": {"h": 700.0, "v": 1000.0}, "derivation": "profile_corridor"},
    "di": {"slope_target_db_per_dec": 0.0, "slope_tolerance": None, "roughness_tolerance": None},
    "loading": {"z_min": 0.7, "band_hz": [700.0, 8000.0]},
    "observation": {"distance_m": 10.0, "width_basis_default": "main_lobe"},
    "mapping": {"status": "historical_exact", "note": "targets are the run's own scored targets"},
    "notes": ["Coverage is TOTAL included angle (KH-011)."],
}
hypothesis = {
    "mechanism_id": "MECH_WAIST_POSITION", "label": "Waist position along the throat",
    "kind": "proposed_mechanism", "applicability": "unknown",
    "applicability_reason": "KH-042 scope is the directional-throat V5 p60 parent; this horn is FREEFORM",
    "evidence": [{"ref": "KH-042", "kind": "claim", "stance": "supports", "review": "unreviewed",
                  "version": "7c1e33aa90db2f44", "locator": "docs/knowledge/claims/KH-042_waist_position_dominates_at_fixed_depth.md",
                  "scope_match": {"family": False, "source": True, "band": True}}],
    "contrary": [], "alternatives": ["MECH_NUMERICAL_DISCRETIZATION", "MECH_UNKNOWN"],
    "required_to_test": ["same-route control", "same source bracket", "verify-fidelity repeat"],
}
finding = {
    "id": "PLACEHOLDER", "code": "COV_V_NARROW", "rule": "R-COV", "plane": "v",
    "position": "interior", "band_hz": [6300.0, 9500.0],
    "bins": [{"f_hz": 6300.0, "value": 38.2, "lo": 40.0, "hi": 60.0, "state": "fail_narrow",
              "censored": False},
             {"f_hz": 8000.0, "value": 39.1, "lo": 40.0, "hi": 60.0, "state": "fail_narrow",
              "censored": False}],
    "measure": {"unit": "deg", "worst_deviation": -6.4, "mean_deviation": -3.1, "n_bins": 3,
                "n_indeterminate": 0, "octave_span": 0.59},
    "support": {"edge_gap_oct": {"lo": 0.0, "hi": 0.0}, "max_internal_gap_oct": 0.33,
                "max_gap_policy_oct": 0.5, "supported": True},
    "method": {"width_basis": "main_lobe", "metric_method": "acoustic_v2.0", "drop_db": 6.0},
    "status": "observed", "hypotheses": [hypothesis], "missing": [],
}
observation_built = C.make_observation_ref(obs)
goal_built = C.make_goal_ref(goal)
finding_built = C.make_finding(finding)
diagnosis = {
    "schema": "di-diagnosis-v1", "rulebook": "di-rules-v1", "id": "PLACEHOLDER",
    "observation": observation_built, "goal": goal_built,
    "inputs": {"curves": {"grid": "g07", "n_freqs": 29, "f_min": 300.0, "f_max": 8000.0},
               "width_basis": "main_lobe", "width_basis_reason": "features ok",
               "response_npz": {"used": False, "path": None}},
    "status": "findings_present",
    "checks": [{"rule": "R-COV", "plane": "h", "status": "ran"},
               {"rule": "R-LOAD", "status": "skipped", "reason": "goal has no z_min"}],
    "findings": [finding_built],
    "caveats": [{"code": "FIDELITY_SCREEN_ONLY", "text": "coarser solve; HF findings need a verify-fidelity repeat"}],
    "summary": {"checks_possible": 9, "checks_run": 7, "observed": 2, "not_observed": 3,
                "incomplete": 1, "unsupported": 1, "not_applicable": 2},
}
inv_item = {
    "id": "PLACEHOLDER", "type": "registered_knob", "addresses": ["F-PLACEHOLDER"],
    "mechanism_ids": ["MECH_WALL_ANGLE_PLANE"],
    "operator": {"id": "knob:g_a_v_deg", "version": "op-v1", "family": "FREEFORM",
                 "knob": "g_a_v_deg", "unit": "deg", "role": "wall_angle_v",
                 "parent_value": 26.757, "doses": [-1.5, 1.5],
                 "dose_basis": "target 3 mm RMS wall displacement from the Jacobian",
                 "hard_lo": None, "hard_hi": None, "source_span": [20.0, 40.0]},
    "authority": {"status": "active", "rms_mm_per_unit": 42.0, "evaluated_at": "parent"},
    "feasibility": {"route": "changed_child_run", "parent_seed_gate": "pass", "size_policy": "pass",
                    "feasible_unit_step": {"plus": 0.20, "minus": 0.15}, "notes": []},
    "precedents": {"by_grade": {"P1": 0, "P2": 3, "P3": 11, "P4": 0},
                   "by_direction": {"toward_target": 2, "away_from_target": 1, "inconclusive": 0,
                                    "mixed": 0}},
    "expected": {"direction": "two_sided_test",
                 "tradeoffs": ["H width 2-4 kHz may change (KH-043 analogue)"]},
    "contrary_count": 1, "cost_class": "screen_solves:4",
    "rank_key": {"evidence": 2, "precedent": "P2", "authority": "active",
                 "route": "changed_child_run", "contrary": 1, "cost": 4},
    "why": "plain sentence built from the fields above",
    "actions": {"precedents": True, "preview": False, "plan": True, "draft": False},
}
investigations = {
    "schema": "di-investigations-v1", "diagnosis": "diag-PLACEHOLDER",
    "items": [inv_item],
    "omitted": [{"operator": "knob:g_k", "reason": "inactive at this point (0.02 mm RMS per unit)"}],
}
precedent_item = {
    "id": "PLACEHOLDER", "relationship": "quasi_controlled_pair", "grade": "P2",
    "parent": {"key": "runs/20261120T185832Z-verify-e5de4a/designs/4140768780f0",
               "design_hash": "4140768780f0", "tier": "verify",
               "run": "runs/20261120T185832Z-verify-e5de4a"},
    "child": {"key": "runs/20261120T190104Z-screen-7b21aa/designs/a55b21c0d9e4",
              "design_hash": "a55b21c0d9e4", "tier": "screen",
              "run": "runs/20261120T190104Z-screen-7b21aa"},
    "edit": {"operator": "knob:g_a_v_deg", "delta": {"g_a_v_deg": 2.0},
             "dominance": {"dominant_unit_step": 0.10, "max_other_unit_step": 0.004},
             "realized": {"status": "not_computed"}},
    "compatibility": {"family": True, "conv_key": True, "grid": True, "tier": True,
                      "brief_sha": True, "mesh_policy": "unknown", "solver_sha": "unknown"},
    "outcome": {"plane": "v", "band_hz": [6300.0, 9500.0], "metric": "main_lobe_v_deg",
                "unit": "deg", "delta_by_bin": [1.2, 2.8, 3.1], "delta_mean": 2.37,
                "direction": "toward_target", "margin_basis": "noise floor unknown; direction only"},
    "source": {"kind": "optimizer_samples", "manifest": None},
    "similarity": {"descriptor_distance": 0.08, "scale": "shared-descriptor z-units"},
    "conflicts": [],
}
precedents = {
    "schema": "di-precedents-v1",
    "for": {"key": "runs/20261120T185832Z-verify-e5de4a/designs/4140768780f0",
            "investigation": "INV-PLACEHOLDER"},
    "index": {"status": "ok", "manifest_digest": "5d2e77b1a0c4f98e",
              "generation": "20261202T041828Z-9eea76d0b9"},
    "items": [precedent_item],
    "excluded": [{"reason": "conv_key mismatch (2 m vs 10 m)", "n": 41}],
    "counts": {"positive": 2, "negative": 1, "inconclusive": 0},
}
history = {
    "schema": "di-history-v1",
    "key": "runs/20261120T185832Z-verify-e5de4a/designs/4140768780f0",
    "index": {"status": "ok", "build_command": "python -m hornlab_search.design_intelligence build-index --gen 20261202T041828Z-9eea76d0b9"},
    "came_from": {"launchpad": None, "warm_start_sources": []},
    "descendants": [{"relationship": "search_descendant", "run": "runs/20261121T093015Z-screen-b1c2d3",
                     "n_observations": 120,
                     "best_key": "runs/20261121T093015Z-screen-b1c2d3/designs/1a2b3c4d5e6f",
                     "setup": "examples/explorer/room_landscape.yaml", "setup_changed": False}],
    "same_geometry": [{"relationship": "fidelity_pair",
                       "key": "runs/20261119T220001Z-screen-aa11bb/designs/4140768780f0",
                       "tier": "screen"},
                      {"relationship": "same_physical_response",
                       "key": "runs/20261119T221500Z-screen-cc22dd/designs/4140768780f0"}],
    "experiments": [{"manifest": "docs/evidence/directional_campaign_2026-11-30/ledger.jsonl",
                     "role": "control", "experiment_id": "dt_A4"}],
}
plan = {
    "schema": "di-plan-v1", "id": "PLACEHOLDER", "plan_digest": "PLACEHOLDER",
    "status": "draft_unapproved", "created_utc": "2026-12-03T10:00:00Z",
    "rulebook": "di-rules-v1",
    "parent": observation_built, "goal": goal_built, "investigation": "INV-PLACEHOLDER",
    "hypothesis": {"statement": "Changing g_a_v_deg moves V main-lobe width in 6.3-9.5 kHz",
                   "mechanism_ids": ["MECH_WALL_ANGLE_PLANE"],
                   "predicted_direction": "unknown_sign",
                   "falsifier": "No arm moves the band mean by more than the acceptance margin"},
    "operator": inv_item["operator"],
    "arms": [
        {"role": "baseline_stored",
         "identity": {"design_hash": "4140768780f0", "physical_id": "8b1e6f2ca04d9e57"},
         "solve": False},
        {"role": "same_route_control", "params_change": {},
         "expected_design_hash": "4140768780f0", "solve": "only_if_route_differs"},
        {"role": "treatment", "dose": -1.5, "params_change": {"g_a_v_deg": 25.257},
         "design_hash": "unknown_until_DI4"},
        {"role": "treatment", "dose": 1.5, "params_change": {"g_a_v_deg": 28.257},
         "design_hash": "unknown_until_DI4"},
        {"role": "remesh_noise", "dose": 0.15, "optional": True,
         "why": "no calibration evidence for this family"},
    ],
    "held_constant": ["source", "mounting", "mesh_policy", "frequency_grid", "brief",
                      "objective_version", "observation_distance", "solver_sha"],
    "measurement": {"primary": {"metric": "main_lobe_v_deg", "plane": "v",
                                "band_hz": [6300.0, 9500.0]},
                    "adverse": [{"metric": "main_lobe_h_deg", "band_hz": [2000.0, 4000.0]},
                                {"metric": "load_deficit", "band_hz": [700.0, 2000.0]}]},
    "acceptance": {"margin": "max(2 x noise_floor, 1.0 deg)", "noise_floor": None,
                   "noise_floor_source": "remesh_noise arm|calibration evidence|unknown"},
    "fidelity": {"screen": "all arms", "verify": "control + best arm only, separate approval"},
    "budget": {"solves": 4, "gpu_minutes_estimate": None, "basis": "unknown: no timing record found"},
    "route": {"mode": "changed_child_run", "supported": False, "gap": "DI4 not done"},
    "evidence": ["KH-043", "PR-PLACEHOLDER"], "unknowns": ["sign of effect", "noise floor"],
    "provenance": {"generation": "20261202T041828Z-9eea76d0b9",
                   "snapshot_content_identity": "9eea76d0b9769b02d471a91d964735d87329b42cc86f97774539b5f6470de81c",
                   "index_manifest_digest": "5d2e77b1a0c4f98e",
                   "code": {"rulebook": "di-rules-v1", "package_git_sha": "0834d152"}},
    "approval": {"required": "owner", "granted": False},
    "launch": "never_from_this_object",
}
capabilities = {
    "schema": "di-capabilities-v1", "rulebook": "di-rules-v1",
    "goals": ["historical", "selection", "explicit"],
    "rules": ["R-SUPPORT", "R-COV", "R-LOBE", "R-BASIS", "R-DI", "R-LOAD", "R-RIPPLE", "R-SIZE"],
    "routes": {"exact_parent_refine": True, "changed_child_run": False,
               "changed_child_preview_only": False, "s8_hybrid_card": False},
    "index": {"status": "ok", "generation": "20261202T041828Z-9eea76d0b9", "built_utc": "2026-12-03T02:00:00Z"},
    "research_index": {"status": "stale"}, "plan_post": True, "preview_post": False,
    "draft_from_plan": False,
}
index_manifest = {
    "schema": "di-index-manifest-v1", "generation": "20261202T041828Z-9eea76d0b9",
    "snapshot_content_identity": "9eea76d0b9769b02d471a91d964735d87329b42cc86f97774539b5f6470de81c",
    "inputs": {"claims_dir_digest": "b1a2c3d4e5f60718", "evidence_manifests_digest": "9f8e7d6c5b4a3210",
               "launchpad_sidecars_digest": "0123456789abcdef"},
    "code": {"rulebook": "di-rules-v1", "package_git_sha": "0834d152",
             "sampler_version": "sampler-v1", "descriptor_version": "desc-v1.0"},
    "counts": {"lineage_edges": 120, "pairs_p1": 0, "pairs_p2": 6, "descriptors": 40,
               "refusals": 2},
    "built_utc": "2026-12-03T02:00:00Z",
    "builder_argv": ["build-index", "--gen", "20261202T041828Z-9eea76d0b9", "--workers", "4"],
}
census = {
    "schema": "di-census-v1", "generation": "20261202T041828Z-9eea76d0b9",
    "funnel": {"L0": 65405, "L1": 51234, "L2": 49222, "L3": 218, "L4": {"P1": 0, "P2": 6, "P3": 41,
               "fidelity": 94}, "L5": 44, "L6": 18},
    "breakdowns": {"family_x_operator_role": {"FREEFORM": {"wall_angle_v": 12}},
                   "source_motion": {"normal": 40}, "distance": {"2.0": 20, "10.0": 22},
                   "tier": {"screen": 30, "verify": 12}},
    "exclusions": [{"reason": "conv_key mismatch", "n": 41},
                   {"reason": "mirror rows excluded", "n": 7541}],
    "thresholds": {"forward_model": "not met (needs >= 300 L2 from >= 10 runs and >= 2 campaigns)",
                   "delta_model": "not met (needs >= 20 independent L6 parent groups of P1/P2)"},
}
outcome = {
    "schema": "di-outcome-v1", "plan_digest": "a1b2c3d4e5f60718",
    "arm_role": "treatment", "arm_index": 1,
    "identity": {"design_hash": "b0c5e1d2a3f4", "physical_id": "55aa11bb22cc",
                 "metrics_sha256": "dd33ee44ff55"},
    "fidelity": "screen",
    "measurement": {"plane": "v", "band_hz": [6300.0, 9500.0], "metric": "main_lobe_v_deg",
                    "delta_mean": 2.37, "direction": "toward_target"},
    "adverse": [{"metric": "main_lobe_h_deg", "delta_mean": -0.4, "direction": "mixed"}],
    "category": None, "changed_plan": False, "review": "unreviewed",
}
preview = {
    "schema": "di-preview-v1",
    "parent": observation_built,
    "operator": {"id": "knob:g_a_v_deg", "version": "op-v1"}, "dose": 1.5,
    "child": {"params_change": {"g_a_v_deg": 28.257}, "design_hash": "c7d8e9f0a1b2",
              "neutral_check": {"zero_dose_hash": "4140768780f0", "equals_parent": True}},
    "validity": {"family_validate": "pass", "hard_limits": "pass", "inside_source_box": "pass",
                 "record": "ok", "size_policy": "deferred_to_DI5"},
    "geometry": {"rms_wall_displacement_mm": 3.1, "max_displacement_mm": 6.8,
                 "by_region_mm": {"throat_u0_0.1": 0.0, "mid_u0.1_0.7": 2.2, "mouth_u0.7_1": 4.9},
                 "throat_ring_moved_mm": 0.0,
                 "descriptor_deltas": {"v_wall_angle_mouth_deg": 1.4, "mouth_height_mm": 9.8},
                 "meridians": {"h": {"parent": [[0, 18.0]], "child": [[0, 18.0]]},
                               "v": {"parent": [], "child": []}}},
    "warnings": [],
    "route": {"mode": "changed_child_run", "supported": True, "gap": None},
    "not_claimed": ["mesh parity", "acoustic effect", "product fit"],
}

built = {
    "observation_ref": C.make_observation_ref(obs),
    "goal_ref": C.make_goal_ref(goal),
    "diagnosis": C.make_diagnosis(diagnosis),
    "finding": C.make_finding(finding),
    "investigations": C.make_investigations(investigations),
    "precedents": C.make_precedents(precedents),
    "history": C.make_history(history),
    "plan": C.make_plan(plan),
    "capabilities": C.make_capabilities(capabilities),
    "index_manifest": C.make_index_manifest(index_manifest),
    "census": C.make_census(census),
    "outcome": C.make_outcome(outcome),
    "preview": C.make_preview(preview),
}
for name, obj in built.items():
    # replace placeholder child ids with the builder's real ids where the parent object references them
    (OUT / f"{name}.json").write_text(json.dumps(obj, sort_keys=True, separators=(",", ":"),
                                                 ensure_ascii=False, allow_nan=False) + "\n",
                                      encoding="utf-8")
    print(name, "->", (OUT / f"{name}.json").stat().st_size, "bytes")

# fix cross-references: finding id inside investigations, diagnosis id, precedent id, plan ids
inv2 = dict(investigations)
inv2["items"] = [dict(inv_item, addresses=[finding_built["id"]])]
inv2["diagnosis"] = diagnosis_built = C.make_diagnosis(diagnosis)["id"]
investigations_built = C.make_investigations(inv2)
(OUT / "investigations.json").write_text(json.dumps(investigations_built, sort_keys=True,
                                                    separators=(",", ":"), ensure_ascii=False,
                                                    allow_nan=False) + "\n", encoding="utf-8")
pr2 = dict(precedents)
pr2["items"] = [dict(precedent_item)]
pr2["for"] = dict(precedents["for"], investigation=investigations_built["items"][0]["id"])
precedents_built = C.make_precedents(pr2)
(OUT / "precedents.json").write_text(json.dumps(precedents_built, sort_keys=True,
                                                separators=(",", ":"), ensure_ascii=False,
                                                allow_nan=False) + "\n", encoding="utf-8")
plan2 = dict(plan)
plan2["parent"] = observation_built
plan2["goal"] = goal_built
plan2["investigation"] = investigations_built["items"][0]["id"]
plan2["operator"] = inv_item["operator"]
plan2["evidence"] = ["KH-043", precedents_built["items"][0]["id"]]
plan_built = C.make_plan(plan2)
(OUT / "plan.json").write_text(json.dumps(plan_built, sort_keys=True, separators=(",", ":"),
                                          ensure_ascii=False, allow_nan=False) + "\n",
                               encoding="utf-8")
print("cross-referenced: investigations", investigations_built["items"][0]["id"],
      "precedents", precedents_built["items"][0]["id"], "plan", plan_built["id"])
