"""Horn + woofer library mesh steps and the optimizer benchmark's arms, with no solver."""
import sys
from pathlib import Path

import numpy as np
import pytest

ROOT = Path(__file__).resolve().parents[1]
sys.path.insert(0, str(ROOT / "tools" / "system"))
sys.path.insert(0, str(ROOT / "tools" / "analysis"))

import optimizer_benchmark as bench  # noqa: E402
import two_way_library as lib  # noqa: E402


def quarter_octahedron(tag=2):
    """The x, y >= 0 quarter of a unit octahedron: two faces, outward normals."""
    points = np.array([[1.0, 0, 0], [0, 1, 0], [0, 0, 1], [0, 0, -1]])
    return points, np.array([[0, 1, 2], [1, 0, 3]]), np.array([1, tag])


def test_mirrored_quarter_is_the_closed_whole():
    points, tris, tags = lib.mirror_quarter(*quarter_octahedron())
    assert (len(points), len(tris)) == (6, 8)                      # shared nodes are not duplicated
    lib.check_closed(points, tris, "octahedron")
    assert lib.signed_volume(points, tris) == pytest.approx(4.0 / 3.0)
    assert (tags == 2).sum() == 4


def test_open_or_inside_out_surfaces_are_refused():
    points, tris, _ = lib.mirror_quarter(*quarter_octahedron())
    with pytest.raises(ValueError, match="not closed"):
        lib.check_closed(points, tris[:-1], "open")
    with pytest.raises(ValueError, match="inward"):
        lib.check_closed(points, tris[:, ::-1], "inside out")


def test_merge_keeps_the_three_driven_surfaces_apart(tmp_path):
    pytest.importorskip("meshio")
    points, tris, tags = lib.mirror_quarter(*quarter_octahedron())
    lib.write_mesh(tmp_path / "horn.msh", points, tris, tags)
    cabinet_tags = np.array([2, 2, 2, 2, 3, 3, 4, 4])              # wall, cone, port
    lib.write_mesh(tmp_path / "cabinet.msh", points, tris, cabinet_tags)
    info = lib.merge(tmp_path / "horn.msh", tmp_path / "cabinet.msh", [0, 5.0, 0], tmp_path / "out" / "mesh.msh")
    assert info["tags"] == {"1": 8, "2": 4, "3": 2, "4": 2}        # the cabinet wall is not the horn throat
    assert lib.read_mesh(tmp_path / "out" / "mesh.msh")[0][:, 1].max() == pytest.approx(6.0)


def test_library_band_is_full_range():
    f = lib.frequencies()
    assert f[0] < 45 and f[-1] >= 3999 and np.all(np.diff(f) > 0)


class Bowl:
    """A smooth function with a refused corner, standing in for the horn solver."""
    best = bench.Problem.best

    def __init__(self, d=4):
        self.d, self.rows, self.draws, self.budget = d, [], 0, 40

    def solve(self, x, source):
        if len(self.rows) >= self.budget:
            raise bench.Stop
        self.draws += 1
        if x[0] > 0.9:
            return None
        self.rows.append({"n": len(self.rows), "J": 1.0 + float(((x - 0.4) ** 2).sum()), "x": list(x), "source": source})
        return self.rows[-1]["J"]


@pytest.mark.parametrize("arm", ["cma", "turbo"])
def test_benchmark_arms_spend_the_same_budget_and_improve(arm):
    pytest.importorskip("cma" if arm == "cma" else "botorch")
    p = Bowl()
    for x in bench.sobol(p.d, 1, 32)[:20]:
        p.solve(x, "init")
    start = p.best()["J"]
    with pytest.raises(bench.Stop):
        {"cma": bench.run_cma, "turbo": bench.run_turbo}[arm](p, 1)
    assert len(p.rows) == p.budget and p.best()["J"] < start
