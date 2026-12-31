"""3D check 1: does my use of the operators give the package's own answer, and does reciprocity hold?"""
import sys, time; from mesh3 import Horn; from solve3 import *
import hornlab_bempp_bem as bb
fm, fs = float(sys.argv[1]), [float(x) for x in sys.argv[2].split(',')]; h = Horn(); path = h.path(fm=fm); L = load_mesh(path, native_symmetry_plane='yz+xz'); g = L.grid
q = Quarter(np.asarray(g.vertices).T, np.asarray(g.elements).T, L.physical_tags); deg = np.arange(0, 91, 15.); P = far_points(deg); print('triangles', len(q.T), 'unknowns', q.c.active_dof_count, flush=True)
o = np.zeros(3); fr = bb.ObservationFrame(axis=np.array([0., 0, 1]), origin=o, u=np.array([1., 0, 0]), v=np.array([0., 1, 0]), mouth_center=o, source_center=o)
for f in fs:
    p = q.factor(f); a = q.at(P); t = time.time(); q.back(P); b = q.recip(); tb = time.time() - t
    cfg = bb.SolveConfig(formulation=bb.BIEFormulation('standard'), native_symmetry_plane='yz+xz', mesh_scale=1., velocity_sources={2: 1.}, air_density=RHO, assembly_backend='numba', precision='double', frame_override=fr, observation=bb.ObservationConfig(planes=['horizontal', 'vertical'], distance_m=10., angle_min_deg=0., angle_max_deg=90., angle_count=len(deg)))
    r = bb.solve_frequencies(path, [f], cfg); c = np.asarray(r.pressure_complex)[0].ravel(); cc = float(getattr(cfg, 'speed_of_sound', C))
    print(f"{f:6.0f} Hz  solve {q.sec:.1f} s, {len(P)} returned waves {tb:.1f} s | c {cc} | mine vs package {np.abs(a / c - 1).max():.1e} | reciprocity {np.abs(b / a - 1).max():.1e} (median {np.median(np.abs(b / a - 1)):.1e})", flush=True)
    print('   dB H', np.round(20 * np.log10(np.abs(a[:7] / a[0])), 1), 'V', np.round(20 * np.log10(np.abs(a[7:] / a[0])), 1))
