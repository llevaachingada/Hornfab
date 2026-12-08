"""DI5 development core: exact-plan admission, CPU config checks, manifest-last publication.

No launch path. A geometry-only DI4 result may be inspected/materialized in scratch,
but is published only when every arm is admitted and passes a CPU mesh dry-run.
"""
from copy import deepcopy
from datetime import datetime, timezone
import hashlib
import json
import os
from pathlib import Path
import re
import subprocess
import sys
import tempfile
import uuid

import yaml

from ..design_intelligence import contracts as C, refs, service
from ..design_intelligence import geometry_preview as GP
from ..design.space import DesignSpace
from ..config import load_config, load_brief
from ..search.campaign_size_policy import require_new_campaign

V2 = "horn_explorer_launchpad_v2"
_SAFE = re.compile(r"[A-Za-z0-9_.-]+\Z")


def _sha(data):
    return hashlib.sha256(data).hexdigest()


def _json(data):
    return json.dumps(data, indent=2, sort_keys=True, allow_nan=False).encode("utf-8")


def _goal_request(goal):
    if goal.get("kind") == "historical_brief":
        return "historical", {}
    kind = goal.get("kind")
    if kind not in ("selection", "explicit"):
        raise C.DIError("stale_plan", "unsupported goal identity")
    params = {}
    lo, hi = goal["band_hz"]
    params.update(band_lo=lo, band_hi=hi)
    for plane in ("h", "v"):
        anchors = goal["coverage"]["plane_"+plane]["anchors"]
        if anchors:
            params[plane+"_lo"], params[plane+"_hi"] = anchors[0][2:4]
    # The default display basis is not necessarily an explicit width override.
    params.update(refs.goal_options(goal))
    if goal.get("loading",{}).get("z_min") is not None:
        params["load_threshold"] = goal["loading"]["z_min"]
    for a,b in (("slope_target_db_per_dec","di_slope"),("slope_tolerance","di_slope_tol")):
        if goal.get("di",{}).get(a) is not None:
            params[b] = goal["di"][a]
    return kind, params


def _admit(root, snap, key, plan):
    """Self-rehashing an edited client plan is not authorization."""
    try:
        if C.make_plan(plan)["plan_digest"] != plan.get("plan_digest"):
            raise C.DIError("stale_plan", "plan digest does not match")
        obs = refs.observation_ref(snap, key)
        if C.canon(obs) != C.canon(plan["parent"]):
            raise C.DIError("stale_plan", "pinned parent differs")
        kind, params = _goal_request(plan["goal"])
        goal = refs.goal_ref(root, snap, obs, kind=kind, params=params)
        if C.canon(goal) != C.canon(plan["goal"]):
            raise C.DIError("stale_plan", "goal reconstruction differs")
        doses = [a["dose"] for a in plan["arms"] if a["role"] == "treatment"]
        remesh = any(a["role"] == "remesh_noise" for a in plan["arms"])
        defaults = plan["operator"].get("doses")
        fresh = service.plan(snap, root, obs, goal, plan["investigation"],
                             doses=None if doses == defaults else doses,
                             include_remesh_arm=remesh)
        if fresh["plan_digest"] != plan["plan_digest"]:
            raise C.DIError("stale_plan", "server regenerated a different plan")
        return obs, fresh
    except C.DIError as exc:
        if exc.code in ("stale_plan", "authority_not_computed"):
            raise
        raise C.DIError("stale_plan", f"current authority cannot reproduce the plan: {exc}") from exc
    except (KeyError, TypeError, ValueError) as exc:
        raise C.DIError("stale_plan", "malformed or unreconstructable plan") from exc


def _within(root, subdir):
    # Compare canonical paths on both sides; Windows may expand a short-name
    # or junction in the destination while the caller retains its spelling.
    root = Path(root).resolve(strict=True)
    destination = root / subdir
    path = destination.resolve()
    if root in path.parents:
        return path
    # Windows can retain the extended-length prefix when the directory appears
    # during resolve(). Accept only the alternate spelling of the same child.
    if os.name == "nt" and root in destination.parents and ".." not in destination.parts:
        plain = str(destination)
        if not plain.startswith(("\\\\?\\", "\\\\.\\")):
            extended = "\\\\?\\UNC\\" + plain[2:] if plain.startswith("\\\\") else "\\\\?\\" + plain
            if path == Path(extended):
                return destination
    raise C.DIError("path_outside_root", "experiment destination escapes repository")


def _approval(plan_digest, arms):
    h = hashlib.sha256(plan_digest.encode("ascii"))
    for arm in arms:
        for key in ("yaml", "brief_yaml"):
            data = arm[key].encode("utf-8")
            h.update(len(data).to_bytes(8,"big"))
            h.update(data)
    return h.hexdigest()


def _check_preview_identity(arm, preview, parent_hash, seen):
    """Bind the checked child to the declared arm, not just its preview call."""
    child = preview["child"]
    identity = child["design_hash"]
    role = arm["role"]
    if role == "same_route_control":
        if identity != parent_hash or arm.get("expected_design_hash") != parent_hash:
            raise C.DIError("stale_plan", "control does not reproduce the declared parent")
    else:
        if arm.get("params_change") != child["params_change"]:
            raise C.DIError("stale_plan", "preview changes differ from the declared treatment")
        declared = arm.get("design_hash")
        if declared not in (None, "unknown_until_DI4", identity):
            raise C.DIError("stale_plan", "preview child differs from the declared identity")
        if identity == parent_hash:
            raise C.DIError("unsupported_route", "treatment is not a changed child")
    if identity in seen:
        raise C.DIError("unsupported_route", "experiment arms resolve to the same design identity")
    seen.add(identity)


def _prepare(root, snap, obs, plan):
    """Internal, already-admitted plan only. Exact identities are independently replayed."""
    from .launchpad import SIZE5, DRAFT_DIR
    op = plan["operator"]["id"]
    if not op.startswith("knob:"):
        raise C.DIError("unsupported_route", "record edits/cross-family transfers are preview-only")
    if any(a["role"] == "remesh_noise" for a in plan["arms"]):
        raise C.DIError("unsupported_route", "no validated remesh-noise setup route; omit this optional arm explicitly")
    host = GP._parent(snap, root, obs)
    cfg = host["cfg"]
    if not isinstance(cfg.raw.get("brief"), dict):
        raise C.DIError("unsupported_route", "source has no embedded resolved brief")
    prefix = re.sub(r"[^A-Za-z0-9_.-]+","_",cfg.name)[:75] + "__exp_" + plan["plan_digest"][:12]
    if not _SAFE.fullmatch(prefix):
        raise C.DIError("bad_value", "unsafe experiment name")
    drafts = _within(root, DRAFT_DIR)
    drafts.mkdir(parents=True, exist_ok=True)
    arms = []
    notes = []
    seen = set()
    with tempfile.TemporaryDirectory(prefix="di5-", dir=drafts) as tmp:
        td = Path(tmp)
        for i, a in enumerate(plan["arms"]):
            role = a["role"]
            if role == "baseline_stored":
                continue
            if role not in ("same_route_control","treatment"):
                raise C.DIError("unsupported_route", f"unsupported arm role {role}")
            dose = 0 if role == "same_route_control" else a["dose"]
            if role == "treatment" and dose == 0:
                raise C.DIError("bad_value", "zero treatment is not a changed child")
            preview = GP.preview(snap,root,obs,op,dose)
            child, ccfg, value = GP._child(host,op.removeprefix("knob:"),dose)
            if child.hash() != preview["child"]["design_hash"]:
                raise C.DIError("stale_plan", "child preview identity differs")
            _check_preview_identity(a, preview, obs["design_hash"], seen)
            name = f"{prefix}__{role}{i}"
            raw = deepcopy(cfg.raw)
            raw["name"] = name
            raw["seed_params"] = deepcopy(ccfg.seed_params)
            raw["brief_file"] = name + ".brief.yaml"
            # The existing CLI run path evaluates one seed, not a search. Do not change
            # source bounds, objective, solver, grid or mounting to manufacture identity.
            if cfg.objective_version >= 11:
                env = dict(raw["brief"].get("envelope") or {})
                old = deepcopy(env)
                env.update(deepcopy(SIZE5))
                raw["brief"]["envelope"] = env
                if env != old and not notes:
                    notes.append("Size5 applied only to copied briefs; new scores are not historical score comparisons.")
            y = yaml.safe_dump(raw, sort_keys=False, allow_unicode=True)
            by = yaml.safe_dump(raw["brief"], sort_keys=False, allow_unicode=True)
            path = td/(name+".yaml"); bp = td/raw["brief_file"]
            path.write_bytes(y.encode("utf-8")); bp.write_bytes(by.encode("utf-8"))
            loaded = load_config(path)
            require_new_campaign(loaded)
            if DesignSpace.from_config(loaded).seed.hash() != child.hash():
                raise C.DIError("stale_plan", "materialized config changes the preview seed identity")
            lb = load_brief(bp)
            if any(lb.get(k) != raw["brief"].get(k) for k in ("target","weights","envelope")):
                raise C.DIError("stale_plan", "copied brief does not round-trip")
            arms.append({"index":i,"role":role,"dose":dose,"name":name,
                         "design_hash":child.hash(),"params_change":{} if dose==0 else preview["child"]["params_change"],
                         "yaml":y,"brief_yaml":by,"warnings":preview["warnings"],
                         "resolved_config_digest":_sha(C.canon(loaded.raw)),
                         "route":preview["route"],"checks":{"config_load":True,"seed_identity":True,
                                                             "size_policy":True,"brief_roundtrip":True}})
    if sum(a["role"]=="same_route_control" for a in arms)!=1 or not any(a["role"]=="treatment" for a in arms):
        raise C.DIError("bad_value","one control and at least one treatment are required")
    if plan.get("goal", {}).get("kind") in ("selection", "explicit"):
        notes.append("Configurations retain the source run's scoring brief. The selected diagnostic goal is not translated into a new objective (R4 mapping pending).")
    return {"prefix":prefix,"parent":obs,"plan_digest":plan["plan_digest"],
            "operator":plan["operator"],"plan":plan,"arms":arms,"notes":notes,
            "approval_digest":_approval(plan["plan_digest"],arms),
            "ready_to_save":all(a["route"]["mode"]=="changed_child_run" and a["route"]["supported"]
                                and not a["warnings"] for a in arms)}


def build_experiment(root, snap, key, plan):
    root = Path(root).resolve()
    obs, fresh = _admit(root,snap,key,plan)
    return _prepare(root,snap,obs,fresh)


def _bundle(d):
    """Only server-built bytes are accepted by this private publication helper."""
    files = {}
    now = datetime.now(timezone.utc).isoformat(timespec="seconds")
    manifest_name = d["prefix"]+".experiment.json"
    for a in d["arms"]:
        name=a["name"]; y=a["yaml"].encode("utf-8"); b=a["brief_yaml"].encode("utf-8")
        config=name+".yaml"; brief=name+".brief.yaml"
        side={"schema":V2,"config":"examples/explorer/"+config,"brief":"examples/explorer/"+brief,
              "parent_key":d["parent"]["key"],"parent_design_hash":d["parent"]["design_hash"],
              "generation":d["parent"]["generation"],"plan_digest":d["plan_digest"],
              "arm_role":a["role"],"arm_index":a["index"],"child_design_hash":a["design_hash"],
              "yaml_sha256":_sha(y),"brief_sha256":_sha(b),"operator":{"id":d["operator"]["id"],
                "version":d["operator"]["version"],"params_change":a["params_change"]},
              "created_utc":now,"manifest":manifest_name}
        # Sidecar first: even a process death after publishing the first file is discoverable.
        files[name+".explorer.json"]=_json(side); files[config]=y; files[brief]=b
    manifest={"schema":"horn_explorer_experiment_v1","plan_digest":d["plan_digest"],
              "approval_digest":d["approval_digest"],"parent":d["parent"],
              "files":{k:_sha(v) for k,v in files.items()},"created_utc":now}
    # Bind the future run to the canonical approved plan and resolved config,
    # without changing the v2 per-arm sidecar or config schema.
    if d.get("plan") is not None:
        if C.make_plan(d["plan"])["plan_digest"] != d["plan_digest"]:
            raise C.DIError("stale_plan","canonical plan differs from publication")
        manifest["plan"] = d["plan"]
        manifest["arm_records"] = [{"index":a["index"],"role":a["role"],"name":a["name"],
                                    "design_hash":a["design_hash"],
                                    "resolved_config_digest":a["resolved_config_digest"]} for a in d["arms"]]
    return files,manifest_name,_json(manifest)


def _publish(root, d):
    from .launchpad import OUT_DIR
    root = Path(root).resolve(strict=True)
    out = _within(root, OUT_DIR); out.mkdir(parents=True,exist_ok=True)
    files, manifest, body = _bundle(d)
    entries = {**files,manifest:body}
    if any(not _SAFE.fullmatch(k) or k in (".","..") for k in entries):
        raise C.DIError("path_outside_root","invalid publication name")
    staging = out/(".tmp-"+uuid.uuid4().hex)
    staging.mkdir()
    created=[]
    try:
        for name, data in entries.items():
            p=staging/name
            with p.open("xb") as f:
                f.write(data); f.flush(); os.fsync(f.fileno())
            if _sha(p.read_bytes()) != _sha(data):
                raise OSError("staging verification failed")
        # Atomic exclusive creation on the same filesystem. All writers for the same
        # plan contend on the same first sidecar; no overwrite or shared scratch name.
        for name in entries:
            target=out/name
            os.link(staging/name,target)
            created.append(target)
        return {"manifest":(out/manifest).relative_to(root).as_posix(),
                "files":[p.relative_to(root).as_posix() for p in created]}
    except Exception:
        for p in reversed(created):
            p.unlink()
        raise
    finally:
        for p in staging.iterdir():
            p.unlink()
        staging.rmdir()


def _mesh_dry_run(root, d):
    """``run --dry-run`` for every arm, from the exact bytes to be saved. No solver, no job.

    A child process per arm: gmsh needs a main thread and the GUI serves requests from workers.
    """
    from .launchpad import DRAFT_DIR
    package_root = str(Path(__file__).resolve().parents[2])
    env = {**os.environ, "PYTHONPATH": os.pathsep.join(filter(None, (package_root, os.environ.get("PYTHONPATH")))),
           "PYTHONIOENCODING": "utf-8"}
    drafts = _within(root, DRAFT_DIR)
    drafts.mkdir(parents=True, exist_ok=True)
    results = []
    with tempfile.TemporaryDirectory(prefix="di5-mesh-", dir=drafts) as tmp:
        for a in d["arms"]:
            path = Path(tmp)/(a["name"]+".yaml")
            path.write_bytes(a["yaml"].encode("utf-8"))
            (Path(tmp)/(a["name"]+".brief.yaml")).write_bytes(a["brief_yaml"].encode("utf-8"))
            try:
                done = subprocess.run([sys.executable, "-m", "hornlab_search.cli", "run", "--config", str(path), "--dry-run"],
                                      cwd=root, env=env, capture_output=True, text=True,
                                      encoding="utf-8", errors="replace", timeout=600)
            except subprocess.TimeoutExpired as exc:
                raise C.DIError("mesh_failed", f"{a['name']}: mesh dry-run exceeded 10 minutes") from exc
            lines = [x.strip() for x in (done.stdout+"\n"+done.stderr).splitlines() if x.strip()]
            if done.returncode != 0:
                raise C.DIError("mesh_failed", f"{a['name']}: {' | '.join(lines[-2:])[:400]}")
            results.append({"name": a["name"], "result": next((x for x in lines if x.startswith("dry-run OK")), "ok")})
    return results


def save_experiment(root, snap, key, plan, approve_digest):
    root=Path(root).resolve()
    d=build_experiment(root,snap,key,plan)
    if approve_digest != d["approval_digest"]:
        raise C.DIError("stale_plan","approval digest differs from rebuilt arm bytes")
    if not d["ready_to_save"]:
        raise C.DIError("unsupported_route","geometry-only previews are not admitted runnable arms")
    mesh = _mesh_dry_run(root,d)
    try:
        return {**_publish(root,d),"mesh_dry_run":mesh}
    except FileExistsError as exc:
        raise C.DIError("stale_plan","experiment output already exists or is incomplete; nothing overwritten") from exc


def inspect_set(root, side):
    """Verify a v2 sidecar's complete set without modifying any files."""
    try:
        name=side["manifest"]
        if not _SAFE.fullmatch(name) or not name.endswith(".experiment.json"):
            return "incomplete"
        from .launchpad import OUT_DIR
        out=_within(Path(root).resolve(),OUT_DIR)
        if (out/name).resolve().parent != out:
            return "incomplete"
        m=json.loads((out/name).read_text(encoding="utf-8"))
        if not isinstance(m, dict) or m.get("schema")!="horn_explorer_experiment_v1":
            return "incomplete"
        if (m["plan_digest"]!=side["plan_digest"]
                or not isinstance(m["files"], dict) or not m["files"]):
            return "incomplete"
        for k,h in m["files"].items():
            if not _SAFE.fullmatch(k) or (out/k).resolve().parent!=out or _sha((out/k).read_bytes())!=h:
                return "incomplete"
        cfg_name=Path(side["config"]).name
        brief_name=Path(side["brief"]).name
        side_name=Path(cfg_name).stem+".explorer.json"
        if (m["files"].get(cfg_name)!=side["yaml_sha256"]
                or m["files"].get(brief_name)!=side["brief_sha256"]
                or side_name not in m["files"]
                or json.loads((out/side_name).read_text(encoding="utf-8"))!=side):
            return "incomplete"
        # New sets retain the exact plan and ordered materialized arm identities.
        # Older fixture-only manifests remain structurally readable, not run-bound.
        if "plan" in m or "arm_records" in m:
            plan=m["plan"]
            if (C.make_plan(plan)["plan_digest"]!=m["plan_digest"]
                    or plan.get("plan_digest")!=m["plan_digest"]
                    or plan["parent"]!=m["parent"]):
                return "incomplete"
            arms=m["arm_records"]
            actual=[]
            expected=[(i,a["role"]) for i,a in enumerate(plan["arms"]) if a["role"]!="baseline_stored"]
            if [(a["index"],a["role"]) for a in arms]!=expected:
                return "incomplete"
            expected_files=set()
            for a in arms:
                n=a["name"]
                if not _SAFE.fullmatch(n) or n in (".",".."):
                    return "incomplete"
                y,b=n+".yaml",n+".brief.yaml"
                side_file=n+".explorer.json"
                arm_files={y,b,side_file}
                if expected_files & arm_files or not arm_files <= set(m["files"]):
                    return "incomplete"
                expected_files.update(arm_files)
                item=json.loads((out/side_file).read_text(encoding="utf-8"))
                if (item.get("schema")!=V2 or item.get("manifest")!=name
                    or item.get("plan_digest")!=m["plan_digest"]
                    or item.get("parent_key")!=m["parent"]["key"]
                    or item.get("parent_design_hash")!=m["parent"]["design_hash"]
                    or item.get("generation")!=m["parent"]["generation"]
                    or item.get("arm_role")!=a["role"] or item.get("arm_index")!=a["index"]
                    or item.get("child_design_hash")!=a["design_hash"]
                    or (a["role"]=="same_route_control" and a["design_hash"]!=m["parent"]["design_hash"])
                    or (item.get("operator") or {}).get("id")!=plan["operator"]["id"]
                    or (item.get("operator") or {}).get("version")!=plan["operator"]["version"]
                    or item.get("config")!="examples/explorer/"+y or item.get("brief")!="examples/explorer/"+b
                    or item.get("yaml_sha256")!=m["files"][y] or item.get("brief_sha256")!=m["files"][b]):
                    return "incomplete"
                actual.append({"yaml":(out/y).read_bytes().decode("utf-8"),"brief_yaml":(out/b).read_bytes().decode("utf-8")})
            if expected_files!=set(m["files"]) or _approval(m["plan_digest"],actual)!=m["approval_digest"]:
                return "incomplete"
        return "complete"
    except (OSError,ValueError,KeyError,TypeError,AttributeError):
        return "incomplete"



def recovery_inventory(root):
    """Read-only startup/recovery inspection; never delete an incomplete set."""
    from .launchpad import OUT_DIR
    out = _within(Path(root).resolve(), OUT_DIR)
    if not out.is_dir():
        return {"sets": [], "staging": []}
    groups = {}
    for path in sorted(out.glob("*.explorer.json")):
        try:
            if path.resolve().parent != out:
                raise ValueError("sidecar escapes experiment directory")
            side = json.loads(path.read_text(encoding="utf-8"))
            if not isinstance(side, dict):
                raise ValueError("sidecar must be an object")
        except (OSError, ValueError):
            # A truncated DI5 sidecar may still be recognizable by its versioned
            # name; do not invent a valid plan for it.
            if "__exp_" in path.name:
                groups[path.name] = {"manifest": None, "status": "incomplete", "sidecars": [path.name]}
            continue
        if side.get("schema") != V2:
            continue
        name = side.get("manifest") or path.name
        if not isinstance(name,str):
            name = path.name
        item = groups.setdefault(name, {"manifest": name, "status": "complete", "sidecars": []})
        item["sidecars"].append(path.name)
        if inspect_set(root, side) != "complete":
            item["status"] = "incomplete"
    # Also report a manifest with missing sidecars (no run/lineage lookup needed).
    for path in sorted(out.glob("*.experiment.json")):
        item = groups.setdefault(path.name, {"manifest": path.name, "status": "incomplete", "sidecars": []})
        try:
            if path.resolve().parent != out:
                raise ValueError("manifest escapes experiment directory")
            m = json.loads(path.read_text(encoding="utf-8"))
            if not isinstance(m, dict) or not isinstance(m.get("files"), dict):
                raise ValueError("manifest files must be an object")
            expected = {k for k in m["files"] if k.endswith(".explorer.json")}
            if not expected or expected != set(item["sidecars"]):
                item["status"] = "incomplete"
        except (OSError, ValueError, KeyError, TypeError):
            item["status"] = "incomplete"
    return {"sets": list(groups.values()),
            "staging": sorted(p.name for p in out.glob(".tmp-*") if p.is_dir())}


def bind_observed_arm(root, snap, row, cfg, side, run_record):
    """Read-only provenance, not a causal comparison or an admitted P1 pair.

    Match the actual effective run config and evaluated seed, not its path alone.
    A saved/changed/incomplete setup is never automatically an observed arm.
    """
    from ..search.rundir import config_sha
    try:
        root=Path(root).resolve()
        if inspect_set(root,side)!="complete":
            return {"status":"incomplete","reason":"experiment files or manifest did not verify"}
        if (root / side["config"]).resolve()!=Path(cfg).resolve():
            return {"status":"unbound","reason":"recorded config path differs from sidecar"}
        out=_within(root,Path("examples/explorer"))
        m=json.loads((out/side["manifest"]).read_text(encoding="utf-8"))
        if not m.get("plan") or not m.get("arm_records"):
            return {"status":"unbound","reason":"manifest lacks frozen plan and effective config identities"}
        arm=next((a for a in m["arm_records"] if a["index"]==side["arm_index"]),None)
        actual=run_record.get("config")
        if (arm is None or not isinstance(actual,dict)
                or run_record.get("config_sha")!=config_sha(actual)
                or _sha(C.canon(actual))!=arm["resolved_config_digest"]):
            return {"status":"unbound","reason":"run's effective configuration does not match approved arm"}
        if (run_record.get("status")!="finished" or (run_record.get("seed") or {}).get("design_hash")!=arm["design_hash"]
                or row.get("design_hash")!=arm["design_hash"] or row.get("tier")!=run_record.get("mode")):
            return {"status":"unbound","reason":"finished evaluated seed identity or fidelity differs"}
        parent=m["parent"]
        i=snap.by_key.get(parent["key"])
        if i is None:
            return {"status":"unbound","reason":"archived planned parent absent from this generation"}
        par=snap.obs[i]
        if (par.get("design_hash")!=parent["design_hash"] or not parent.get("metrics_sha256")
                or par.get("metrics_sha256")!=parent["metrics_sha256"]
                or not parent.get("physical_id") or par.get("physical_id")!=parent["physical_id"]):
            return {"status":"unbound","reason":"planned parent evidence identity differs"}
        return {"status":"bound_unreviewed","manifest":"examples/explorer/"+side["manifest"],
                "plan_digest":m["plan_digest"],"arm_role":arm["role"],"arm_index":arm["index"],
                "parent_key":parent["key"],"review":"unreviewed",
                "note":"Exact setup/seed provenance only; same-route control and causal compatibility not established."}
    except (OSError,ValueError,KeyError,TypeError,AttributeError):
        return {"status":"unbound","reason":"malformed or missing run/manifest evidence"}
