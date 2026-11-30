"""Frequency-sweep viewer contract tests (no BEM/GPU work)."""
from pathlib import Path
import sys

import pytest

sys.path.insert(0, str(Path(__file__).resolve().parents[1]/"tools/visualizations"))
import acoustic_field_3d_v3 as v3


def test_wide_preset_preserves_standard_and_axial_extent(monkeypatch):
    presets = {"near":{"zlim":[-.1,.3],"side":.2},
               "extended":{"zlim":[-.2,.8],"side":.3}}
    def init(self, args):
        self.presets = dict(presets)
    monkeypatch.setattr(v3.Viewer, "__init__", init)
    viewer = v3.SweepViewer(None)
    for name, old in presets.items():
        assert viewer.presets[name] == old
        assert viewer.presets["wide-"+name]["zlim"] == old["zlim"]
        assert viewer.presets["wide-"+name]["side"] == pytest.approx(1.5*old["side"])


def test_surface_response_carries_exact_frequency(monkeypatch):
    def init(self, args):
        self.presets = {}
    monkeypatch.setattr(v3.Viewer, "__init__", init)
    monkeypatch.setattr(v3.Viewer, "surface", lambda self,f: {"re":[1],"im":[2]})
    viewer = v3.SweepViewer(None)
    assert viewer.surface(1849.28) == {"re":[1],"im":[2],"frequency":1849.28}
