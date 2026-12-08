"""Agent B (DI session 2): descriptors + operators -- roles, authority, doses (02 section 4).

Every fixture is CPU-only and built under ``tmp_path``: a ``generator.name: grid`` run whose
canonical record uses the pure ``grid.grid_points`` route (no mesher, no solver). The inert
knob is ``wall_thickness_mm``: it is a real documented generator knob, but the canonical record
is the INNER wall, so its column is exactly zero at this point -- which is what a geometric
authority statement is allowed to say.
"""

from __future__ import annotations

import json
import shutil
from pathlib import Path

import pytest
import yaml

from hornlab_search.design_intelligence import descriptors as D
from hornlab_search.design_intelligence import operators as O

REPO = Path(__file__).resolve().parents[1]
EXAMPLES = REPO / "examples"


def test_host_cache_separates_roots_and_observations(tmp_path, monkeypatch):
    class Snapshot:
        generation = "same-generation"

    from hashlib import sha256

    source = tmp_path / "config.yaml"
    source.write_text("initial", encoding="utf-8")
    calls = []
    def resolve(snap, root, obs):
        calls.append((root, obs["key"]))
        return {"ok": True, "root": str(root), "key": obs["key"],
                "cfg_file": source, "_config_inputs": {source: sha256(source.read_bytes()).hexdigest()}}

    monkeypatch.setattr(O, "_host_uncached", resolve)
    O.clear_host_cache()
    a, b = tmp_path / "a", tmp_path / "b"
    assert O._host(Snapshot(), a, {"key": "one"})["root"] == str(a)
    assert O._host(Snapshot(), a, {"key": "one"})["root"] == str(a)
    assert O._host(Snapshot(), b, {"key": "one"})["root"] == str(b)
    assert O._host(Snapshot(), a, {"key": "two"})["key"] == "two"
    assert len(calls) == 3
    source.write_text("changed", encoding="utf-8")
    O._host(Snapshot(), a, {"key": "one"})
    assert len(calls) == 4
    O.clear_host_cache()


# --------------------------------------------------------------------------- fixtures

def _write_run_config(root: Path, run_name: str, typology: Path, brief: Path, *,
                      extra_bounds: dict | None = None, seed_extra: dict | None = None) -> Path:
    d = yaml.safe_load(typology.read_text(encoding="utf-8-sig"))
    run_dir = root / "runs" / run_name
    (run_dir / "briefs").mkdir(parents=True, exist_ok=True)
    shutil.copyfile(brief, run_dir / "briefs" / "brief.yaml")
    d["brief_file"] = "briefs/brief.yaml"
    for k, v in (extra_bounds or {}).items():
        d.setdefault("bounds", {})[k] = dict(v)
    for k, v in (seed_extra or {}).items():
        d.setdefault("seed_params", {})[k] = v
    cfg_path = run_dir / "config.yaml"
    cfg_path.write_text(yaml.safe_dump(d, sort_keys=False, allow_unicode=True), encoding="utf-8")
    return cfg_path


def _design_dir(root: Path, run_name: str, cfg_path: Path) -> tuple[str, str, Path]:
    from hornlab_search.config import load_config
    from hornlab_search.design.space import DesignSpace
    cfg = load_config(cfg_path)
    space = DesignSpace.from_config(cfg)
    h = space.seed.hash()
    ddir = root / "runs" / run_name / "designs" / h
    ddir.mkdir(parents=True)
    payload = {"family": space.seed.family, "params": space.seed.params}
    if getattr(space, "seed_knobs", None):
        payload["generator"] = {"knobs": space.seed_knobs}
    (ddir / "design.json").write_text(json.dumps(payload), encoding="utf-8")
    key = f"runs/{run_name}/designs/{h}"
    return key, h, ddir


class _Snap:
    """Minimal snapshot surface used by ``operators`` (obs + by_key + generation)."""

    def __init__(self, rows: list[dict], generation: str = "20260101T000000Z-0000000000"):
        self.obs = rows
        self.by_key = {r["key"]: i for i, r in enumerate(rows)}
        self.generation = generation


def _row(key: str, run: str, h: str) -> dict:
    return {"key": key, "run": run, "design_hash": h, "family": "FREEFORM", "tier": "screen",
            "method": "search_cma", "exclusion": None, "features": {}, "grid": None,
            "native_j": 1.0, "study_links": [], "dup_of": None, "physical_id_conflict": False}


@pytest.fixture(scope="module")
def grid_repo(tmp_path_factory):
    root = tmp_path_factory.mktemp("di_grid")
    cfg_path = _write_run_config(root, "r_grid", EXAMPLES / "typologies" / "grid_ellipse.yaml",
                                 EXAMPLES / "briefs" / "axi_90x90_1in.yaml",
                                 extra_bounds={"wall_thickness_mm": {"lo": 3.0, "hi": 4.0}},
                                 seed_extra={"wall_thickness_mm": 3.0})
    key, h, _ddir = _design_dir(root, "r_grid", cfg_path)
    from hornlab_search.config import load_config
    from hornlab_search.design.space import DesignSpace
    cfg = load_config(cfg_path)
    space = DesignSpace.from_config(cfg)
    snap = _Snap([_row(key, "runs/r_grid", h)])
    table = O.compute_authority(space, cfg)
    O.remember_authority(snap.generation, key, table, root=root)
    yield {"root": root, "snap": snap, "key": key, "hash": h, "cfg": cfg, "space": space,
           "table": table}
    O.clear_authority_cache()


@pytest.fixture(scope="module")
def rows_repo(tmp_path_factory):
    """A rows-family run with role-carrying knobs; only the (cheap) catalog is exercised."""
    root = tmp_path_factory.mktemp("di_rows")
    typ = EXAMPLES / "typologies" / "cd_pm5const_2026-11-25" / "favl_pm5.yaml"
    brief = EXAMPLES / "briefs" / "hf2in_2026-11-20" / (
        "compact500_xo900_80x50_hf2in_v11cd_open115_pm5const_2026-11-25.yaml")
    cfg_path = _write_run_config(root, "r_fav", typ, brief)
    key, h, _ddir = _design_dir(root, "r_fav", cfg_path)
    snap = _Snap([_row(key, "runs/r_fav", h)])
    return {"root": root, "snap": snap, "key": key}


def test_authority_tracks_ancestor_and_effective_brief_bytes(tmp_path, monkeypatch):
    monkeypatch.chdir(tmp_path)
    cfg_path = _write_run_config(
        tmp_path, "r_grid", EXAMPLES / "typologies" / "grid_ellipse.yaml",
        EXAMPLES / "briefs" / "axi_90x90_1in.yaml",
    )
    base = cfg_path.with_name("base.yaml")
    cfg_path.replace(base)
    cfg_path.write_text("extends: base.yaml\n", encoding="utf-8")
    brief = cfg_path.parent / "briefs/brief.yaml"
    brief_base = brief.with_name("base-brief.yaml")
    brief.replace(brief_base)
    brief.write_text("extends: base-brief.yaml\n", encoding="utf-8")
    key, design_hash, _ = _design_dir(tmp_path, "r_grid", cfg_path)
    snap = _Snap([_row(key, "runs/r_grid", design_hash)])
    ref = {"key": key}

    host = O._host(snap, tmp_path, ref)
    identity = O.authority_identity(host)
    shadow = tmp_path / "briefs/brief.yaml"
    assert identity["config_inputs"][shadow.as_posix()] is None
    for path in (cfg_path, base, brief, brief_base):
        assert identity["config_inputs"][path.as_posix()]
    for path in (base, brief_base):
        path.write_bytes(path.read_bytes() + b"\n# source bytes changed\n")
        with pytest.raises(ValueError, match="configuration inputs changed"):
            O.authority_identity(host)
        host = O._host(snap, tmp_path, ref)
        changed = O.authority_identity(host)
        assert changed["config_inputs"][path.as_posix()] != identity["config_inputs"][path.as_posix()]
        identity = changed

    shadow.parent.mkdir()
    shutil.copyfile(brief_base, shadow)
    with pytest.raises(ValueError, match="configuration inputs changed"):
        O.authority_identity(host)
    shifted = O.authority_identity(O._host(snap, tmp_path, ref))
    assert shifted["config_inputs"][shadow.as_posix()]
    assert brief.as_posix() not in shifted["config_inputs"]


def test_authority_tracks_higher_priority_archive_tier_config(tmp_path, monkeypatch):
    monkeypatch.chdir(tmp_path)
    cfg_path = _write_run_config(
        tmp_path, "r_grid", EXAMPLES / "typologies" / "grid_ellipse.yaml",
        EXAMPLES / "briefs" / "axi_90x90_1in.yaml",
    )
    raw = yaml.safe_load(cfg_path.read_text(encoding="utf-8"))
    raw.pop("brief_file")
    raw["brief"] = yaml.safe_load((cfg_path.parent / "briefs/brief.yaml").read_text(encoding="utf-8"))
    cfg_path.write_text(yaml.safe_dump(raw), encoding="utf-8")
    key, design_hash, _ = _design_dir(tmp_path, "r_grid/screen", cfg_path)
    snap = _Snap([_row(key, "runs/r_grid/screen", design_hash)])
    ref = {"key": key}
    shadow = cfg_path.parent / "screen/config.yaml"
    host = O._host(snap, tmp_path, ref)
    assert host["seed_gate"] and host["cfg_file"] == cfg_path
    before = O.authority_identity(host)
    assert before["config_inputs"][shadow.as_posix()] is None

    shadow.write_bytes(cfg_path.read_bytes())
    with pytest.raises(ValueError, match="configuration inputs changed"):
        O.authority_identity(host)
    selected = O._host(snap, tmp_path, ref)
    assert selected["seed_gate"] and selected["cfg_file"] == shadow
    after = O.authority_identity(selected)
    assert after["config_inputs"][shadow.as_posix()]
    assert cfg_path.as_posix() not in after["config_inputs"]
    assert before != after

    shadow.unlink()
    restored = O._host(snap, tmp_path, ref)
    assert restored["seed_gate"] and restored["cfg_file"] == cfg_path
    assert O.authority_identity(restored) == before


def test_indexed_authority_refuses_legacy_schema_with_valid_digests(tmp_path, monkeypatch):
    import gzip
    import hashlib
    from hornlab_search.design_intelligence import contracts as C

    snap = _Snap([])
    snap.path = tmp_path / "snapshot.json.gz"
    snap.path.write_bytes(b"pinned snapshot")
    snap.meta = {"content_identity": "snapshot-identity"}
    target = tmp_path / "runs/explorer/di" / snap.generation
    target.mkdir(parents=True)
    host = {"seed_gate": True, "key": "parent", "seed_hash": "seed"}
    identity = {"config_inputs": {}}
    table = {"schema": O.AUTHORITY_SCHEMA, "design_hash": "seed", "knobs": {}}
    monkeypatch.setattr(O, "authority_identity", lambda _: identity)
    data = {"generation": snap.generation,
            "entries": {"parent": {"status": "ok", "identity": identity, "table": table}}}

    def write_authority(schema):
        data["schema"] = schema
        with gzip.open(target / "authority.json.gz", "wt", encoding="utf-8") as stream:
            json.dump(data, stream)
        manifest = {"generation": snap.generation, "snapshot_content_identity": "snapshot-identity",
                    "inputs": {"snapshot_sha256": hashlib.sha256(snap.path.read_bytes()).hexdigest(),
                               "authority": {"digest": C.digest(data)}}}
        manifest["manifest_digest"] = C.digest(manifest)
        (target / "MANIFEST.json").write_text(json.dumps(manifest), encoding="utf-8")

    write_authority(O.AUTHORITY_INDEX_SCHEMA)
    assert O.indexed_authority(snap, tmp_path, host) == table
    write_authority("di-index-authority-v1")
    assert O.indexed_authority(snap, tmp_path, host) is None


# --------------------------------------------------------------------------- descriptor tests

def test_descriptors_are_versioned_and_cached(grid_repo):
    res = D.descriptors_for(grid_repo["root"], grid_repo["hash"], grid_repo["cfg"],
                            grid_repo["space"].seed)
    assert res["schema"] == D.SCHEMA and res["status"] == "ok"
    assert res["sampler_version"] == "record-v2.0" and res["descriptor_version"] == "desc-v1.0"
    assert res["generator"]["sha256"] and res["generator"]["path"].endswith("grid.py")
    assert res["generator"]["resolution"].startswith("generator.name=grid")
    assert res["record"]["mouth_width_mm"] > 0 and res["record"]["depth_mm"] == pytest.approx(180.0)
    assert set(res["shared"]) == {
        "mouth_width_mm", "mouth_height_mm", "depth_mm", "h_wall_angle_mouth_deg",
        "v_wall_angle_mouth_deg", "diag_wall_angle_mouth_deg", "mouth_aspect",
        "mouth_area_mm2", "h_halfwidth_mid_mm", "v_halfwidth_mid_mm"}
    assert D.cached(res["cache_key"]) == res
    again = D.descriptors_for(grid_repo["root"], grid_repo["hash"], grid_repo["cfg"],
                              grid_repo["space"].seed)
    assert again == res


def test_descriptors_refusal_is_typed(grid_repo, monkeypatch):
    from hornlab_search.geometry.record import RecordRefusal

    def refuse(*_a, **_k):
        raise RecordRefusal("cad_body", "CAD bodies take their own route")

    monkeypatch.setattr("hornlab_search.geometry.record.record_for_design", refuse)
    D.clear_cache()
    res = D.descriptors_for(grid_repo["root"], grid_repo["hash"], grid_repo["cfg"],
                            grid_repo["space"].seed)
    assert res["status"] == "refused" and res["code"] == "cad_body"
    assert "shared" not in res
    D.clear_cache()


# --------------------------------------------------------------------------- roles

def test_role_evidence_matches_catalog_verbatim():
    """Every assignment is justified by a documented typology's exact label and summary."""
    from hornlab_search.design.params import _catalog, describe
    typologies = _catalog()["typologies"]
    by_family: dict[str, list[str]] = {}
    for name, t in typologies.items():
        by_family.setdefault(str(t.get("family")), []).append(name)
    unmatched = []
    for (family, knob), ev in sorted(O.ROLE_EVIDENCE.items()):
        found = False
        for name in by_family.get(family, []):
            if knob not in (typologies[name].get("knob_names") or []):
                continue
            doc = describe(name, knob)
            if doc.get("label") == ev["label"] and doc.get("summary") == ev["summary"]:
                found = True
                break
        if not found:
            unmatched.append((family, knob))
    assert not unmatched, f"role evidence not stated verbatim by the catalog: {unmatched}"


def test_role_table_uses_only_frozen_vocabulary():
    assert O.KNOB_ROLES, "the role table must not be empty"
    for (family, knob), role in O.KNOB_ROLES.items():
        assert role in O.KNOB_ROLES_VOCAB and role != "unknown"
        assert family and knob
    for spec in O.EDIT_OPERATORS:
        assert spec["role"] in O.KNOB_ROLES_VOCAB


def test_undocumented_knob_name_is_unknown_not_inferred():
    # The catalog has no authored entry for these; the name alone proves nothing.
    assert O.role_for("FREEFORM", "m_wall_angle_h_deg") == "unknown"
    assert O.role_for("FREEFORM", "g_roundover_mm") == "unknown"
    assert O.role_for("OSSE", "a_deg") == "unknown"       # documented half-angle, no plane stated
    assert O.role_for("OSSE", "a0_deg") == "throat_entry_angle"


# --------------------------------------------------------------------------- catalog

def test_catalog_offers_searched_knobs_with_roles_and_doses(grid_repo):
    cat = O.catalog_for(grid_repo["snap"], grid_repo["root"], {"key": grid_repo["key"]}, [])
    assert cat["status"] == "ok" and cat["host"]["authority"] == "cached"
    ids = [i["id"] for i in cat["items"]]
    assert "knob:L_mm" in ids and "knob:h_rm_mm" in ids
    by_id = {i["id"]: i for i in cat["items"]}
    assert by_id["knob:L_mm"]["role"] == "depth"
    assert by_id["knob:h_rm_mm"]["role"] == "mouth_width"
    for op in cat["items"]:
        if not op["id"].startswith("knob:"):
            continue
        assert op["version"] == O.OPERATOR_VERSION
        assert op["authority"]["status"] in ("active", "weak")
        assert op["authority"]["rms_mm_per_unit"] >= 0.0
        assert op["feasibility"]["route"] == "exact_parent_refine"
        assert op["feasibility"]["parent_seed_gate"] == "pass"
        assert op["doses"] and op["doses"][0] < 0 < op["doses"][1]
    # five record edits, preview-only, with the mandatory negative-control note
    edits = [i for i in cat["items"] if i["id"].startswith("edit:")]
    assert {i["id"] for i in edits} == {f"edit:{s['name']}" for s in O.EDIT_OPERATORS}
    for e in edits:
        assert e["feasibility"]["route"] == "changed_child_preview_only"
        assert e["authority"]["status"] == "not_computed"
        assert "termination-overlay negative control" in " ".join(e["notes"])


def test_inert_knob_is_inactive_and_omitted(grid_repo):
    cat = O.catalog_for(grid_repo["snap"], grid_repo["root"], {"key": grid_repo["key"]}, [])
    ids = [i["id"] for i in cat["items"]]
    assert "knob:wall_thickness_mm" not in ids
    omitted = {o["operator"]: o["reason"] for o in cat["omitted"]}
    assert "inactive" in omitted["knob:wall_thickness_mm"]
    entry = O.authority(grid_repo["snap"], grid_repo["root"], {"key": grid_repo["key"]},
                        "knob:wall_thickness_mm")
    assert entry["status"] == "inactive" and entry["rms_mm_per_unit"] == 0.0


def test_doses_inside_feasible_steps_and_run_span(grid_repo):
    cat = O.catalog_for(grid_repo["snap"], grid_repo["root"], {"key": grid_repo["key"]}, [])
    space = grid_repo["space"]
    table = O.cached_authority(grid_repo["snap"].generation, grid_repo["key"], root=grid_repo["root"])
    for op in cat["items"]:
        if not op["id"].startswith("knob:") or not op["doses"]:
            continue
        knob = op["knob"]
        lo, hi = op["source_span"]
        entry = table["knobs"][knob]
        feat = entry["feasible_unit"]
        bound = space.bounds[knob]
        for dose in op["doses"]:
            u, _clipped = bound.to_unit(op["parent_value"] + dose)
            # the unit step from x0 must stay inside the measured feasible interval
            assert (u - feat["x0"]) <= feat["plus"] + 1e-9
            assert (feat["x0"] - u) <= feat["minus"] + 1e-9
            assert lo - 1e-9 <= op["parent_value"] + dose <= hi + 1e-9
            if op["hard_lo"] is not None:
                assert op["parent_value"] + dose >= op["hard_lo"] - 1e-9
            if op["hard_hi"] is not None:
                assert op["parent_value"] + dose <= op["hard_hi"] + 1e-9


def test_zero_dose_child_equals_parent_params(grid_repo):
    from hornlab_search.geometry import sensitivity
    space = grid_repo["space"]
    x0 = sensitivity.seed_unit(space)
    child = space.denormalize(x0)
    assert child.params == space.seed.params
    assert child.hash() == space.seed.hash()


def test_mechanism_role_request_excludes_unknown_knobs(rows_repo):
    cat = O.catalog_for(rows_repo["snap"], rows_repo["root"], {"key": rows_repo["key"]},
                        ["wall_angle_h"])
    roles = {i["role"] for i in cat["items"]}
    assert roles == {"wall_angle_h"}
    assert "knob:g_a_h_deg" in [i["id"] for i in cat["items"]]
    # a documented but unassigned knob is absent from a mechanism request
    assert "knob:g_throat_hv_ratio" not in [i["id"] for i in cat["items"]]


def test_knob_absent_from_run_search_space_is_not_offered(rows_repo):
    cat = O.catalog_for(rows_repo["snap"], rows_repo["root"], {"key": rows_repo["key"]}, [])
    ids = [i["id"] for i in cat["items"]]
    assert "knob:g_q" not in ids            # frozen in this run (search: false)
    assert "knob:g_L_mm" in ids
    assert "knob:g_a_v_deg" in ids


def test_unknown_role_vocabulary_is_refused(grid_repo):
    from hornlab_search.design_intelligence.contracts import DIError
    with pytest.raises(DIError) as err:
        O.catalog_for(grid_repo["snap"], grid_repo["root"], {"key": grid_repo["key"]},
                      ["not_a_role"])
    assert err.value.code == "bad_value"


# --------------------------------------------------------------------------- authority

def test_authority_for_edit_is_not_computed(grid_repo):
    res = O.authority(grid_repo["snap"], grid_repo["root"], {"key": grid_repo["key"]},
                      "edit:vertical_timing")
    assert res["status"] == "not_computed" and "preview" in res["reason"]


def test_authority_uses_cached_table_without_recompute(grid_repo, monkeypatch):
    def boom(*_a, **_k):
        raise AssertionError("authority must read the companion-index cache on the GET path")

    monkeypatch.setattr("hornlab_search.geometry.sensitivity.jacobian", boom)
    res = O.authority(grid_repo["snap"], grid_repo["root"], {"key": grid_repo["key"]},
                      "knob:L_mm")
    assert res["status"] == "active" and res["rms_mm_per_unit"] > 0.0


def test_authority_refusal_is_typed(grid_repo, monkeypatch):
    import hornlab_search.design_intelligence.operators as OPS

    def refuse(*_a, **_k):
        raise ValueError("base point is not a legal record: cad_body")

    monkeypatch.setattr("hornlab_search.geometry.sensitivity.jacobian", refuse)
    OPS.clear_authority_cache()
    res = OPS.authority(grid_repo["snap"], grid_repo["root"], {"key": grid_repo["key"]},
                        "knob:L_mm")
    assert res["status"] == "refused" and "cad_body" in res["reason"]
    OPS.remember_authority(grid_repo["snap"].generation, grid_repo["key"], grid_repo["table"], root=grid_repo["root"])


def test_refused_record_is_typed_with_the_reason_code(grid_repo, monkeypatch):
    from hornlab_search.geometry.record import RecordRefusal

    def refuse(*_a, **_k):
        raise RecordRefusal("has_ports", "multi-entry wall")

    monkeypatch.setattr("hornlab_search.geometry.record.record_for_design", refuse)
    O.clear_host_cache()
    cat = O.catalog_for(grid_repo["snap"], grid_repo["root"], {"key": grid_repo["key"]}, [])
    assert cat["host"]["record"] == "refused: has_ports"
    assert not [i for i in cat["items"] if i["id"].startswith("edit:")]
    O.clear_authority_cache()
    fresh = O.catalog_for(grid_repo["snap"], grid_repo["root"], {"key": grid_repo["key"]}, [])
    assert fresh["host"]["authority"] == "not_computed"
    O.remember_authority(grid_repo["snap"].generation, grid_repo["key"], grid_repo["table"], root=grid_repo["root"])
    O.clear_host_cache()


def test_authority_memory_cache_isolated_by_root_and_manifest(tmp_path):
    root1, root2 = tmp_path / "one", tmp_path / "two"
    O.remember_authority("gen", "key", {"id": 1}, root=root1)
    assert O.cached_authority("gen", "key", root=root2) is None
    manifest = root1 / "runs/explorer/di/gen/MANIFEST.json"
    manifest.parent.mkdir(parents=True)
    manifest.write_text("{}", encoding="utf-8")
    assert O.cached_authority("gen", "key", root=root1) is None
    O.clear_authority_cache()
