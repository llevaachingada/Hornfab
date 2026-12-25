"""The different horns one run found: its designs by score, near-copies folded (read-only, no index needed).

A run's best score is one horn; the owner's own picks are often another (FAV-004 and FAV-009 are not their run's
best). Near-copy means what it means in the Explorer: every outer dimension within ``KIND_SIZE_MM`` and both held
angles within ``KIND_ANGLE_DEG``. A run solved over too short a band has no held angles; there, size alone folds and
``folded_by`` says so.

Three horns are worth a look whatever their score, so they are listed and labelled (``why``) even when far down it:
the steadiest (its worse plane wobbles least; H and V count the same), the smallest of the better-scoring half and, when
the best score has a clearly uneven throat load, the one of that half whose load falls back least. No score counts the
last one. All are facts about this one run, not a ranking across runs and not a verdict.
"""
from __future__ import annotations

from pathlib import Path

from ..explorer.query import KIND_ANGLE_DEG, KIND_SIZE_MM, home_hold
from ..metrics.throat_swing import load_swing
from . import data as D

MAX_READ = 1500                 # designs whose stored response is read; more than this and the answer says it stopped
SMOOTHER_DB = 1.0               # a smaller gain in load swing than this is not worth an extra row


def _far(a: dict, b: dict) -> bool:
    """Whether two designs differ enough to be shown as two horns. Unknown size never folds."""
    if a["dims"] is None or b["dims"] is None:
        return True
    if any(abs(x - y) > KIND_SIZE_MM for x, y in zip(a["dims"], b["dims"])):
        return True
    if (a["angles"] is None) != (b["angles"] is None):
        return True
    return a["angles"] is not None and any(abs(x - y) > KIND_ANGLE_DEG for x, y in zip(a["angles"], b["angles"]))


def _notable(kinds: list[dict]) -> None:
    """Label the steadiest horn, and the smallest and the evenest-loading one of the better-scoring half.

    ``kinds`` is best score first.
    """
    held, better = [k for k in kinds if k["angles"] is not None], kinds[:(len(kinds) + 1) // 2]
    sized = [k for k in better if k["dims"] is not None]
    even = min((k for k in better if "db" in k["load_swing"]), key=lambda k: k["load_swing"]["db"], default=None)
    if len(held) > 1:
        min(held, key=lambda k: max(k["hold"]["h_wobble"], k["hold"]["v_wobble"]))["why"].append("steadiest")
    if len(sized) > 1:
        min(sized, key=lambda k: k["dims"][0] * k["dims"][1] * k["dims"][2])["why"].append("smallest")
    if even is not None and kinds[0]["load_swing"].get("db", 0.0) - even["load_swing"]["db"] >= SMOOTHER_DB:
        even["why"].append("even_load")


def run_designs(run_dir: Path, *, limit: int = 8, keep=()) -> dict:
    """The best-scoring design of each kind, best first. ``keep`` lists designs shown even when folded (starred)."""
    best: dict[str, tuple[int, dict]] = {}
    for n, row in enumerate(D.read_ndjson(run_dir / "search.ndjson")):
        h, j = row.get("design_hash"), row.get("objective")
        if row.get("ok") and h and D.HASH.match(str(h)) and j is not None and (h not in best or j < best[h][1]["objective"]):
            best[h] = (n, row)
    ranked = sorted(best.items(), key=lambda kv: (kv[1][1]["objective"], kv[0]))
    keep, kinds, no_response, no_angle = set(keep), [], 0, 0
    for h, (n, row) in ranked[:MAX_READ] + [x for x in ranked[MAX_READ:] if x[0] in keep]:
        m = D._read_json(run_dir / "designs" / h / "metrics.json")
        if not isinstance(m, dict) or not m.get("freqs_hz"):
            no_response += 1
            continue
        hold, dims = home_hold(m.get("freqs_hz"), m.get("bw_h_deg"), m.get("bw_v_deg")), D.horn_dims(row)
        no_angle += "reason" in hold
        one = {"hash": h, "eval": n, "j": row["objective"], "hold": hold, "similar": 0,
               "load_swing": load_swing(m.get("freqs_hz"), m.get("z_throat_real")),
               "dims": [dims["mouth_w_mm"], dims["mouth_h_mm"], dims["depth_mm"]] if dims else None,
               "angles": None if "reason" in hold else (hold["h_deg"], hold["v_deg"]), "kept": [], "why": [],
               "curve": {k: m.get(k) for k in ("freqs_hz", "bw_h_deg", "bw_v_deg")}}
        twin = next((k for k in kinds if not _far(k, one)), None)
        if twin is None:
            kinds.append(one)
        else:
            twin["similar"] += 1
            if h in keep:
                twin["kept"].append({**one, "near_copy_of": twin["hash"]})
    _notable(kinds)
    for i, k in enumerate(kinds):
        k["rank"] = i + 1                       # among this run's different horns, by its own score
    shown = [x for i, k in enumerate(kinds)
             for x in ([k] if i < limit or k["hash"] in keep or k["why"] else []) + k["kept"]]
    for k in shown:
        del k["angles"], k["kept"]
        k["profile"] = D._profile_from_mesh(run_dir / "designs" / k["hash"] / "mesh.msh") or None   # its wall, H and V cuts
    return D.clean({"designs": shown, "kinds": len(kinds), "solved": len(ranked), "read": min(len(ranked), MAX_READ),
                    "no_response": no_response,
                    "folded_by": "size" if no_angle and no_angle == len(ranked[:MAX_READ]) - no_response else "size and held angle"})
