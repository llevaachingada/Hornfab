"""Start a new CMA search from one horn found in the Explorer (draft, check, save; never solve).

Draft = the horn's OWN run snapshot ``config.yaml`` (historical, with its merged brief embedded,
exactly what ``load_config`` replays) with:

* ``seed_params``  = the horn's stored ``design.json`` params, so the ES mean starts AT this horn;
* ``bounds``       = for every searched knob, seed +/- ``range_frac`` x the source span, clipped to
                     the source box and the parameter catalog's hard limits (caller may override
                     each lo/hi, still inside the hard limits); frozen knobs stay frozen;
* ``search``       = ``algorithm: cma`` (local refinement), ``sigma0``, ``budget``; a run-level
                     ``warm_start``/``restarts``/QD block is removed because the seed IS the start;
* ``name``         = ``<source name>__from_<hash>``.

Checks (CPU only): the draft loads with ``load_config``; the seed gate (``DesignSpace.from_config``)
reproduces the horn's own design hash; the seed sits inside the new box; the mandatory size
policy (``campaign_size_policy.require_new_campaign``) passes. For a v11+ brief that predates the
policy, ``apply_size_policy`` writes the standard size5 envelope into the draft's own embedded
brief copy (never the shared brief file), and says so.

Saving writes ``examples/explorer/<name>.yaml`` (refusing to overwrite) plus a lineage sidecar
``<name>.explorer.json``; no new config keys are invented. Launching is the GUI's existing job
launcher, after an explicit click.
"""
from __future__ import annotations

import copy
import hashlib
import json
import math
import os
import re
from datetime import datetime, timezone
from pathlib import Path

import yaml

LAUNCHPAD_SCHEMA = "horn_explorer_launchpad_v1"
OUT_DIR = Path("examples/explorer")
DRAFT_DIR = Path("runs/explorer/drafts")       # derived scratch for checks (gitignored)
SIZE5 = {"enforce": False, "max_utilization": 1.30, "sanity_max_mm": 1200.0,
         "soft_penalty": {"weight": 1.0, "tolerance": 0.05}}
_NAME_OK = re.compile(r"[^A-Za-z0-9_.\-]+")
#: What the new run does. Bayesian policies are limited to the ones the size policy allows for new
#: searches (metric_composite_v1 / pareto have no validated size5 contract: AGENTS size policy).
GOALS = ("refine", "explore", "bayes")
BAYES_POLICIES = ("turbo", "scalar")
COHORT_DIR = Path("runs/studies/cohorts")
BAYES_MIN_ROWS = 100          # owner rule: BO only on families with >= 100 solved rows
#: CMA-ME descriptors when the source run had none: the convention recorded by earlier CMA-ME runs
#: (search/cma_me.py _DESCRIPTOR_FIELDS), 16 x 16 bins.
QD_DEFAULT = {"descriptor_h": "mean_bw_h_deg", "descriptor_v": "mean_bw_v_deg", "bins_h": 16, "bins_v": 16}


class LaunchpadError(ValueError):
    pass


class LaunchpadMismatchError(LaunchpadError):
    """The draft content changed between the shown draft and the save call."""
    pass


def _source(root: Path, snap, key: str) -> tuple[dict, Path, Path, dict]:
    i = snap.by_key.get(key)
    if i is None:
        raise FileNotFoundError(f"no observation {key!r} in generation {snap.generation}")
    o = snap.obs[i]
    runs = (Path(root) / "runs").resolve()
    ddir = (Path(root) / key).resolve()
    if runs not in ddir.parents:
        raise LaunchpadError("observation key escapes the runs folder")
    tier = ddir.parent.parent
    cfg_path = next((p for p in (tier / "config.yaml", tier.parent / "config.yaml") if p.is_file()), None)
    if cfg_path is None:
        raise LaunchpadError("this horn's run has no config.yaml snapshot to start from")
    dj = ddir / "design.json"
    if not dj.is_file():
        raise LaunchpadError("this horn has no stored design.json parameters")
    design = json.loads(dj.read_text(encoding="utf-8"))
    if not isinstance(design.get("params"), dict):
        raise LaunchpadError("design.json holds no params")
    return o, cfg_path, ddir, design


def _catalog(family: str, key: str) -> dict:
    """Hard limits and plain description for one knob from the parameter catalog (advisory).

    The catalog is keyed by typology, and one family has several typologies. A value is used only
    when every documented typology of this family agrees on it; disagreement means "not stated".
    """
    try:
        from ..design.params import _catalog as cat_fn, bounds_for
        typs = [n for n, t in cat_fn()["typologies"].items()
                if str(t.get("family")) == str(family) and key in (t.get("knob_names") or [])]
        entries = [bounds_for(n, key) or {} for n in typs]
    except Exception:  # noqa: BLE001 - an absent catalog only means no extra limit
        entries = []
    entries = [e for e in entries if e.get("documented")]

    def agreed(get):
        vals = {json.dumps(get(e), sort_keys=True, default=str) for e in entries}
        return get(entries[0]) if entries and len(vals) == 1 else None
    hard = agreed(lambda e: {k: (e.get("hard") or {}).get(k) for k in ("lo", "hi")}) or {}
    return {"hard_lo": _fin(hard.get("lo")), "hard_hi": _fin(hard.get("hi")),
            "label": agreed(lambda e: e.get("label")), "unit": agreed(lambda e: e.get("unit")),
            "summary": agreed(lambda e: e.get("summary")), "documented": bool(entries)}


def _fin(x):
    try:
        f = float(x)
    except (TypeError, ValueError):
        return None
    return f if math.isfinite(f) else None


def _cohort_tool():
    """``tools/`` is not an installed package; the GUI may start from any folder."""
    import sys
    repo = str(Path(__file__).resolve().parents[2])
    if repo not in sys.path:
        sys.path.append(repo)
    from tools.analysis import study_cohort
    return study_cohort


def bayes_eligibility(root: Path, config: Path, cfg, brief: Path | None = None) -> dict:
    """Can a study of this exact task be trained AND launched? Counts the dataset's own records.

    A study learns only from solves of the same task (config name, objective, backend, brief, grid),
    so a family-wide count says nothing about it.
    """
    from ..studies.production import objective_admission
    available = _cohort_tool().available
    refusal = objective_admission(cfg, {"config": str(config), "brief": str(brief or config)})
    if refusal:
        return {"measured": None, "threshold": BAYES_MIN_ROWS, "ok": False,
                "note": f"Bayesian studies do not support this horn's scoring yet ({refusal}). Use Refine instead."}
    dataset = Path(root) / "dataset"
    n = available(config, dataset) if dataset.is_dir() else 0
    return {"measured": n, "threshold": BAYES_MIN_ROWS, "ok": n >= BAYES_MIN_ROWS,
            "note": f"{n} solves of this exact design task to learn from" if n >= BAYES_MIN_ROWS else
                    (f"only {n} solves of this exact design task; a Bayesian model needs at least {BAYES_MIN_ROWS}. "
                     "Refine with CMA first.")}


def build_draft(root: Path, snap, key: str, *, range_frac: float = 0.15, sigma0: float = 0.15,
                budget: int = 120, bounds: dict | None = None, apply_size_policy: bool = True,
                goal: str = "refine", policy: str = "turbo",
                brief_override: dict | None = None) -> dict:
    """Draft + every check, nothing written outside ``runs/explorer/drafts``.

    ``brief_override`` is an optional compiled target profile
    (``hornlab-woofer-target-v1``) that patches the coverage intent of the
    embedded brief.  The patched brief is written only into this draft's own
    copy; the shared brief file and historical run briefs are never modified.
    The result always includes ``brief_override_diff`` (the field-level diff) and
    ``brief_override_error`` (a dict with ``kind`` and ``reason`` if the mapping
    is unsupported, else ``None``).  Unsupported mappings are reported, never
    silently dropped.  With no override both fields are ``None`` and output is
    unchanged.
    """
    if goal not in GOALS:
        raise LaunchpadError(f"goal must be one of {GOALS}")
    if goal == "bayes" and policy not in BAYES_POLICIES:
        raise LaunchpadError(f"Bayesian policy must be one of {BAYES_POLICIES} (others are not allowed for new searches)")
    if not (0.01 <= float(range_frac) <= 1.0):
        raise LaunchpadError("range_frac must be between 0.01 and 1.0")
    if not (0.01 <= float(sigma0) <= 0.5):
        raise LaunchpadError("sigma0 must be between 0.01 and 0.5")
    if int(budget) != budget or not (5 <= int(budget) <= 2000):
        raise LaunchpadError("budget must be a whole number of evaluations between 5 and 2000")
    root = Path(root).resolve()
    o, cfg_path, ddir, design = _source(root, snap, key)
    src = yaml.safe_load(cfg_path.read_text(encoding="utf-8-sig")) or {}
    raw = copy.deepcopy(src)
    family = str(raw.get("family") or design.get("family") or "")
    notes: list[str] = []
    gen = design.get("generator") if isinstance(design.get("generator"), dict) else None
    if isinstance(raw.get("generator"), dict) and gen and isinstance(gen.get("knobs"), dict):
        # A generator config searches KNOBS; design.json "params" holds the generated geometry
        # (cross-sections, profiles). The knob values this horn was generated from are recorded in
        # design.json generator.knobs - those are this config's seed_params.
        seed = dict(gen["knobs"])
        notes.append("generator config: the start values are the generator knobs recorded for this horn")
    else:
        seed = dict(design["params"])
    raw["seed_params"] = seed
    src_bounds = raw.get("bounds") if isinstance(raw.get("bounds"), dict) else {}
    overrides = bounds or {}
    unknown = sorted(set(overrides) - set(src_bounds))
    if unknown:
        raise LaunchpadError(f"bounds for unknown knob(s): {unknown}")
    table = []
    new_bounds = {}
    for k, b in src_bounds.items():
        b = dict(b or {})
        lo0, hi0 = _fin(b.get("lo")), _fin(b.get("hi"))
        searched = b.get("search", True) is not False and lo0 is not None and hi0 is not None and hi0 > lo0
        s = _fin(seed.get(k))
        cat = _catalog(family, k)
        hard_lo, hard_hi = cat["hard_lo"], cat["hard_hi"]
        row = {"key": k, "seed": s, "source_lo": lo0, "source_hi": hi0, "hard_lo": hard_lo, "hard_hi": hard_hi,
               "label": cat["label"], "unit": cat["unit"], "summary": cat["summary"], "search": bool(searched)}
        if searched and s is not None:
            span = hi0 - lo0
            lo, hi = max(lo0, s - range_frac * span), min(hi0, s + range_frac * span)
            if k in overrides:
                ov = overrides[k] or {}
                lo = _fin(ov.get("lo")) if ov.get("lo") is not None else lo
                hi = _fin(ov.get("hi")) if ov.get("hi") is not None else hi
                if ov.get("search") is False:
                    searched = False
            if lo is None or hi is None or lo >= hi:
                raise LaunchpadError(f"{k}: lower bound must be below upper bound")
            if (hard_lo is not None and lo < hard_lo) or (hard_hi is not None and hi > hard_hi):
                raise LaunchpadError(f"{k}: range {lo:g}..{hi:g} leaves the hard limits {hard_lo}..{hard_hi}")
            if not (lo <= s <= hi):
                raise LaunchpadError(f"{k}: this horn's value {s:g} must stay inside the range {lo:g}..{hi:g}")
            if searched:
                b.update(lo=float(lo), hi=float(hi))
                b.pop("search", None)
            else:
                b.update(lo=float(s), hi=float(s), search=False)
            row.update(lo=b["lo"], hi=b["hi"], search=searched)
        elif s is not None and not searched and lo0 is not None and not (lo0 <= s <= (hi0 if hi0 is not None else lo0)):
            # a frozen knob must hold this horn's value, or the seed would be clipped/refused
            b.update(lo=float(s), hi=float(s), search=False)
            row.update(lo=s, hi=s)
            notes.append(f"{k}: frozen at this horn's value {s:g} (the source froze it at {lo0:g})")
        else:
            row.update(lo=lo0, hi=hi0)
        new_bounds[k] = b
        table.append(row)
    raw["bounds"] = new_bounds
    search = dict(raw.get("search") or {})
    src_qd = search.get("qd") if isinstance(search.get("qd"), dict) else None
    for drop in ("warm_start", "restarts", "qd", "surrogate"):
        if drop in search:
            search.pop(drop)
            if drop != "qd" or goal != "explore":
                notes.append(f"search.{drop} removed: the new search starts at this horn")
    algorithm = "cma_me" if goal == "explore" else "cma"
    if search.get("algorithm") not in (None, algorithm) and goal != "bayes":
        notes.append(f"search.algorithm {search.get('algorithm')!r} -> {algorithm!r}")
    if goal == "explore":
        search["qd"] = {k: src_qd[k] for k in ("descriptor_h", "descriptor_v", "bins_h", "bins_v")} \
            if src_qd and all(k in src_qd for k in ("descriptor_h", "descriptor_v", "bins_h", "bins_v")) \
            else dict(QD_DEFAULT)
        notes.append("diversity search spreads the archive over mean horizontal x vertical beam width "
                     f"({search['qd']['bins_h']} x {search['qd']['bins_v']} cells)")
        for k, bad in (("infeasible_penalty", "resample"), ("record_gate", "resample")):
            if search.get(k) == bad:
                search.pop(k)
                notes.append(f"search.{k} {bad!r} is not supported by the diversity search; using the default")
    search.update(algorithm=algorithm, sigma0=float(sigma0), budget=int(budget))
    raw["search"] = search
    h = o["design_hash"]
    base = str(src.get("name") or cfg_path.parent.name)
    raw["name"] = _NAME_OK.sub("_", f"{base}__from_{h}" + ({"refine": "", "explore": "__explore",
                                                           "bayes": "__bayes"}[goal]))[:120]
    # A brief embedded in the run snapshot is what load_config replays. It is also saved beside the
    # config (brief_file) so a study task can name it explicitly: a missing brief path would make
    # the study builder fall back to an unrelated default brief.
    embedded = raw.get("brief") if isinstance(raw.get("brief"), dict) else None
    stem = raw["name"]
    if goal == "bayes":
        # A study only trains on solves of the SAME task, so keep the task: its name, bounds and brief.
        # The model's trust region does the narrowing; only the start point is this horn.
        if brief_override is not None:
            raise LaunchpadError("a target profile makes a new task with no solved horns; use Refine or Explore for it")
        if overrides:
            raise LaunchpadError("a Bayesian study keeps the original knob ranges; use Refine to change them")
        raw["name"] = base
        raw["bounds"] = copy.deepcopy(src_bounds)
        apply_size_policy = False
        for row in table:
            row.update(lo=row["source_lo"], hi=row["source_hi"])
        notes.append("the study keeps the original task and knob ranges, so it can learn from every solve of it")
    if embedded is not None:
        raw["brief_file"] = f"{stem}.brief.yaml"

    # Apply target-profile override if provided (coverage intent only; never the shared brief file).
    _brief_override_diff: dict | None = None
    _brief_override_error: dict | None = None
    if brief_override is not None:
        from ..explorer import target_profile as _TP
        _schema = _TP.TARGET_PROFILE_SCHEMA
        if not isinstance(brief_override, dict) or brief_override.get("schema") != _schema:
            _got = repr(brief_override.get("schema")) if isinstance(brief_override, dict) else type(brief_override).__name__
            _brief_override_error = {
                "kind": "invalid_profile",
                "reason": f"brief_override must be a {_schema!r} dict (got schema {_got})",
            }
        elif embedded is None:
            _brief_override_error = {
                "kind": "no_embedded_brief",
                "reason": "this run has no embedded brief; a target profile can only patch a brief "
                          "that is already embedded in the run's config snapshot",
            }
        else:
            try:
                patched = _TP.patch_brief(embedded, brief_override, apply_size_policy=apply_size_policy)
                _brief_override_diff = _TP.brief_diff(embedded, patched)
                _brief_override_diff["changes"] = [
                    {"field": f"{block}.{k}", "old": old.get(k), "new": new.get(k)}
                    for block in ("target", "envelope")
                    for old, new in [(embedded.get(block) or {}, patched.get(block) or {})]
                    for k in sorted(set(old) | set(new)) if old.get(k) != new.get(k)]
                # load_config replays an embedded brief as is and scores the TOP-LEVEL target,
                # so the override must change both copies or the search keeps the old target.
                raw["brief"] = patched
                raw["target"] = json.loads(json.dumps(patched["target"]))
            except _TP.MissingBriefKeyError as _exc:
                _brief_override_error = {"kind": "unsupported_mapping", "reason": str(_exc)}
            except _TP.TargetProfileError as _exc:
                _brief_override_error = {"kind": "profile_error", "reason": str(_exc)}

    checks: list[dict] = []

    def check(cid, ok, msg):
        checks.append({"id": cid, "ok": bool(ok), "message": msg})
        return ok

    # size policy (mandatory for new v11+ searches)
    from ..config import load_config
    from ..design.space import DesignSpace
    from ..search import campaign_size_policy as SP
    draft_dir = root / DRAFT_DIR
    draft_dir.mkdir(parents=True, exist_ok=True)
    tmp = draft_dir / f"{stem}.yaml"

    def _load(r):
        tmp.write_text(yaml.safe_dump(r, sort_keys=False, allow_unicode=True), encoding="utf-8")
        return load_config(tmp)

    try:
        cfg = _load(raw)
    except Exception as exc:  # noqa: BLE001 - reported as a failed check
        check("loads", False, f"the draft does not load: {type(exc).__name__}: {exc}")
        return _result(raw, table, checks, notes, o, cfg_path, family, None,
                       _brief_override_diff, _brief_override_error)
    check("loads", True, "the draft loads with the same loader every search uses")
    size_note = None
    optimizer = policy if goal == "bayes" else None
    try:
        SP.require_new_campaign(cfg, optimizer=optimizer)
        check("size_policy", True, "meets the mandatory size policy for new searches")
    except Exception as exc:  # noqa: BLE001
        if apply_size_policy and isinstance(raw.get("brief"), dict):
            env = dict((raw["brief"].get("envelope") or {}))
            env.update(copy.deepcopy(SIZE5))
            raw["brief"]["envelope"] = env
            size_note = ("standard size rules (soft size: enforce false, max utilization 1.30, sanity 1200 mm, "
                         "soft penalty weight 1 tolerance 0.05) written into this draft's own copy of the brief; "
                         "scores of the new search therefore include the size term and are not comparable to "
                         "the parent's")
            try:
                cfg = _load(raw)
                SP.require_new_campaign(cfg, optimizer=optimizer)
                check("size_policy", True, "meets the mandatory size policy after applying the standard size rules")
                notes.append(size_note)
            except Exception as exc2:  # noqa: BLE001
                check("size_policy", False, f"size policy still refuses: {exc2}")
        else:
            check("size_policy", False, f"size policy refuses this brief: {exc}" if goal != "bayes" else
                  "this horn's brief predates the current size rules, and a Bayesian study must keep the original brief; "
                  "use Refine instead")
    try:
        space = DesignSpace.from_config(cfg)
        got = space.seed.hash()
        check("seed_is_this_horn", got[:len(h)] == h,
              f"the draft's starting design reproduces this horn exactly (design hash {got[:12]})"
              if got[:len(h)] == h else f"the draft's starting design hash {got[:12]} differs from this horn's {h}")
    except Exception as exc:  # noqa: BLE001
        check("seed_is_this_horn", False, f"the starting design does not materialize: {type(exc).__name__}: {exc}")
    if isinstance(raw.get("brief"), dict):
        from ..config import load_brief
        bp = draft_dir / raw["brief_file"]
        bp.write_text(yaml.safe_dump(raw["brief"], sort_keys=False, allow_unicode=True), encoding="utf-8")
        try:
            lb = load_brief(bp)
            same = all(lb.get(k) == raw["brief"].get(k) for k in ("target", "weights", "envelope"))
            check("brief_file", same, "the brief saved beside the setup loads and matches the embedded one"
                  if same else "the saved brief does not round-trip to the embedded one")
        except Exception as exc:  # noqa: BLE001
            check("brief_file", False, f"the brief saved beside the setup does not load: {exc}")
    if goal == "bayes":
        el = bayes_eligibility(root, tmp, cfg, tmp.with_name(raw["brief_file"]) if embedded is not None else None)
        check("bayes_data", el["ok"], el["note"])
    if _brief_override_error is not None:
        check("brief_override", False,
              f"target profile override: {_brief_override_error['kind']}: {_brief_override_error['reason']}")
    n_search = sum(1 for r in table if r["search"])
    check("searched_knobs", n_search > 0, f"{n_search} knob(s) will be searched" if n_search else
          "no knob is searched; widen at least one range")
    out = _result(raw, table, checks, notes, o, cfg_path, family, cfg,
                  _brief_override_diff, _brief_override_error)
    out.update(goal=goal, policy=policy if goal == "bayes" else None, name=stem)
    return out


def _plain(c: dict) -> str | None:
    """A non-technical sentence for a failed check (the technical message is kept alongside)."""
    if c["ok"]:
        return None
    m = c["message"]
    if c["id"] == "loads":
        return ("This horn came from a special-purpose run whose setup cannot drive a new search "
                "(for example a directional-sculpt, reference or fixed-candidate run).")
    if c["id"] == "seed_is_this_horn":
        return ("This horn's exact starting values cannot be rebuilt from what was saved for it, so a new "
                "search could not start precisely at this horn. Nothing is started from an approximation.")
    if c["id"] == "searched_knobs":
        return ("Nothing would vary: the run this horn came from kept every shape knob fixed (a single "
                "verification run). Open a horn from the search it was found in instead.")
    if c["id"] == "size_policy" and "use Refine instead" in m:
        return m[0].upper() + m[1:] + "."
    if c["id"] == "size_policy":
        return "The size rules required for new searches could not be satisfied for this horn's brief."
    if c["id"] == "brief_file":
        return "The horn's brief could not be saved in a form a study can read back exactly."
    if c["id"] == "bayes_data":
        return m
    if c["id"] == "brief_override":
        return m   # already plain language from the error dict
    return None


def _result(raw, table, checks, notes, o, cfg_path, family, cfg,
            brief_override_diff=None, brief_override_error=None) -> dict:
    for c in checks:
        c["plain"] = _plain(c)
    text = yaml.safe_dump(raw, sort_keys=False, allow_unicode=True)
    return {"schema": LAUNCHPAD_SCHEMA, "name": raw.get("name"), "family": family,
            "source_config": cfg_path.as_posix(), "parent_key": o["key"], "design_hash": o["design_hash"],
            "objective_version": getattr(cfg, "objective_version", None) if cfg is not None else None,
            "brief": (raw.get("brief") or {}).get("name") if isinstance(raw.get("brief"), dict) else None,
            "search": raw.get("search"), "params": table, "checks": checks, "notes": notes,
            "ok": all(c["ok"] for c in checks), "yaml": text,
            "brief_yaml": yaml.safe_dump(raw["brief"], sort_keys=False, allow_unicode=True)
            if isinstance(raw.get("brief"), dict) else None,
            "yaml_sha256": hashlib.sha256(text.encode()).hexdigest(),
            "brief_override_diff": brief_override_diff,
            "brief_override_error": brief_override_error}


def save_draft(root: Path, snap, key: str, *, draft_sha256: str | None = None, **kw) -> dict:
    """Re-run the draft and checks, then write the config + lineage sidecar (never overwrite).

    ``draft_sha256`` is the ``yaml_sha256`` returned by a prior :func:`build_draft` call.  When
    provided, the freshly rebuilt draft must produce the same hash; if any input (including
    ``brief_override``) changed between the draft and this save, a :class:`LaunchpadMismatchError`
    is raised.  Omit ``draft_sha256`` for the existing save-without-sha256 path (unchanged
    behaviour).
    """
    root = Path(root).resolve()
    d = build_draft(root, snap, key, **kw)
    if draft_sha256 is not None and d["yaml_sha256"] != draft_sha256:
        raise LaunchpadMismatchError(
            f"the draft changed since it was shown: the config content differs from what was "
            f"checked (expected sha256 {draft_sha256[:12]}…, got {d['yaml_sha256'][:12]}…). "
            "Re-prepare the draft before saving.")
    if not d["ok"]:
        raise LaunchpadError("not saved: " + "; ".join(c["message"] for c in d["checks"] if not c["ok"]))
    out = root / OUT_DIR
    out.mkdir(parents=True, exist_ok=True)
    path = out / f"{d['name']}.yaml"
    bpath = out / f"{d['name']}.brief.yaml"
    for existing in (path, bpath):
        if existing.exists():
            raise LaunchpadError(f"{existing.relative_to(root).as_posix()} already exists; it is never overwritten")
    side = out / f"{d['name']}.explorer.json"
    if d.get("brief_yaml"):
        bpath.write_bytes(d["brief_yaml"].encode("utf-8"))
    tmp = path.with_name(".tmp-" + path.name)
    tmp.write_bytes(d["yaml"].encode("utf-8"))      # exact bytes: the lineage hash must match on Windows
    os.replace(tmp, path)
    side.write_text(json.dumps({"schema": LAUNCHPAD_SCHEMA, "config": path.relative_to(root).as_posix(),
                                "parent_key": key, "design_hash": d["design_hash"],
                                "generation": snap.generation,
                                "parent_metrics_sha256": snap.obs[snap.by_key[key]].get("metrics_sha256"),
                                "source_config": Path(d["source_config"]).relative_to(root).as_posix()
                                if Path(d["source_config"]).is_relative_to(root) else d["source_config"],
                                "settings": {k: kw.get(k) for k in ("range_frac", "sigma0", "budget", "bounds",
                                                                    "apply_size_policy", "goal", "policy")},
                                "brief": bpath.relative_to(root).as_posix() if d.get("brief_yaml") else None,
                                "notes": d["notes"], "yaml_sha256": d["yaml_sha256"],
                                "created_utc": datetime.now(timezone.utc).isoformat(timespec="seconds")},
                               indent=1), encoding="utf-8")
    return {**d, "saved": path.relative_to(root).as_posix(), "lineage": side.relative_to(root).as_posix(),
            "brief_saved": bpath.relative_to(root).as_posix() if d.get("brief_yaml") else None}


def study_spec(root: Path, saved_config: str, *, policy: str = "turbo") -> dict:
    """A bo-study-v1.1 draft for a setup SAVED by this launchpad (verified via its lineage sidecar).

    The study names the config AND its brief explicitly. Creating the draft only writes the study
    registry; data, explanation, proposals and any solve stay behind the study pages' own gates.
    """
    if policy not in BAYES_POLICIES:
        raise LaunchpadError(f"policy must be one of {BAYES_POLICIES}")
    root = Path(root).resolve()
    cfg = (root / saved_config).resolve()
    out = (root / OUT_DIR).resolve()
    if out not in cfg.parents or cfg.suffix != ".yaml" or not cfg.is_file():
        raise LaunchpadError("the study must use a setup saved by the Explorer (examples/explorer/*.yaml)")
    side = cfg.with_name(cfg.stem + ".explorer.json")
    if not side.is_file():
        raise LaunchpadError("this setup has no Explorer lineage note; save it from a horn page first")
    meta = json.loads(side.read_text(encoding="utf-8"))
    if meta.get("schema") == "horn_explorer_launchpad_v2":
        raise LaunchpadError("controlled experiment arms are not Bayesian study setups; use the separate study workflow")
    if meta.get("yaml_sha256") != hashlib.sha256(cfg.read_bytes()).hexdigest():
        raise LaunchpadError("the saved setup changed after it was checked; prepare and save it again")
    if not meta.get("brief"):
        raise LaunchpadError("this setup has no saved brief; a study needs one explicitly")
    if (meta.get("settings") or {}).get("goal") != "bayes":
        raise LaunchpadError("this setup was saved for a search; choose \"Let the model propose\" on the horn page")
    return {"protocol": "bo-study-v1.1",
            "question": f"Bayesian {policy} study around horn {meta['design_hash']} ({meta['parent_key']})",
            "task": {"name": cfg.stem, "config": meta["config"], "brief": meta["brief"]},
            "policy": {"proposal_policy": policy},
            "explorer_lineage": {"parent_key": meta["parent_key"], "design_hash": meta["design_hash"],
                                 "generation": meta["generation"], "setup": meta["config"]}}


def study_data(root: Path, saved_config: str) -> dict:
    """Build (once) the training data for a saved Bayesian setup; returns the study ``source`` block.

    CPU only: stored responses are re-scored with the task's own brief. About half a minute.
    """
    prepare = _cohort_tool().prepare
    root = Path(root).resolve()
    cfg = root / saved_config
    out = root / COHORT_DIR / f"{cfg.stem}-{hashlib.sha256(cfg.read_bytes()).hexdigest()[:12]}"
    done = out / "offline_scores.json"                  # prepare() writes it last
    if not done.is_file():
        try:
            prepare(cfg, root / "dataset", out)
        except ValueError as exc:
            raise LaunchpadError(f"no training data for this setup: {exc}") from exc
    return {"scores_json": str(done), "catalog_csv": str(out / "catalog.csv"), "dataset_root": str(root / "dataset")}


def lineage(root: Path, snap, key: str) -> dict | None:
    """"Descended from ..." for a horn whose run used a setup saved by this launchpad (read-only).

    The run's own ``run.json`` names its ``config_path``; only a path inside ``examples/explorer/``
    with a lineage sidecar counts. ``setup_changed`` is true when the setup file no longer has the
    bytes the sidecar recorded (the link is still shown, labelled).
    """
    i = snap.by_key.get(key)
    if i is None:
        return None
    root = Path(root).resolve()
    tier = (root / str(snap.obs[i].get("run") or "")).resolve()
    runs = (root / "runs").resolve()
    rj = next((p for p in (tier / "run.json", tier.parent / "run.json") if runs in p.parents and p.is_file()), None)
    if rj is None:
        return None
    try:
        run_record = json.loads(rj.read_text(encoding="utf-8"))
        cp = run_record.get("config_path")
    except (OSError, ValueError):
        return None
    if not isinstance(cp, str) or not cp:
        return None
    cfg = Path(cp) if Path(cp).is_absolute() else root / cp
    cfg = cfg.resolve()
    out = (root / OUT_DIR).resolve()
    side = cfg.with_name(cfg.stem + ".explorer.json")
    if out not in cfg.parents or not side.is_file():
        return None
    try:
        meta = json.loads(side.read_text(encoding="utf-8"))
    except (OSError, ValueError):
        return None
    from .experiment_setup import V2, inspect_set, bind_observed_arm
    if meta.get("schema") == V2 and meta.get("parent_key"):
        state = inspect_set(root, meta)
        binding = bind_observed_arm(root, snap, snap.obs[i], cfg, meta, run_record)
        return {"parent_key": meta["parent_key"], "design_hash": meta.get("parent_design_hash"),
                "child_design_hash": meta.get("child_design_hash"), "setup": cfg.relative_to(root).as_posix(),
                "generation": meta.get("generation"), "parent_in_snapshot": meta["parent_key"] in snap.by_key,
                "setup_changed": state != "complete", "experiment_status": state,
                "arm_role": meta.get("arm_role"), "plan_digest": meta.get("plan_digest"),
                "observed_arm": binding,
                "created_utc": meta.get("created_utc")}
    if meta.get("schema") != LAUNCHPAD_SCHEMA or not meta.get("parent_key"):
        return None
    changed = (not cfg.is_file()) or meta.get("yaml_sha256") != hashlib.sha256(cfg.read_bytes()).hexdigest()
    return {"parent_key": meta["parent_key"], "design_hash": meta.get("design_hash"),
            "setup": cfg.relative_to(root).as_posix(), "generation": meta.get("generation"),
            "parent_in_snapshot": meta["parent_key"] in snap.by_key, "setup_changed": changed,
            "created_utc": meta.get("created_utc")}


def build_experiment(root, snap, key, plan):
    """Build checked DI5 arm drafts; no published files or jobs."""
    from .experiment_setup import build_experiment as build
    return build(root, snap, key, plan)


def save_experiment(root, snap, key, plan, approve_digest):
    """Rebuild and verify the exact approval before exclusive publication."""
    from .experiment_setup import save_experiment as save
    return save(root, snap, key, plan, approve_digest)
