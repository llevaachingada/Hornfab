"""Nested rows_bb_v1 parity tooling (P0, 2026-12-10).

CPU/JSON only: no mesher, no native solve, no archive write. The real mesh comparison remains the
gated ``--write-allowlist`` run.
"""
from __future__ import annotations

import json

from tools.geometry import rows_bb_replay_parity as P


def _write(root, name, rows, *, family="FREEFORM", config=True):
    d = root / "runs" / name / "designs" / "abc123"
    d.mkdir(parents=True)
    (d / "design.json").write_text(json.dumps({
        "design_hash": "abc123", "family": family, "params": {"grid": {"rows": rows}},
    }), encoding="utf-8")
    if config:
        (d.parent.parent / "config.yaml").write_text("name: fixture\n", encoding="utf-8")
    return d


def test_top_level_and_nested_digests_are_collected(tmp_path):
    top = {"type": "rows_bb_v1", "implementation_sha256": "a" * 64}
    nested = {"type": "beak_v1", "implementation_sha256": "w" * 64,
              "parent_rows": {"type": "rows_bb_v1", "implementation_sha256": "b" * 64}}
    deep = {"type": "beak_v1", "implementation_sha256": "w" * 64,
            "parent_rows": {"type": "beak_v1", "implementation_sha256": "x" * 64,
                            "parent_rows": {"type": "rows_bb_v1",
                                            "implementation_sha256": "c" * 64}}}
    assert P._rows_bb_digests({"params": {"grid": {"rows": top}}}) == ["a" * 64]
    assert P._rows_bb_digests({"params": {"grid": {"rows": nested}}}) == ["b" * 64]
    assert P._rows_bb_digests({"params": {"grid": {"rows": deep}}}) == ["c" * 64]
    assert P._top_kind({"params": {"grid": {"rows": nested}}}) == "beak_v1"


def test_saved_designs_inventory_finds_top_and_wrapper(tmp_path):
    _write(tmp_path, "top", {"type": "rows_bb_v1", "implementation_sha256": "a" * 64})
    _write(tmp_path, "wrapper", {"type": "beak_v1", "implementation_sha256": "w" * 64,
                                 "parent_rows": {"type": "rows_bb_v1",
                                                 "implementation_sha256": "b" * 64}})
    _write(tmp_path, "other", {"type": "lecleach", "implementation_sha256": "c" * 64})
    designs = P.saved_designs(tmp_path)
    assert len(designs) == 2
    assert [x[2] for x in designs] == ["beak_v1", "rows_bb_v1"] or \
           sorted(x[2] for x in designs) == ["beak_v1", "rows_bb_v1"]
    assert sorted(x[3][0] for x in designs) == ["a" * 64, "b" * 64]


def test_inventory_counts_and_ambiguous_design(tmp_path):
    _write(tmp_path, "top", {"type": "rows_bb_v1", "implementation_sha256": "a" * 64})
    _write(tmp_path, "wrapper", {"type": "beak_v1", "implementation_sha256": "w" * 64,
                                 "parent_rows": {"type": "rows_bb_v1",
                                                 "implementation_sha256": "b" * 64}})
    _write(tmp_path, "ambiguous", {"type": "beak_v1", "implementation_sha256": "w" * 64,
                                   "parent_rows": {"type": "rows_bb_v1",
                                                   "implementation_sha256": "d" * 64,
                                                   "parent_rows": {
                                                       "type": "rows_bb_v1",
                                                       "implementation_sha256": "e" * 64}}})
    inv = P._inventory(P.saved_designs(tmp_path))
    assert inv["designs"] == 3
    assert inv["by_kind"] == {"rows_bb_v1": 1, "beak_v1": 2}
    assert inv["by_rows_bb_digest"] == {"a" * 64: 1, "b" * 64: 1, "d" * 64: 1, "e" * 64: 1}
    assert inv["multi_digest_designs"] == 1


def test_run_dir_finds_nested_config(tmp_path):
    d = _write(tmp_path, "nested/run", {"type": "rows_bb_v1",
                                        "implementation_sha256": "a" * 64})
    assert P._run_dir(d) == d.parent.parent


def test_cli_inventory_is_read_only(tmp_path, capsys):
    _write(tmp_path, "top", {"type": "rows_bb_v1", "implementation_sha256": "a" * 64})
    assert P.main(["--runs-root", str(tmp_path), "--inventory"]) == 0
    out = json.loads(capsys.readouterr().out)
    assert out["designs"] == 1
    assert out["by_rows_bb_digest"] == {"a" * 64: 1}
