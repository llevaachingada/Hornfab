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
"""
from __future__ import annotations

from dataclasses import dataclass, field
from typing import Any, Mapping, Sequence

import numpy as np

from hornlab_search.system import contracts as C, optimize, score
from hornlab_search.system import horn_assets as HA
from hornlab_search.system import horn_import, provenance

__all__ = ["PortfolioResult", "select_diverse_assets", "run_portfolio", "cuts_beamwidth_by_xo"]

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


def preview_archive(root, observations, spec, *, drivers=None, limit=64, batch_size=3,
                    checkpoints=None, progress=None, placement_profile=None):
    """CPU-only 1–24 occurrence pilot. Caller-owned in-memory checkpoints only.

    Each occurrence contains run/design and optionally asset_id. A frozen input
    hash addresses the complete evidence, never a local top-k. Resume requires
    re-reading the source. No row is authorized for installed use.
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
            if time.monotonic() - started > 900:
                raise TimeoutError("archive CPU pilot reached 15 minutes")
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
        support = [[p, out["support"][p]["source"], out["support"][p]["angles_deg"]] for p in ("H", "V")]
        for driver in out["drivers"]:
            for xo in driver.get("crossovers", []):
                group = ids.digest([out["brief_id"] or sha, out["target"], out["quality"], support,
                                    xo["hz"], xo["band_hz"], bool(any(xo["null_fraction"]))])
                for box in driver["boxes"]:
                    b = box["box"]
                    axes = [max(xo["h_db2"], xo["v_db2"]), box["pose"]["vertical_spacing_mm"],
                            box["f3_hz"], b["external_width_mm"] * b["external_depth_mm"]]
                    groups.setdefault(group, []).append(dict(observation=sha, driver=driver["driver_id"],
                        placement=box["assembly_sha256"], hz=xo["hz"], axes=axes))
    return dict(evidence=evidence, refused=sorted(refused, key=ids.digest),
                duplicate_observations=len(observations) - len(refused) - len(evidence),
                groups={k: dict(pairs=len(v), front=_preview_front(v)) for k, v in sorted(groups.items())})
