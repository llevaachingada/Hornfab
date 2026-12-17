import numpy as np
import pytest

from conftest import requires_local_path

from hornlab_search.system.installed_work_audit import grid_weights, mesh_tag_areas, work_matrices


def test_flat_analytic_power_and_incorrect_sign():
    # Constant unit-velocity pressure 1 Pa on a sphere, single uniform flat source.
    # Build unit-acceleration data in the stored exp(-i wt) convention.
    f = np.array([100.]); omega = 2 * np.pi * f[0]
    area = 2.; radius = 3.; rho = 1.204; c = 343.
    power = 4 * np.pi * radius**2 / (rho * c)
    velocity_pressure = power / area
    z = np.array([[[np.conj(velocity_pressure) / (-1j * omega)]]])
    p = np.full((1, 1, 12), 1 / (-1j * omega), dtype=complex)
    raw, surf, rad = work_matrices(f, z, p, [area], np.ones(12) / 12, radius)
    assert np.allclose(surf, rad)
    assert np.allclose(surf[0, 0, 0], power)
    _, bad, _ = work_matrices(f, -z, p, [area], np.ones(12) / 12, radius)
    assert bad[0, 0, 0] < 0 < rad[0, 0, 0]
    assert np.allclose(raw, surf)


def test_radiation_gram_is_coherent_quadratic_energy():
    f = np.array([100.]); p = np.array([[[1, 2, 3], [1j, 2j, -1j]]], complex)
    weights = np.array([0.2, 0.3, 0.5]); q = np.array([1 + 2j, 0.4 - 0.3j])
    _, _, g = work_matrices(f, np.zeros((1, 2, 2), dtype=complex), p, [1, 1], weights, 1)
    pv = np.conj(p[0] * (-1j * 2 * np.pi * f[0]))
    explicit = np.sum(weights * np.abs(q @ pv)**2) * 4 * np.pi / (1.204 * 343.)
    assert np.vdot(q, g[0] @ q).real == pytest.approx(explicit)
    assert np.linalg.eigvalsh(g[0]).min() >= -1e-8


def test_mesh_curved_and_flat_projected_area(tmp_path):
    mesh = tmp_path / 'mesh.msh'
    mesh.write_text('$MeshFormat\n2.2 0 8\n$EndMeshFormat\n$Nodes\n4\n1 0 0 0\n2 1 0 0\n3 0 1 0\n4 0 1 1\n$EndNodes\n$Elements\n2\n1 2 1 2 1 2 3\n2 2 1 3 1 2 4\n$EndElements\n')
    a = mesh_tag_areas(mesh, [2, 3])
    assert a['2']['surface_m2'] == pytest.approx(.5)
    assert a['2']['signed_projected_m2'] == pytest.approx(.5)
    assert a['3']['surface_m2'] == pytest.approx(2**.5 / 2)
    assert a['3']['signed_projected_m2'] == pytest.approx(.5)
    with pytest.raises(ValueError): mesh_tag_areas(mesh, [9])


def test_full_sphere_grid_and_reject_corruption():
    theta = np.linspace(0, np.pi, 5); phi = np.arange(8) * 2 * np.pi / 8
    dirs = np.array([[np.sin(t)*np.cos(p), np.sin(t)*np.sin(p), np.cos(t)] for t in theta for p in phi])
    layout = 'theta-major; not equal-area; sin(theta)'
    w = grid_weights(dirs, layout)
    assert w.sum() == pytest.approx(1)
    assert np.sum(w * dirs[:, 2]) == pytest.approx(0, abs=1e-15)
    with pytest.raises(ValueError): grid_weights(dirs, 'unknown')
    dirs[10] = dirs[11]
    with pytest.raises(ValueError): grid_weights(dirs, layout)


@pytest.mark.parametrize('freq,area,weights', [([0], [1], [1]), ([100], [0], [1]), ([100], [1], [-1]), ([100, 90], [1], [1])])
def test_malformed_input_rejected(freq, area, weights):
    with pytest.raises(ValueError):
        work_matrices(freq, np.zeros((len(freq), 1, 1)), np.zeros((len(freq), 1, 1)), area, weights, 1)


def test_missing_evidence_fails_closed(tmp_path, capsys):
    import json
    from hornlab_search.system.installed_work_audit import main
    (tmp_path / "case.json").write_text(json.dumps({"status": "solved", "drive": "unit axial ACCELERATION", "solver_meta": {"source_motion": "axial"}}))
    assert main([str(tmp_path)]) == 1
    output = json.loads(capsys.readouterr().out)
    assert output["cases"][0]["status"] == "unavailable"
    assert "fields.npz" in output["cases"][0]["reason"]


def test_incompatible_basis_and_nonfinite_fields_rejected():
    with pytest.raises(ValueError):
        work_matrices([100], np.zeros((1, 2, 2)), np.zeros((1, 1, 3)), [1, 1], [1/3]*3, 1)
    with pytest.raises(ValueError):
        work_matrices([100], np.zeros((1, 1, 1)), np.full((1, 1, 3), np.nan), [1], [1/3]*3, 1)


def test_degenerate_tagged_mesh_rejected(tmp_path):
    import meshio
    mesh = tmp_path / "invalid.msh"
    meshio.write(mesh, meshio.Mesh(np.array([[0., 0., 0.], [1., 0., 0.], [2., 0., 0.]]),
        [("triangle", np.array([[0, 1, 2]]))], cell_data={"gmsh:physical": [np.array([2])], "gmsh:geometrical": [np.array([2])]}), file_format="gmsh22", binary=False)
    with pytest.raises(ValueError, match="degenerate"):
        mesh_tag_areas(mesh, [2])


def test_real_fields_refused_even_with_compatible_shape():
    with pytest.raises(ValueError, match='must be complex'):
        work_matrices([100], np.ones((1, 1, 1)), np.ones((1, 1, 3)), [1], [1/3]*3, 1)


def test_audit_case_rejects_fractional_tags_and_frequency_mismatch(tmp_path):
    import json
    from hornlab_search.system.installed_work_audit import audit_case
    case = {'status': 'solved', 'drive': 'unit axial ACCELERATION', 'solver_meta': {'source_motion': 'axial'}, 'frequencies': 1}
    (tmp_path / 'case.json').write_text(json.dumps(case))
    arrays = {'freqs_hz': np.array([100.]), 'channel_tags': np.array([2.5]),
              'balloon_pressure': np.ones((1, 1, 3), complex), 'impedance': np.ones((1, 1, 1), complex),
              'balloon_dirs': np.ones((3, 3))}
    np.savez(tmp_path / 'fields.npz', **arrays)
    with pytest.raises(ValueError, match='channel tags'):
        audit_case(tmp_path)
    arrays['channel_tags'] = np.array([2])
    case['frequencies'] = 2
    (tmp_path / 'case.json').write_text(json.dumps(case))
    np.savez(tmp_path / 'fields.npz', **arrays)
    with pytest.raises(ValueError, match='frequency count'):
        audit_case(tmp_path)


def test_sensitivity_rounding_projection_and_singular_matrix(tmp_path):
    import json
    import hashlib
    import meshio
    from hornlab_search.system.installed_work_audit import audit_case
    mesh = tmp_path / 'mesh.msh'
    points = np.array([[0., 0., 0.], [1., 0., 0.], [0., 1., 1.]])
    meshio.write(mesh, meshio.Mesh(points, [('triangle', np.array([[0, 1, 2]]))],
        cell_data={'gmsh:physical': [np.array([2])], 'gmsh:geometrical': [np.array([2])]}),
        file_format='gmsh22', binary=False)
    theta = np.linspace(0, np.pi, 3); phi = np.arange(4)*np.pi/2
    dirs = np.array([[np.sin(t)*np.cos(p), np.sin(t)*np.sin(p), np.cos(t)] for t in theta for p in phi])
    area = 2**.5 / 2
    case = {'status':'solved', 'drive':'unit axial ACCELERATION', 'frequencies':1, 'distance_m':1,
            'mesh':{'sha256':hashlib.sha256(mesh.read_bytes()).hexdigest()}, 'tag_areas_m2':{'2':area},
            'solver_meta':{'source_motion':'axial', 'balloon_layout':'theta-major not equal-area sin(theta)'}}
    (tmp_path / 'case.json').write_text(json.dumps(case))
    data = {'freqs_hz':np.array([100.]), 'channel_tags':np.array([2]), 'balloon_dirs':dirs,
            'balloon_pressure':np.ones((1, 1, 12), dtype=np.complex64),
            'impedance':np.array([[[1.123456789 + 2.123456789j]]], dtype=np.complex128)}
    np.savez(tmp_path / 'fields.npz', **data)
    result = audit_case(tmp_path)
    assert result['quantization_radiation_change_over_radiation'] == [0.]
    assert result['quantization_surface_change_over_radiation'][0] > 0
    assert result['projection_surface_change_over_radiation'][0] > result['quantization_surface_change_over_radiation'][0]
    assert result['raw_work_condition'] == [1.]
    data['balloon_pressure'][:] = 0
    np.savez(tmp_path / 'fields.npz', **data)
    zero = audit_case(tmp_path)
    assert zero['radiation_condition'] == [None]
    assert zero['radiation_relative_discrepancy'] == [None]
    assert zero['projection_surface_change_over_radiation'] == [None]


def _write_flat_sphere_case(directory, impedance):
    """Minimal solved-case directory with a planar source and a full sphere.

    The two triangles share tag 2, total surface 1.0 m2, both normal to +z, so
    the recorded area and the signed projected area agree. Constant unit sphere
    pressure keeps the radiation Gram and the provisional surface comparable.
    """
    import json
    import hashlib
    import meshio
    mesh = directory / 'mesh.msh'
    points = np.array([[0., 0., 0.], [1., 0., 0.], [0., 1., 0.], [2., 0., 0.]])
    meshio.write(mesh, meshio.Mesh(points, [('triangle', np.array([[0, 1, 2], [1, 3, 2]]))],
        cell_data={'gmsh:physical': [np.array([2, 2])], 'gmsh:geometrical': [np.array([2, 2])]}),
        file_format='gmsh22', binary=False)
    theta = np.linspace(0, np.pi, 3); phi = np.arange(4) * np.pi / 2
    dirs = np.array([[np.sin(t)*np.cos(p), np.sin(t)*np.sin(p), np.cos(t)] for t in theta for p in phi])
    case = {'status': 'solved', 'drive': 'unit axial ACCELERATION', 'frequencies': 1, 'distance_m': 1,
            'mesh': {'sha256': hashlib.sha256(mesh.read_bytes()).hexdigest()},
            'tag_areas_m2': {'2': 1.0},
            'solver_meta': {'source_motion': 'axial', 'balloon_layout': 'theta-major not equal-area sin(theta)'}}
    (directory / 'case.json').write_text(json.dumps(case))
    np.savez(directory / 'fields.npz', freqs_hz=np.array([100.]), channel_tags=np.array([2]),
             balloon_dirs=dirs, balloon_pressure=np.ones((1, 1, 12), dtype=np.complex64),
             impedance=np.array([[[impedance]]], dtype=np.complex128))


def test_main_is_diagnostic_only_and_exits_zero(tmp_path, capsys):
    """Available cases audit as diagnostic_only; main exits 0 with no verdict or gate."""
    import json
    from hornlab_search.system.installed_work_audit import audit_case, main
    _write_flat_sphere_case(tmp_path, 1.5 + 0.75j)
    result = audit_case(tmp_path)
    assert result['status'] == 'diagnostic_only'
    assert 'verdict' not in result and 'pass' not in result
    assert main([str(tmp_path)]) == 0
    payload = json.loads(capsys.readouterr().out)
    assert payload['diagnostic_only'] is True and payload['count'] == 1
    assert payload['cases'][0]['status'] == 'diagnostic_only'


def test_sign_inversion_surfaces_negative_eigenvalue_and_large_discrepancy(tmp_path):
    """A deliberate sign flip stays visible as a negative minimum and a doubled ratio."""
    from hornlab_search.constants import RHO_AIR, C_AIR
    from hornlab_search.system.installed_work_audit import audit_case
    # Constant unit sphere pressure, flat unit-area source: Re(zv) = omega*Im(z),
    # so Im(z) = omega*4*pi*r^2/(rho*c) makes the provisional surface equal the
    # radiation Gram at r = 1 m. Only the imaginary part drives the surface, and
    # negating z negates the surface while leaving the Gram fixed.
    omega = 2 * np.pi * 100.
    impedance = 0.5 + 1j * omega * 4 * np.pi / (RHO_AIR * C_AIR)
    _write_flat_sphere_case(tmp_path, impedance)
    upright = audit_case(tmp_path)
    assert upright['minimum_surface_eigenvalue'][0] > 0
    assert upright['radiation_relative_discrepancy'][0] < 1e-9
    _write_flat_sphere_case(tmp_path, -impedance)
    flipped = audit_case(tmp_path)
    assert flipped['minimum_surface_eigenvalue'][0] < 0
    assert flipped['radiation_relative_discrepancy'][0] == pytest.approx(2., rel=1e-6)


def test_v2_cohort_manifest_is_pinned():
    """The pinned 49-case cohort matches the tracked v2 manifest exactly.

    Data independent: reads only the tracked ``cases_v2`` manifest and never
    ``system_runs`` (gitignored, absent in CI and on a clean clone). The numeric
    reproduction needs the stored cases and is gated by ``requires_local_path``
    below.
    """
    import json
    from pathlib import Path
    from hornlab_search.system.installed_work_audit import (
        V2_EXCLUDED_REPEAT, V2_NON_REPEAT_COHORT, V2_NON_REPEAT_EPW6, V2_NON_REPEAT_EPW8)
    manifest = (Path(__file__).resolve().parents[2]
                / 'docs/evidence/campaign_rev6_2026-12-12/speaker/cases_v2')
    entries = [json.loads(p.read_text(encoding='utf-8')) for p in sorted(manifest.glob('*.json'))]
    assert len(entries) == 50
    by_cohort = {}
    for entry in entries:
        by_cohort.setdefault(entry['cohort'], []).append(entry)
    assert sorted(by_cohort) == ['EPW6', 'EPW8', 'REPEAT']
    assert (len(by_cohort['EPW6']), len(by_cohort['EPW8']), len(by_cohort['REPEAT'])) == (22, 27, 1)
    assert {entry['score_id'] for entry in entries} == {'speaker_l_spk_v2'}
    # Order the manifest entries explicitly: Path sorting is case-folded on
    # Windows and case-sensitive on POSIX, so the pin is compared as a multiset.
    epw6 = tuple(sorted((entry['case'] for entry in by_cohort['EPW6']), key=str))
    epw8 = tuple(sorted((entry['case'] for entry in by_cohort['EPW8']), key=str))
    assert len(epw6) == len(set(epw6)) == 22 and len(epw8) == len(set(epw8)) == 27
    assert tuple(sorted(V2_NON_REPEAT_EPW6, key=str)) == epw6
    assert tuple(sorted(V2_NON_REPEAT_EPW8, key=str)) == epw8
    assert sorted(V2_NON_REPEAT_COHORT, key=str) == sorted(epw6 + epw8, key=str)
    assert len(V2_NON_REPEAT_COHORT) == len(set(V2_NON_REPEAT_COHORT)) == 49
    repeat, = by_cohort['REPEAT']
    assert (repeat['case'],) == V2_EXCLUDED_REPEAT
    assert repeat['case'] not in V2_NON_REPEAT_COHORT
    # The excluded repeat re-solves exactly one cohort member (same case name).
    twins = [entry for entry in by_cohort['EPW6'] + by_cohort['EPW8']
             if entry['case_name'] == repeat['case_name']]
    assert len(twins) == 1


@requires_local_path("system_runs/two_way_library", "system_runs/campaign_home_2026-12-11_epw8",
                     "system_runs/home_next_2026-12-09_epw8")
def test_v2_non_repeat_cohort_reproduces_section10_counts():
    """The pinned 49-case cohort reproduces 2,499 matrices and 305 negative minima.

    The plan's section 10 figures are not a whole-tree value. On 2026-12-14 an
    unfiltered audit of ``system_runs`` covers 64 solved stored cases, 3,264
    matrices and 401 negative minima (median Frobenius discrepancy 9.652 %,
    p95 16.099 %; projected-area 0.883 %, p95 2.745 %). Only the non-repeat v2
    choice set pinned in ``V2_NON_REPEAT_COHORT`` reproduces 49/2,499/305, so a
    whole-tree number must never be read as the section 10 cohort.
    """
    import json
    from pathlib import Path
    from hornlab_search.system.installed_work_audit import (
        V2_EXCLUDED_REPEAT, V2_NON_REPEAT_EPW6, V2_NON_REPEAT_EPW8, audit_case, cohort_paths)
    root = Path(__file__).resolve().parents[2]
    assert (len(V2_NON_REPEAT_EPW6), len(V2_NON_REPEAT_EPW8)) == (22, 27)
    cohort = cohort_paths(root, 'v2')
    assert len(cohort) == 49 and len(set(cohort)) == 49
    missing = [str(p) for p in cohort if not (p / 'case.json').is_file()]
    assert not missing, missing
    # The excluded repeat re-solves a cohort member: same design, box and pose.
    repeat = json.loads((root / V2_EXCLUDED_REPEAT[0] / 'case.json').read_text(encoding='utf-8'))
    assert repeat['status'] == 'solved'
    stored = [json.loads((p / 'case.json').read_text(encoding='utf-8')) for p in cohort]
    identity = lambda m: (m['design_hash'], m['box'], m.get('pose_offset_mm'))
    twins = [p for p, meta in zip(cohort, stored) if identity(meta) == identity(repeat)]
    assert len(twins) == 1
    results = [audit_case(path) for path in cohort]
    assert all(r['status'] == 'diagnostic_only' for r in results)
    assert sum(len(r['frequencies_hz']) for r in results) == 2499
    assert all(len(r['frequencies_hz']) == 51 for r in results)
    per_frequency = {}
    for r in results:
        for frequency, value in zip(r['frequencies_hz'], r['minimum_surface_eigenvalue']):
            if value < 0:
                key = round(frequency, 3)
                per_frequency[key] = per_frequency.get(key, 0) + 1
    assert per_frequency == {39.685: 49, 50.0: 49, 62.996: 49, 79.37: 49, 100.0: 49, 125.992: 47, 158.74: 13}
    assert sum(per_frequency.values()) == 305
    assert not [f for f in per_frequency if 600 <= f <= 1600]
    discrepancy = [x for r in results for x in r['radiation_relative_discrepancy']]
    projected = [x for r in results for x in r['projection_radiation_relative_discrepancy']]
    assert len(discrepancy) == len(projected) == 2499
    assert round(100 * float(np.median(discrepancy)), 2) == 9.63
    assert round(100 * float(np.percentile(discrepancy, 95)), 2) == 16.10
    assert round(100 * float(np.median(projected)), 2) == 0.88
    assert round(100 * float(np.percentile(projected, 95)), 2) == 2.74
    # Gram condition peaks at 4.34e6 against 162.14 for the provisional work matrix,
    # matching the section 10 comparison. Neither is a BEM system condition.
    gram_condition = max(x for r in results for x in r['radiation_condition'] if x is not None)
    work_condition = max(x for r in results for x in r['raw_work_condition'] if x is not None)
    assert gram_condition == pytest.approx(4339678.364914147, rel=1e-6)
    assert work_condition == pytest.approx(162.14476596824895, rel=1e-6)
