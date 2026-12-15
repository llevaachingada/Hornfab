"""Read-only inventory of historical installed-field identity exposure (2026-12-14 audit P0-C).

Answers, with counts and example paths, five bounded questions:

1. How many stored installed *fields* exist, and does each field's own ``freqs_hz`` vector agree
   with the grid its record declares (``grid_id`` / ``n_frequencies`` / ``frequencies``)?
2. How many stored *score* records are pre-manifest v2 (identity-blind to driver exit) versus v3?
3. Is there any evidence that a v2 record was produced at a non-legacy driver exit (the reverse
   collision), i.e. a v2 record whose case/session carries an exit that is not 18 mm / 2 deg?
4. Did any search row actually consume a legacy v2 cache hit (``speaker_cache: hit`` with a legacy
   schema) rather than solving?
5. Is the frozen Queue-2 runtime (``hornlab-runtime-rev6d``) exposed: are the running configs on the
   legacy exit, and does its code contain the driver-exit mesh fix?

Nothing is written outside this directory; no cache is modified; no solve is run. A classification
is a statement about *recorded evidence*, never about acoustic merit.
"""
from __future__ import annotations

import hashlib
import json
from collections import Counter, defaultdict
from pathlib import Path

import numpy as np

REPO = Path(__file__).resolve().parents[4]
OUT = Path(__file__).resolve().parents[1] / "data"
V2 = "hornlab-speaker-fitness-cache-v2"
V3 = "hornlab-speaker-fitness-cache-v3"


def read_json(path: Path):
    try:
        return json.loads(path.read_text(encoding="utf-8"))
    except (OSError, ValueError):
        return None


def read_freqs(path: Path):
    try:
        with np.load(path, allow_pickle=False) as z:
            return np.asarray(z["freqs_hz"], dtype=float), tuple(int(v) for v in np.asarray(z["pressure"]).shape)
    except Exception as exc:  # noqa: BLE001 - unreadable is a classification, not a crash
        return None, repr(exc)


def classify_field(case_dir: Path) -> dict:
    case = read_json(case_dir / "case.json") or {}
    freqs, shape = read_freqs(case_dir / "fields.npz") if (case_dir / "fields.npz").is_file() else (None, None)
    declared = case.get("frequencies") if case.get("frequencies") is not None else case.get("n_frequencies")
    grid_id = case.get("grid_id")
    has_manifest = isinstance(case.get("physical_inputs"), dict)
    exit_info = (case.get("physical_inputs") or {}).get("driver_exit") if has_manifest else None
    agrees = None
    if isinstance(freqs, np.ndarray) and isinstance(declared, int):
        agrees = int(freqs.size) == int(declared)
        if agrees and isinstance(shape, tuple) and len(shape) == 4:
            agrees = shape[0] == int(freqs.size)
        if agrees and isinstance(grid_id, str):
            # grid id is g<N>_<hash> of the rounded vector
            from hornlab_search.system.speaker_solve import grid_id as grid_id_of
            agrees = grid_id_of(freqs) == grid_id
    return {
        "path": str(case_dir.relative_to(REPO)), "design_hash": case.get("design_hash"),
        "status": case.get("status"), "frequencies_declared": declared, "grid_id": grid_id,
        "n_field_freqs": None if not isinstance(freqs, np.ndarray) else int(freqs.size),
        "fields_agree_with_record": agrees, "physical_manifest": has_manifest,
        "driver_exit": exit_info, "pose_offset_mm": case.get("pose_offset_mm"),
        "half": case.get("half"), "model": case.get("model"),
    }


def classify_score(path: Path) -> dict:
    rec = read_json(path) or {}
    schema = rec.get("cache_schema")
    case = read_json(path.parent / "case.json") or {}
    manifest = case.get("physical_inputs") if isinstance(case.get("physical_inputs"), dict) else None
    exit_info = (manifest or {}).get("driver_exit")
    freqs, shape = (None, None)
    if (path.parent / "fields.npz").is_file():
        freqs, shape = read_freqs(path.parent / "fields.npz")
    agrees = None
    if isinstance(freqs, np.ndarray) and rec.get("n_frequencies") is not None:
        agrees = int(freqs.size) == int(rec["n_frequencies"])
        if agrees and isinstance(shape, tuple) and len(shape) == 4:
            agrees = shape[0] == int(freqs.size)
    return {
        "path": str(path.relative_to(REPO)), "schema": schema, "grid_id": rec.get("grid_id"),
        "n_frequencies": rec.get("n_frequencies"), "n_field_freqs": None if not isinstance(freqs, np.ndarray) else int(freqs.size),
        "fields_agree_with_score": agrees, "pose_offset_mm": rec.get("pose_offset_mm"),
        "driver_exit": exit_info,
    }


def classify_record(rec: dict, schema: str) -> str:
    if rec["fields_agree_with_score"] is False:
        return "AFFECTED"
    if schema == V3 and rec.get("driver_exit") is not None:
        exit_ = rec["driver_exit"]
        if exit_.get("legacy") is False:
            return "VERIFIED"
        return "VERIFIED" if rec["fields_agree_with_score"] is True else "AMBIGUOUS"
    if schema == V2:
        # no exit record; agreement of bytes is all we can prove
        return "AMBIGUOUS"
    return "UNKNOWN"


def main() -> int:
    lines: list[str] = []
    summary: dict = {}

    # 1/2/3 -- stored fields and scores in every cache root we can see (runtime copies excluded)
    field_roots = []
    for p in REPO.glob("**/speaker_cases/*/*/fields.npz"):
        if "hornlab-runtime" in str(p) or "\\.venv" in str(p):
            continue
        field_roots.append(p.parent)
    fields = [classify_field(d) for d in sorted(field_roots)]
    lines.append(f"installed field directories under the canonical checkout (runtime copies excluded): {len(fields)}")
    agree = Counter(str(f["fields_agree_with_record"]) for f in fields)
    lines.append(f"  fields vs their own record (grid/count/shape): {dict(agree)}")
    exits = Counter(json.dumps(f["driver_exit"], sort_keys=True) for f in fields if f["physical_manifest"])
    lines.append(f"  v3 fields by recorded driver exit: {dict(exits)}")
    lines.append(f"  v2/unknown-manifest fields: {sum(1 for f in fields if not f['physical_manifest'])}")
    summary["fields_total"] = len(fields)
    summary["fields_agreement"] = dict(agree)
    summary["fields_exit"] = dict(exits)

    scores = []
    for p in REPO.glob("**/speaker_cases/*/*/score.json"):
        if "hornlab-runtime" in str(p) or "\\.venv" in str(p):
            continue
        scores.append(classify_score(p))
    lines.append(f"\nstored installed score records (runtime copies excluded): {len(scores)}")
    by_schema = Counter(str(s["schema"]) for s in scores)
    lines.append(f"  schema: {dict(by_schema)}")
    classified = Counter()
    examples: dict[str, list[str]] = defaultdict(list)
    for s in scores:
        label = classify_record(s, s["schema"])
        classified[label] += 1
        if len(examples[label]) < 6:
            examples[label].append(s["path"])
    lines.append(f"  classification: {dict(classified)}")
    for label, paths in examples.items():
        lines.append(f"    {label}: " + "; ".join(paths))
    summary["scores_total"] = len(scores)
    summary["scores_schema"] = dict(by_schema)
    summary["scores_classification"] = dict(classified)

    # 4 -- did any search row consume a cache hit?
    rows: Counter = Counter()
    hit_examples: list[str] = []
    for nd in REPO.glob("runs/**/search.ndjson"):
        try:
            with nd.open("r", encoding="utf-8") as fh:
                for line in fh:
                    if '"speaker_cache"' not in line:
                        continue
                    try:
                        row = json.loads(line)
                    except ValueError:
                        rows["unparsable"] += 1
                        continue
                    cache = None
                    stack = [row]
                    while stack:
                        node = stack.pop()
                        if isinstance(node, dict):
                            if "speaker_cache" in node and cache is None:
                                cache = node["speaker_cache"]
                            stack.extend(node.values())
                        elif isinstance(node, list):
                            stack.extend(node)
                    if cache is not None:
                        rows[str(cache)] += 1
                        if str(cache) == "hit" and len(hit_examples) < 6:
                            hit_examples.append(str(nd.relative_to(REPO)))
        except OSError:
            continue
    lines.append(f"\nsearch rows that recorded speaker_cache: {dict(rows)}")
    if hit_examples:
        lines.append("  examples of 'hit': " + "; ".join(hit_examples))
    summary["search_cache_rows"] = dict(rows)

    # 5 -- the frozen runtime and the running queue configs
    runtime = Path("C:/Users/hunte/Hrns/hornlab-runtime-rev6d")
    lines.append(f"\nfrozen runtime {runtime}: exists={runtime.is_dir()}")
    if runtime.is_dir():
        sf = runtime / "hornlab_search" / "search" / "speaker_fitness.py"
        types_py = runtime / "hornlab_search" / "types.py"
        has_identity = sf.is_file() and "physical_identity" in sf.read_text(encoding="utf-8", errors="replace")
        has_exit = types_py.is_file() and "driver_exit" in types_py.read_text(encoding="utf-8", errors="replace")
        lines.append(f"  speaker_fitness has physical identity: {has_identity}; "
                     f"MeshSpec has driver_exit: {has_exit}")
        summary["runtime_has_identity"] = bool(has_identity)
        summary["runtime_has_exit"] = bool(has_exit)
    queue = REPO / "runs" / "nights" / "rev6_queue2_2026-12-12.yaml"
    qtext = queue.read_text(encoding="utf-8", errors="replace") if queue.is_file() else ""
    cfg_paths = []
    for token in qtext.split():
        if token.endswith(".yaml") and "campaign_rev6" in token:
            cfg_paths.append(token.replace(",", "").strip())
    lines.append("  queue configs named: " + ", ".join(sorted(set(cfg_paths))))
    exits_seen = Counter()
    for rel in sorted(set(cfg_paths)):
        path = REPO / rel
        if not path.is_file():
            continue
        text = path.read_text(encoding="utf-8", errors="replace")
        for key in ("exit_radius_mm", "exit_angle_deg", "fitness"):
            for line2 in text.splitlines():
                if key in line2:
                    exits_seen[f"{key}: {line2.strip()}"] += 1
    lines.append("  queue config exit/fitness lines: " + json.dumps(dict(exits_seen), indent=2))
    summary["queue_config_lines"] = dict(exits_seen)

    OUT.mkdir(parents=True, exist_ok=True)
    text = "\n".join(lines)
    (OUT / "identity_exposure.txt").write_text(text + "\n", encoding="utf-8")
    (OUT / "identity_exposure.json").write_text(json.dumps(
        {"summary": summary, "fields": fields, "scores": scores}, indent=1), encoding="utf-8")
    print(text)
    return 0


if __name__ == "__main__":
    raise SystemExit(main())
