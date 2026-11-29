"""Space-filling (scrambled-Sobol) wave generator for the directional-sculpt lane (WP5 T7). CPU only: no solve, no GPU.

Covers the predeclared properties of ``tools/geometry/directional_wave_sobol``:
  * determinism for a fixed seed (byte-identical wave YAML), and a different design for a different seed;
  * every value inside its coordinate's bounds, the waist-z step keeping the knot span, and ``--levels`` snapping;
  * dedup against every given bank's ``variant_sha256`` (no built variant is re-proposed) and inside one wave;
  * the wave YAML passing the bank builder's own ``resolve``/id-charset validation;
  * the bank-incumbent path ranking with ``directional_wave_next``'s predeclared rules, and knob-name coordinates
    resolving to the ``COORDS`` bounds.
The fake banks here are two JSON files each (manifest + screen gate); nothing under ``runs/`` is read.
"""
import json
from pathlib import Path

import pytest
import yaml

from tools.geometry import directional_sculpt_throat_bank as tb
from tools.geometry import directional_wave_sobol as sobol
from tools.geometry.directional_wave_next import COORDS

ROOT = Path(__file__).resolve().parents[1]
PARENT = {"bank": "examples/typologies/directional_sculpt_v3_2026-11-28/bank.yaml", "case": "E6_replay",
          "reference": "runs/directional_sculpt_v3_2026-11-28_r2/E6_replay"}
TERMS = {
    "v_channel": {"breaks_mm": [4.0, 18.0, 28.0, 36.0], "slope": 0.035, "lift_mm": 0.8},
    "h_waist": {"knots_mm": [8.0, 32.0, 68.0], "radius_mm": 10.5, "curvature_per_mm": 0.008, "end_offset_mm": 0.0},
    "h_soften": {"amp": 0.48, "on_mm": 8.0, "rise_mm": 21.0, "off_mm": 43.0, "fall_mm": 25.0},
    "h_tail": None, "h_extension": None, "diagonal": None,
}
BOUNDS = {f"{term}.{key}": (lo, hi) for term, key, _s, _m, lo, hi in COORDS}


def _template(tmp_path: Path, terms=None) -> Path:
    p = tmp_path / "terms.yaml"
    p.write_text(yaml.safe_dump(dict(terms or TERMS)), encoding="utf-8")
    return p


def _bank(tmp_path: Path, name="bank", rows=None) -> Path:
    """A bank ``rank`` accepts: manifest.json plus ``<name>_screen/gate.json`` in the same parent dir."""
    bank = tmp_path / name
    bank.mkdir(parents=True, exist_ok=True)
    manifest = {}
    for cid in (rows or {"E6_replay": 0.0}):
        manifest[cid] = {"id": cid, "status": "meshed", "control": "E6_replay", "parent": dict(PARENT),
                         "terms": TERMS, "variant_sha256": tb.variant_sha(TERMS), "note": "fake"}
    (bank / "manifest.json").write_text(json.dumps(manifest, indent=1), encoding="utf-8")
    screen = tmp_path / f"{name}_screen"
    screen.mkdir(exist_ok=True)
    (screen / "gate.json").write_text(json.dumps({"cases": {cid: {"dJ": -(i + 1) * 0.1}
                                                           for i, cid in enumerate(manifest)}}), encoding="utf-8")
    return bank


def _run(tmp_path, out: str, *args, template=True):
    argv = ["--n", "4", "--seed", "11", "--wave", "9", "--out", str(tmp_path / out)]
    if template:
        argv += ["--terms-template", str(_template(tmp_path))]
    return sobol.main(argv + list(args))


def _variants(path: Path) -> list[dict]:
    return yaml.safe_load(path.read_text(encoding="utf-8"))["variants"]


# ----------------------------------------------------------------------------- determinism
def test_same_seed_writes_a_byte_identical_wave(tmp_path):
    _run(tmp_path, "a.yaml")
    _run(tmp_path, "b.yaml")
    assert (tmp_path / "a.yaml").read_bytes() == (tmp_path / "b.yaml").read_bytes()
    assert len(_variants(tmp_path / "a.yaml")) == 4


def test_different_seed_gives_a_different_design(tmp_path):
    _run(tmp_path, "a.yaml")
    sobol.main(["--terms-template", str(_template(tmp_path)), "--n", "4", "--seed", "12", "--wave", "9",
                "--out", str(tmp_path / "b.yaml")])
    assert [tb.variant_sha({k: v[k] for k in tb.KINDS}) for v in _variants(tmp_path / "a.yaml")] != \
           [tb.variant_sha({k: v[k] for k in tb.KINDS}) for v in _variants(tmp_path / "b.yaml")]


# ----------------------------------------------------------------------------- bounds
@pytest.mark.parametrize("levels", [0, 3])
def test_every_value_is_inside_its_bounds(tmp_path, levels):
    _run(tmp_path, "w.yaml", "--levels", str(levels))
    variants = _variants(tmp_path / "w.yaml")
    assert variants
    for v in variants:
        for term, key, _step, _min, lo, hi in COORDS:
            t = v[term]
            if t is None:                  # a disabled term is not a sampled coordinate
                continue
            value = t["knots_mm"][1] if key == "waist_z_mm" else t[key]
            assert lo <= value <= hi, f"{v['id']}: {term}.{key}={value} outside [{lo}, {hi}]"


def test_levels_snap_to_three_levels(tmp_path):
    _run(tmp_path, "w.yaml", "--levels", "3", "--coords", "h_waist.radius_mm,h_waist.curvature_per_mm")
    for v in _variants(tmp_path / "w.yaml"):
        for key in ("radius_mm", "curvature_per_mm"):
            lo, hi = BOUNDS[f"h_waist.{key}"]
            value = v["h_waist"][key]
            assert min(abs(value - (lo + f * (hi - lo))) for f in (0.0, 0.5, 1.0)) < 1e-9


def test_waist_z_keeps_the_knot_span(tmp_path):
    _run(tmp_path, "w.yaml", "--coords", "h_waist.waist_z_mm")
    for v in _variants(tmp_path / "w.yaml"):
        start, waist_z, end = v["h_waist"]["knots_mm"]
        assert start == 8.0 and end - waist_z == 68.0 - 32.0


# ----------------------------------------------------------------------------- dedup
def test_dedup_skips_an_already_built_variant_and_says_so(tmp_path, capsys):
    _run(tmp_path, "first.yaml")
    first = _variants(tmp_path / "first.yaml")
    built_sha = tb.variant_sha({k: first[0][k] for k in tb.KINDS})
    bank = _bank(tmp_path, "built")
    manifest = json.loads((bank / "manifest.json").read_text(encoding="utf-8"))
    manifest["old_variant"] = {"id": "old_variant", "status": "meshed", "control": "E6_replay",
                               "parent": dict(PARENT), "terms": {k: first[0][k] for k in tb.KINDS},
                               "variant_sha256": built_sha}
    (bank / "manifest.json").write_text(json.dumps(manifest, indent=1), encoding="utf-8")
    capsys.readouterr()
    _run(tmp_path, "second.yaml", "--bank", str(bank))
    out = capsys.readouterr().out
    second = _variants(tmp_path / "second.yaml")
    shas = [tb.variant_sha({k: v[k] for k in tb.KINDS}) for v in second]
    assert len(second) == 4 and built_sha not in shas
    assert "1 already built" in out


def test_dedup_spans_every_given_bank_and_the_wave_itself(tmp_path):
    _run(tmp_path, "one.yaml")
    bank_a = _bank(tmp_path, "a")
    bank_b = _bank(tmp_path, "b")
    for bank, variants in ((bank_a, _variants(tmp_path / "one.yaml")),
                           (bank_b, _variants(tmp_path / "one.yaml")[2:])):
        manifest = json.loads((bank / "manifest.json").read_text(encoding="utf-8"))
        for i, v in enumerate(variants):
            manifest[f"v{i}"] = {"id": f"v{i}", "status": "meshed", "control": "E6_replay",
                                 "parent": dict(PARENT), "terms": {k: v[k] for k in tb.KINDS},
                                 "variant_sha256": tb.variant_sha({k: v[k] for k in tb.KINDS})}
        (bank / "manifest.json").write_text(json.dumps(manifest, indent=1), encoding="utf-8")
    _run(tmp_path, "again.yaml", "--bank", str(bank_a), "--bank", str(bank_b), "--max-draws", "32")
    blocked = {tb.variant_sha({k: v[k] for k in tb.KINDS}) for v in _variants(tmp_path / "one.yaml")}
    shas = [tb.variant_sha({k: v[k] for k in tb.KINDS}) for v in _variants(tmp_path / "again.yaml")]
    assert len(shas) == 4 and len(set(shas)) == 4 and not (set(shas) & blocked)


# ----------------------------------------------------------------------------- output contract
def test_wave_yaml_resolves_in_the_bank_builder(tmp_path):
    _run(tmp_path, "w.yaml")
    doc = yaml.safe_load((tmp_path / "w.yaml").read_text(encoding="utf-8"))
    assert doc["schema"] == tb.SCHEMA and doc["parent"]["case"] == "E6_replay"
    resolved = tb.resolve(doc)
    assert list(resolved) == [v["id"] for v in doc["variants"]]
    for vid in resolved:
        assert vid.replace("_", "").replace("-", "").replace(".", "").isalnum()


def test_bank_incumbent_comes_from_the_ranked_rows(tmp_path, capsys):
    bank = _bank(tmp_path, "real", rows={"E6_replay": 0.0, "H_only_r10p5": -0.4})
    sobol.main(["--bank", str(bank), "--parent", "E6_replay", "--n", "2", "--seed", "3", "--wave", "2",
                "--out", str(tmp_path / "w.yaml")])
    out = capsys.readouterr().out
    assert "incumbent: H_only_r10p5" in out          # ranked first: no sweep gate, so dJ decides
    assert "sobol of H_only_r10p5" in yaml.safe_load((tmp_path / "w.yaml").read_text())["variants"][0]["note"]


def test_knob_names_resolve_to_the_cords_bounds():
    coords = sobol.resolve_coords(["g_dst_h_radius_mm"], {}, defaults=False)
    assert (coords[0]["term"], coords[0]["key"]) == ("h_waist", "radius_mm")
    assert (coords[0]["lo"], coords[0]["hi"]) == BOUNDS["h_waist.radius_mm"]
    with pytest.raises(SystemExit):
        sobol.resolve_coords(["g_not_a_knob"], {}, defaults=False)


def test_v2_knob_names_resolve_or_demand_bounds():
    """``g_dt2_*`` names come from WP4's family module: a knob whose term.key has COORDS bounds resolves, one that
    does not must name its bounds (there is no invented bound)."""
    knobs = sobol._knob_tables()
    if not any(name.startswith("g_dt2_") for name in knobs):
        pytest.skip("directional_throat_v2_family is not in this tree (WP4)")
    name = next(n for n in knobs if n.startswith("g_dt2_") and f"{knobs[n]['term']}.{knobs[n]['key']}" in BOUNDS)
    term, key = knobs[name]["term"], knobs[name]["key"]
    item = sobol.resolve_coords([name], {}, defaults=False)[0]
    assert (item["term"], item["key"], item["lo"], item["hi"]) == (term, key, *BOUNDS[f"{term}.{key}"])
    unbounded = sorted(n for n in knobs if n.startswith("g_dt2_")
                       and f"{knobs[n]['term']}.{knobs[n]['key']}" not in BOUNDS)
    if unbounded:
        with pytest.raises(SystemExit, match="no COORDS bounds"):
            sobol.resolve_coords([unbounded[0]], {}, defaults=False)
        item = sobol.resolve_coords([unbounded[0]], {unbounded[0]: (0.5, 1.5)}, defaults=False)[0]
        assert (item["lo"], item["hi"]) == (0.5, 1.5)


def test_more_than_twelve_variants_is_refused(tmp_path):
    with pytest.raises(SystemExit):
        _run(tmp_path, "w.yaml", "--n", "13")


def test_a_disabled_term_leaves_no_live_coordinate(tmp_path):
    """``diagonal``/``h_extension`` count as live at 0.0 (the ±-step convention); a null
    ``v_channel`` does not, so a wave over only that coordinate is refused."""
    _run(tmp_path, "diag.yaml", "--coords", "diagonal.amp_mm")     # allowed: starts from 0.0
    assert _variants(tmp_path / "diag.yaml")
    no_channel = _template(tmp_path, {**TERMS, "v_channel": None})
    with pytest.raises(SystemExit):
        sobol.main(["--terms-template", str(no_channel), "--coords", "v_channel.lift_mm", "--n", "2",
                    "--out", str(tmp_path / "w.yaml")])
