"""Local GUI adapter for the archived acoustic field research viewer.

Numerical work lives in one persistent, CPU-only child, not in the main GUI.
The browser never selects arbitrary filesystem paths or talks to the child.
"""
from __future__ import annotations

import atexit
import json
import os
from pathlib import Path, PureWindowsPath
import re
import secrets
import subprocess
import sys
import tempfile
import threading
import time
from urllib.parse import urlencode
from urllib.request import Request, urlopen
from urllib.error import HTTPError

TRACE_ID = re.compile(r"(dataset|dataset_cpu):([0-9a-f]{12}(?:-[0-9]+)?\.npz)")
FAMILIES = ("dataset", "dataset_cpu")


def trace_path(root, trace_id):
    match = TRACE_ID.fullmatch(trace_id)
    if not match:
        raise ValueError("Invalid archived trace ID")
    directory = (Path(root)/match[1]/"traces").resolve()
    path = (directory/match[2]).resolve()
    if path.parent != directory or not path.is_file():
        raise FileNotFoundError("Archived trace not available")
    return path


def portable_mesh(saved_path, runs):
    """Resolve an archived absolute mesh path against the configured run tree.

    The caller still verifies the mesh coordinates, face order and response
    before use. No search by bare design hash, which can select a wrong tier.
    """
    saved=str(saved_path)
    parts=PureWindowsPath(saved).parts if "\\" in saved else Path(saved).parts
    positions=[i for i,p in enumerate(parts) if p.lower()=="runs"]
    if positions:
        suffix=parts[positions[-1]+1:]
        base=Path(runs).resolve()
        if suffix and all(p not in ("..",".","") for p in suffix):
            candidate=base.joinpath(*suffix).resolve()
            if base in candidate.parents and candidate.is_file():
                return candidate
    original=Path(saved)
    return original if original.is_file() else None


def catalog(root, runs=None, design=None):
    """Trace census; a direct design jump need not open every archive header."""
    if design is not None and not re.fullmatch(r"[0-9a-f]{12}",design):
        raise ValueError("Invalid design hash")
    rows = []
    for store in FAMILIES:
        base = Path(root)/store
        labels = {}
        index = base/"index.jsonl"
        if index.is_file():
            with index.open(encoding="utf-8") as f:
                for line in f:
                    try:
                        row = json.loads(line)
                        if not row.get("traces"):
                            continue
                        h = row["design_hash"]
                        if design and h!=design:
                            continue
                        labels.setdefault(h,set()).add((row.get("family") or "",row.get("mode") or ""))
                    except (ValueError,KeyError,TypeError):
                        continue
        for path in (base/"traces").glob((design+"*.npz") if design else "*.npz"):
            key = store+":"+path.name
            if not TRACE_ID.fullmatch(key):
                continue
            try:
                stat = path.stat()
            except OSError:
                continue
            h = path.stem.split("-")[0]
            if design and h!=design:
                continue
            options = labels.get(h,set())
            family,tier = next(iter(options)) if len(options)==1 else ("","")
            rows.append(dict(id=key,design=h,store=store,family=family,tier=tier,
                             modified=stat.st_mtime,bytes=stat.st_size))
    from .field_catalog import enrich
    missing=enrich(root, runs or Path(root)/"runs", rows)
    if design:
        missing=[r for r in missing if r["design"]==design]
    rows.sort(key=lambda r:(r["modified"],r["id"]),reverse=True)
    return {"traces":rows,"count":len(rows),"missing_favorites":missing,"note":"Scores from archived origin run only; rank within one run. Availability is a file check, not numerical validation."}


def viewer_html(root, trace_id):
    trace_path(root,trace_id)
    src = Path(root)/"tools"/"visualizations"/"acoustic_field_3d_v3.html"
    if not src.is_file():
        raise FileNotFoundError("Acoustic field viewer requires the HornFab source checkout")
    from urllib.parse import quote
    prefix = "/api/acoustic-fields/"+quote(trace_id,safe="")+"/"
    html = src.read_text(encoding="utf-8")
    for name in ("meta","field","surface"):
        html = html.replace("/api/"+name,prefix+name)
    html = html.replace('href="/gui-style.css"','href="/app.css"')
    # The iframe's first ResizeObserver pass has not run when setup() fits
    # the scene. Fit once after its real aspect ratio is known, not on every resize.
    html = html.replace('new ResizeObserver(()=>{let s=el(\'scene\');renderer.setSize(s.clientWidth,s.clientHeight);cam.aspect=s.clientWidth/s.clientHeight;cam.updateProjectionMatrix()}).observe(el(\'scene\'));camera(\'orbit\');',
        'let initialFit=true;new ResizeObserver(()=>{let s=el(\'scene\');if(!s.clientWidth||!s.clientHeight)return;renderer.setSize(s.clientWidth,s.clientHeight);cam.aspect=s.clientWidth/s.clientHeight;cam.updateProjectionMatrix();if(initialFit){initialFit=false;camera(surfMode()?"detail":"orbit")}}).observe(el(\'scene\'));camera(\'orbit\');')
    html = html.replace("new Option(n+' × '+n,n)", "new Option(n+' × '+n+(n===21?' · draft':n===31?' · preview':n===61?' · detail':''),n)")
    return html.encode("utf-8")


class FieldBridge:
    def __init__(self,root,runs=None):
        self.root=Path(root).resolve()
        self.runs=Path(runs or self.root/'runs').resolve()
        self.lock=threading.Lock()
        self.proc=None
        self.temp=None
        self.port=None
        self.token=None
        self.catalog_cache=None
        self.catalog_time=0
        self.catalog_lock=threading.Lock()
        self._registered=False

    def list(self, design=None):
        if design:
            return catalog(self.root,self.runs,design)
        now=time.monotonic()
        with self.catalog_lock:
            if self.catalog_cache is None or now-self.catalog_time>60:
                self.catalog_cache=catalog(self.root,self.runs)
                self.catalog_time=time.monotonic()
            return self.catalog_cache

    def _start(self):
        with self.lock:
            if self.proc is not None and self.proc.poll() is None and self.port:
                return self.port,self.token
            self._close_unlocked()
            if not (self.root/"tools"/"visualizations"/"acoustic_field_3d_v3.py").is_file():
                raise ValueError("Acoustic field worker requires the HornFab source checkout")
            self.temp=tempfile.TemporaryDirectory(prefix="hornfab-field-")
            ready=Path(self.temp.name)/"ready.json"
            self.token=secrets.token_urlsafe(32)
            env=dict(os.environ, HORNLAB_FIELD_TOKEN=self.token)
            for name in ("OMP_NUM_THREADS","OPENBLAS_NUM_THREADS","MKL_NUM_THREADS","NUMBA_NUM_THREADS"):
                env[name]="1"
            log=Path(self.temp.name)/"worker.log"
            with log.open("wb") as f:
                self.proc=subprocess.Popen([sys.executable,"-u","-m","hornlab_search.gui.field_worker",
                    "--root",str(self.root),"--runs",str(self.runs),"--ready",str(ready)],cwd=self.root,env=env,
                    stdin=subprocess.PIPE,stdout=f,stderr=subprocess.STDOUT)
            if not self._registered:
                atexit.register(self.close)
                self._registered=True
            end=time.monotonic()+30
            while time.monotonic()<end:
                if ready.is_file():
                    try:
                        self.port=int(json.loads(ready.read_text())["port"])
                        return self.port,self.token
                    except (ValueError,KeyError,OSError):
                        pass
                if self.proc.poll() is not None:
                    raise ValueError("Field worker failed: "+log.read_text(errors="replace")[-1200:])
                time.sleep(.05)
            self._close_unlocked()
            raise ValueError("Field worker did not start")

    def request(self,trace_id,kind,q):
        trace_path(self.root,trace_id)
        if kind not in ("meta","field","surface"):
            raise FileNotFoundError(kind)
        port,token=self._start()
        params={k:v for k,v in q.items() if k in ("angle","frequency","preset","samples","offset")}
        params["trace"]=[trace_id]
        url=f"http://127.0.0.1:{port}/{kind}?"+urlencode(params,doseq=True)
        req=Request(url,headers={"X-HornFab-Field":token})
        try:
            with urlopen(req,timeout=900) as r:
                return json.load(r)
        except HTTPError as e:
            try:
                message=json.load(e)["error"]
            except Exception:
                message=f"Field worker HTTP {e.code}"
            raise ValueError(message) from e

    def _close_unlocked(self):
        if self.proc is not None:
            if self.proc.stdin is not None:
                self.proc.stdin.close()
            if self.proc.poll() is None:
                try:
                    self.proc.wait(timeout=5)
                except subprocess.TimeoutExpired:
                    self.proc.terminate()
                    try:
                        self.proc.wait(timeout=5)
                    except subprocess.TimeoutExpired:
                        self.proc.kill()
                        self.proc.wait(timeout=5)
            self.proc=None
        if self.temp is not None:
            self.temp.cleanup()
            self.temp=None
        self.port=None

    def close(self):
        with self.lock:
            self._close_unlocked()
