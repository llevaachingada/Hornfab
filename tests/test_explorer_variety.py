"""Finding different horns in one search, and one held-angle reading on every page (2026-12-24).

Covers the near-copy fold against a compare-every-pair oracle, the per-run and per-typology views,
the curve samples the result cards draw, and the browser module that draws them.
"""
from __future__ import annotations

import shutil
import subprocess
from pathlib import Path

import numpy as np
import pytest

from hornlab_search.explorer import build as B
from hornlab_search.explorer import query as Q
from tests.test_explorer import _design, _run
from tests.test_explorer_home_goal import F, FLAT, WANDER, snapshot
from tests.test_explorer_live import _api, _get

ROOT = Path(__file__).resolve().parents[1]


def _every_pair(snap, ranked):
    """The definition, spelled out: walk down the ranking and drop anything close to a horn already kept."""
    cols = [snap._cols[k] for k in ("width_mm", "height_mm", "depth_mm")] + [snap.home[k] for k in ("h_level", "v_level")]
    limit = [Q.KIND_SIZE_MM] * 3 + [Q.KIND_ANGLE_DEG] * 2
    kept = []
    for i in ranked:
        same = lambda j: (snap.obs[i].get("family") == snap.obs[j].get("family")
                          and all(abs(c[i] / m - c[j] / m) <= 1.0 for c, m in zip(cols, limit)))     # nan is never close
        if not any(same(j) for j in kept):
            kept.append(int(i))
    return kept


@pytest.mark.parametrize("seed", range(4))
def test_near_copy_fold_matches_comparing_every_pair(seed):
    rng = np.random.default_rng(seed)
    n = 400
    s = snapshot([(h * FLAT, v * FLAT) for h, v in zip(rng.uniform(70, 80, n), rng.uniform(45, 52, n))],
                 sizes=np.round(rng.uniform((440, 330, 240), (500, 380, 290), (n, 3)), 0).tolist())
    for i, o in enumerate(s.obs):
        o["family"] = ("OSSE", "FREEFORM", None)[i % 3]
    s._cols["depth_mm"][::17] = np.nan                 # unknown size: never folded, never folds another
    ranked = rng.permutation(n)
    kept = Q._one_per_kind(s, ranked)
    assert kept.tolist() == _every_pair(s, ranked)
    assert n * 0.05 < len(kept) < n * 0.95             # the case really folds and really keeps
    assert Q._one_per_kind(s, np.array([], int)).size == 0


def test_the_fold_limit_itself_still_counts_as_a_copy():
    at, past = Q.KIND_SIZE_MM, Q.KIND_SIZE_MM + 0.5
    s = snapshot([(80 * FLAT, 50 * FLAT)] * 3, sizes=[(500, 390, 280), (500 + at, 390, 280), (500 - past, 390, 280)])
    assert Q._one_per_kind(s, np.array([0, 1, 2])).tolist() == [0, 2]


def test_held_angle_is_the_number_the_ranking_uses_and_says_why_when_it_is_missing():
    s = snapshot([(80 + WANDER, 50 * FLAT)])
    held = Q.home_hold(F, 80 + WANDER, 50 * FLAT)
    assert held["h_deg"] == pytest.approx(s.home["h_level"][0]) and held["h_wobble"] == pytest.approx(s._cols["h_wobble_deg"][0])
    assert held["v_deg"] == pytest.approx(50) and held["v_wobble"] == pytest.approx(0, abs=1e-9)
    assert "does not cover" in Q.home_hold([1000, 2000, 4000], [80] * 3, [50] * 3)["reason"]
    assert "fewer than five" in Q.home_hold([800, 3000, 8000], [80] * 3, [50] * 3)["reason"]
    assert "missing" in Q.home_hold(F, [None, *([80.0] * (len(F) - 2)), None], 50 * FLAT)["reason"]
    for nothing in ((None, None, None), ([], [], []), (F, 80 * FLAT, None), (F, 80 * FLAT, [50.0])):
        assert Q.home_hold(*nothing) == {"reason": "no stored beamwidth samples"}


@pytest.fixture()
def archive(tmp_path):
    """Two runs of one typology and one of another; the first run has a verify folder and near-copies."""
    f = [float(x) for x in np.round(np.geomspace(500, 10000, 14), 1)]
    v = lambda deg: [deg] * len(f)                     # noqa: E731
    _run(tmp_path, "runs/a", family="OSSE")
    _design(tmp_path, "runs/a", "a" * 12, freqs=f, bw_h=v(80.0), bw_v=v(50.0), solve_hash="1", dims=(480, 380, 280))
    _design(tmp_path, "runs/a", "b" * 12, freqs=f, bw_h=v(70.0), bw_v=v(50.0), solve_hash="2", dims=(480, 330, 280))
    _run(tmp_path, "runs/a/verify", mode="verify", family="OSSE")
    _design(tmp_path, "runs/a/verify", "a" * 12, freqs=f, bw_h=v(74.0), bw_v=v(50.0), solve_hash="3", dims=(420, 380, 280))
    _run(tmp_path, "runs/b", family="OSSE")
    _design(tmp_path, "runs/b", "c" * 12, freqs=f, bw_h=v(73.0), bw_v=v(50.0), solve_hash="4", dims=(300, 200, 150))
    _run(tmp_path, "runs/c", family="FREEFORM")
    _design(tmp_path, "runs/c", "d" * 12, freqs=f, bw_h=v(60.0), bw_v=v(50.0), solve_hash="5", dims=(350, 250, 200), fam="FREEFORM")
    _design(tmp_path, "runs/c", "e" * 12, freqs=[500.0, 1000.0], bw_h=[60.0] * 2, bw_v=[50.0] * 2, solve_hash="6", fam="FREEFORM")
    man = B.build(tmp_path, None, Path("runs/explorer"), features=False)
    return tmp_path, Q.Snapshot(Path(man["path"]))


def test_one_per_run_counts_a_verify_folder_as_its_run_and_one_per_family_keeps_one_each(archive):
    _root, snap = archive
    rows = lambda **p: [x["key"].split("runs/")[1] for x in Q.run_query(snap, {"sort": "home_fit_deg", **p})["rows"]]   # noqa: E731
    assert rows() == ["a/designs/" + "a" * 12, "a/verify/designs/" + "a" * 12, "b/designs/" + "c" * 12,
                      "a/designs/" + "b" * 12, "c/designs/" + "d" * 12]
    assert rows(one_per="run") == ["a/designs/" + "a" * 12, "b/designs/" + "c" * 12, "c/designs/" + "d" * 12]
    assert rows(one_per="family") == ["a/designs/" + "a" * 12, "c/designs/" + "d" * 12]
    r = Q.run_query(snap, {"sort": "home_fit_deg", "one_per": "run"})
    assert r["counts"]["folded_similar"] == 2 and r["counts"]["unranked_missing_sort_value"] == 1
    with pytest.raises(Q.QueryError, match="run.*family|family.*run"):
        Q.run_query(snap, {"one_per": "campaign"})


def test_an_unfolded_search_keeps_the_query_hash_it_always_had(archive):
    _root, snap = archive
    assert "one_per" not in Q.normalize({"sort": "home_fit_deg"}, snap)
    assert "one_per" not in Q.normalize({"sort": "home_fit_deg", "one_per": ""}, snap)


def test_curve_samples_are_the_stored_ones_and_a_missing_horn_has_a_reason(archive):
    _root, snap = archive
    a, short = "runs/a/designs/" + "a" * 12, "runs/c/designs/" + "e" * 12
    out = Q.curves(snap, {"key": [a, short, "runs/a/designs/nope", a]})
    assert list(out["curves"]) == [a, short] and out["missing"] == {"runs/a/designs/nope": "not in this generation"}
    assert out["grids"][out["curves"][short]["grid"]] == [500.0, 1000.0]
    assert out["curves"][a]["bw_h_deg"] == [80.0] * 14 and out["curves"][a]["bw_v_deg"] == [50.0] * 14
    with pytest.raises(Q.QueryError, match="at least one"):
        Q.curves(snap, {})
    with pytest.raises(Q.QueryError, match="at most"):
        Q.curves(snap, {"key": [f"k{i}" for i in range(Q.MAX_PAGE + 1)]})
    with pytest.raises(Q.QueryError, match="unknown"):
        Q.curves(snap, {"key": [a], "w_max": ["400"]})


def test_curve_route_names_each_run_with_its_score_version(archive):
    import yaml
    root, _snap = archive
    (root / "runs/a/config.yaml").write_text(yaml.safe_dump({"name": "first_try", "brief": {"name": "home_80x50"}}), encoding="utf-8")
    a, ver = "runs/a/designs/" + "a" * 12, "runs/a/verify/designs/" + "a" * 12
    before = sorted(str(p) for p in (root / "runs").rglob("designs/*/*"))
    with _api(root) as (base, _app):
        code, body = _get(f"{base}/api/explorer/curves?key={a}&key={ver}&key=runs/a/designs/nope")
        assert code == 200 and set(body["curves"]) == {a, ver} and "runs/a/designs/nope" in body["missing"]
        assert body["runs"]["runs/a"]["name"] == body["runs"]["runs/a/verify"]["name"] == "first_try"
        assert "objective_version" in body["runs"]["runs/a"]
        assert _get(base + "/api/explorer/curves")[0] == 400
    assert sorted(str(p) for p in (root / "runs").rglob("designs/*/*")) == before


def test_result_cards_and_beam_module():
    node = shutil.which("node")
    if node is None:
        pytest.skip("node is not available; run `node tests/explorer_results.mjs` where it is")
    r = subprocess.run([node, str(ROOT / "tests/explorer_results.mjs")], capture_output=True, text=True,
                       encoding="utf-8", timeout=120, cwd=str(ROOT))
    assert r.returncode == 0, r.stdout + r.stderr
    assert "explorer results ok" in r.stdout
