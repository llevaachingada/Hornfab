"""Tests for the components CLI: stable JSON, honest refusals, no writes without --out."""
from __future__ import annotations

import json
from pathlib import Path

from hornlab_search.components.__main__ import build_parser, main


def test_parser_exposes_the_three_read_only_commands():
    parser = build_parser()
    assert parser.parse_args(["library"]).command == "library"
    assert parser.parse_args(["select", "--max-price", "100"]).command == "select"
    args = parser.parse_args(["enclosure", "--driver", "prv_10w650a", "--size", "10in"])
    assert args.command == "enclosure"
    assert args.tuning == [35.0, 80.0]


def test_library_json_matches_the_library(capsys):
    assert main(["library", "--kind", "woofer", "--json"]) == 0
    payload = json.loads(capsys.readouterr().out)
    assert {row["component_id"] for row in payload["records"]} == {
        "faitalpro_10pr300",
        "faitalpro_10pr320",
        "faitalpro_12pr300",
        "faitalpro_12pr320",
        "faitalpro_8pr155",
        "prv_10w650a",
    }
    assert payload["rejected"] == []
    for row in payload["records"]:
        assert row["cabinet"]["complete_for_installed_bem"] is False


def test_select_reports_exclusions_with_reasons(capsys):
    assert main(["select", "--kinds", "compression_driver", "--max-price", "75", "--json"]) == 0
    payload = json.loads(capsys.readouterr().out)
    included = {row["component_id"] for row in payload["included"]}
    assert included == {"CDX1-1010-8", "D2200Ph-8", "D290Py-B-8", "DE10-8"}
    excluded = {item["component_id"]: item["reasons"] for item in payload["excluded"]}
    assert any("price unknown" in " ".join(reasons) for reasons in excluded.values())


def test_select_pareto_front_is_reported(capsys):
    assert main(
        [
            "select",
            "--kinds",
            "compression_driver",
            "--max-price",
            "200",
            "--pareto",
            "price_usd:min",
            "min_crossover_hz:min",
            "--json",
        ]
    ) == 0
    payload = json.loads(capsys.readouterr().out)
    assert payload["pareto"]["front"]
    assert "D2200Ph-8" in payload["pareto"]["front"]


def test_enclosure_command_writes_only_when_asked(tmp_path, capsys):
    out = tmp_path / "study.json"
    assert main(["enclosure", "--driver", "prv_10w650a", "--size", "10in", "--out", str(out)]) == 0
    payload = json.loads(out.read_text(encoding="utf-8"))
    assert payload["driver_id"] == "prv_10w650a"
    assert payload["net_volume_l_range"] == [12.0, 25.0]
    assert payload["vented"]
    assert payload["assumptions"]
    assert list(payload["best_by_volume"])


def test_enclosure_command_refuses_an_unknown_driver(capsys):
    assert main(["enclosure", "--driver", "no_such_driver", "--size", "8in"]) == 2
    captured = capsys.readouterr()
    assert "unknown woofer" in captured.err
    assert captured.out == ""


def test_default_enclosure_run_writes_nothing(tmp_path, monkeypatch, capsys):
    monkeypatch.chdir(tmp_path)
    assert main(["enclosure", "--driver", "faitalpro_8pr155", "--size", "8in"]) == 0
    assert list(Path(tmp_path).iterdir()) == []
    assert "vented rows" in capsys.readouterr().out
