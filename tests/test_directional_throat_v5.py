"""V5 true-waist directional throat: mathematical and recipe regressions (CPU, no BEM)."""
from pathlib import Path

import numpy as np
import pytest

from hornlab_search.config import load_config
from hornlab_search.design.generators import (
    _directional_throat_v5 as K, directional_throat_v5_family as F,
    directional_throat_v2_family as V2, directional_throat_v3_family as V3,
    directional_throat_v4_family as V4, family_registry as registry,
)
from hornlab_search.design.generators.registry import GeneratorError
from hornlab_search.design.space import DesignSpace

ROOT = Path(__file__).resolve().parents[1]
DIR = ROOT / "examples/typologies/directional_throat_2026-11-30_true_waist"
CFGS = sorted(DIR.glob("dt_A5_e6_s7*.yaml"))


@pytest.fixture(scope="module", params=[p.name for p in CFGS])
def model(request):
    cfg = load_config(DIR / request.param)
    space = DesignSpace.from_config(cfg)
    block = space.seed.params["grid"]
    m, prow, phi, info, n = F.continuous_model(block, cfg.brief)
    grid = F.resolve_grid(block, cfg.brief)
    return cfg, m, grid


def test_realized_waist_is_commanded(model):
    _, m, grid = model
    inner = grid["inner_points"]
    r = np.hypot(inner[0, :, 0], inner[0, :, 1])
    z = inner[0, :, 2]
    core = z <= m.core_end
    i = int(np.argmin(r[core]))
    assert r[core][i] == pytest.approx(m.a, abs=1e-3)
    assert m.z_w - 2.0 <= z[core][i] <= m.z_h + 2.0
    zz = np.linspace(m.source_end, m.core_end, 4001)
    assert np.min(m.r_h(zz)) == pytest.approx(m.a, abs=1e-9)


def test_h_meridian_c2_joins(model):
    _, m, _ = model
    for zj in (m.z_on, m.z_w, m.z_h, m.z_rec):
        h = 1e-3
        f = lambda z: float(m.L(np.array([z]))[0])
        a, b, c, d, e = [f(zj + v * h) for v in (-2, -1, 0, 1, 2)]
        assert abs((3 * c - 4 * b + a) / (2 * h) - (-3 * c + 4 * d - e) / (2 * h)) < 2e-3
        assert abs((a - 2 * b + c) / h ** 2 - (e - 2 * d + c) / h ** 2) < 0.5
    assert m.L(np.array([m.z_w]))[0] == pytest.approx(m.a)
    assert float(m.desc(m.z_w, 1)) == pytest.approx(0.0, abs=1e-12)


def test_exact_crest_circle_on_hold(model):
    _, m, _ = model
    z = 0.5 * (m.z_w + m.z_h) if m.z_h > m.z_w else m.z_w
    p = np.linspace(0, float(K.arc_phi(m.a, m.R)), 61)
    t = m._target(np.full_like(p, z), p)
    np.testing.assert_allclose(np.hypot(t * np.cos(p) - (m.a + m.R), t * np.sin(p)), m.R, atol=1e-9)
    # On the hold w == 1 and phi < phi_s: the modified section IS the target.
    base = np.array([1.0])
    for ph in p[::10]:
        rp = float(np.interp(z, m.zt, m._psec(ph)))
        assert float(m.modify(np.array([z]), np.array([rp]), ph)[0]) == pytest.approx(
            float(m._target(np.array([z]), np.array([ph]))[0]) + m.diag * float(m.Q(ph)) + m.v * float(m.V(ph)), abs=1e-9)
    del base


def test_variable_fillet_law(model):
    _, m, _ = model
    zd = 0.5 * (m.z_on + m.z_w)
    a = float(m.L(np.array([zd]))[0])
    Rz = m.R * (a / m.a) ** m.gamma
    p = np.linspace(0, float(K.arc_phi(a, Rz)), 31)
    t = m._target(np.full_like(p, zd), p)
    np.testing.assert_allclose(np.hypot(t * np.cos(p) - (a + Rz), t * np.sin(p)), Rz, atol=1e-8)


def test_frozen_source_return_and_other_digests(model):
    cfg, m, grid = model
    assert V2.implementation_digest() == "c59ee6e0184c821ec3da5e4b9bb8b89bfcf6fa72219e5718bac2395429f980bb"
    assert V3.implementation_digest() == "96861525468f9d6ef2875d87ef06c81858d927d7803e967f879682da1946ae37"
    assert V4.implementation_digest() == "f797fcc3282941d47377ad7ba7f1bba362495f1922f9d274d7ef5a8c47ef620d"
    assert F in registry.generated_space_families() and F not in registry.bo_surface_families()


def test_double_neck_and_knob_set_refused():
    cfg = load_config(CFGS[0])
    space = DesignSpace.from_config(cfg)
    block = dict(space.seed.params["grid"])
    bad = dict(block["knobs"]); bad.pop("g_dt5_crest_growth")
    with pytest.raises(GeneratorError):
        F.continuous_model({**block, "knobs": bad}, cfg.brief)
    # The finite crest arc must fit inside the shoulder span: a 12 mm crest on a deep waist with a
    # 28 deg shoulder cannot, and is refused explicitly (never clipped).
    k = dict(block["knobs"], g_dt5_crest_radius_mm=12.0, g_dt5_shoulder_deg=28.0, g_dt5_depth_frac=0.35)
    with pytest.raises(GeneratorError, match="shoulder span"):
        F.continuous_model({**block, "knobs": k}, cfg.brief)
