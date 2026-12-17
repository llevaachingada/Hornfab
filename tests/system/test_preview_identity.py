import json
import hashlib
import numpy as np
import pytest

from hornlab_search.solve import cache
from hornlab_search.system import preview_identity as I
from hornlab_search.types import Response


def make_asset(tmp_path):
    run = tmp_path / 'nested' / 'run'
    d = run / 'designs' / 'abcdef123456'
    d.mkdir(parents=True)
    a = np.array([-90., 0., 90.])
    cache.save_response(d / 'response.npz', Response(freqs_hz=np.array([500., 1000.]),
        h_angles_deg=a, v_angles_deg=a, spl_h_db=np.ones((2, 3)),
        spl_v_db=np.ones((2, 3)), balloon_dirs=None, spl_balloon_db=None, z_throat=None, backend='test', n_dof=1, meta={}))
    (d / 'status.json').write_text(json.dumps({'ok': True, 'key': 'abcdef123456-123456789abc-abcdefabcdef'}))
    (d / 'design.json').write_text('{"family":"fixture"}')
    (run / 'run.json').write_text('{"family":"fixture"}')
    return run, d


def physical(case):
    values = {k: {'declared': k} for k in I._REQUIRED_PHYSICS}
    values['fields_sha256'] = hashlib.sha256((case / 'fields.npz').read_bytes()).hexdigest()
    return values


def make_case(tmp_path):
    case = tmp_path / 'case'
    case.mkdir()
    manifest = {'status':'solved', 'mesh':{'triangles': 2, 'sha256': hashlib.sha256(b'mesh').hexdigest()}, 'drive':'unit acceleration',
        'solver_meta': {'angle_convention':'horizontal and vertical',
                        'balloon_layout':'theta-major not equal-area sin(theta)'},
        'frame_origin_m':[0,0,0], 'distance_m':10, 'frequencies':2}
    (case / 'case.json').write_text(json.dumps(manifest))
    (case / 'mesh.msh').write_bytes(b'mesh')
    dirs = np.repeat(np.array([[0,0,1], [1,0,0], [0,0,-1]], dtype=float), 3, axis=0)
    np.savez(case / 'fields.npz', freqs_hz=np.array([500.,1000.]),
        angles_deg=np.array([-90.,0.,90.]), channel_tags=np.array([2,3]),
        pressure=np.ones((2,2,2,3), dtype=complex), balloon_dirs=dirs,
        balloon_pressure=np.ones((2,2,9), dtype=complex), impedance=np.ones((2,2,2), dtype=complex))
    return case


def test_nested_exact_lookup_digest_mutation_and_stale(tmp_path):
    run, d = make_asset(tmp_path)
    asset = I.exact_asset(tmp_path, 'nested/run', d.name)
    assert I.exact_asset(tmp_path, 'nested/run', d.name, asset.asset_id) == asset
    before = I.observation_digest(asset)
    (d / 'design.json').write_text('{"family":"changed"}')
    assert I.observation_digest(asset) != before
    (d / 'status.json').write_text('{"ok":false}')
    with pytest.raises(ValueError, match='stale|unusable'):
        I.exact_asset(tmp_path, 'nested/run', d.name)
    with pytest.raises(ValueError):
        I.observation_digest(asset)


def test_exact_lookup_rejects_traversal_and_identity_mismatch(tmp_path):
    run, d = make_asset(tmp_path)
    for bad in ('../nested/run', '/nested/run', 'nested/../run', 'nested\\run'):
        with pytest.raises(ValueError):
            I.exact_asset(tmp_path, bad, d.name)
    with pytest.raises(ValueError, match='asset identity'):
        I.exact_asset(tmp_path, 'nested/run', d.name, 'wrong')
    with pytest.raises(ValueError):
        I.exact_asset(tmp_path, 'nested/run', '../x')


def test_digest_lossless_and_finite():
    assert I.digest({'a':1, 'b':[2.0]}) == I.digest({'b':[2.0], 'a':1})
    assert I.digest({'x':1.000000000001}) != I.digest({'x':1.000000000002})
    for bad in ({'x':float('nan')}, {'x':float('inf')}, {1:'x'}, {'x':(1,2)}):
        with pytest.raises(ValueError):
            I.digest(bad)


def test_installed_key_requires_proof_and_binds_all_bytes(tmp_path):
    case = make_case(tmp_path)
    p = physical(case)
    key = I.verified_installed_key(case, p)
    assert key == I.verified_installed_key(case, p)
    changed = physical(case); changed['solver'] = {'declared':'different'}
    assert key != I.verified_installed_key(case, changed)
    (case / 'mesh.msh').write_bytes(b'changed mesh')
    with pytest.raises(ValueError, match='mesh sha256'):
        I.verified_installed_key(case, p)
    del p['basis']
    with pytest.raises(ValueError, match='discriminants'):
        I.verified_installed_key(case, p)
    (case / 'fields.npz').unlink()
    with pytest.raises(ValueError, match='required'):
        I.verified_installed_key(case, {**p, 'basis': {'declared':'basis'}})


def test_exact_lookup_refuses_symlink_escape(tmp_path, monkeypatch):
    from pathlib import Path
    root = tmp_path / "root"
    root.mkdir()
    outside = tmp_path / "outside"
    outside.mkdir()
    real_resolve = Path.resolve
    def resolve_with_link(self, *args, **kwargs):
        if self == root / "escape":
            return outside
        return real_resolve(self, *args, **kwargs)
    monkeypatch.setattr(Path, "resolve", resolve_with_link)
    with pytest.raises(ValueError, match="escapes"):
        I.exact_asset(root, "escape", "abcdef123456")


def test_installed_case_requires_solved_and_complete_manifest(tmp_path):
    case = make_case(tmp_path)
    data = json.loads((case / "case.json").read_text())
    data["status"] = "built"
    (case / "case.json").write_text(json.dumps(data))
    with pytest.raises(ValueError, match="not solved"):
        I.verified_installed_key(case, physical(case))
    data["status"] = "solved"
    del data["solver_meta"]
    (case / "case.json").write_text(json.dumps(data))
    with pytest.raises(ValueError, match="solver_meta"):
        I.verified_installed_key(case, physical(case))


def test_installed_refuses_field_hash_or_basis_corruption(tmp_path):
    case = make_case(tmp_path)
    inputs = physical(case)
    wrong = dict(inputs, fields_sha256='0' * 64)
    with pytest.raises(ValueError, match='fields sha256 mismatch'):
        I.verified_installed_key(case, wrong)
    del wrong['fields_sha256']
    with pytest.raises(ValueError, match='independent fields_sha256'):
        I.verified_installed_key(case, wrong)
    with np.load(case / 'fields.npz') as data:
        arrays = {k: data[k] for k in data.files}
    arrays['impedance'] = np.ones((2, 2, 1), dtype=complex)
    np.savez(case / 'fields.npz', **arrays)
    with pytest.raises(ValueError, match='shape'):
        I.verified_installed_key(case, physical(case))


def test_installed_refuses_fractional_or_duplicate_tags(tmp_path):
    case = make_case(tmp_path)
    with np.load(case / 'fields.npz') as data:
        arrays = {k: data[k] for k in data.files}
    for tags in (np.array([2.1, 3.]), np.array([2, 2])):
        arrays['channel_tags'] = tags
        np.savez(case / 'fields.npz', **arrays)
        with pytest.raises(ValueError, match='channel tags'):
            I.verified_installed_key(case, physical(case))


def test_installed_detects_changed_file_during_validation(tmp_path, monkeypatch):
    case = make_case(tmp_path)
    inputs = physical(case)
    original = I._files_digest
    calls = 0
    def changed(root, paths):
        nonlocal calls
        calls += 1
        if calls == 2:
            (case / 'mesh.msh').write_bytes(b'concurrent edit')
        return original(root, paths)
    monkeypatch.setattr(I, '_files_digest', changed)
    with pytest.raises(ValueError, match='changed while being read'):
        I.verified_installed_key(case, inputs)
