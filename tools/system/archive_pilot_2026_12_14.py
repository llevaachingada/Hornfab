#!/usr/bin/env python
"""Archive-preview pilot: 12 then 24 explicit observations (P1, 2026-12-14).

Thin, bounded, reproducible harness. It contains NO reducer, evaluator, placement or
selection-from-scratch logic of its own:

* ``hornlab_search.system.portfolio.preview_archive`` owns the per-observation digest,
  the recipe/catalog freeze, the in-memory checkpoint contract, the group keys and the
  global front;
* ``hornlab_search.system.horn_assets.inventory_runs`` owns the run/design inventory and
  the ``(asset_id, design_hash) -> run paths`` alias table used for the duplicate
  occurrence;
* ``hornlab_search.system.preview_identity.exact_asset`` / ``observation_digest`` own the
  exact source load and the observation identity;
* ``hornlab_search.system.portfolio.select_diverse_assets`` owns the
  ``(family, brief_id)`` round-robin stratification.

CPU-only, read-only, no solver, no mesher, no GPU, no git invocation, no package action.
The only writes are the JSON receipt under ``--out``.

Selection policy (documented, deterministic, identical for 12 and 24 so the 12 list is a
subset of the 24 list):

1. inventory window = newest ``--scan-limit`` run directories by mtime (bounded: no full
   archive sweep);
2. eligible = assets whose stored quality is ``MAGNITUDE_ONLY``/``EXACT_COMPLEX`` (the only
   qualities ``exact_asset`` accepts) with a non-degenerate frequency axis;
3. stratified order = ``select_diverse_assets(eligible, k=24)`` -> round-robin over
   ``(family, brief[:40])`` buckets, ``asset_id`` order inside a bucket, ``design_hash``
   deduplicated;
4. specials, first match in that order:
   * ``duplicate_occurrence``: ``(asset_id, design_hash)`` with >= 2 run paths in
     ``InventoryResult.run_aliases``; both occurrences are listed (same design, same
     asset, different run path);
   * ``distinct_response``: ``design_hash`` carried by >= 2 distinct inventory assets
     (different declared solve identity); both occurrences are listed;
5. for ``N`` observations the remaining ``N - 4`` slots are the first ``N - 4`` designs of
   the stratified order that are not a special, then the two special pairs.

Usage (acceptance runs)::

    ... python.exe tools/system/archive_pilot_2026_12_14.py --observations 12
    ... python.exe tools/system/archive_pilot_2026_12_14.py --observations 24
"""
from __future__ import annotations

import argparse
import copy
import dataclasses
import hashlib
import json
import os
import sys
import time
from collections import Counter
from pathlib import Path

ROOT_FILE = Path(__file__).resolve()
REPO = ROOT_FILE.parents[2]
if str(REPO) not in sys.path:
    sys.path.insert(0, str(REPO))

import numpy as np

from hornlab_search.system import contracts as C
from hornlab_search.system import horn_assets as HA
from hornlab_search.system import portfolio, preview_identity as ids
from hornlab_search.system.placement.contract import FREESTANDING_POLICY_ID

KIND = "archive_preview_pilot_v1"
SPEC_PATH = "examples/systems/two_way_80x50_700_research.yaml"
DEFAULT_PROFILE = "freestanding"
THREAD_ENV = ("OMP_NUM_THREADS", "OPENBLAS_NUM_THREADS", "MKL_NUM_THREADS",
              "NUMEXPR_NUM_THREADS", "VECLIB_MAXIMUM_THREADS")


# --------------------------------------------------------------------------- helpers
def sha256_file(path):
    return hashlib.sha256(Path(path).read_bytes()).hexdigest()


def _rel(path, root):
    return str(Path(path).resolve().relative_to(Path(root).resolve())).replace("\\", "/")


def _git_from_files(root):
    """HEAD/branch read straight from the git files (this lane never invokes git)."""
    root = Path(root)
    head_file = root / ".git/HEAD"
    out = {"source": ".git/HEAD + .git/refs", "head_file": None, "branch": None, "sha": None}
    if not head_file.is_file():
        out["source"] = "absent"
        return out
    text = head_file.read_text(encoding="utf8").strip()
    out["head_file"] = text
    if text.startswith("ref: "):
        ref = text[5:]
        out["branch"] = ref.split("refs/heads/", 1)[-1]
        loose = root / ".git" / ref
        if loose.is_file():
            out["sha"] = loose.read_text(encoding="utf8").strip()
        else:
            packed = root / ".git/packed-refs"
            if packed.is_file():
                for line in packed.read_text(encoding="utf8").splitlines():
                    if line.endswith(" " + ref):
                        out["sha"] = line.split(" ", 1)[0]
                        break
    else:
        out["sha"] = text
        out["branch"] = "(detached)"
    return out


def _env_snapshot():
    return {"threads": {name: os.environ.get(name) for name in THREAD_ENV},
            "HORNLAB_GPU_LOCK": os.environ.get("HORNLAB_GPU_LOCK"),
            "HORNLAB_BL_REAL_TESTS": os.environ.get("HORNLAB_BL_REAL_TESTS"),
            "python": sys.version.split()[0],
            "executable": sys.executable}


def _peak_mib():
    try:
        import psutil
        return round(psutil.Process().memory_info().peak_wset / (1024 * 1024), 1)
    except Exception:                                            # pragma: no cover
        return None


def _import_closure(root):
    """SHA-256 of every repo-local module imported so far (evaluator import surface)."""
    root = Path(root).resolve()
    out = {}
    for name in sorted(sys.modules):
        mod = sys.modules.get(name)
        path = getattr(mod, "__file__", None)
        if not path:
            continue
        resolved = Path(path).resolve()
        if not resolved.is_relative_to(root) or resolved.suffix != ".py":
            continue
        rel = str(resolved.relative_to(root)).replace("\\", "/")
        if not (rel.startswith("hornlab_search/") or rel.startswith("tools/")):
            continue
        out[rel] = sha256_file(resolved)
    return dict(sorted(out.items()))


def _input_files(root):
    """Every file whose bytes the evaluator can read: the package, its recipe extra and the spec."""
    root = Path(root)
    files = [str(p.resolve().relative_to(root.resolve())).replace("\\", "/")
             for p in sorted((root / "hornlab_search").rglob("*.py"))]
    for extra in ("tools/bassbox.py", SPEC_PATH):
        if (root / extra).is_file():
            files.append(extra)
    files.append(_rel(Path(__file__), root))
    return sorted(set(files))


def _hash_files(root, files):
    out = {}
    for rel in files:
        path = Path(root) / rel
        out[rel] = sha256_file(path) if path.is_file() else None
    return out


def _bind_inputs(root, before_files, before):
    """Re-hash the identical set, and re-walk for added/removed files."""
    root = Path(root)
    after_files = _input_files(root)
    after = _hash_files(root, after_files)
    added = sorted(set(after_files) - set(before_files))
    removed = sorted(set(before_files) - set(after_files))
    changed = {name: {"start": before[name], "end": after.get(name)}
               for name in before_files if before[name] != after.get(name)}
    ok = not (added or removed or changed)
    return {"status": "OK" if ok else "INVALID: inputs changed during the run",
            "files_hashed": len(before_files), "changed": changed,
            "added": added, "removed": removed, "start": before, "end": after}


def _nondominated_mask(values):
    """Brute-force strict-dominance oracle (ties kept), O(n^2) reference."""
    v = np.asarray(values, dtype=float)
    n = len(v)
    keep = np.ones(n, dtype=bool)
    for i in range(n):
        if np.any(np.all(v <= v[i], axis=1) & np.any(v < v[i], axis=1)):
            keep[i] = False
    return keep


def _axes(row):
    return list(row["axes"])


# --------------------------------------------------------------------------- selection
def _eligible(assets):
    keep, lost = [], []
    for asset in assets:
        reason = None
        if asset.quality not in ("MAGNITUDE_ONLY", "EXACT_COMPLEX"):
            reason = f"quality {asset.quality} is not loadable by exact_asset"
        elif len(asset.freqs_hz) < 2:
            reason = "degenerate frequency axis"
        elif "p_balloon" not in asset.available_fields:
            reason = "no p_balloon field"
        (lost if reason else keep).append(
            {"asset_id": asset.asset_id, "reason": reason} if reason else asset)
    return tuple(keep), tuple(lost)


def _load_pinned(path):
    """Observation list, receipt digest and receipt end time from a prior pilot receipt."""
    import gzip

    source = Path(path)
    if not source.is_file():
        raise SystemExit(f"--from-receipt: no receipt at {source}")
    raw = source.read_bytes()
    if source.suffix == ".gz" or raw[:2] == b"\x1f\x8b":
        raw = gzip.decompress(raw)
    record = json.loads(raw)
    rows = record.get("observations")
    if not isinstance(rows, list) or not rows:
        raise SystemExit("--from-receipt: receipt has no observations")
    pinned = []
    for row in rows:
        for key in ("run", "design", "asset_id", "observation_digest"):
            if not isinstance(row.get(key), str) or not row[key]:
                raise SystemExit(f"--from-receipt: observation lacks {key}: {row!r}")
        pinned.append({key: row[key] for key in
                       ("run", "design", "asset_id", "observation_digest", "role")})
    end_epoch = (record.get("wall_clock") or {}).get("end_epoch_s")
    return pinned, hashlib.sha256(raw).hexdigest(), end_epoch


def _observation_files(asset):
    """The files ``preview_identity.observation_digest`` covers, resolved for this asset."""
    design = Path(asset.response_path).parent.resolve()
    run = Path(asset.geometry.run_dir).resolve()
    names = [design / name for name in ("response.npz", "status.json", "mesh.msh", "design.json")]
    names += [run / name for name in ("run.json", "config.yaml", "config.yml",
                                      "resolved_config.yaml")]
    return names


def _occurrence(asset, run_path, role):
    return {"run": run_path, "design": asset.design_hash, "asset_id": asset.asset_id,
            "role": role}


def _run_rel(path):
    """Run id relative to the runs root, as preview_identity requires (posix, nested ok)."""
    return str(Path(path).resolve().relative_to(_RUNS_ROOT)).replace("\\", "/")


def _alias_paths(asset):
    """Run paths recorded for this exact (asset_id, design_hash) by inventory_runs."""
    return _ALIASES.get((asset.asset_id, asset.design_hash), ())


def _select(eligible, n_observations):
    """Stratified order + the two required special pairs (policy in the module docstring)."""
    order, strat_lost = portfolio.select_diverse_assets(eligible, k=24)
    order = list(order)
    if len(order) < 24:
        raise SystemExit(f"stratified order too short for the pilot: {len(order)} < 24")

    aliases, sibling = None, None
    for asset in order:
        paths = _alias_paths(asset)
        if aliases is None and len(paths) >= 2:
            aliases = (asset, paths)
        if sibling is None:
            same = [a for a in eligible if a.design_hash == asset.design_hash
                    and a.asset_id != asset.asset_id]
            if same:
                sibling = (asset, sorted(same, key=lambda a: a.asset_id)[0])
    if aliases is None:
        raise SystemExit("no duplicate occurrence (same design_hash, two run paths) available")
    if sibling is None:
        raise SystemExit("no distinct-response case (same design_hash, two assets) available")

    chosen = []
    base = [a for a in order if a is not aliases[0] and a is not sibling[0]]
    for asset in base[:n_observations - 4]:
        chosen.append(_occurrence(asset, _run_rel(asset.geometry.run_dir), "stratified"))

    alias_asset, alias_paths = aliases
    rels = sorted(_run_rel(path) for path in alias_paths)
    own = _run_rel(alias_asset.geometry.run_dir)
    chosen.append(_occurrence(alias_asset, own, "duplicate_occurrence"))
    chosen.append(_occurrence(alias_asset, [r for r in rels if r != own][0],
                              "duplicate_occurrence"))

    sib_asset, sib_partner = sibling
    chosen.append(_occurrence(sib_asset, _run_rel(sib_asset.geometry.run_dir),
                              "distinct_response"))
    chosen.append(_occurrence(sib_partner, _run_rel(sib_partner.geometry.run_dir),
                              "distinct_response"))

    if len(chosen) != n_observations:
        raise SystemExit(f"selection produced {len(chosen)} observations, wanted {n_observations}")
    return {"stratified_order": order, "stratified_lost": strat_lost, "base": base,
            "aliases": aliases, "sibling": sibling, "observations": chosen}


_ALIASES = {}
_RUNS_ROOT = None


# --------------------------------------------------------------------------- pilot runs
class _Progress:
    def __init__(self, stop_after=None):
        self.batches = []
        self.stop_after = stop_after
        self.started = time.perf_counter()

    def __call__(self, done, total):
        self.batches.append({"done": done, "total": total,
                             "elapsed_s": round(time.perf_counter() - self.started, 4)})
        if self.stop_after is not None and len(self.batches) >= self.stop_after:
            raise InterruptedError("pilot interrupted on purpose (resume check)")


def _call(root, observations, spec, *, limit, batch_size, checkpoints, profile,
          stop_after=None, attempts=2, include_candidates=False):
    """One preview_archive call; a concurrent writer to a frozen input is retried, recorded."""
    retries = []
    for attempt in range(1, attempts + 1):
        progress = _Progress(stop_after)
        started = time.perf_counter()
        try:
            out = portfolio.preview_archive(root, observations, spec, drivers=None,
                                            limit=limit, batch_size=batch_size,
                                            checkpoints=checkpoints, progress=progress,
                                            placement_profile=profile,
                                            include_candidates=include_candidates)
        except ValueError as exc:
            if "archive inputs changed" not in str(exc) or attempt == attempts:
                raise
            retries.append({"attempt": attempt, "error": str(exc),
                            "after_s": round(time.perf_counter() - started, 3)})
            time.sleep(2.0)
            continue
        return out, {"wall_s": round(time.perf_counter() - started, 4),
                     "progress": progress.batches, "attempts": attempt,
                     "concurrent_writer_retries": retries}
    raise AssertionError("unreachable")


def _output_digest(out):
    """Canonical digest of the complete pilot output (what a receipt can compare)."""
    return ids.digest({"evidence": out["evidence"], "refused": out["refused"],
                       "duplicate_observations": out["duplicate_observations"],
                       "groups": out["groups"]})


def _checkpoint_rows(chunks, observation_index):
    rows = []
    for key, (checksum, payload) in sorted(chunks.items()):
        sha = payload.get("observation_sha256")
        rows.append({"key": key, "checksum": checksum, "observation_sha256": sha,
                     "observation": observation_index.get(sha)})
    return rows


# --------------------------------------------------------------------------- checks
def _seeded_front_check(rows):
    """Exercise portfolio._preview_front on given axes + constructed rows vs brute force."""
    seeded = [dict(axes=list(row)) for row in rows]
    for row in rows[:4]:
        worse = list(row)
        worse[0] = worse[0] + 1.0
        seeded.append(dict(axes=worse))
    if rows:
        seeded.append(dict(axes=list(rows[0])))          # exact tie must be kept
    index = {id(row): i for i, row in enumerate(seeded)}
    got = {index[id(row)] for row in portfolio._preview_front(seeded)}
    want = set(np.flatnonzero(_nondominated_mask([r["axes"] for r in seeded])).tolist())
    return {"n_rows": len(seeded), "identical": got == want,
            "routine": len(got), "bruteforce": len(want)}


def _row_identity(row):
    """Exact canonical identity of one archive candidate row (multiset-comparable)."""
    return json.dumps(row, sort_keys=True, separators=(",", ":"))


def _candidate_oracle(out, oneshot_groups):
    """Full-group candidate oracle over the rows the producer itself exposes.

    ``preview_archive(include_candidates=True)`` returns the exact rows each front
    was computed from, so nothing is rebuilt here: the reference is
    ``portfolio.bruteset_front`` over the producer's own candidate list.  A front
    is accepted only when its canonical row multiset is identical to the reference
    and every returned row belongs to that group's candidates.
    """
    per_group, mismatched, stray = {}, [], []
    for key, group in sorted(out["groups"].items()):
        candidates = group.get("candidates")
        front = group["front"]
        if not isinstance(candidates, list) or len(candidates) != group["pairs"]:
            mismatched.append({"group": key, "reason": "candidates absent or != pairs"})
            continue
        reference = portfolio.bruteset_front(candidates)
        got = Counter(_row_identity(row) for row in front)
        want = Counter(_row_identity(row) for row in reference)
        candidate_ids = {row["placement"] for row in candidates}
        outside = [row for row in front if row["placement"] not in candidate_ids]
        if outside:
            stray.append({"group": key, "rows": len(outside)})
        per_group[key[:16]] = {"pairs": group["pairs"], "front": len(front),
                               "matching": got == want}
        if got != want:
            mismatched.append({"group": key, "pairs": group["pairs"], "front": len(front),
                               "missing": sum((want - got).values()),
                               "extra": sum((got - want).values())})
    same_fronts = ({k: [_row_identity(r) for r in g["front"]] for k, g in out["groups"].items()}
                   == {k: [_row_identity(r) for r in g["front"]]
                       for k, g in oneshot_groups.items()})
    return {
        "status": "PASS" if not mismatched and not stray and same_fronts else "FAIL",
        "scope": "every candidate row of every group (include_candidates=True); reference is "
                 "portfolio.bruteset_front over the producer's own rows",
        "producer": "portfolio.preview_archive(include_candidates=True)",
        "groups": len(per_group), "groups_mismatched": len(mismatched),
        "front_rows": sum(v["front"] for v in per_group.values()),
        "candidate_rows": sum(v["pairs"] for v in per_group.values()),
        "stray_front_rows": sum(v["rows"] for v in stray),
        "fronts_identical_to_oneshot": same_fronts,
        "mismatches": mismatched[:5], "stray": stray[:5],
        "per_group": per_group,
    }


def _candidate_identity(row):
    """Content identity of a candidate row, excluding the observation that reports it."""
    return json.dumps([row["driver"], row["placement"], row["hz"], row["axes"]],
                      sort_keys=True, separators=(",", ":"))


def _front_row_accounting(groups):
    """Reconcile front rows against unique assemblies and duplicate rows.

    Three different quantities appear in this receipt and must not be conflated:

    * ``front_rows`` - every row on every front;
    * ``distinct_rows`` - a candidate is identified by its content
      ``(driver, placement, hz, axes)``; the observation that reports it is *not*
      part of that identity, so one candidate seen in two observations is one row
      with multiplicity two;
    * ``distinct_assemblies_global`` - one per ``placement`` (the box's
      ``assembly_sha256``) anywhere on the fronts.

    ``duplicate_rows`` counts the extra copies retained on a front because exact
    ties are mutually non-dominated and must not be silently pruned.
    """
    rows = [row for group in groups.values() for row in group["front"]]
    identity = Counter(_candidate_identity(row) for row in rows)
    observers = {}
    for row in rows:
        observers.setdefault(_candidate_identity(row), set()).add(row["observation"])
    duplicate_identities = [key for key, count in identity.items() if count > 1]
    per_group_unique_assemblies = sum(
        len({row["placement"] for row in group["front"]}) for group in groups.values())
    front_rows = len(rows)
    distinct_rows = len(identity)
    accounting = {
        "dedup_assembly_key": "placement (the box's assembly_sha256)",
        "dedup_row_key": "(driver, placement, hz, axes) exactly; the reporting observation "
                         "is not part of a candidate's identity",
        "front_rows": front_rows,
        "distinct_rows": distinct_rows,
        "duplicate_rows": front_rows - distinct_rows,
        "duplicate_identities": len(duplicate_identities),
        "duplicate_identities_from_distinct_observations": sum(
            1 for key in duplicate_identities if len(observers[key]) > 1),
        "distinct_assemblies_global": len({row["placement"] for row in rows}),
        "distinct_assemblies_per_group_sum": per_group_unique_assemblies,
        "rows_per_distinct_assembly": round(
            front_rows / max(1, len({row["placement"] for row in rows})), 3),
    }
    accounting["status"] = "PASS" if (
        front_rows == distinct_rows + accounting["duplicate_rows"]
        and accounting["duplicate_identities"] == accounting[
            "duplicate_identities_from_distinct_observations"]
        and accounting["distinct_assemblies_global"] <= distinct_rows) else "FAIL"
    return accounting


def _front_checks(groups):
    """Front vs brute force: per-group nondominance, per-group routine parity, long-tie path."""
    per_group, routine, brute_failures = {}, [], []
    for key, group in sorted(groups.items()):
        rows = group["front"]
        values = [_axes(row) for row in rows]
        ok = bool(_nondominated_mask(values).all()) if values else True
        per_group[key] = {"pairs": group["pairs"], "front": len(rows),
                          "unique_assemblies": len({row["placement"] for row in rows}),
                          "nondominated_within_front": ok,
                          "path": "exact" if len(rows) <= 512 else "divide_and_conquer"}
        if ok is False:
            brute_failures.append(key)
        if values:
            routine.append({"group": key, **_seeded_front_check(values)})
    base = next((_axes(row) for group in groups.values() for row in group["front"]),
                [1.0, 1.0, 1.0, 1.0])
    long_rows = [dict(axes=list(base)) for _ in range(520)]
    late = list(base)
    late[0] = late[0] - 1.0
    long_rows += [dict(axes=late), dict(axes=late)]
    index = {id(row): i for i, row in enumerate(long_rows)}
    got = {index[id(row)] for row in portfolio._preview_front(long_rows)}
    want = set(np.flatnonzero(_nondominated_mask([r["axes"] for r in long_rows])).tolist())
    long_check = {"n_rows": len(long_rows), "identical": got == want,
                  "routine": len(got), "bruteforce": len(want),
                  "note": "520 tied rows on the pilot's own scale plus two identical late "
                          "improvements; exercises the divide-and-conquer path and tie keeping"}
    return per_group, brute_failures, routine, long_check


def _strata(evidence, singleton_groups, combined_groups, observations):
    """Support strata and selection buckets: pairs and global front rows per stratum (exact)."""
    label_of = {}
    tables = {"support_strata": {}, "selection_buckets": {}}
    for row in observations:
        sha = row["observation_digest"]
        support = evidence[sha]["support"]
        label_of[sha] = ids.digest([support["H"]["source"], support["H"]["angles_deg"],
                                    support["V"]["source"], support["V"]["angles_deg"]])[:16]
        tables["support_strata"].setdefault(label_of[sha], {
            "support_H": support["H"]["source"], "support_V": support["V"]["source"],
            "window_h_deg": support["H"]["angles_deg"][-1],
            "window_v_deg": support["V"]["angles_deg"][-1],
            "observations": [], "groups": set(), "pairs": 0, "front_rows": 0})
        tables["support_strata"][label_of[sha]]["observations"].append(row["run"])
        tables["selection_buckets"].setdefault(row["bucket"], {
            "observations": [], "groups": set(), "pairs": 0, "front_rows": 0})
        tables["selection_buckets"][row["bucket"]]["observations"].append(row["run"])

    observations_bucket = {row["observation_digest"]: row["bucket"] for row in observations}

    def tables_for(sha):
        return (tables["support_strata"][label_of[sha]],
                tables["selection_buckets"][observations_bucket[sha]])

    # pairs: exact per (group, observation) from the singleton runs.
    for group_key, group in singleton_groups.items():
        for sha, pairs in group["pairs_by_sha"].items():
            for table in tables_for(sha):
                table["pairs"] += pairs
                table["groups"].add(group_key)
    # front rows: each combined front row names the observation it came from.
    seen_rows = 0
    for group_key, group in combined_groups.items():
        for row in group["front"]:
            for table in tables_for(row["observation"]):
                table["front_rows"] += 1
            seen_rows += 1
    for name, table in tables.items():
        for entry in table.values():
            entry["groups"] = len(entry["groups"])
    return tables, seen_rows


def _counts(out, evidence_count):
    groups = out["groups"]
    return {"observations_submitted": len(out["refused"]) + evidence_count
            + out["duplicate_observations"],
            "evidence": evidence_count, "refused": len(out["refused"]),
            "duplicate_observations": out["duplicate_observations"],
            "groups": len(groups),
            "pairs": sum(g["pairs"] for g in groups.values()),
            "front_rows": sum(len(g["front"]) for g in groups.values()),
            "groups_empty_front": sum(1 for g in groups.values() if not g["front"]),
            "pairs_le_front": sum(1 for g in groups.values() if g["pairs"] < len(g["front"]))}


def main(argv=None):
    parser = argparse.ArgumentParser(description=__doc__.splitlines()[0])
    parser.add_argument("--observations", type=int, required=True, choices=(12, 24))
    parser.add_argument("--from-receipt", default=None,
                        help="pin the exact observation list of a prior receipt (.json/.json.gz)")
    parser.add_argument("--accept-observation-drift", action="store_true",
                        help="record (never hide) pinned observations whose stored bytes moved")
    parser.add_argument("--root", default=str(REPO))
    parser.add_argument("--out", default=None)
    parser.add_argument("--scan-limit", type=int, default=200)
    parser.add_argument("--limit", type=int, default=8)
    parser.add_argument("--batch-size", type=int, default=3)
    parser.add_argument("--placement-profile", default=DEFAULT_PROFILE)
    parser.add_argument("--head", default=None, help="declared HEAD (cross-checked)")
    parser.add_argument("--branch", default=None, help="declared branch (cross-checked)")
    args = parser.parse_args(argv)

    env = _env_snapshot()
    bad = [name for name, value in env["threads"].items() if value != "1"]
    if bad or env["HORNLAB_GPU_LOCK"] != "refuse" or env["HORNLAB_BL_REAL_TESTS"] != "0":
        raise SystemExit("refusing to run: thread caps must be 1, HORNLAB_GPU_LOCK=refuse, "
                         f"HORNLAB_BL_REAL_TESTS=0 (bad thread env {bad}, "
                         f"lock {env['HORNLAB_GPU_LOCK']!r}, "
                         f"BL {env['HORNLAB_BL_REAL_TESTS']!r})")

    root = Path(args.root).resolve()
    out_dir = Path(args.out) if args.out else root / "docs/evidence/archive_pilot_2026-12-14"
    out_dir.mkdir(parents=True, exist_ok=True)
    started = time.perf_counter()
    wall_start = time.time()
    input_files = _input_files(root)
    input_before = _hash_files(root, input_files)

    # 1. spec bytes + parsed contract (read-only).
    spec_path = root / SPEC_PATH
    spec_bytes_sha = sha256_file(spec_path)
    import yaml
    spec_doc = yaml.safe_load(spec_path.read_text(encoding="utf8"))
    parsed = C.parse_system_spec_dict(spec_doc)
    if parsed.fidelity != "screen_only":
        raise SystemExit("spec is not screen_only")

    # 2. inventory window + eligibility + stratified selection.
    inv_started = time.perf_counter()
    inventory = HA.inventory_runs(root / "runs", limit=args.scan_limit)
    global _ALIASES, _RUNS_ROOT
    _ALIASES = dict(inventory.run_aliases)
    _RUNS_ROOT = (root / "runs").resolve()
    eligible, ineligible = _eligible(inventory.assets)
    selection = _select(eligible, args.observations)
    pinned, pinned_sha, pinned_end = None, None, None
    if args.from_receipt:
        pinned, pinned_sha, pinned_end = _load_pinned(args.from_receipt)
        selection = _select(eligible, 24)
    inventory_s = time.perf_counter() - inv_started

    if pinned is None:
        observations = [{"run": o["run"], "design": o["design"], "asset_id": o["asset_id"]}
                        for o in selection["observations"]]
        tagged_rows = selection["observations"]
    else:
        observations = [{"run": o["run"], "design": o["design"], "asset_id": o["asset_id"]}
                        for o in pinned]
        tagged_rows = [{**o, "role": o.get("role") or "pinned"} for o in pinned]
    resolved = []
    drift = []
    for index, (item, tagged) in enumerate(zip(observations, tagged_rows)):
        asset = ids.exact_asset(root / "runs", item["run"], item["design"], item["asset_id"])
        digest = ids.observation_digest(asset)
        if pinned is not None and digest != pinned[index]["observation_digest"]:
            changed = []
            for path in _observation_files(asset):
                if path.is_file() and pinned_end is not None and (
                        path.stat().st_mtime > float(pinned_end)):
                    changed.append({"file": str(path),
                                    "mtime_local": time.strftime(
                                        "%Y-%m-%dT%H:%M:%S", time.localtime(path.stat().st_mtime)),
                                    "sha256": sha256_file(path)[:16]})
            drift.append({"run": item["run"], "design": item["design"],
                          "asset_id": item["asset_id"],
                          "recorded": pinned[index]["observation_digest"],
                          "current": digest,
                          "files_written_after_receipt": changed})
        resolved.append({
            **tagged,
            "observation_digest": digest,
            "family": asset.geometry.family, "brief_id": asset.geometry.brief_id,
            "bucket": f"{asset.geometry.family or 'UNKNOWN'}|{(asset.geometry.brief_id or 'UNKNOWN')[:40]}",
            "quality": asset.quality,
            "freq_lo_hz": float(asset.freqs_hz[0]), "freq_hi_hz": float(asset.freqs_hz[-1])})
    if drift and not args.accept_observation_drift:
        raise SystemExit(
            "pinned observation(s) changed since the source receipt; refusing to silently use "
            "different bytes. Re-run with --accept-observation-drift to record the change and "
            "proceed: " + json.dumps(drift))
    observation_by_sha = {r["observation_digest"]: r["run"] for r in resolved}
    checks, timings = {}, {}

    profile = args.placement_profile
    limit = args.limit
    batch_size = args.batch_size

    # 3. one-shot pilot.
    oneshot, timings["oneshot"] = _call(root, observations, spec_doc, limit=limit,
                                        batch_size=batch_size, checkpoints=None,
                                        profile=profile)
    digest_oneshot = _output_digest(oneshot)
    payloads = oneshot["evidence"]
    body_profiles = {p.get("placement_profile") for p in payloads.values()}
    body_policies = {p.get("placement_policy_id") for p in payloads.values()}
    recipe = {p.get("recipe_sha256") for p in payloads.values()}
    catalog = next(iter(payloads.values())).get("catalog") if payloads else None
    driver_ids = sorted(catalog) if catalog else []
    checks["placement_profile_from_body"] = {
        "status": "PASS" if body_profiles == {profile}
        and body_policies == {FREESTANDING_POLICY_ID} and profile == "freestanding" else "FAIL",
        "declared_profile": profile, "body_profiles": sorted(body_profiles),
        "body_policy_ids": sorted(body_policies),
        "freestanding_policy_id": FREESTANDING_POLICY_ID}
    checks["recipe_and_catalog_frozen"] = {
        "status": "PASS" if len(recipe) == 1 and all(p.get("catalog") == catalog
                                                    for p in payloads.values()) else "FAIL",
        "recipe_sha256": sorted(recipe), "catalog_entries": len(driver_ids)}

    # 3a. full-group candidate oracle: the exact rows each front was computed from.
    #     Same inputs, same frozen profile; only the opt-in candidate exposure differs.
    oracle, timings["candidate_oracle"] = _call(
        root, observations, spec_doc, limit=limit, batch_size=batch_size, checkpoints=None,
        profile=profile, include_candidates=True)
    checks["front_bruteforce_full_group_candidates"] = _candidate_oracle(
        oracle, oneshot["groups"])
    checks["front_row_accounting"] = _front_row_accounting(oneshot["groups"])

    # 4. incremental with one deliberate interruption, then resume.
    chunks = {}
    try:
        _call(root, observations, spec_doc, limit=limit, batch_size=batch_size,
              checkpoints=chunks, profile=profile, stop_after=1)
        interrupted = False
    except InterruptedError:
        interrupted = True
    resumed, timings["incremental_resume"] = _call(
        root, observations, spec_doc, limit=limit, batch_size=batch_size,
        checkpoints=chunks, profile=profile)
    digest_incremental = _output_digest(resumed)
    checks["incremental_interrupted"] = {
        "status": "PASS" if interrupted and len(chunks) <= len(resolved) else "FAIL",
        "interrupted": interrupted, "checkpoints_before_resume": len(chunks)}
    checks["oneshot_vs_incremental"] = {
        "status": "PASS" if digest_incremental == digest_oneshot else "FAIL",
        "oneshot_output_sha256": digest_oneshot,
        "incremental_output_sha256": digest_incremental}

    # 5. order permutation after canonicalization.
    permuted, timings["permutation"] = _call(root, observations[::-1], spec_doc, limit=limit,
                                             batch_size=batch_size, checkpoints=None,
                                             profile=profile)
    checks["order_permutation"] = {
        "status": "PASS" if _output_digest(permuted) == digest_oneshot else "FAIL",
        "permuted_output_sha256": _output_digest(permuted),
        "note": "preview_archive canonicalises by observation digest, not by input order"}

    # 6. stale checkpoint (built for limit, used at limit+1) is ignored, not reused.
    fresh_chunks = copy.deepcopy(chunks)
    stale_limit = limit + 1
    stale_out, timings["stale_limit_plus_one"] = _call(
        root, observations, spec_doc, limit=stale_limit, batch_size=batch_size,
        checkpoints=fresh_chunks, profile=profile)
    fresh_stale, timings["fresh_limit_plus_one"] = _call(
        root, observations, spec_doc, limit=stale_limit, batch_size=batch_size,
        checkpoints=None, profile=profile)
    checks["stale_checkpoint_ignored"] = {
        "status": "PASS" if _output_digest(stale_out) == _output_digest(fresh_stale)
        and len(fresh_chunks) == len(chunks) + len(stale_out["evidence"]) else "FAIL",
        "stale_limit": limit, "used_limit": stale_limit,
        "checkpoints_before": len(chunks), "checkpoints_after": len(fresh_chunks),
        "recomputed_output_sha256": _output_digest(stale_out),
        "fresh_output_sha256": _output_digest(fresh_stale)}

    # 7. damaged / malformed / foreign checkpoint refusal (exact messages).
    def _refusal(mutate, expected):
        probe = copy.deepcopy(chunks)
        mutate(probe)
        try:
            _call(root, observations, spec_doc, limit=limit, batch_size=batch_size,
                  checkpoints=probe, profile=profile)
        except ValueError as exc:
            return {"status": "PASS" if expected in str(exc) else "FAIL",
                    "expected": expected, "raised": str(exc)}
        return {"status": "FAIL", "expected": expected, "raised": None}

    def _damage(probe):
        key = sorted(probe)[0]
        checksum, payload = probe[key]
        broken = dict(payload)
        broken["quality"] = "tampered"
        probe[key] = (checksum, broken)

    def _malform(probe):
        key = sorted(probe)[0]
        probe[key] = (probe[key][0],)

    def _foreign(probe):
        keys = sorted(probe)
        first, second = probe[keys[0]], probe[keys[1]]
        probe[keys[0]] = (first[0], second[1])

    checks["damaged_checkpoint_refused"] = _refusal(_damage, "damaged archive checkpoint")
    checks["malformed_checkpoint_refused"] = _refusal(_malform, "malformed archive checkpoint")
    checks["foreign_checkpoint_refused"] = _refusal(_foreign, "damaged archive checkpoint")

    # 8. per-observation payload parity + stratum attribution (singleton runs).
    singleton_groups, parity_bad, pair_mismatch, missing_front = {}, [], [], []
    singles_started = time.perf_counter()
    for item, row in zip(observations, resolved):
        single, _ = _call(root, [item], spec_doc, limit=limit, batch_size=1,
                          checkpoints=None, profile=profile)
        sha = row["observation_digest"]
        if single["evidence"].get(sha) != payloads.get(sha):
            parity_bad.append(sha)
        for group_key, group in single["groups"].items():
            entry = singleton_groups.setdefault(group_key, {"pairs": 0,
                                                           "pairs_by_sha": {},
                                                           "front": []})
            entry["pairs"] += group["pairs"]
            entry["pairs_by_sha"][sha] = entry["pairs_by_sha"].get(sha, 0) + group["pairs"]
            entry["front"].extend(group["front"])
    timings["per_observation_singletons"] = {"wall_s": round(time.perf_counter() - singles_started, 4),
                                             "calls": len(observations)}
    for group_key, group in oneshot["groups"].items():
        single = singleton_groups.get(group_key)
        if single is None or single["pairs"] != group["pairs"]:
            pair_mismatch.append({"group": group_key, "combined": group["pairs"],
                                  "singletons": None if single is None else single["pairs"]})
        union = {row["placement"] for row in (single["front"] if single else [])}
        for row in group["front"]:
            if row["placement"] not in union:
                missing_front.append({"group": group_key, "row": row})
    combined_pairs = sum(g["pairs"] for g in oneshot["groups"].values())
    singleton_pairs = sum(g["pairs"] for g in singleton_groups.values())
    checks["singleton_payload_parity"] = {
        "status": "PASS" if not parity_bad else "FAIL", "mismatched": parity_bad}
    checks["pair_count_additivity"] = {
        "status": "PASS" if not pair_mismatch and combined_pairs == singleton_pairs else "FAIL",
        "combined_pairs": combined_pairs, "singleton_pairs": singleton_pairs,
        "mismatched_groups": pair_mismatch}
    checks["front_subset_of_singleton_fronts"] = {
        "status": "PASS" if not missing_front else "FAIL", "missing": missing_front[:5]}

    # 9. front vs brute force.
    per_group_front, brute_failures, routine, long_check = _front_checks(oneshot["groups"])
    checks["front_nondominated_vs_bruteforce"] = {
        "status": "PASS" if not brute_failures else "FAIL",
        "scope": "returned front rows only (row-level nondominance); the full candidate "
                 "oracle is front_bruteforce_full_group_candidates",
        "groups": len(per_group_front), "failures": brute_failures,
        "front_paths": sorted({v["path"] for v in per_group_front.values()})}
    checks["front_routine_vs_bruteforce"] = {
        "status": "PASS" if all(v["identical"] for v in routine) and long_check["identical"]
        else "FAIL",
        "per_group": routine, "long_tie_case": long_check,
        "note": "portfolio._preview_front is the routine preview_archive calls; exercised per "
                "group on the pilot's own axis values plus constructed dominated and duplicate "
                "rows, and on a 523-row case that takes its divide-and-conquer path"}

    # 10. counts and strata.
    evidence_count = len(payloads)
    counts = _counts(oneshot, evidence_count)
    assemblies = set()
    for payload in payloads.values():
        for driver in payload["drivers"]:
            for box in driver.get("boxes", []):
                assemblies.add(box["assembly_sha256"])
    front_assemblies = {row["placement"] for g in oneshot["groups"].values() for row in g["front"]}
    counts["unique_assembly_ids_in_evidence"] = len(assemblies)
    counts["unique_assembly_ids_on_fronts"] = len(front_assemblies)
    counts["front_assemblies_seen_in_evidence"] = len(front_assemblies & assemblies)
    strata, front_rows_attributed = _strata(payloads, singleton_groups, oneshot["groups"],
                                            resolved)
    counts["front_rows_attributed_to_strata"] = front_rows_attributed

    # 11. git + sources (hashes taken after every import the evaluator performs).
    git = _git_from_files(root)
    git["declared_head"] = args.head
    git["declared_branch"] = args.branch
    git["head_matches_declared"] = (args.head is None and args.branch is None) or (
        git["sha"] == args.head and git["branch"] == args.branch)

    payload = {
        "kind": KIND,
        "head": {"sha": git["sha"], "branch": git["branch"],
                 "declared_sha": args.head, "declared_branch": args.branch,
                 "matches_declared": git["head_matches_declared"],
                 "source": git["source"],
                 "note": "read from .git/HEAD and refs; this lane never invokes git"},
        "environment": env,
        "spec": {"path": SPEC_PATH, "sha256": spec_bytes_sha,
                 "parsed_digest": ids.digest(json.loads(json.dumps(
                     dataclasses.asdict(parsed)))),
                 "mode": parsed.mode, "fidelity": parsed.fidelity,
                 "experiment_id": parsed.experiment_id,
                 "horn_asset_declaration": parsed.horn.asset_id,
                 "target": json.loads(json.dumps(dataclasses.asdict(parsed.target))),
                 "note": "bytes hashed as read from disk; the parsed contract is what "
                         "preview_archive receives"},
        "request": {"observations": args.observations, "limit": limit,
                    "batch_size": batch_size, "scan_limit": args.scan_limit,
                    "drivers": None, "driver_ids": driver_ids,
                    "driver_catalog_digest": ids.digest(catalog) if catalog else None,
                    "recipe_sha256": sorted(recipe),
                    "placement_profile_declared": profile,
                    "placement_profile_from_body": sorted(body_profiles),
                    "placement_policy_id": sorted(body_policies),
                    "selection_policy": "select_diverse_assets(k=24) round-robin over "
                                        "(family, brief[:40]); eligible = loadable quality "
                                        "with p_balloon; N-4 stratified + duplicate_occurrence "
                                        "pair + distinct_response pair",
                    "selection_mode": "pinned" if pinned is not None else "fresh",
                    "pinned_receipt": str(args.from_receipt) if args.from_receipt else None,
                    "pinned_receipt_sha256": pinned_sha,
                    "pinned_drift_accepted": bool(args.accept_observation_drift),
                    "seed": "deterministic-no-rng"},
        "inventory": {"runs_root": str(inventory.runs_root), "scan_limit": args.scan_limit,
                      "runs_scanned": inventory.runs_scanned,
                      "design_dirs_scanned": inventory.design_dirs_scanned,
                      "skipped_dirs": inventory.skipped_dirs,
                      "duplicates_collapsed": inventory.duplicates_collapsed,
                      "assets_total": len(inventory.assets),
                      "by_quality": inventory.quality_counts(),
                      "eligible": len(eligible), "ineligible": len(ineligible),
                      "ineligible_examples": list(ineligible[:20]),
                      "buckets": _bucket_census(eligible),
                      "aliases_used": {"duplicate_occurrence":
                                       [str(p) for p in selection["aliases"][1]] if
                                       selection["aliases"] else None,
                                       "distinct_response":
                                       [selection["sibling"][0].asset_id,
                                        selection["sibling"][1].asset_id]},
                      "stratified_lost": [dict(row) for row in selection["stratified_lost"]],
                      "wall_s": round(inventory_s, 4)},
        "observations": resolved,
        "pinned_drift": drift,
        "evidence": payloads,
        "refused": oneshot["refused"],
        "duplicate_observations": oneshot["duplicate_observations"],
        "groups": oneshot["groups"],
        "output_sha256": digest_oneshot,
        "checkpoint": {"entries": _checkpoint_rows(chunks, observation_by_sha),
                       "count": len(chunks),
                       "note": "key = digest([archive-preview-v1, recipe, observation, spec, "
                               "catalog, limit, placement_profile]); checksum = "
                               "digest([key, payload]); caller-owned, in memory only"},
        "timings": {**timings,
                    "total_wall_s": round(time.perf_counter() - started, 4),
                    "peak_working_set_mib": _peak_mib()},
        "counts": counts,
        "front_per_group": per_group_front,
        "strata": strata,
        "checks": checks,
        "source_files": _import_closure(root),
        "limits": {"cpu_budget_s": 900, "observed_total_wall_s": None,
                   "memory_budget_mib": 4096,
                   "gpu_or_solves_used": False,
                   "note": "screen_only CPU preview; no solver, mesh, stage or GPU call"},
    }
    payload["limits"]["observed_total_wall_s"] = payload["timings"]["total_wall_s"]

    failures = [name for name, value in checks.items() if value["status"] == "FAIL"]
    wall_end = time.time()
    binding = _bind_inputs(root, input_files, input_before)
    core = {"hornlab_search/system/portfolio.py": binding["start"].get(
                "hornlab_search/system/portfolio.py"),
            "hornlab_search/system/preview_identity.py": binding["start"].get(
                "hornlab_search/system/preview_identity.py")}
    core_end = {"hornlab_search/system/portfolio.py": binding["end"].get(
                    "hornlab_search/system/portfolio.py"),
                "hornlab_search/system/preview_identity.py": binding["end"].get(
                    "hornlab_search/system/preview_identity.py")}
    payload["input_binding"] = {"status": binding["status"],
                                "files_hashed": binding["files_hashed"],
                                "changed": binding["changed"], "added": binding["added"],
                                "removed": binding["removed"],
                                "start": binding["start"], "end": binding["end"],
                                "rule": "start digests are taken before any inventory or "
                                        "preview work; the same set is re-hashed after the "
                                        "pilot. Any difference marks the receipt INVALID."}
    payload["evaluator_core"] = {"start": core, "end": core_end,
                                 "note": "portfolio.py owns the pilot and preview_identity.py "
                                         "owns the observation digest; both changed after the "
                                         "pilot brief was written, so their exact bytes are "
                                         "recorded here"}
    payload["wall_clock"] = {
        "start_local": time.strftime("%Y-%m-%dT%H:%M:%S%z", time.localtime(wall_start)),
        "end_local": time.strftime("%Y-%m-%dT%H:%M:%S%z", time.localtime(wall_end)),
        "start_epoch_s": round(wall_start, 3), "end_epoch_s": round(wall_end, 3),
        "elapsed_s": round(wall_end - wall_start, 3)}
    status = "OK" if binding["status"] == "OK" and not failures else (
        binding["status"] if binding["status"] != "OK" else "FAILED CHECKS")
    payload["status"] = status
    payload["summary"] = {"observations": args.observations, "status": status,
                          "checks": {name: value["status"] for name, value in checks.items()},
                          "failed_checks": failures}
    target = out_dir / f"pilot_{args.observations}.json"
    target.write_text(json.dumps(payload, sort_keys=True, indent=1, allow_nan=False) + "\n",
                      encoding="utf8")
    print(json.dumps({"written": str(target), "sha256": sha256_file(target),
                      "bytes": target.stat().st_size, "status": status,
                      "input_binding": {"status": binding["status"],
                                        "changed": sorted(binding["changed"]),
                                        "files_hashed": binding["files_hashed"]},
                      "evaluator_core": payload["evaluator_core"],
                      "wall_clock": payload["wall_clock"],
                      "output_sha256": digest_oneshot,
                      "counts": counts, "timings": payload["timings"],
                      "checks": payload["summary"]["checks"]}, indent=1, sort_keys=True))
    return 0 if status == "OK" else 1


def _bucket_census(assets):
    counts = {}
    for asset in assets:
        key = f"{asset.geometry.family or 'UNKNOWN'}|{(asset.geometry.brief_id or 'UNKNOWN')[:40]}"
        counts[key] = counts.get(key, 0) + 1
    return dict(sorted(counts.items()))


if __name__ == "__main__":
    raise SystemExit(main())
