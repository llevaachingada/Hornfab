"""Any solved horn, for every page that builds a speaker on one (``GET /api/hw/horns?q=`` or ``?horn=``).

The speaker pages each had their own idea of which horns exist: only the starred ones, or only the newest 40 run
folders. This is one list over the Explorer index. It finds a horn by part of its run or brief name, a run id, the
first characters of a design code, or a favorite's number or title. With nothing typed it offers the starred horns, then
the horns that hold the home angle most steadily, one per run. ``horn=`` describes one named horn instead.

Read-only, and every number is the Explorer's own. A run found by name is stood for by its best-scoring horn.
"""
from __future__ import annotations

import re
from collections.abc import Callable

import numpy as np

from ..explorer import query as Q
from .data_jump import _CODE, _FAV, _clean_query, _score

__all__ = ["default_horn", "find_horn", "horns", "one_horn", "starred"]

PER_GROUP = 40
STEADY = 16             # how many to offer before anything is typed
_HASH = re.compile(r"[0-9a-f]{8,64}\Z")


def find_horn(snap: Q.Snapshot, horn: str) -> int:
    """An exact Explorer key, or a design code (the verified solve wins over the screen)."""
    if horn in snap.by_key:
        return snap.by_key[horn]
    if "/designs/" in horn:                                     # an exact horn is never swapped for a namesake
        raise FileNotFoundError(f"{horn} is not in this horn index")
    if not _HASH.fullmatch(horn):
        raise ValueError("horn must be an Explorer horn key or a design code of at least 8 characters")
    hits = [i for i, o in enumerate(snap.obs) if str(o.get("design_hash") or "").startswith(horn[:12])
            and o.get("exclusion") is None and snap.row_grid.get(i) is not None]
    if not hits:
        raise FileNotFoundError(f"no solved horn {horn} in this horn index")
    if len({snap.obs[i]["design_hash"][:12] for i in hits}) > 1:
        raise ValueError(f"{horn} matches more than one horn; give more of the code")
    return max(hits, key=lambda i: (snap.obs[i].get("tier") == "verify", snap.curve(i).get("re_z_throat") is not None,
                                    len(snap.curve(i)["freqs_hz"]), snap.obs[i]["key"]))


def _names(snap: Q.Snapshot, rows: list[int], run_names: Callable[[set], dict]) -> dict:
    ids = {Q._run_id_for(snap.obs[i]["key"].split("/designs/")[0])[0] for i in rows}
    return run_names({i for i in ids if i}) if ids else {}


def one_horn(snap: Q.Snapshot, horn: str, *, run_names: Callable[[set], dict]) -> dict:
    """The horn a page is already on; 404 when this index does not hold it."""
    i = find_horn(snap, horn)
    return {"generation": snap.generation, "horn": horn_row(snap, i, _names(snap, [i], run_names))}


def horn_row(snap: Q.Snapshot, i: int, names: dict, **extra) -> dict:
    """What a person needs to recognise a horn and judge it for a speaker."""
    o = snap.obs[i]
    run_id, _ = Q._run_id_for(o["key"].split("/designs/")[0])
    swing = snap._cols["load_swing_db"][i]
    return {**{k: o.get(k) for k in ("key", "design_hash", "tier", "family", "dims_mm")}, "run_id": run_id,
            "name": (names.get(run_id) or {}).get("name") or o.get("run"), "home": Q._home_row(snap, i),
            "load_swing_db": float(swing) if np.isfinite(swing) else None,
            "has_curves": snap.row_grid.get(i) is not None, **extra}


def starred(snap: Q.Snapshot, favorites: list[dict]) -> list[tuple[int, dict]]:
    """``(row, favorite)`` for each active favorite this index holds. A favorite names its runs; the verified one wins."""
    out, seen = [], set()
    for fav in favorites:
        if fav.get("status", "active") != "active":
            continue
        runs = [str(r.get("run_dir") or "") for r in (fav.get("runs") or {}).values() if isinstance(r, dict)]
        hits = [snap.by_key[k] for r in runs if (k := f"{r}/designs/{fav.get('design_hash')}") in snap.by_key]
        if hits and (i := max(hits, key=lambda i: (snap.obs[i].get("tier") == "verify", snap.obs[i]["key"]))) not in seen:
            seen.add(i)
            out.append((i, fav))
    return out


def _steadiest(snap: Q.Snapshot, n: int) -> list[int]:
    rows = Q.run_query(snap, {"sort": ["home_fit_deg"], "one_per": ["run"], "page_size": [str(n)]})["rows"]
    return [snap.by_key[r["key"]] for r in rows]


def default_horn(snap: Q.Snapshot, favorites: list[dict]) -> str | None:
    """The horn a page opens on when it was given none: the first starred horn here, else the steadiest one."""
    i = next((i for i, _ in starred(snap, favorites) if snap.row_grid.get(i) is not None), None)
    i = next(iter(_steadiest(snap, 1)), None) if i is None else i
    return None if i is None else snap.obs[i]["key"]


def horns(snap: Q.Snapshot, text: str, *, favorites: Callable[[], list], runs: Callable[[], list],
          run_names: Callable[[set], dict], per_group: int = PER_GROUP) -> dict:
    """Groups of horns matching ``text``; a source that cannot be read is named in ``unavailable``."""
    out: dict = {"generation": snap.generation, "query": "", "groups": [], "unavailable": []}
    found: list[tuple[str, int, list[tuple[int, dict]]]] = []

    def add(label: str, load: Callable[[], tuple[int, list[tuple[int, dict]]]]) -> None:
        try:
            total, rows = load()
        except (OSError, ValueError, KeyError) as exc:
            out["unavailable"].append({"label": label, "reason": str(exc)[:160] or type(exc).__name__})
            return
        if total:
            found.append((label, total, rows[:per_group]))

    out["query"] = query = _clean_query(text)
    terms, number = query.split(), _FAV.match(query)

    def stars():
        hits = [(i, {"favorite": f"{f.get('id')} {f.get('title') or ''}".strip()}) for i, f in starred(snap, favorites())
                if not query or (number and str(f.get("id") or "").upper() == f"FAV-{int(number.group(1)):03d}")
                or _score(query, terms, [str(f.get("id") or ""), str(f.get("title") or "")]) is not None]
        return len(hits), hits

    def codes():
        rows, total = Q.find_designs(snap, query, per_group)
        return total, [(snap.by_key[r["key"]], {}) for r in rows]

    def by_run():
        hits = []
        for r in runs():
            rid, best = str(r.get("id") or ""), r.get("best_hash")
            key = f"runs/{rid.replace('~', '/')}/designs/{best}"
            s = _score(query, terms, [str(r.get("name") or ""), rid], str(r.get("brief") or ""))
            if s is not None and best and key in snap.by_key:
                hits.append((s, str(r.get("started") or r.get("last") or ""), snap.by_key[key]))
        hits.sort(key=lambda h: h[1], reverse=True)
        hits.sort(key=lambda h: h[0])                           # stable: best match first, newest first within it
        return len(hits), [(i, {}) for _, _, i in hits]

    def steady():
        rows = _steadiest(snap, STEADY)
        return len(rows), [(i, {}) for i in rows]

    if len(query) == 1:
        return out
    add("Starred", stars)
    if not query:
        add("Steadiest for a room, one per run", steady)
    else:
        if _CODE.match(query):
            add("Design code", codes)
        add("Runs, each by its best-scoring horn", by_run)
    names = _names(snap, [i for _, _, rows in found for i, _ in rows], run_names)
    out["groups"] = [{"label": label, "total": total, "rows": [horn_row(snap, i, names, **extra) for i, extra in rows]}
                     for label, total, rows in found]
    return out
