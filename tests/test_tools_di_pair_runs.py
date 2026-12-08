from tools.analysis import di_pair_runs as T


def _f(width, cens=(0, 0, 0), conv="c", freqs=(1000.0, 1500.0, 2000.0)):
    return {"freqs": list(freqs), "ml_v": list(width), "ml_v_cens": list(cens), "conv_key": conv}


def test_effect_uses_only_shared_uncensored_points():
    e = T.effect(_f([50, 60, 70]), _f([53, 63, 170], cens=(0, 0, 1)), "ml_v", [900, 2100], 1.0)
    assert e["status"] == "measured" and e["points"] == 2 and e["change"] == 3.0


def test_small_mismatched_and_unsupported_changes_are_not_findings():
    assert T.effect(_f([50, 60, 70]), _f([50.4, 60.4, 70.4]), "ml_v", [900, 2100], 1.0)["status"] == "no_measurable_effect"
    assert T.effect(_f([50, 60, 70]), _f([55, 65, 75], conv="d"), "ml_v", [900, 2100], 1.0)["status"] == "not_comparable"
    assert T.effect(_f([50, 60, 70]), _f([55, 65, 75]), "ml_v", [3000, 4000], 1.0)["status"] == "no_supported_points"


def test_unsolved_arms_are_reported_not_dropped(tmp_path):
    arms = [{"parent": "runs/r/designs/p", "role": r, "run": True, "config": f"{r}.yaml", "hash": r, "knob": "k", "dose": 1.0,
             "primary": {"band_hz": [1000, 2000], "plane": "v"}, "goal_band": None} for r in ("same_route_control", "treatment")]
    rows = T.report(arms, tmp_path)["rows"]
    assert len(rows) == 1 and rows[0]["status"] == "control not_solved, treatment not_solved"
