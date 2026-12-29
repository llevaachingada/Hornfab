"""tools/handle_lines.py: angles, blends and thresholds behind docs/knowledge/typologies/handle_lines_guide.md."""
import numpy as np
import pytest

from hornlab_search.design.generators import record_handles_family as wall
from tools import handle_lines as hl


def test_corner_follows_the_goals_and_is_45_only_when_h_equals_v():
    assert hl.corner_angle(90, 90) == pytest.approx(45)
    assert hl.corner_angle(80, 50) == pytest.approx(29.06, abs=0.01)      # tan 25 / tan 40
    assert hl.corner_angle(50, 80) == pytest.approx(90 - hl.corner_angle(80, 50))
    assert hl.mouth_corner(414, 280) == pytest.approx(34.07, abs=0.01)


def test_diagonal_starts_at_45_and_reaches_the_corner_half_way():
    assert hl.corner_along([0, 0.5, 0.8], 30) == pytest.approx([45, 30, 30])


@pytest.mark.parametrize("n", [1, 2, 3, 4, 5])
@pytest.mark.parametrize("corner", [29.0, 45.0])
def test_blend_is_one_on_its_line_zero_on_the_others_and_sums_to_one(n, corner):
    at = hl.weights(np.radians(hl.line_angles(n, corner)), n, corner)
    assert at == pytest.approx(np.eye(n), abs=1e-9)
    phi = np.linspace(0, np.pi / 2, 91)
    assert hl.weights(phi, n, corner).sum(-1) == pytest.approx(np.ones(91))
    d = np.gradient(hl.weights(np.linspace(-0.02, 0.02, 5), n, corner), axis=0)[2]
    assert d == pytest.approx(np.zeros(n), abs=1e-9)                       # no crease on the mirror plane


def test_three_lines_at_45_are_todays_handles_and_a_moved_corner_is_a_new_shape():
    phi = np.linspace(0, np.pi / 2, 91)
    now = wall.azimuth(phi)
    assert hl.weights(phi, 3, 45.0) == pytest.approx(now)
    assert np.linalg.matrix_rank(np.c_[now, hl.weights(phi, 3, 34.0)], tol=1e-6) > 3


def test_odd_counts_put_a_line_on_the_corner():
    assert hl.line_angles(3, 29)[1] == pytest.approx(29) and hl.line_angles(5, 29)[2] == pytest.approx(29)
    assert min(abs(x - 29) for x in hl.line_angles(4, 29)) > 5


def test_lines_heard_grow_with_radius_and_match_the_duct_thresholds():
    assert [round(hl.radius_for(n, 12700)) for n in (2, 3, 4, 5)] == [13, 23, 32, 41]
    for n in (2, 3, 4, 5):
        assert hl.lines_heard(hl.radius_for(n, 12700) * 1.01, 12700) == n
        assert hl.lines_heard(hl.radius_for(n, 12700) * 0.99, 12700) == n - 1


def test_recommended_lines_by_symmetry():
    n = {s: hl.recommend(80, 50, symmetry=s)["lines"] for s in hl.SYMMETRY}
    assert n == {"axi": 1, "square": 2, "quarter": 3, "half": 5, "none": 8}
    r = hl.recommend(80, 60, symmetry="half", v_up=25, v_down=35)
    assert r["angles"][0] == pytest.approx(-90) and r["angles"][-1] == pytest.approx(90)
    assert r["angles"][3] == pytest.approx(hl.corner_angle(80, 50)) and r["angles"][1] == pytest.approx(-hl.corner_angle(80, 70))
    with pytest.raises(ValueError):
        hl.recommend(80, 50, symmetry="round")
