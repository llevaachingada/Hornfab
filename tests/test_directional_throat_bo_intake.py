"""Metric-BO bridge readiness for the ``directional_throat_v1`` campaign-A family (WP6, 2026-11-29).

CPU only, offline. These are the integration gates the CMA -> BO handover depends on, checked on the
*saved* rows that exist today (the smoke run and any tranche-1 ``dt_A_honly_s*`` run), never on a new
solve:

* ``GeneratedSpace.knobs_for`` recovers the searched knobs from a saved design dir + the run's config;
* ``studies.metric_intake`` rebuilds the same historical design from its persisted provenance recipe
  (and refuses a generated record that carries no recipe proof);
* ``bo.encoding.ActiveProjection`` accepts this family's 3-dimensional ``g_dst_*`` space and round-trips
  a saved design hash-exactly (the encoding ``study_cohort`` / ``build_native_training_set`` use);
* the three campaign configs really are one BO identity (same generator block, bounds and brief).

Every test skips when the local runs are absent (they are gitignored artifacts).
"""
import json
from pathlib import Path

import pytest
import yaml

from hornlab_search.bo.encoding import ActiveProjection
from hornlab_search.config import load_config
from hornlab_search.design.generated import GeneratedSpace, design_from_recipe
from hornlab_search.studies.metric_intake import _historical_design
from hornlab_search.types import Design

ROOT = Path(__file__).resolve().parents[1]
CONFIG_DIR = ROOT / "examples" / "typologies" / "directional_throat_2026-11-29"
CONFIGS = {seed: CONFIG_DIR / f"dt_A_honly_s{seed}.yaml" for seed in (1, 2, 3)}
SMOKE_RUN = ROOT / "runs" / "20261129T061809Z-screen-47791b"
#: The smoke run exercises the smoke path; each tranche run contributes its first saved design only, so
#: the suite stays a few geometry rebuilds long even when a night is appending rows. This family rebuilds
#: its rows geometry per design (~2-5 s), which is why the set is bounded.
_MAX_PER_RUN = 2


def _dt_a_designs():
    """``[(run_dir, design_dir, config_path)]`` for saved ``directional_throat_v1`` designs."""
    out = []
    for run_json in sorted((ROOT / "runs").glob("*/run.json")):
        run_dir = run_json.parent
        try:
            meta = json.loads(run_json.read_text(encoding="utf-8"))
        except (OSError, ValueError):
            continue
        cfg_path = meta.get("config_path") or ""
        if Path(cfg_path).stem not in {p.stem for p in CONFIGS.values()}:
            continue
        config = (ROOT / cfg_path) if not Path(cfg_path).is_absolute() else Path(cfg_path)
        if not config.is_file():
            continue
        designs = []
        for dfile in sorted((run_dir / "designs").glob("*/design.json")):
            try:  # a live run may be mid-write; an unreadable record is not this test's business
                record = json.loads(dfile.read_text(encoding="utf-8"))
            except (OSError, ValueError):
                continue
            if record.get("design_hash") and "grid" in (record.get("params") or {}):
                designs.append(dfile)
        limit = _MAX_PER_RUN if run_dir == SMOKE_RUN else 1
        for dfile in designs[:limit]:
            out.append((run_dir, dfile.parent, config))
    return out


_DESIGNS = _dt_a_designs()
_SPACES = {}
_KNOBS = {}
_REBUILT = {}


def _space(config: Path) -> GeneratedSpace:
    """One GeneratedSpace per config for the whole module (building it resolves seed geometry)."""
    key = str(config)
    if key not in _SPACES:
        space = GeneratedSpace.from_config(load_config(config))
        _SPACES[key] = space
    return _SPACES[key]


def _load(design_dir: Path):
    record = json.loads((design_dir / "design.json").read_text(encoding="utf-8"))
    return record, Design(record["family"], record["params"])


def _recovered(design_dir: Path, config: Path):
    """``(record, knobs)`` once per saved design: a geometry rebuild is ~2-5 s on this family."""
    key = (str(config), str(design_dir))
    if key not in _KNOBS:
        record, design = _load(design_dir)
        knobs = _space(config).knobs_for(design)
        _KNOBS[key] = (record, knobs)
    return _KNOBS[key]


def _recipe_rebuild(design_dir: Path, config: Path):
    """The design rebuilt from its persisted provenance recipe (also once per saved design)."""
    key = (str(config), str(design_dir))
    if key not in _REBUILT:
        record, _design = _load(design_dir)
        _REBUILT[key] = design_from_recipe(_space(config), record["generator"],
                                           expected_design_hash=record["design_hash"])
    return _REBUILT[key]


@pytest.mark.skipif(not _DESIGNS, reason="local dt_A_honly_s* runs absent")
def test_saved_designs_rebuild_to_their_recorded_hash():
    for _run, ddir, _config in _DESIGNS:
        record, design = _load(ddir)
        assert record["family"] == "FREEFORM"
        assert "grid" in record["params"]
        assert design.hash() == record["design_hash"] == ddir.name


@pytest.mark.skipif(not _DESIGNS, reason="local dt_A_honly_s* runs absent")
def test_knobs_for_recovers_the_searched_vector_from_a_saved_design():
    for _run, ddir, config in _DESIGNS:
        record, knobs = _recovered(ddir, config)
        space = _space(config)
        assert knobs is not None, f"{ddir}: knobs not recoverable"
        assert set(knobs) == set(space.keys()) == set(space.seed_knobs)
        for key, value in knobs.items():
            bound = space.bounds[key]
            assert bound.lo <= float(value) <= bound.hi, f"{ddir}: {key} outside its bound"
        # the recovered vector must reproduce the saved design exactly
        assert space.design_from_knobs(knobs).hash() == record["design_hash"]
        # ... and match the provenance block written by the evaluator
        assert knobs == record["generator"]["knobs"]


@pytest.mark.skipif(not _DESIGNS, reason="local dt_A_honly_s* runs absent")
def test_metric_intake_rebuilds_history_from_the_provenance_recipe():
    for _run, ddir, config in _DESIGNS:
        record, _design = _load(ddir)
        recipe = record["generator"]
        space = _space(config)
        rebuilt = _recipe_rebuild(ddir, config)
        assert rebuilt.hash() == record["design_hash"]
        cache = {}
        historical = _historical_design(
            space,
            {"params": record["params"], "family": record["family"],
             "design_hash": record["design_hash"], "provenance": {"generator": recipe}},
            key=f"{ddir.name}:{config.stem}", cache=cache)
        assert historical.hash() == record["design_hash"]
        # the second call is served from the per-intake recipe cache
        assert _historical_design(
            space,
            {"params": record["params"], "family": record["family"],
             "design_hash": record["design_hash"], "provenance": {"generator": recipe}},
            key=f"{ddir.name}:{config.stem}", cache=cache) is historical


@pytest.mark.skipif(not _DESIGNS, reason="local dt_A_honly_s* runs absent")
def test_generated_record_without_recipe_proof_is_refused():
    from hornlab_search.studies.schema import Unavailable

    _run, ddir, config = _DESIGNS[0]
    record, _design = _load(ddir)
    space = _space(config)
    with pytest.raises(Unavailable):
        _historical_design(space, {"params": record["params"], "family": record["family"],
                                   "design_hash": record["design_hash"],
                                   "provenance": {}}, key="no-recipe", cache={})


@pytest.mark.skipif(not _DESIGNS, reason="local dt_A_honly_s* runs absent")
def test_active_projection_accepts_the_three_knob_dst_space():
    for _run, ddir, config in _DESIGNS:
        record, design = _load(ddir)
        space = _space(config)
        projection = ActiveProjection.from_space(space)
        assert projection.d == 3
        assert projection.full_d == 3
        assert projection.active_keys == tuple(space.keys())
        x = projection.normalize_design(design, verify_round_trip=True)
        assert x.shape == (3,)
        assert ((x >= 0.0) & (x <= 1.0)).all()
        assert projection.denormalize(x).hash() == record["design_hash"]


@pytest.mark.skipif(not all(p.is_file() for p in CONFIGS.values()), reason="campaign configs absent")
def test_campaign_configs_are_one_bo_identity():
    """The BO floor pools ``dt_A_honly_s*`` rows under one identity: prove the configs agree."""
    loaded = {seed: load_config(path) for seed, path in CONFIGS.items()}
    names = {seed: cfg.name for seed, cfg in loaded.items()}
    assert len(set(names.values())) == 3
    reference = loaded[1]
    for seed, cfg in loaded.items():
        assert cfg.generator == reference.generator, f"s{seed}: generator block differs"
        assert cfg.bounds_raw == reference.bounds_raw, f"s{seed}: bounds differ"
        assert cfg.brief == reference.brief, f"s{seed}: brief differs"
        assert int(cfg.objective_version) == 11
        assert cfg.solve.backend == reference.solve.backend
        assert set(cfg.seed_params) == {"g_dst_h_radius_mm", "g_dst_h_waist_z_mm",
                                       "g_dst_h_curv_per_mm"}


@pytest.mark.skipif(not CONFIGS[1].is_file(), reason="campaign config absent")
def test_registered_task_resolves_to_the_campaign_config():
    """``studies.builders`` must already register the campaign-A task identity."""
    from hornlab_search.studies import builders

    entry = builders._read_task({"name": "dt_A_honly__home700_v11cd"}, root=ROOT)
    assert Path(entry["config"]).resolve() == CONFIGS[1].resolve()
    assert int(entry["objective_version"]) == 11
    brief = yaml.safe_load(Path(entry["brief"]).read_text(encoding="utf-8"))
    assert brief["name"] == "room_landscape_80x50_700_hf1440_v11cd"
    assert int(brief["objective"]["version"]) == 11
