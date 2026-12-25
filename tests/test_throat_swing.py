"""Load swing: how far a horn's throat load falls back after its peak, and the same number on every page (2026-12-24)."""
from __future__ import annotations

import json
from pathlib import Path

import numpy as np
import pytest

from hornlab_search.explorer import build as B
from hornlab_search.explorer import query as Q
from hornlab_search.gui import data as D
from hornlab_search.metrics import throat_swing as T
from tests.test_explorer import _design, _run, _write_response

# One solved horn of the archive (run 20261115T150043Z-screen-d1ebf6, 6fd58e6d9fd1): the best score of its search, and a
# resonance no score had mentioned.
HZ = [250.0, 315.0, 400.0, 500.0, 643.3, 827.8, 1065.0, 1370.3, 1763.2, 2268.6, 2573.0, 2919.0, 3311.0, 3755.7, 4260.0, 4832.4, 6217.6, 8000.0]
RESONANT = [0.007, 0.032, 0.238, 0.453, 4.639, 0.921, 0.491, 0.533, 1.184, 1.081, 0.817, 0.841, 1.073, 1.068, 0.919, 1.013, 0.97, 0.984]
RISING = np.linspace(0.1, 1.0, len(HZ))


def _spelled_out(freqs, r):
    """The definition, every pair compared: the largest fall from an earlier point to a later one, 700 Hz to 8.1 kHz."""
    at_700 = np.interp(np.log(700.0), np.log(freqs), r)
    pts = [at_700, *(v for f, v in zip(freqs, r) if 700.0 < f <= 8100.0)]
    return max([10 * np.log10(a / b) for i, a in enumerate(pts) for b in pts[i:]], default=0.0)


@pytest.mark.parametrize("seed", range(5))
def test_swing_is_the_largest_fall_over_every_pair_of_points(seed):
    rng = np.random.default_rng(seed)
    freqs = np.sort(rng.uniform(200, 9500, 24))
    freqs[0], freqs[-1] = 250.0, 8000.0 if seed % 2 else 9500.0
    freqs = np.unique(freqs)
    r = np.exp(rng.normal(0, 0.5, (60, freqs.size)))
    rows = T.swing_rows(freqs, r)
    for k, curve in enumerate(r):
        one = T.load_swing(freqs, curve)
        assert one["db"] == pytest.approx(_spelled_out(freqs, curve), abs=1e-9) and rows[0][k] == one["db"]
        if one["db"] > 0:
            assert one["db"] == pytest.approx(10 * np.log10(one["peak"] / one["dip"])) and one["peak_hz"] < one["dip_hz"]


def test_a_real_resonance_is_read_from_700_hz_and_its_peak_is_named():
    s = T.load_swing(HZ, RESONANT)
    assert s["db"] == pytest.approx(8.4, abs=0.05) and s["peak_hz"] == 700.0 and s["dip_hz"] == 1065.0
    assert s["below"] == {"hz": 643.3, "r": 4.639}                         # said out loud, not silently cut away
    assert s["points"] == 13 and s["gap_oct"] == pytest.approx(0.364, abs=0.001)
    above = [0.1, 0.1, 0.1, 0.1, 0.5, 2.0, *RESONANT[6:]]                  # the same dip after a peak inside the band
    s = T.load_swing(HZ, above)
    assert s["peak_hz"] == 827.8 and "below" not in s


def test_a_load_that_never_falls_back_reads_zero_and_a_louder_one_reads_the_same():
    assert T.load_swing(HZ, RISING) == {"db": 0.0, "points": 13, "gap_oct": pytest.approx(0.364, abs=0.001)}
    assert T.load_swing(HZ, 3 * np.array(RESONANT))["db"] == pytest.approx(T.load_swing(HZ, RESONANT)["db"])


@pytest.mark.parametrize("freqs, r, why", [
    (None, None, "no stored"), ([], [], "no stored"), (HZ, None, "no stored"), (HZ, [None] * len(HZ), "no stored"), (HZ, RESONANT[:-1], "no stored"),
    (HZ[5:], RESONANT[5:], "828-8000 Hz, which does not cover"), (HZ[:-2], RESONANT[:-2], "250-4832 Hz, which does not cover"),
    ([500.0, 2000.0, 8000.0], [1.0, 2.0, 1.0], "does not cover"),
    (HZ, [*RESONANT[:8], None, *RESONANT[9:]], "missing at one or more"), (HZ, [*RESONANT[:8], -0.1, *RESONANT[9:]], "zero or negative"),
])
def test_a_load_that_cannot_be_read_has_a_reason_and_no_number(freqs, r, why):
    s = T.load_swing(freqs, r)
    assert why in s["reason"] and set(s) == {"reason"}


def test_a_hole_outside_the_band_does_not_matter_and_one_inside_spoils_only_its_own_row():
    assert T.load_swing(HZ, [None, *RESONANT[1:]])["db"] == T.load_swing(HZ, RESONANT)["db"]
    db = T.swing_rows(HZ, [RESONANT, [*RESONANT[:8], np.nan, *RESONANT[9:]], RISING])[0]
    assert db[0] > 8 and np.isnan(db[1]) and db[2] == 0


# ── the Explorer ────────────────────────────────────────────────────────────────────────────────────

@pytest.fixture()
def archive(tmp_path):
    """A resonant horn, an even one, one solved over a short band, and one without a stored load."""
    _run(tmp_path, "runs/a")
    for h, freqs, z in (("a" * 12, HZ, RESONANT), ("b" * 12, HZ, RISING), ("c" * 12, HZ[5:], RESONANT[5:]), ("d" * 12, HZ, None)):
        _design(tmp_path, "runs/a", h, freqs=freqs, bw_h=[80.0] * len(freqs), bw_v=[50.0] * len(freqs), solve_hash=h)
        if z is not None:
            _write_response(tmp_path / f"runs/a/designs/{h}/response.npz", freqs, 40.0, re_z=z)
    man = B.build(tmp_path, None, Path("runs/explorer"), feature_workers=1)
    return Q.Snapshot(Path(man["path"]))


def _hashes(r):
    return [x["design_hash"][0] for x in r["rows"]]


def test_explorer_sorts_and_filters_by_load_swing_and_counts_the_unknown(archive):
    r = Q.run_query(archive, {"sort": "load_swing_db"})
    assert _hashes(r) == ["b", "a"] and r["counts"]["unranked_missing_sort_value"] == 2
    assert r["rows"][0]["load_swing_db"] == 0 and r["rows"][1]["load_swing_db"] == pytest.approx(8.4, abs=0.05)
    cut = Q.run_query(archive, {"sort": "width_mm", "load_swing_max": "3"})
    assert _hashes(cut) == ["b"] and cut["counts"]["excluded"] == 1 and cut["counts"]["unknown"] == 2
    assert any("load swing unknown" in k for k in cut["unknown_reasons"])
    empty = Q.run_query(archive, {"load_swing_max": "0", "w_max": "10"})
    assert {x["constraint"]: x["admitted_if_removed"] for x in empty["relaxations"]} == {"w_max": 1, "load_swing_max": 0}
    with pytest.raises(Q.QueryError, match="load_swing_max"):
        Q.run_query(archive, {"load_swing_max": "-1"})


def test_a_search_that_does_not_ask_for_it_keeps_the_query_hash_it_always_had(archive):
    assert "load_swing_max" not in Q.normalize({}, archive) and "load_swing_max" not in Q.normalize({"load_swing_max": ""}, archive)


def test_a_horns_detail_reads_the_same_swing_as_its_row(archive):
    for h, stored in (("a" * 12, RESONANT), ("b" * 12, RISING)):
        s = Q.observation_detail(archive, f"runs/a/designs/{h}")["load_swing"]
        assert s["db"] == pytest.approx(T.load_swing(HZ, stored)["db"], abs=1e-5)
    assert "does not cover" in Q.observation_detail(archive, f"runs/a/designs/{'c' * 12}")["load_swing"]["reason"]
    assert Q.observation_detail(archive, f"runs/a/designs/{'d' * 12}")["load_swing"] == {"reason": "no stored throat resistance"}


# ── one run and one horn ────────────────────────────────────────────────────────────────────────────

RUN = "20261115T150043Z-screen-d1ebf6"


def _horn(root, i, z, *, j, freqs=HZ):
    h = f"{i:012x}"
    _design(root, f"runs/{RUN}", h, freqs=freqs, bw_h=[80.0] * len(freqs), bw_v=[50.0] * len(freqs), j=j, dims=(500.0 + 40 * i, 390.0, 280.0),
            solve_hash=str(i))
    p = root / f"runs/{RUN}/designs/{h}/metrics.json"
    m = json.loads(p.read_text())
    p.write_text(json.dumps({**m, "z_throat_real": None if z is None else list(z), "on_axis_db": [90.0] * len(freqs),
                             "ripple_h_db": [0.0] * len(freqs), "ripple_v_db": [0.0] * len(freqs)}))
    return h


def test_a_run_row_a_run_page_and_a_horn_page_carry_the_same_swing(tmp_path):
    run = _run(tmp_path, f"runs/{RUN}")
    assert D.run_summary(run)["load_swing"] == {"reason": "no design solved yet"}
    best = _horn(tmp_path, 1, RESONANT, j=1.0)
    _horn(tmp_path, 2, RISING, j=2.0)
    row, page = D.run_summary(run)["load_swing"], D.design_curves_at(run / "designs" / best, run, best)["load_swing"]
    assert row == page and row["db"] == pytest.approx(8.4, abs=0.05) and row["below"]["hz"] == 643.3


def test_a_summary_cached_under_an_older_definition_is_read_again(tmp_path):
    run = _run(tmp_path, f"runs/{RUN}")
    _horn(tmp_path, 1, RESONANT, j=1.0)
    now = D.run_summary(run)["load_swing"]
    for _stamp, body in D._RUN_SUMMARY_CACHE.values():
        body.update(load_swing={"db": 99.0}, reading=D.READING - 1)
    assert D.run_summary(run)["load_swing"] == now


def _why(run):
    from hornlab_search.gui.data_run_designs import run_designs
    return {d["hash"]: d["why"] for d in run_designs(run)["designs"]}


def test_the_evenest_load_is_pointed_out_only_when_the_best_score_is_clearly_worse(tmp_path):
    run = _run(tmp_path, f"runs/{RUN}")
    best, even = _horn(tmp_path, 1, RESONANT, j=1.0), _horn(tmp_path, 2, RISING, j=2.0)
    evener_but_poor = [_horn(tmp_path, i, RISING, j=float(i)) for i in (3, 4)][-1]
    why = _why(run)
    assert "even_load" in why[even] and "even_load" not in why[best] and "even_load" not in why[evener_but_poor]


def test_an_even_best_horn_or_one_without_a_load_gets_no_even_load_label(tmp_path):
    half_a_db = [*RISING[:-1], 0.9 * RISING[-2]]
    for name, z in (("even", half_a_db), ("unknown", None)):
        root = tmp_path / name
        run = _run(root, f"runs/{RUN}")
        for i, curve in enumerate((z, RISING, RISING), 1):
            _horn(root, i, curve, j=float(i))
        assert not any("even_load" in w for w in _why(run).values()), name


def test_the_archive_study_reads_a_snapshot_and_prints_what_it_could_not(tmp_path, capsys, archive):
    import importlib.util
    path = Path(__file__).resolve().parents[1] / "tools/analysis/throat_swing_report.py"
    spec = importlib.util.spec_from_file_location("throat_swing_report", path)
    tool = importlib.util.module_from_spec(spec)
    spec.loader.exec_module(tool)
    assert tool.main(["--root", str(tmp_path), "--only", "census"]) == 0
    assert "2 of 4 solves can be read" in capsys.readouterr().out
