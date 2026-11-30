"""Local-only 3D field research viewer. No BEM re-solve or production GUI edits."""
from __future__ import annotations
import argparse
from collections import OrderedDict
from http.server import BaseHTTPRequestHandler, HTTPServer
import hashlib
import importlib.metadata
import json
from pathlib import Path
from urllib.parse import urlparse, parse_qs
import os
import time
import tempfile

for name in ("OMP_NUM_THREADS", "OPENBLAS_NUM_THREADS", "MKL_NUM_THREADS", "NUMBA_NUM_THREADS"):
    os.environ[name] = "1"

import numpy as np
from acoustic_field_preview import load_trace, expand, section, plane_mask, original_check
from acoustic_field_clearance import clearance_mask
from hornlab_search.solve.traces import field_from_traces

HERE = Path(__file__).resolve().parent
SCHEMA = "field-3d-v2"


def basis(angle_deg):
    a = np.deg2rad(angle_deg)
    c, s = np.cos(a), np.sin(a)
    return np.array([[c, s, 0], [-s, c, 0], [0, 0, 1]])


def sample_rotated(t, v, f, angle, freq, n, offset, clearance, zlim, side):
    b = basis(angle)
    seg = section(v @ b.T, f, 0, offset)
    z = np.linspace(*zlim, n)
    lat = np.linspace(-side, side, n)
    zz, ll = np.meshgrid(z, lat)
    valid = plane_mask(np.column_stack([zz.ravel(), ll.ravel()]), seg, clearance)
    local = np.column_stack([ll.ravel(), np.full(zz.size, offset), zz.ravel()])
    world = local @ b
    valid &= clearance_mask(world, v, f, clearance)
    q = np.zeros(zz.size, dtype=complex)
    if not valid.any():
        raise ValueError("No valid points in plane")
    q[valid] = field_from_traces(t, world[valid], np.array([freq]))[0]
    if not np.isfinite(q[valid]).all():
        raise ValueError("Nonfinite pressure")
    return dict(angle=angle, frequency=freq, z=z.tolist(), lateral=lat.tolist(),
                offset=offset, section=seg.tolist(), valid=valid.tolist(),
                re=q.real.tolist(), im=q.imag.tolist())


def sha(path):
    return hashlib.sha256(Path(path).read_bytes()).hexdigest()


def digest(data):
    return hashlib.sha256(json.dumps(data, sort_keys=True, allow_nan=False).encode()).hexdigest()


def atomic_json(path, data):
    fd, name = tempfile.mkstemp(dir=path.parent, suffix=".tmp")
    try:
        with os.fdopen(fd, "w", encoding="utf-8") as f:
            json.dump(data, f, allow_nan=False, separators=(",", ":"))
        os.replace(name, path)
    finally:
        Path(name).unlink(missing_ok=True)


class Viewer:
    def __init__(self, args):
        self.args = args
        self.t, self.v0, self.f0 = load_trace(args.trace, args.mesh)
        self.v, self.f, _ = expand(self.v0, self.f0, self.t["pressure"][0], self.t["symmetry_plane"])
        self.freqs = self.t["freqs_hz"].tolist()
        span = max(float(np.ptp(self.v[:, 2])), float(np.max(np.ptp(self.v[:, :2], axis=0))))
        z0, z1 = float(self.v[:,2].min()), float(self.v[:,2].max())
        self.presets = {
            "horn": dict(zlim=[z0-.15*span,z1+.35*span],side=.65*span),
            "near": dict(zlim=[z0-.25*span,z1+1.1*span],side=.85*span),
            "extended": dict(zlim=[z0-.35*span,z1+args.forward*span],side=.9*span),
        }
        self.offset = args.offset_mm/1000
        self.clearance = args.clearance_mm/1000
        self.parity = {}
        self.cache = OrderedDict()
        self.surface_cache = {}
        self.cache_dir = args.cache_dir
        self.cache_dir.mkdir(parents=True, exist_ok=True)
        response = Path(self.t["mesh_path"]).parent/"response.npz"
        self.identity = digest(dict(schema=SCHEMA, trace=sha(args.trace),
            mesh=sha(self.t["mesh_path"]), response=sha(response),
            code=[sha(HERE/x) for x in ("acoustic_field_3d.py","acoustic_field_clearance.py","acoustic_field_preview.py")],
            evaluator=sha(Path(field_from_traces.__code__.co_filename)),
            versions={x:importlib.metadata.version(x) for x in ("hornlab-bempp-bem","bempp-cl","numpy","scipy")}))
        self.cache_dir = self.cache_dir / self.identity
        self.cache_dir.mkdir(exist_ok=True)

    def surface(self, freq):
        if freq not in self.freqs:
            raise ValueError("Unsolved frequency")
        if freq not in self.surface_cache:
            j = self.freqs.index(freq)
            _, _, p = expand(self.v0, self.f0, self.t["pressure"][j], self.t["symmetry_plane"])
            self.surface_cache[freq] = dict(re=p.real.tolist(), im=p.imag.tolist(),
                                            max_pa=float(np.abs(p).max()))
        return self.surface_cache[freq]

    def metadata(self):
        from matplotlib import colormaps
        palettes = {k: np.round(colormaps[n](np.linspace(0, 1, 256))[:, :3]*255).astype(int).tolist()
                    for k,n in (("seq","viridis"), ("div","RdBu_r"), ("legacy","jet"))}
        return dict(name=self.args.trace.stem, vertices=self.v.ravel().tolist(),
                    faces=self.f.ravel().tolist(), frequencies=self.freqs,
                    initial=min(self.freqs, key=lambda f:abs(f-self.args.frequency)),
                    presets=self.presets, offset=self.offset,
                    clearance_mm=self.args.clearance_mm, samples=self.args.samples,
                    sample_options=sorted(set([41,61,101,151,self.args.samples])), palettes=palettes,
                    cache_identity=self.identity[:12])

    def field(self, angle, freq, preset="extended", samples=None, offset_mm=None):
        n = self.args.samples if samples is None else samples
        off = self.offset if offset_mm is None else offset_mm/1000
        if (not np.isfinite(angle) or not 0 <= angle <= 360 or freq not in self.freqs
                or preset not in self.presets or not 21 <= n <= 151
                or not np.isfinite(off) or abs(off) > .2 or off == 0):
            raise ValueError("Invalid plane settings or unsolved frequency")
        angle = round(angle % 360, 3)
        spec = self.presets[preset]
        key = digest(dict(angle=angle,freq=freq,n=n,offset=off,clearance=self.clearance,
                          zlim=spec["zlim"],side=spec["side"]))
        path = self.cache_dir / (key+".json")
        start = time.perf_counter()
        q = self.cache.get(key)
        origin = "memory"
        if q is None and path.is_file():
            try:
                q = json.loads(path.read_text(encoding="utf-8"))
                if q["key"] != key or len(q["re"]) != n*n or len(q["valid"]) != n*n:
                    raise ValueError("Cache mismatch")
                origin = "disk"
            except (OSError,ValueError,KeyError,TypeError):
                q = None
        if q is None:
            if freq not in self.parity:
                self.parity[freq] = original_check(self.t, freq)
            q = sample_rotated(self.t,self.v,self.f,angle,freq,n,off,self.clearance,
                               spec["zlim"],spec["side"])
            q.update(parity=self.parity[freq], key=key, compute_s=time.perf_counter()-start)
            atomic_json(path,q)
            origin = "computed"
        self.cache[key] = q
        self.cache.move_to_end(key)
        if len(self.cache)>24:
            self.cache.popitem(last=False)
        out = dict(q,source=origin,elapsed_s=time.perf_counter()-start)
        print(f"{origin}: {angle:g} deg, {freq:g} Hz, {preset}, {n} samples, {out['elapsed_s']:.3f}s",flush=True)
        return out


def make_handler(viewer):
    class Handler(BaseHTTPRequestHandler):
        def send_bytes(self, data, content_type, status=200):
            self.send_response(status)
            self.send_header("Content-Type", content_type)
            self.send_header("Content-Length", str(len(data)))
            self.send_header("Cache-Control", "no-store")
            self.end_headers()
            self.wfile.write(data)

        def send_json(self, data, status=200):
            self.send_bytes(json.dumps(data, allow_nan=False).encode(), "application/json", status)

        def do_GET(self):
            u = urlparse(self.path)
            try:
                if u.path == "/":
                    self.send_bytes((HERE/"acoustic_field_3d.html").read_bytes(), "text/html; charset=utf-8")
                elif u.path == "/api/meta":
                    self.send_json(viewer.metadata())
                elif u.path == "/api/surface":
                    q = parse_qs(u.query)
                    self.send_json(viewer.surface(float(q["frequency"][0])))
                elif u.path == "/api/field":
                    q = parse_qs(u.query)
                    self.send_json(viewer.field(float(q["angle"][0]),float(q["frequency"][0]),
                        q.get("preset",["extended"])[0],
                        int(q["samples"][0]) if "samples" in q else None,
                        float(q["offset"][0]) if "offset" in q else None))
                elif u.path == "/favicon.ico":
                    self.send_bytes(b"", "image/x-icon", 404)
                else:
                    self.send_json({"error": "Not found"}, 404)
            except (BrokenPipeError, ConnectionResetError):
                pass
            except Exception as e:
                print(f"Request refused: {e}", flush=True)
                self.send_json({"error": str(e)}, 400)
    return Handler


def main():
    p = argparse.ArgumentParser(description=__doc__)
    p.add_argument("trace", type=Path)
    p.add_argument("--mesh", type=Path)
    p.add_argument("--frequency", type=float, default=1849.28)
    p.add_argument("--samples", type=int, default=61)
    p.add_argument("--offset-mm", type=float, default=.123)
    p.add_argument("--clearance-mm", type=float, default=5)
    p.add_argument("--forward", type=float, default=2.5)
    p.add_argument("--port", type=int, default=8766)
    p.add_argument("--cache-dir", type=Path, default=HERE.parents[1]/"scratch"/"acoustic_field_cache_v2")
    a = p.parse_args()
    if not 21 <= a.samples <= 151 or a.offset_mm == 0 or a.clearance_mm <= 0 or not .5 <= a.forward <= 5:
        p.error("Invalid preview sampling, offset, clearance or extent")
    viewer = Viewer(a)
    print(f"Research viewer http://127.0.0.1:{a.port}/; Ctrl+C to stop", flush=True)
    with HTTPServer(("127.0.0.1", a.port), make_handler(viewer)) as srv:
        srv.serve_forever()


if __name__ == "__main__":
    main()
