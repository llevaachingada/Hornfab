"""B1 multi-config cohort pooling guard (config-level task fingerprint)."""
from pathlib import Path

import pytest
import yaml

from hornlab_search.bo.config_pool import ConfigPoolError, check_poolable, fingerprint

ROOT = Path(__file__).resolve().parents[1]
A2 = sorted((ROOT / "examples/typologies/directional_throat_2026-11-29").glob("dt_A2v2_s*.yaml"))


def test_campaign_seeds_pool():
    pool = check_poolable(A2)
    assert len(pool["names"]) == len(A2) >= 2
    assert len({fingerprint(p) for p in A2}) == 1


def test_run_only_fields_ignored_and_task_fields_not(tmp_path):
    raw = yaml.safe_load(A2[0].read_text())
    a = tmp_path / "a.yaml"
    b = tmp_path / "b.yaml"
    raw_b = dict(raw, name="other", description="x", seed_params={k: v for k, v in raw["seed_params"].items()})
    raw_b["search"] = dict(raw["search"], seed=999, budget=7, sigma0=0.3)
    a.write_text(yaml.safe_dump(raw)); b.write_text(yaml.safe_dump(raw_b))
    assert fingerprint(a) == fingerprint(b)
    for mutate in (lambda r: r["mesh"].__setitem__("epw", 9.0),
                   lambda r: r["bounds"][next(iter(r["bounds"]))].__setitem__("hi", 99.0),
                   lambda r: r["weights"].__setitem__("load", 2.0)):
        r = yaml.safe_load(A2[0].read_text()); r["name"] = "mut"
        mutate(r)
        c = tmp_path / "c.yaml"; c.write_text(yaml.safe_dump(r))
        with pytest.raises(ConfigPoolError):
            check_poolable([a, c])


def test_duplicate_names_refused(tmp_path):
    raw = yaml.safe_load(A2[0].read_text())
    a, b = tmp_path / "a.yaml", tmp_path / "b.yaml"
    a.write_text(yaml.safe_dump(raw)); b.write_text(yaml.safe_dump(raw))
    with pytest.raises(ConfigPoolError, match="duplicate"):
        check_poolable([a, b])


def test_fixed_seed_collision_is_refused():
    from copy import deepcopy
    from hornlab_search.bo.config_pool import fingerprint_raw
    a = {"family": "OSSE", "name": "a",
         "seed_params": {"a_deg": 24.2, "L_mm": 150.0},
         "bounds": {"L_mm": {"lo": 100., "hi": 200.}}}
    b = deepcopy(a)
    b["name"] = "b"
    b["seed_params"]["a_deg"] = 25.2
    assert fingerprint_raw(a) != fingerprint_raw(b)
    b["seed_params"]["a_deg"] = 24.2
    b["seed_params"]["L_mm"] = 175.
    assert fingerprint_raw(a) == fingerprint_raw(b)
    for bound in ({"lo": 150., "hi": 150.}, {"lo": 100., "hi": 200., "search": False}):
        a["bounds"]["L_mm"] = b["bounds"]["L_mm"] = bound
        assert fingerprint_raw(a) != fingerprint_raw(b)


def test_pinned_pool_revalidation(tmp_path):
    from copy import deepcopy
    from hornlab_search.bo.config_pool import validate_cohort_pool
    raw = yaml.safe_load(A2[0].read_text())
    a, b = tmp_path / "a.yaml", tmp_path / "b.yaml"
    a.write_text(yaml.safe_dump(raw))
    raw["name"] = "other"
    b.write_text(yaml.safe_dump(raw))
    proof = check_poolable([a, b])
    cohort = {"native_config": proof["names"][0], "native_configs": proof["names"],
              "config_pool": proof}
    assert validate_cohort_pool(cohort, a) == set(proof["names"])
    forged = deepcopy(cohort)
    forged["native_configs"].append("not_pinned")
    with pytest.raises(ConfigPoolError):
        validate_cohort_pool(forged, a)
    b.write_text(b.read_text() + "\n# tampered after preparation\n")
    with pytest.raises(ConfigPoolError, match="changed"):
        validate_cohort_pool(cohort, a)
    assert validate_cohort_pool({"native_config": "legacy"}, a) is None


def test_relative_brief_content_resolved(tmp_path):
    import copy
    from hornlab_search.config import load_config
    native = ROOT / "examples/typologies/campaign_2026-10-26_v4/native__ath_core_v4.yaml"
    cfg = load_config(native)
    raw = copy.deepcopy(cfg.raw)
    brief = raw.pop("brief")
    raw["brief_file"] = "brief.yaml"
    folders = [tmp_path / n for n in ("a", "b")]
    paths = []
    for i, folder in enumerate(folders):
        folder.mkdir()
        body = copy.deepcopy(brief)
        if i:
            body["envelope"]["max_depth_mm"] += 10.
        (folder / "brief.yaml").write_text(yaml.safe_dump(body))
        p = folder / "config.yaml"
        p.write_text(yaml.safe_dump(dict(raw, name=folder.name)))
        paths.append(p)
    assert fingerprint(paths[0]) != fingerprint(paths[1])

def test_repo_relative_pool_relocates(tmp_path, monkeypatch):
    import shutil
    from copy import deepcopy
    from hornlab_search.bo import config_pool as cp

    original = tmp_path / "original"
    relocated = tmp_path / "relocated"
    folder = original / "examples"
    folder.mkdir(parents=True)
    raw = yaml.safe_load(A2[0].read_text())
    a, b = folder / "a.yaml", folder / "b.yaml"
    a.write_text(yaml.safe_dump(raw), encoding="utf-8")
    b.write_text(yaml.safe_dump(dict(raw, name="other")), encoding="utf-8")
    monkeypatch.setattr(cp, "REPO_ROOT", original)
    proof = cp.check_poolable([a, b])
    assert proof["path_base"] == "repo"
    assert all(not Path(x).is_absolute() for x in proof["paths"])
    cohort = {"native_config": raw["name"], "native_configs": proof["names"],
              "config_pool": proof}
    shutil.copytree(original, relocated)
    shutil.rmtree(original)
    monkeypatch.setattr(cp, "REPO_ROOT", relocated)
    assert cp.validate_cohort_pool(cohort, relocated / "examples/a.yaml") == set(proof["names"])
    forged = deepcopy(cohort)
    forged["config_pool"]["sources"]["other"]["path"] = "../outside.yaml"
    with pytest.raises(ConfigPoolError, match="invalid repository source locator"):
        cp.validate_cohort_pool(forged, relocated / "examples/a.yaml")
    (relocated / "examples/b.yaml").write_text("# changed", encoding="utf-8")
    with pytest.raises(ConfigPoolError, match="changed"):
        cp.validate_cohort_pool(cohort, relocated / "examples/a.yaml")


def test_join_recomputes_catalog_identity_and_rejects_forged_metadata():
    from copy import deepcopy
    from hornlab_search.bo.config_pool import record_catalog_mismatches
    from hornlab_search.dataset.catalog_identity import catalog_identity_from_record
    meta = {"ok": True, "family": "FREEFORM", "design_hash": "design", "mesh_hash": "mesh",
            "solve_hash": "solve", "objective_version": 11, "target": {"f0_hz": 700.},
            "terms": {"total": 1.}, "provenance": {"brief": "b", "brief_hash": "h"},
            "solve": {"mode": "screen", "backend": "beat_cuda", "freqs_hz": [500.,8000.]},
            "lib_shas": {"hornlab_beat_bem": "a"}}
    entry = catalog_identity_from_record(meta)
    entry["score_identity"] = entry.pop("score_hash")
    entry.update(design_hash=meta["design_hash"], solve_hash=meta["solve_hash"], objective_version="11")
    assert record_catalog_mismatches(meta, entry) == []
    forged = deepcopy(meta)
    forged["solve"]["freqs_hz"] = [500., 9000.]
    assert "grid_hash" in record_catalog_mismatches(forged, entry)
    forged = deepcopy(meta)
    forged["terms"]["unexpected"] = 1.
    assert "score_hash" in record_catalog_mismatches(forged, entry)
    forged = deepcopy(meta)
    forged["ok"] = False
    assert "ok" in record_catalog_mismatches(forged, entry)
