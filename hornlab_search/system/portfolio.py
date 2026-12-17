"""Stage 3 portfolio screening: diverse saved horns under ONE identical CPU budget.

Rules (master doc §6.2/§10.4 Stage 3):
* Selection is stratified by (family, brief) coverage FIRST, never by a scalar objective.
  v7/v9 horn J values are NOT loaded here at all — they exist in different objective versions
  and must never be compared "as if common"; this module simply never reads them.
* Every selected horn gets the IDENTICAL inner budget: same driver set, same spec ranges,
  same box sample size, same crossover grid (via :func:`optimize.run_pilot`).
* A second, independent screen approximation (plane-cuts -6 dB width, max of H/V planes)
  runs beside the balloon screen; disagreements are REPORTED rows, not silent corrections
  (false-negative visibility). Nothing is deleted silently: ineligible candidates, design-hash
  duplicates and round-robin depth skips all keep reported lost rows with a reason (only the
  round-robin depth tail is bounded, for report size).
* Outputs are deterministic; reruns reproduce byte-identical reports and ids.

**Intra-group fronts (archive pilot).**  :func:`preview_archive` is CPU-only and report-only.
It buckets candidate rows by ``_group_key`` -- (brief, target, quality, support, XO band) -- and
keeps one exact non-dominated set per group over *every* candidate in that group (one global
pass after all evidence is collected; there is no local top-k and no per-observation
pre-selection).  Rows from different group keys are not comparable and are never mixed.
``include_candidates=True`` exposes those rows so an external verifier can compare the returned
front against a brute-force non-dominated set without re-implementing the reducer here.

**Historical pilot counts are CLOSED (2026-12-14).**  The earlier counts `12 -> 280/140` and
`24 -> 464/136/17` (input SHA ``b512f00a…``) have no retained input list, so they cannot be
recomputed or audited; no recovery is attempted and no number from them is used.  They are
superseded by the reproducible pilot in ``docs/evidence/archive_pilot_2026-12-14/`` (explicit
observation digests, freestanding policy, recorded spec/catalogue/recipe bytes).
"""
from __future__ import annotations

import threading
from dataclasses import dataclass, field
from typing import Any, Mapping, Sequence

import numpy as np
from hornlab_search.system import contracts as C, optimize, score
from hornlab_search.system import horn_assets as HA
from hornlab_search.system import horn_import, provenance

__all__ = ["PortfolioResult", "select_diverse_assets", "run_portfolio", "cuts_beamwidth_by_xo",
           "preview_archive", "bruteset_front", "front_scaling_table", "select_cohort",
           "archive_discovery", "COHORT_POLICY_ID"]

#: Disagreement tolerance between the balloon-radius screen and the cuts-width screen (deg).
SCREEN_DISAGREE_TOL_DEG = 8.0


@dataclass(frozen=True)
class PortfolioResult:
    asset_summary: tuple[dict, ...]
    rows: tuple[dict, ...]
    report: Mapping[str, str]
    meta: dict[str, Any] = field(default_factory=dict)

    def to_manifest_payload(self) -> dict[str, Any]:
        return {
            "kind": "system_portfolio_v0",
            "study_id": self.meta.get("study_id"),
            "asset_summary": list(self.asset_summary),
            "rows": list(self.rows),
            "meta": dict(self.meta),
        }


def _bucket(asset: C.HornAsset) -> str:
    family = asset.geometry.family or "UNKNOWN"
    brief = asset.geometry.brief_id or "UNKNOWN"
    return f"{family}|{brief[:40]}"


def select_diverse_assets(assets: Sequence[C.HornAsset], k: int = 6) -> tuple[tuple[C.HornAsset, ...], tuple[dict, ...]]:
    """Round-robin over (family, brief) buckets, asset_id order inside each bucket.

    Deterministic; eligibility = complex-balloon-capable stored fields (the screens need them)
    and a nonempty frequency axis. Rejections stay visible in ``rejected`` rows with reasons,
    including a later candidate whose ``design_hash`` or ``asset_id`` was already selected.
    """
    eligible: dict[str, list[C.HornAsset]] = {}
    rejected: list[dict] = []
    for asset in sorted(assets, key=lambda a: (a.asset_id,)):
        if "p_balloon" not in asset.available_fields:
            rejected.append({"asset_id": asset.asset_id, "reason": "no p_balloon field",
                             "family": asset.geometry.family})
            continue
        if len(asset.freqs_hz) < 2:
            rejected.append({"asset_id": asset.asset_id, "reason": "degenerate frequency axis",
                             "family": asset.geometry.family})
            continue
        eligible.setdefault(_bucket(asset), []).append(asset)

    buckets = sorted(eligible)
    chosen: list[C.HornAsset] = []
    taken: set[str] = set()
    skipped: list[dict] = []     # design_hash / asset_id skips are lost rows, never silent
    idx = 0
    while len(chosen) < k and any(idx < len(eligible[b]) for b in buckets):
        for bucket in buckets:
            if idx < len(eligible[bucket]) and len(chosen) < k:
                asset = eligible[bucket][idx]
                chosen_by_design = {a.design_hash: a.asset_id for a in chosen}
                if asset.design_hash in chosen_by_design:
                    skipped.append({
                        "asset_id": asset.asset_id,
                        "reason": (f"design_hash {asset.design_hash} already selected "
                                   f"(asset {chosen_by_design[asset.design_hash]})"),
                        "family": asset.geometry.family})
                    continue
                if asset.asset_id in taken:
                    skipped.append({
                        "asset_id": asset.asset_id,
                        "reason": f"duplicate asset_id already selected (round-robin depth {idx})",
                        "family": asset.geometry.family})
                    continue
                taken.add(asset.asset_id)
                chosen.append(asset)
        idx += 1
    summary = [{"asset_id": a.asset_id, "design_hash": a.design_hash,
                "family": a.geometry.family, "brief_id": a.geometry.brief_id,
                "bucket": _bucket(a),
                "freq_lo_hz": a.freqs_hz[0], "freq_hi_hz": a.freqs_hz[-1],
                "n_freqs": len(a.freqs_hz), "quality": a.quality}
               for a in chosen]
    # Eligibility rejects and design_hash/duplicate skips are never truncated; only the
    # round-robin depth tail is bounded so a large inventory cannot flood the report.
    lost = rejected + skipped
    tail = [{"asset_id": a.asset_id,
             "reason": f"bucket {_bucket(a)} already filled (round-robin depth {idx})",
             "family": a.geometry.family}
            for b in buckets for a in eligible[b][idx:]]
    return tuple(chosen), tuple(lost + tail[:max(0, 16 - len(lost))])


def cuts_beamwidth_by_xo(converted: Any, xo_points: Sequence[float]) -> dict[float, float | None]:
    """Alternate diagnostic: max of measured H/V total included widths divided by two.

    Uses actual stored signed cuts and bounded frequency brackets. This is not
    the same angular statistic as the minimum radius around a balloon peak.
    Missing/censored planes yield unavailable rather than a fabricated width.
    """
    widths = optimize.horn_cut_widths_by_xo(converted.asset, xo_points)
    return {float(xo): (max(widths["H"][float(xo)], widths["V"][float(xo)]) / 2.0
                        if widths["H"][float(xo)] is not None
                        and widths["V"][float(xo)] is not None else None)
            for xo in xo_points}


def run_portfolio(spec: C.SystemSpecV1, *,
                  driver_stems: Sequence[str],
                  inventory: HA.InventoryResult | None = None,
                  runs_root: str | None = None,
                  scan_limit: int = 60,
                  k: int = 6,
                  limit_boxes: int = 8,
                  driver_ts_dir: str | None = None,
                  out_dir: str | None = None) -> PortfolioResult:
    """One portfolio pass: identical budget for every (horn, driver) cell, report-only.

    ``inventory`` may be injected (tests); otherwise a bounded newest-first scan builds one.
    """
    if inventory is None:
        inventory = HA.inventory_runs(runs_root, limit=scan_limit)
    selected, rejected = select_diverse_assets(inventory.assets, k=k)
    if not selected:
        raise C.DataQualityError("no eligible horn assets for the portfolio screen")

    rows: list[dict] = []
    asset_summary: list[dict] = []
    xo_grid = optimize._xo_grid(spec.dsp)
    for asset in selected:
        converted_balloon = horn_import.convert_asset(asset, mode="balloon")
        converted_cuts = (horn_import.convert_asset(asset, mode="cuts")
                          if {"p_h", "p_v"} <= set(asset.available_fields) else None)
        cuts_by_xo = (None if converted_cuts is None
                      else cuts_beamwidth_by_xo(converted_cuts, xo_grid))
        entry = {"asset_id": asset.asset_id, "design_hash": asset.design_hash,
                 "family": asset.geometry.family, "brief_id": asset.geometry.brief_id,
                 "freq_range_hz": [asset.freqs_hz[0], asset.freqs_hz[-1]],
                 "n_freqs": len(asset.freqs_hz),
                 "quality": asset.quality,
                 "cuts_screen_by_xo_deg": cuts_by_xo}
        asset_summary.append(entry)

        for stem in driver_stems:
            result = optimize.run_pilot(
                spec, driver_stem=stem, asset=asset,
                limit_boxes=limit_boxes, driver_ts_dir=driver_ts_dir)
            for row in result.rows:
                grow = dict(row)
                disagreement = None
                bal: dict = row["crossover_screen"]["horn_bw_deg"]
                if cuts_by_xo is not None:
                    diffs = []
                    for k, bal_v in bal.items():
                        cuts_v = cuts_by_xo.get(k)
                        if (bal_v is not None and cuts_v is not None
                                and np.isfinite(bal_v) and np.isfinite(cuts_v)):
                            diffs.append(abs(float(bal_v) - float(cuts_v)))
                    disagreement = max(diffs, default=None)
                grow["portfolio"] = {
                    "asset_id": asset.asset_id,
                    "family": asset.geometry.family,
                    "brief_id": asset.geometry.brief_id,
                    "driver": stem,
                    "alternate_cuts_half_angle_deg": cuts_by_xo,
                    "alternate_screen_note": ("max(H,V) included cut width / 2 at each XO; "
                                              "not the same statistic as minimum balloon peak radius; "
                                              "difference is diagnostic only, not model validation"),
                    "screen_disagreement_deg": disagreement,
                    "screen_disagreement_flag": bool(
                        disagreement is not None and disagreement > SCREEN_DISAGREE_TOL_DEG),
                }
                grow["row_id"] = f"{asset.asset_id[:6]}|{stem}|{row['row_id']}"
                # top-level axis aliases again (renderer convention)
                for name in ("feasible_construction", "lf_headroom", "crossover_physics",
                             "angular_field"):
                    grow[name] = row["axes"][name]
                rows.append(grow)
    rejected_rows = [
        {"row_id": f"lost|{i:02d}", "portfolio": {"asset_id": r["asset_id"],
                                                  "reason": r["reason"],
                                                  "family": r.get("family")},
         "lost_candidate": True}
        for i, r in enumerate(rejected)]
    rows_out = rows + rejected_rows
    report = score.render_report(
        rows_out, axes=("feasible_construction", "lf_headroom", "crossover_physics",
                        "angular_field"))
    study_hash = C.system_study_id({
        "experiment_id": spec.experiment_id,
        "mode": spec.mode,
        "drivers": tuple(sorted(driver_stems)),
        "assets": tuple(sorted(a.asset_id for a in selected)),
        "k": k, "limit_boxes": limit_boxes, "scan_limit": scan_limit,
        "seed": "deterministic-no-rng",
        "screen_policy": optimize.POLAR_SCREEN_POLICY,
        "note": "not a horn leaderboard; v9/v7 J never loaded",
    })
    result = PortfolioResult(
        asset_summary=tuple(asset_summary), rows=tuple(rows_out), report=report,
        meta={"study_id": study_hash,
              "system_objective_version": C.SYSTEM_OBJECTIVE_VERSION,
              "fidelity_cap": "screen_only",
              "screen_policy": optimize.POLAR_SCREEN_POLICY,
              "same_budget_per_cell": True,
              "rejected_count": len(rejected),
              "gpu_or_solves_used": False,
              "screen_disagree_tol_deg": SCREEN_DISAGREE_TOL_DEG})
    if out_dir is not None:
        case = provenance.new_case_dir("portfolio_screen", store_root=out_dir, tag="portfolio")
        provenance.write_manifest(case, result.to_manifest_payload())
        result.meta["case_dir"] = str(case)
    return result


def _preview_front(rows):
    """Exact union frontier. Bound the quadratic NSGA workspace even on all ties."""
    from ..search.nsga import fast_nondominated_sort

    if not rows:
        return []
    values = np.asarray([row["axes"] for row in rows], dtype=float)
    if not np.isfinite(values).all():
        raise ValueError("unsupported axis in archive preview")
    if len(rows) <= 512:
        return [rows[i] for i in fast_nondominated_sort(values)[0]]
    # Strict dominance is transitive. Both halves keep ties. The input ledger
    # remains intact for controls even if a row leaves the front.
    middle = len(rows) // 2
    left, right = _preview_front(rows[:middle]), _preview_front(rows[middle:])

    def survivors(a, b):
        x = np.asarray([r["axes"] for r in a])
        y = np.asarray([r["axes"] for r in b])
        for start in range(0, len(x), 128):
            block = x[start:start + 128]
            dominated = np.zeros(len(block), dtype=bool)
            for j in range(0, len(y), 512):
                other = y[j:j + 512, None, :]
                dominated |= ((other <= block).all(-1) & (other < block).any(-1)).any(0)
            for i in np.flatnonzero(~dominated):
                yield a[start + i]

    return [*survivors(left, right), *survivors(right, left)]


def _group_key(out: Mapping[str, Any], xo: Mapping[str, Any], sha: str) -> str:
    """The ONE group identity for archive candidates.

    Rows are comparable only inside the same (brief/target/quality/support/XO band)
    key.  Nothing else is mixed in and nothing is dropped: two observations with a
    different brief, target, quality, support basis or crossover band land in
    different groups by construction, so a front can never span them.
    """
    from . import preview_identity as ids

    support = [[p, out["support"][p]["source"], out["support"][p]["angles_deg"]]
               for p in ("H", "V")]
    return ids.digest([out["brief_id"] or sha, out["target"], out["quality"], support,
                       xo["hz"], xo["band_hz"], bool(any(xo["null_fraction"]))])


def bruteset_front(rows: Sequence[Mapping[str, Any]]) -> list[Mapping[str, Any]]:
    """Reference non-dominated set over ALL given rows (verification only, O(N²)).

    Deliberately naive and independent of :func:`_preview_front`: no divide and
    conquer, no batching, ties kept.  A row survives unless another row is at least
    as good on every axis and strictly better on one.  This is the yardstick an
    external verifier compares a group's returned front against; it is never used
    to produce a reported front.
    """
    out: list[Mapping[str, Any]] = []
    axes = [(i, tuple(float(v) for v in row["axes"])) for i, row in enumerate(rows)]
    for i, point in axes:
        dominated = False
        for j, other in axes:
            if i == j:
                continue
            if all(o <= p for o, p in zip(other, point)) and \
                    any(o < p for o, p in zip(other, point)):
                dominated = True
                break
        if not dominated:
            out.append(rows[i])
    return out


def _scaling_rows(n: int) -> list[dict[str, Any]]:
    """Deterministic worst-case rows: every row non-dominated (front == all rows)."""
    return [{"id": i, "axes": [float(i), float(n - i), 1.0, 2.0]} for i in range(n)]


def front_scaling_table(ns: Sequence[int] = (64, 128, 256, 512, 1024, 2048),
                        *, repeats: int = 3) -> list[dict[str, Any]]:
    """Measure :func:`_preview_front` time and peak live memory against N.

    Reported bound: ``_preview_front`` keeps one global front over N rows in
    O(N²) time worst case (a linear pass below 512 rows, then a divide-and-conquer
    whose merge is quadratic in the survivors) and O(N) live memory (the rows plus
    the survivor lists; no N×N matrix is ever materialised -- the comparisons are
    streamed in 128×512 blocks).  ``front_rows`` is the front size, so a caller can
    read the measured time per row against N directly.  Deterministic input; no
    random state, no clock in the output identity.
    """
    import time
    import tracemalloc

    table: list[dict[str, Any]] = []
    for n in ns:
        rows = _scaling_rows(int(n))
        seconds: list[float] = []
        front = _preview_front(rows)
        for _ in range(max(1, int(repeats))):
            start = time.perf_counter()
            front = _preview_front(rows)
            seconds.append(time.perf_counter() - start)
        tracemalloc.start()
        _preview_front(_scaling_rows(int(n)))
        _current, peak = tracemalloc.get_traced_memory()
        tracemalloc.stop()
        best = min(seconds)
        table.append({"rows": int(n), "front_rows": len(front),
                      "seconds": round(best, 6),
                      "microseconds_per_row": round(1e6 * best / int(n), 3),
                      "peak_kib": round(peak / 1024.0, 1),
                      "peak_bytes_per_row": round(peak / int(n), 1),
                      "path": "linear_nds" if int(n) <= 512 else "divide_and_conquer"})
    return table


def preview_archive(root, observations, spec, *, drivers=None, limit=64, batch_size=3,
                    checkpoints=None, progress=None, placement_profile=None,
                    include_candidates: bool = False, budget_s: float = 900.0):
    """CPU-only 1–24 occurrence pilot. Caller-owned in-memory checkpoints only.

    Each occurrence contains run/design and optionally asset_id. A frozen input
    hash addresses the complete evidence, never a local top-k. Resume requires
    re-reading the source. No row is authorized for installed use.

    ``include_candidates=True`` adds the per-group candidate rows (the exact rows
    the front was computed from) beside ``pairs``/``front``, so a verifier can
    brute-force every candidate of a group without rebuilding the bucket key or
    the four axes.  It is off by default: receipts stay the documented
    ``{pairs, front}`` shape and do not double in size.
    """
    import time
    from pathlib import Path
    from . import fixed_preview as fixed, preview_identity as ids

    if not 1 <= len(observations) <= 24 or type(batch_size) is not int or not 1 <= batch_size <= 24:
        raise ValueError("expected 1–24 explicit observations and batch size 1–24")
    if type(limit) is not int or not 1 <= limit <= 64:
        raise ValueError("expected 1–64 quick samples per driver")
    if any(not isinstance(x, dict) or set(x) not in ({"run", "design"}, {"run", "design", "asset_id"})
           for x in observations):
        raise ValueError("expected run/design occurrences")
    # New archive pilots default to freestanding; explicit legacy_flush
    # reproduces historical controls.  The profile is part of the frozen
    # checkpoint identity below.
    placement_profile = fixed._resolve_profile(placement_profile)
    parsed = C.parse_system_spec_dict(spec)
    if parsed.fidelity != "screen_only":
        raise ValueError("archive preview requires screen_only")
    fixed_spec = dict(spec, mode="fixed_horn")
    base = Path(root) / "examples/systems"
    catalog = fixed._catalog_snapshot(base, drivers)
    recipe = fixed._recipe()
    frozen, refused, evidence, cache = {}, [], {}, {}
    chunks = {} if checkpoints is None else checkpoints
    started = time.monotonic()
    for item in observations:
        try:
            asset = ids.exact_asset(Path(root) / "runs", item["run"], item["design"], item.get("asset_id"))
            frozen[ids.observation_digest(asset)] = (asset, dict(item, asset_id=asset.asset_id))
        except (OSError, ValueError) as exc:
            refused.append(dict(item, reason=str(exc)))
    ordered = sorted(frozen)
    for offset in range(0, len(ordered), batch_size):
        for sha in ordered[offset:offset + batch_size]:
            if time.monotonic() - started > budget_s:
                raise TimeoutError(f"archive CPU pilot reached {budget_s:g} seconds")
            asset, item = frozen[sha]
            key = ids.digest(["archive-preview-v1", recipe, sha, fixed_spec, catalog,
                              limit, placement_profile])
            if key in chunks:
                if (not isinstance(chunks[key], tuple) or len(chunks[key]) != 2
                        or not isinstance(chunks[key][1], dict)):
                    raise ValueError("malformed archive checkpoint")
                checksum, payload = chunks[key]
                if (ids.digest([key, payload]) != checksum or payload.get("observation_sha256") != sha
                        or payload.get("recipe_sha256") != recipe or payload.get("catalog") != catalog):
                    raise ValueError("damaged archive checkpoint")
            else:
                try:
                    payload = fixed._preview(root, dict(item, spec=fixed_spec, drivers=drivers),
                                             quick=True, limit=limit, enclosure_cache=cache,
                                             placement_profile=placement_profile)
                except (OSError, ValueError) as exc:
                    refused.append(dict(item, reason=str(exc)))
                    continue
                if payload["observation_sha256"] != sha or payload["catalog"] != catalog:
                    raise ValueError("archive inputs changed")
                chunks[key] = (ids.digest([key, payload]), payload)
            evidence[sha] = payload
        if progress:
            progress(min(offset + batch_size, len(ordered)), len(ordered))
    if recipe != fixed._recipe() or catalog != fixed._catalog_snapshot(base, drivers) or any(
            ids.observation_digest(asset) != sha for sha, (asset, _) in frozen.items()):
        raise ValueError("archive inputs changed")
    groups = {}
    for sha, out in evidence.items():
        for driver in out["drivers"]:
            for xo in driver.get("crossovers", []):
                group = _group_key(out, xo, sha)
                for box in driver["boxes"]:
                    b = box["box"]
                    axes = [max(xo["h_db2"], xo["v_db2"]), box["pose"]["vertical_spacing_mm"],
                            box["f3_hz"], b["external_width_mm"] * b["external_depth_mm"]]
                    groups.setdefault(group, []).append(dict(observation=sha, driver=driver["driver_id"],
                        placement=box["assembly_sha256"], hz=xo["hz"], axes=axes))
    def _group(rows):
        body = dict(pairs=len(rows), front=_preview_front(rows))
        if include_candidates:
            body["candidates"] = rows
        return body

    return dict(evidence=evidence, refused=sorted(refused, key=ids.digest),
                duplicate_observations=len(observations) - len(refused) - len(evidence),
                groups={k: _group(v) for k, v in sorted(groups.items())})


# --------------------------------------------------------------------------- cohort discovery
#: The one cohort-selection policy identity.  Any change to the rule below must change this id.
COHORT_POLICY_ID = "archive_cohort_v1"
COHORT_POLICY_TEXT = (
    "select_diverse_assets(k=n) round-robin over (family, brief[:40]) buckets, asset_id order "
    "inside a bucket, one occurrence per design_hash, eligible = loadable quality with p_balloon; "
    "no RNG; the inventory window is newest-first by run mtime and is part of the policy digest")

#: Process-wide single-flight guard: one archive discovery at a time in a shared server process.
_DISCOVERY_LOCK = threading.Lock()

#: Upper bound on the inventory window a *public request* may ask for.  ``select_cohort`` itself
#: keeps ``scan_limit=None`` for internal research (an explicit full scan); the HTTP/CLI request
#: path refuses anything above this so a caller cannot turn one POST into an unbounded directory
#: scan.  2000 run dirs is the measured research ceiling (~0.37 s/observation on the stored runs).
COHORT_SCAN_LIMIT_MAX = 2000


def select_cohort(root, *, n: int = 12, scan_limit: int | None = 200,
                  deadline: float | None = None) -> dict:
    """Deterministic, bounded cohort of saved horns for archive discovery. Read-only.

    Selection is the existing :func:`select_diverse_assets` rule run over the current
    inventory window: round-robin across ``(family, brief)`` buckets, asset-id order inside a
    bucket, no random seed, one occurrence per ``design_hash``.  The result records the exact
    observation list with its identity digests and a policy digest, so a later run can tell
    whether it saw the same population.  It does **not** force the duplicate/distinct-response
    control pairs used by the research pilot; those are a pilot design, not a discovery cohort.

    Raises ``ValueError`` for a request outside 1..24 observations or when the window cannot
    supply ``n`` distinct designs, and ``TimeoutError`` when ``deadline`` (an absolute
    ``time.monotonic()`` value) passes during the inventory or selection step.  Nothing is
    written and no solver is involved.
    """
    import time

    from pathlib import Path

    from . import preview_identity as ids

    if type(n) is not int or not 1 <= n <= 24:
        raise ValueError("expected 1-24 cohort observations")
    if scan_limit is not None and (type(scan_limit) is not int or scan_limit < 1):
        raise ValueError("scan_limit must be a positive integer or None")

    def _check_deadline() -> None:
        if deadline is not None and time.monotonic() >= deadline:
            raise TimeoutError("cohort selection exceeded its processing deadline")

    _check_deadline()
    root = Path(root)
    runs_root = root / "runs"
    inventory = HA.inventory_runs(runs_root, limit=scan_limit)
    _check_deadline()
    chosen, rejected = select_diverse_assets(inventory.assets, k=n)
    _check_deadline()
    if len(chosen) < n:
        raise ValueError(
            f"cohort wants {n} distinct designs but the {len(inventory.assets)}-asset window "
            f"supplies {len(chosen)}; widen --scan-limit")
    observations = []
    for asset in chosen:
        observations.append({
            "run": str(Path(asset.geometry.run_dir).resolve().relative_to(runs_root.resolve()))
            .replace("\\", "/"),
            "design": asset.design_hash,
            "asset_id": asset.asset_id,
            "observation_digest": ids.observation_digest(asset),
            "family": asset.geometry.family,
            "brief_id": asset.geometry.brief_id,
            "bucket": f"{asset.geometry.family or 'UNKNOWN'}|"
                      f"{(asset.geometry.brief_id or 'UNKNOWN')[:40]}",
            "quality": asset.quality,
            "freq_lo_hz": float(asset.freqs_hz[0]),
            "freq_hi_hz": float(asset.freqs_hz[-1]),
        })
    inventory_digest = ids.digest({
        "window": scan_limit,
        "runs_scanned": inventory.runs_scanned,
        "assets_total": len(inventory.assets),
        "assets": sorted(f"{a.asset_id}:{a.design_hash}:{a.quality}"
                         for a in inventory.assets),
    })
    policy_sha256 = ids.digest({
        "policy": COHORT_POLICY_ID,
        "n": n,
        "scan_limit": scan_limit,
        "inventory_sha256": inventory_digest,
        "observations": [o["observation_digest"] for o in observations],
    })
    return {
        "policy": COHORT_POLICY_ID,
        "policy_text": COHORT_POLICY_TEXT,
        "policy_sha256": policy_sha256,
        "inventory_sha256": inventory_digest,
        "scan_limit": scan_limit,
        "runs_scanned": inventory.runs_scanned,
        "assets_total": len(inventory.assets),
        "n": len(observations),
        "observations": observations,
        "rejected": [dict(row) for row in rejected],
        "buckets": sorted(_bucket_counts(inventory.assets).items()),
    }


def _bucket_counts(assets):
    counts: dict[str, int] = {}
    for asset in assets:
        counts[_bucket(asset)] = counts.get(_bucket(asset), 0) + 1
    return counts


def archive_discovery(root, body: Mapping[str, Any]) -> dict:
    """Read-only archive discovery for the GUI/CLI: cohort + bounded preview, no dispatch.

    ``body`` carries ``n`` (1-24) or an explicit ``observations`` list, plus the ``spec`` that
    the preview uses and optional ``limit`` (1-64), ``batch_size`` (1-24), ``budget_s`` (5-900) and
    ``scan_limit`` (1-2000; no ``None``).  One cooperative deadline covers inventory selection and
    evaluation, and the selected observation digests must equal the evaluated ones or the request is
    refused.  The response is a compact report: the cohort with its exact sources and policy digests,
    per-group pair/front counts and front rows, refusals and timings.  The internal evidence payloads
    are never returned.  No job is created, nothing is written, no solver/GPU/stage call is made.

    A process-wide non-blocking lock makes this single-flight: a second concurrent request fails
    fast instead of stacking multi-hundred-megabyte previews in one server.
    """
    import time

    from pathlib import Path

    from . import fixed_preview as fixed

    if not _DISCOVERY_LOCK.acquire(blocking=False):
        raise ValueError("archive discovery is already running in this process")
    started = time.monotonic()
    try:
        try:
            spec = body.get("spec")
            if not isinstance(spec, Mapping):
                raise ValueError("archive discovery needs a system spec")
            n = body.get("n", 12)
            limit = body.get("limit", 8)
            batch_size = body.get("batch_size", 3)
            budget_s = body.get("budget_s", 120.0)
            scan_limit = body.get("scan_limit", 200)
            if type(limit) is not int or not 1 <= limit <= 64:
                raise ValueError("expected 1-64 quick samples per driver")
            if type(batch_size) is not int or not 1 <= batch_size <= 24:
                raise ValueError("expected batch size 1-24")
            if not isinstance(budget_s, (int, float)) or not 5 <= float(budget_s) <= 900:
                raise ValueError("expected a 5-900 s budget")
            if type(scan_limit) is not int or not 1 <= scan_limit <= COHORT_SCAN_LIMIT_MAX:
                raise ValueError(
                    f"expected a scan limit of 1-{COHORT_SCAN_LIMIT_MAX} runs for a discovery "
                    "request")
            # One cooperative deadline covers inventory selection AND evaluation: selection can
            # exceed a small budget by itself, so the preview only ever receives the remainder.
            deadline = started + float(budget_s)
            explicit = body.get("observations")
            if explicit is not None:
                if not isinstance(explicit, list) or not 1 <= len(explicit) <= 24:
                    raise ValueError("expected 1-24 explicit observations")
                observations = []
                for row in explicit:
                    if not isinstance(row, Mapping) or set(row) not in (
                            {"run", "design"}, {"run", "design", "asset_id"}):
                        raise ValueError("expected run/design occurrences")
                    observations.append({k: row[k] for k in ("run", "design", "asset_id")
                                         if k in row})
                cohort = None
            else:
                cohort = select_cohort(Path(root), n=n, scan_limit=scan_limit,
                                       deadline=deadline)
                observations = [{"run": o["run"], "design": o["design"],
                                 "asset_id": o["asset_id"]} for o in cohort["observations"]]
            remaining = deadline - time.monotonic()
            if remaining <= 0:
                raise ValueError(
                    f"archive discovery exceeded its {float(budget_s):g} s budget during cohort "
                    "selection; reduce n, the scan limit or raise the budget")
            out = preview_archive(Path(root), observations, spec, limit=limit,
                                  batch_size=batch_size, placement_profile="freestanding",
                                  budget_s=remaining)
        except TimeoutError as exc:
            raise ValueError(
                f"archive discovery exceeded its {float(budget_s):g} s budget; reduce n, the "
                "sample limit or the driver set") from exc
        digest_to_source = {}
        for row in (cohort or {}).get("observations", []):
            digest_to_source[row["observation_digest"]] = row
        if cohort is not None:
            # Fail closed on identity drift, but keep an honest evaluation refusal a refusal.
            # For every selected occurrence that produced no evidence, re-read the exact
            # occurrence now: if its digest still equals the selected digest it is a normal
            # preview refusal (reported in ``refused``); if it moved or vanished it is an
            # input change and the whole request is refused.  A collapsed duplicate or a
            # stray evaluated digest also fails closed.
            from . import preview_identity as ids

            evaluated = set(out["evidence"])
            refused_pairs = {(r.get("run"), r.get("design")) for r in out["refused"]}
            changed, unexplained = [], []
            for sha, row in digest_to_source.items():
                if sha in evaluated:
                    continue
                try:
                    asset = ids.exact_asset(Path(root) / "runs", row["run"], row["design"],
                                            row.get("asset_id"))
                    current = ids.observation_digest(asset)
                except (OSError, ValueError):
                    changed.append(sha)
                    continue
                if current != sha:
                    changed.append(sha)
                elif (row["run"], row["design"]) not in refused_pairs:
                    unexplained.append(sha)
            if changed:
                raise ValueError(
                    "cohort observation changed between selection and evaluation: "
                    + ", ".join(sha[:12] for sha in sorted(changed)))
            if (unexplained or out["duplicate_observations"]
                    or evaluated - set(digest_to_source)):
                detail = sorted(unexplained) or sorted(evaluated - set(digest_to_source))
                raise ValueError(
                    "cohort evaluation did not account for every selected occurrence: "
                    + ", ".join(sha[:12] for sha in detail)
                    + (f" ({out['duplicate_observations']} duplicate observation(s))"
                       if out["duplicate_observations"] else ""))
        groups = []
        for key, group in sorted(out["groups"].items(),
                                 key=lambda item: (-item[1]["pairs"], item[0])):
            front = [{"placement": row["placement"], "driver": row["driver"],
                      "hz": row["hz"], "axes": list(row["axes"]),
                      "observation": row["observation"]} for row in group["front"]]
            groups.append({
                "key": key,
                "pairs": group["pairs"],
                "front_rows": len(front),
                "unique_assemblies": len({row["placement"] for row in front}),
                "front": front,
            })
        return {
            "kind": "archive-discovery-v1",
            "cohort": cohort,
            "sources": digest_to_source,
            "groups": groups,
            "refused": out["refused"],
            "duplicate_observations": out["duplicate_observations"],
            "counts": {
                "observations": len(observations),
                "groups": len(groups),
                "pairs": sum(group["pairs"] for group in groups),
                "front_rows": sum(group["front_rows"] for group in groups),
                "unique_assemblies_global": len({
                    row["placement"] for group in groups for row in group["front"]}),
                "refused": len(out["refused"]),
            },
            "request": {"n": len(observations), "limit": limit, "batch_size": batch_size,
                        "budget_s": float(budget_s), "scan_limit": scan_limit,
                        "placement_profile": "freestanding",
                        "placement_policy_id": fixed.FREESTANDING_POLICY_ID},
            "timings": {"total_s": round(time.monotonic() - started, 3)},
            "notes": [
                "Screening axes only: worst-plane dB^2, vertical spacing mm, F3 Hz, footprint mm^2.",
                "Fronts are within one group key (brief/target/quality/support/XO band) only.",
                "No acoustic result, no installed authorization, no buildable-pose claim.",
                "No job is created; nothing is written; no solver/GPU/stage call is made.",
            ],
        }
    finally:
        _DISCOVERY_LOCK.release()
