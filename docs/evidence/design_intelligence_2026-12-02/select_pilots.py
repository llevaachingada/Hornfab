"""DI0 step 0.7: choose the pilot set from the pinned generation (read-only)."""
import json
from pathlib import Path

from hornlab_search.explorer import query as Q

OUT = Path("docs/evidence/design_intelligence_2026-12-02")
OUT.mkdir(parents=True, exist_ok=True)
snap = Q.load_snapshot(Path("."))
obs = snap.obs

pilots: list[dict] = []
not_found: list[dict] = []


def add(category, key, query_used, why):
    if key is None:
        not_found.append({"category": category, "query_used": query_used, "why": why})
        return
    i = snap.by_key.get(key)
    if i is None:
        not_found.append({"category": category, "query_used": query_used, "why": f"key not in snapshot: {key}"})
        return
    o = obs[i]
    pilots.append({"category": category, "key": key,
                   "design_hash": o.get("design_hash"), "tier": o.get("tier"),
                   "family": o.get("family"), "query_used": query_used, "why": why})


def find(pred, limit=1):
    hits = []
    for i, o in enumerate(obs):
        try:
            if pred(o):
                hits.append(o["key"])
                if len(hits) >= limit:
                    break
        except Exception:
            continue
    return hits


# 1 owner favourite, CD v11, verify tier: FAV-001
add(1, "runs/20261120T185832Z-verify-e5de4a/designs/4140768780f0",
    "exact key runs/20261120T185832Z-verify-e5de4a/designs/4140768780f0",
    "owner favourite FAV-001 Crowe-X, verify tier, FREEFORM")

# 2 native OSSE, termination-overlay host
add(2, "runs/20261120T185416Z-verify-9d392f/designs/e85cdd7c61f6",
    "exact key .../e85cdd7c61f6", "native OSSE termination-overlay host")

# 3 fold-warm OSSE (known geometry mismatch)
add(3, "runs/20261120T185520Z-verify-fec2a6/designs/68001408e339",
    "exact key .../68001408e339", "fold-warm OSSE known mismatch")

# 4 legacy-only OSSE screen, 18 freqs, no lineage
for k in ("runs/20261119T143021Z-screen-1a2b3c/ec561c920d47",):
    pass
legacy_hits = [o["key"] for o in obs
               if isinstance(o.get("features"), dict) and o["family"] == "OSSE"
               and o["tier"] == "screen" and o["features"].get("status") == "ok"]
# find the three known hashes by design hash
by_hash = {}
for o in obs:
    h = o.get("design_hash")
    if h in ("ec561c920d47", "622f8752ace7", "86144f4da13c") and o["family"] == "OSSE":
        by_hash.setdefault(h, []).append((o["tier"], o["key"]))
for h in ("ec561c920d47", "622f8752ace7", "86144f4da13c"):
    got = by_hash.get(h)
    if got:
        tier, key = sorted(got)[0]
        add(4, key, f"design_hash={h} family=OSSE (tier={tier})",
            "legacy-only OSSE screen, 18 freqs, no lineage (spec section 1)")
    else:
        add(4, None, f"design_hash={h} family=OSSE", "known hash not in generation")

# 5 directional throat parent and WP3 arms (positive and negative)
dir_hits = find(lambda o: o["family"] == "DIRECTIONAL_SCULPT" and o["tier"] in ("verify", "screen")
                and (o.get("method") or "").startswith("verification"), limit=2)
if dir_hits:
    add(5, dir_hits[0], "family=DIRECTIONAL_SCULPT tier=verify|screen method=verification*",
        "directional throat/sculpt verify parent (WP3 arm analogue)")
else:
    add(5, None, "family=DIRECTIONAL_SCULPT tier=verify|screen method=verification*",
        "no directional verify parent in generation")

# 6 intentionally non-CD
noncd = find(lambda o: o["family"] == "DIRECTIONAL_SCULPT" and o["tier"] == "screen", limit=1)
add(6, noncd[0] if noncd else None, "family=DIRECTIONAL_SCULPT tier=screen",
    "intentionally non-CD (directional sculpt)")

# 7 screen/verify same design hash
hash_tiers = {}
for o in obs:
    h = o.get("design_hash")
    if h and o["family"] != "?":
        hash_tiers.setdefault(h, set()).add(o["tier"])
collide = [h for h, ts in hash_tiers.items() if {"screen", "verify"} <= ts]
if collide:
    h = sorted(collide)[0]
    k = [o["key"] for o in obs if o["design_hash"] == h and o["tier"] == "screen"][0]
    add(7, k, f"same design_hash in screen and verify tiers ({len(collide)} collisions)",
        "screen/verify same design hash (ADR collision set)")
else:
    add(7, None, "same design_hash in screen and verify tiers", "no collision found")

# 8 2 m cohort R-OSSE
r2 = find(lambda o: o["family"] == "R-OSSE" and (o.get("features") or {}).get("distance_m") == 2.0,
          limit=1)
add(8, r2[0] if r2 else None, "family=R-OSSE features.distance_m=2.0", "2 m cohort R-OSSE")

# 9 2 m cohort ICW
ic2 = find(lambda o: o["family"] == "ICW" and (o.get("features") or {}).get("distance_m") == 2.0,
           limit=1)
add(9, ic2[0] if ic2 else None, "family=ICW features.distance_m=2.0", "2 m cohort ICW")

# 10 Bayesian study horn
bo = find(lambda o: (o.get("method") or "").startswith("bo_study:"), limit=1)
add(10, bo[0] if bo else None, "method=bo_study:*", "Bayesian study horn")

# 11 unsupported host (expect RecordRefusal cad_body or has_ports)
# No CAD-multicell or ported run exists in the pinned generation (rg over runs/*/config.yaml
# for "ports|ported|multicell|plughorn|cad" matched only comments; snapshot families are exactly
# "?", DIRECTIONAL_SCULPT, FREEFORM, ICW, OSSE, R-OSSE, ath_reference). Recorded as a gap.
add(11, None, "runs/*/config.yaml containing ports/ported/multicell/plughorn/cad generator; "
              "or snapshot family outside the 7 known codes",
    "not_found: no CAD-multicell or ported run in the pinned generation")

# 12 detached lobe present
lobe = find(lambda o: (o.get("features") or {}).get("status") == "ok"
            and any((snap.curve(i) or {}).get(k) is not None
                    and max(v for v in (snap.curve(i)[k] or [-99]) if v is not None) > -6.0
                    for k in ("outside_peak_h_db", "outside_peak_v_db")), limit=1)
add(12, lobe[0] if lobe else None, "max(outside_peak_*)> -6.0 with features ok",
    "detached lobe present" if lobe else
    "not_found: no features-ok row has outside_peak above -6.0 in the pinned generation")

# 13 censored main lobe dominating
cen = []
for o in obs:
    if o["family"] in ("?",):
        continue
    i = snap.by_key.get(o["key"])
    c = snap.curve(i) or {}
    mc = c.get("main_lobe_v_censored") or []
    if mc and sum(1 for v in mc if v) >= 0.5 * len(mc) and len(mc) >= 8:
        cen.append(o["key"])
        if len(cen) >= 1:
            break
add(13, cen[0] if cen else None, ">=50% censored main_lobe_v bins, >=8 bins",
    "censored main lobe dominating")

# 14 loading not reached in band
load = find(lambda o: (o.get("features") or {}).get("loading_status") == "not_reached", limit=1)
if not load:
    load = find(lambda o: (o.get("features") or {}).get("loading_status") not in (None, "valid"),
                limit=1)
add(14, load[0] if load else None, "features.loading_status=not_reached (or non-valid)",
    "loading not reached in band")

# 15 ATH reference horn
ath = find(lambda o: o["family"] == "ath_reference", limit=1)
add(15, ath[0] if ath else None, "family=ath_reference", "ATH reference horn")

# 16 explorer-launchpad descendant
add(16, None, "config_path under examples/explorer/", "not_found: V-13 shows 0 *.explorer.json sidecars")

out = {"generation": "20261202T041828Z-9eea76d0b9", "pilots": pilots, "not_found": not_found}
(OUT / "pilot_set.json").write_text(json.dumps(out, indent=2, ensure_ascii=False) + "\n",
                                    encoding="utf-8")
print("pilots:", len(pilots))
for p in pilots:
    print(f"  cat {p['category']:>2} {p['tier']}/{p['family']}: {p['key']}")
print("not_found:", [(n['category'], n['why'][:60]) for n in not_found])
