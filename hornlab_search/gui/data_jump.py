"""One search box over everything the app can open (``GET /api/jump?q=``).

Part of a run name, a run id, the first characters of a design code, a pasted run or design path, a
favorite's number or a speaker's name lists the pages that hold it, grouped by what each thing is. With no
text it lists the favorites, speakers and latest runs. Read-only: it searches the lists the app already
serves, and a source that cannot be read is named in ``unavailable`` instead of just missing.
"""
from __future__ import annotations

import re
from collections.abc import Callable

__all__ = ["jump", "GROUPS"]

#: Order of the groups in the answer, and their headings.
GROUPS = (("favorite", "Favorites"), ("horn", "Horns"), ("speaker", "Speakers"), ("run", "Runs"),
          ("campaign", "Campaigns"), ("typology", "Typologies"))
PER_GROUP = 8
RECENT = {"favorite": 8, "speaker": 5, "run": 6}      # what an empty search box offers
_CODE = re.compile(r"^[0-9a-f]{4,12}$")
_PATH_CODE = re.compile(r"designs/([0-9a-f]{4,12})\b")
_FAV = re.compile(r"^(?:fav)?[-_ ]?0*(\d{1,3})$")


def _score(query: str, terms: list[str], names: list[str], rest: str = "") -> int | None:
    """0 the name itself, 1 starts with it, 2 a word in the name starts with it, 3 anywhere; None = no match."""
    low = [n.lower() for n in names if n]
    hay = " ".join((*low, rest.lower()))
    if not all(t in hay for t in terms):
        return None
    if query in low:
        return 0
    if any(n.startswith(query) for n in low):
        return 1
    return 2 if any(re.search(r"(?:^|[\s_\-./~])" + re.escape(query), n) for n in low) else 3


def _size(d) -> str:
    return " × ".join(f"{float(v):.0f}" for v in d) + " mm" if d and all(v is not None for v in d) else ""


def _held(home: dict | None) -> str:
    if not home or home.get("h_deg") is None or home.get("h_wobble") is None:
        return ""
    return f"H {home['h_deg']:.0f}° ±{home['h_wobble']:.1f}  V {home['v_deg']:.0f}° ±{home['v_wobble']:.1f}"


def _clean_query(q: str) -> str:
    """Lower-case text to look for; a pasted path becomes its design code, or else its run id."""
    text = " ".join(str(q or "").split()).lower().replace("\\", "/")[:300]
    if (m := _PATH_CODE.search(text)):
        return m.group(1)
    if "runs/" in text:
        text = text.rsplit("runs/", 1)[1].strip("/").replace("/", "~")
    return text[:120]


def _favorites(rows, query, terms, link):
    m = _FAV.match(query)
    for f in rows:
        fid = str(f.get("id") or "")
        exact = m and fid.upper() == f"FAV-{int(m.group(1)):03d}"
        s = 0 if exact else _score(query, terms, [fid, str(f.get("title") or ""), str(f.get("design_hash") or "")],
                                   str(f.get("owner_note") or ""))
        if s is None:
            continue
        href, note = link(f)
        yield s, fid, {"title": f"{fid}  {f.get('title') or ''}".strip(), "sub": str(f.get("owner_note") or "")[:140],
                       "href": href, "badge": note or (None if f.get("status") == "active" else str(f.get("status") or ""))}


def _runs(rows, query, terms, _link):
    for r in rows:
        rid = str(r.get("id") or "")
        s = _score(query, terms, [str(r.get("name") or ""), rid, str(r.get("best_hash") or "")],
                   f"{r.get('family') or ''} {r.get('brief') or ''} {r.get('generator') or ''}")
        if s is None:
            continue
        bits = [str(r.get("family") or ""), str(r.get("started") or r.get("last") or "")[:10], str(r.get("brief") or "")]
        yield s, str(r.get("started") or r.get("last") or ""), {
            "title": str(r.get("name") or rid), "sub": " · ".join(b for b in bits if b), "href": f"#/run/{rid}",
            "badge": "verify" if r.get("mode") == "verify" else None}


def _speakers(rows, query, terms, _link):
    for sp in rows:
        name = str(sp.get("name") or "")
        s = _score(query, terms, [name, str(sp.get("horn_design") or "")], f"{sp.get('woofer') or ''} {sp.get('box') or ''}")
        if s is not None:
            yield s, str(sp.get("date") or ""), {
                "title": name, "sub": " · ".join(str(x) for x in (sp.get("woofer"), sp.get("horn_design")) if x),
                "href": f"#/speaker/{name}", "badge": None}


def _campaigns(rows, query, terms, _link):
    for c in rows:
        cid = str(c.get("id") or "")
        s = _score(query, terms, [cid, str(c.get("brief") or "")], " ".join(map(str, c.get("families") or [])))
        if s is not None:
            yield s, cid, {"title": str(c.get("brief") or cid), "sub": f"{cid} · {c.get('n_entries') or 0} runs",
                           "href": f"#/campaign/{cid}", "badge": None}


def _typologies(rows, query, terms, _link):
    for t in rows:
        s = _score(query, terms, [str(t.get("name") or "")], f"{t.get('group') or ''} {t.get('description') or ''}")
        if s is not None:
            yield s, "", {"title": str(t.get("name")), "sub": str(t.get("description") or "")[:140],
                          "href": f"#/typology/{t.get('name')}", "badge": None}


def jump(q: str, sources: dict[str, Callable[[], list]], *, find_horns: Callable[[str, int], tuple[list, int]] | None = None,
         run_names: Callable[[set], dict] | None = None,
         favorite_link: Callable[[dict], tuple[str | None, str | None]] = lambda f: (None, None),
         per_group: int = PER_GROUP) -> dict:
    """Search ``sources`` (group name -> loader).

    ``find_horns(prefix, limit)`` looks up a design code; ``favorite_link(entry)`` answers a favorite's page
    and a short note when it has none here.
    """
    query = _clean_query(q)
    out = {"query": query, "groups": [], "unavailable": []}
    if len(query) == 1:
        return out
    terms = query.split()
    match = {"favorite": _favorites, "run": _runs, "speaker": _speakers, "campaign": _campaigns, "typology": _typologies}
    for kind, label in GROUPS:
        if not query and kind not in RECENT:
            continue
        limit = per_group if query else RECENT[kind]
        try:
            if kind == "horn":
                if find_horns is None or not _CODE.match(query):
                    continue
                rows, total = find_horns(query, limit)
                names = run_names({r["run_id"] for r in rows if r.get("run_id")}) if run_names else {}
                items = [{"title": f"{r['design_hash']}  {names.get(r.get('run_id'), {}).get('name') or r['run']}",
                          "sub": " · ".join(x for x in (str(r.get("family") or ""), _size(r.get("dims_mm")), _held(r.get("home"))) if x),
                          "href": r["href"], "badge": "verified" if r.get("tier") == "verify" else None} for r in rows]
            else:
                if kind not in sources:
                    continue
                hits = sorted(match[kind](sources[kind](), query, terms, favorite_link), key=lambda h: h[1], reverse=True)
                hits.sort(key=lambda h: h[0])                       # stable: best match first, newest first within it
                items, total = [h[2] for h in hits[:limit]], len(hits)
        except (OSError, ValueError, KeyError) as exc:
            out["unavailable"].append({"kind": kind, "label": label, "reason": str(exc)[:160] or type(exc).__name__})
            continue
        if total:
            out["groups"].append({"kind": kind, "label": label, "total": total, "items": items})
    return out
