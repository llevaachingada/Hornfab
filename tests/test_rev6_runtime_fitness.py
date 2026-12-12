"""Rev 6.2: ``search.fitness: speaker_v1`` is a sanctioned opt-in research fitness (OD-8).

The allowlist in ``hornlab_search/config.py`` is the only gate: the key must load, an unknown value
must still be refused, and the fitness id must survive into the resolved config unchanged (it is never
rewritten into an objective version).
"""
from __future__ import annotations

from pathlib import Path

import pytest
import yaml

from hornlab_search.config import ConfigError, load_config


def _config_with(tmp_path: Path, fitness: str | None):
    src = Path(__file__).resolve().parents[1] / "examples/typologies/home_next_2026-12-09/a.yaml"
    raw = yaml.safe_load(src.read_text(encoding="utf-8"))
    raw["brief_file"] = str((src.parent / raw["brief_file"]).resolve())
    if fitness is not None:
        raw["search"]["fitness"] = fitness
    out = tmp_path / "cfg.yaml"
    out.write_text(yaml.safe_dump(raw, sort_keys=False), encoding="utf-8")
    return load_config(out)


def test_speaker_v1_is_accepted_and_kept_verbatim(tmp_path):
    cfg = _config_with(tmp_path, "speaker_v1")
    assert cfg.search.fitness == "speaker_v1"
    # it is a research fitness, never an objective version
    assert "speaker_v1" not in str(getattr(cfg, "objective_version", ""))


@pytest.mark.parametrize("value", ["home_w1_v1", ""])
def test_existing_values_still_load(tmp_path, value):
    assert _config_with(tmp_path, value).search.fitness == value


@pytest.mark.parametrize("value", ["v12", "speaker", "speaker_v2", "SPEAKER_V1"])
def test_unknown_fitness_values_are_still_refused(tmp_path, value):
    with pytest.raises(ConfigError):
        _config_with(tmp_path, value)
