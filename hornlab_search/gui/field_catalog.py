"""Enrich trace catalog from exact archived mesh origin; never join scores by hash alone."""
from __future__ import annotations
from collections import defaultdict
from functools import lru_cache
import json
import math
from pathlib import Path, PureWindowsPath
import zipfile


def stamp(path):
    try:
        s=path.stat()
        return s.st_mtime_ns,s.st_size
    except OSError:
        return None


@lru_cache(maxsize=8192)
def trace_header(path, fingerprint):
    # Only the small NPZ members are decompressed; no pressure matrices.
    import numpy as np
    try:
        with np.load(path,allow_pickle=False) as z:
            mesh=str(z["mesh_path"])
            f=z["freqs_hz"]
            return mesh,[float(f.min()),float(f.max()),int(f.size)]
    except (OSError,ValueError,KeyError,TypeError,zipfile.BadZipFile):
        return None,None


def origin(saved, design):
    parts=PureWindowsPath(saved).parts if "\\" in saved else Path(saved).parts
    indices=[i for i,p in enumerate(parts) if p.lower()=="runs"]
    if not indices:
        return None
    suffix=parts[indices[-1]+1:]
    if len(suffix)<4 or tuple(suffix[-3:-1])!=("designs",design):
        return None
    if any(p in ("..",".","") for p in suffix):
        return None
    return "/".join(suffix[:-3])


@lru_cache(maxsize=512)
def run_info(directory, config_stamp, search_stamp, run_stamp):
    from . import data as D
    d=Path(directory)
    cfg=D._config(d)
    rows=D.read_ndjson(d/"search.ndjson")
    brief=cfg.get("brief") or {}
    if not isinstance(brief,dict):
        brief={}
    generator=cfg.get("generator") or {}
    if not isinstance(generator,dict):
        generator={}
    shape=generator.get("rows") or {}
    if not isinstance(shape,dict):
        shape={}
    version=D.run_objective_version(d,rows)
    valid=[r for r in rows if r.get("ok") and isinstance(r.get("objective"),(int,float))
           and math.isfinite(r["objective"])]
    best=min(valid,key=lambda r:r["objective"],default={}).get("design_hash")
    by_hash=defaultdict(list)
    for r in valid:
        by_hash[r.get("design_hash")].append(r)
    out={}
    for h,matches in by_hash.items():
        # Refuse ambiguous stored scores, even in the same run.
        scores={(r.get("key"),r["objective"]) for r in matches}
        if len(scores)!=1:
            continue
        r=matches[0]
        out[h]={"score":r["objective"],"eval_no":r.get("n"),"dims":D.horn_dims(r),
                "best":h==best,"tier":r.get("mode"),"family":r.get("family"),
                "dofs":r.get("n_dof")}
    return dict(name=cfg.get("name") or d.name,brief=brief.get("name"),
                generator=generator.get("name"),typology=shape.get("type") or generator.get("name"),
                objective_version=version),out


def enrich(root,runs,rows):
    from .favorites import load_favorites
    from .field_bridge import portable_mesh
    favs=load_favorites(root)
    by_fav={f.get("id"):f for f in favs["favorites"]}
    runs=Path(runs).resolve()
    for row in rows:
        fid=favs["by_hash"].get(row["design"])
        fav=by_fav.get(fid,{})
        row.update(favorite=fid,favorite_title=fav.get("title"),favorite_note=fav.get("owner_note"))
        path=Path(root)/row["store"]/"traces"/row["id"].split(":",1)[1]
        saved,freq=trace_header(str(path),stamp(path))
        if not saved:
            row["availability"]="unreadable trace header"
            continue
        row["frequency_range"]=freq
        mesh=portable_mesh(saved,runs)
        row["availability"]="mesh and response present" if mesh and (mesh.parent/"response.npz").is_file() else "mesh or response missing"
        rid=origin(saved,row["design"])
        if rid is None:
            continue
        d=(runs/rid).resolve()
        if runs not in d.parents:
            continue
        from .data import _run_id
        row["run_id"]=_run_id(runs,d)
        row["favorite_run"]=favs["by_run"].get(d.name,[]) if "/" not in rid else []
        if not (d/"search.ndjson").is_file():
            continue
        info,designs=run_info(str(d),stamp(d/"config.yaml"),stamp(d/"search.ndjson"),stamp(d/"run.json"))
        row.update(info)
        if row["design"] in designs:
            row.update({k:v for k,v in designs[row["design"]].items() if v is not None})
            row["score_source"]="archived origin run / search.ndjson"
    missing=[]
    known={r["design"] for r in rows}
    for f in favs["favorites"]:
        h=str(f.get("design_hash") or "")
        if f.get("status","active")=="active" and h not in known:
            refs=f.get("runs") or {}
            run_ids=[str(v["run_dir"]).replace("\\","/").removeprefix("runs/").replace("/","~") for v in refs.values() if isinstance(v,dict) and v.get("run_dir")]
            missing.append(dict(design=h,favorite=f.get("id"),favorite_title=f.get("title"),family=f.get("family"),run_ids=run_ids,availability="No saved boundary trace"))
    return missing
