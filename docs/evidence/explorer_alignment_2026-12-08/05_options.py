"""Compare ranking options offline on the re-scored archive. Read-only; needs rescore_ledger.npz from 03b_from_ledger.py (8,221 ledger rows + favourites)."""
import json, re, yaml
from common import *
from scipy.stats import spearmanr
s = snap(); c = descriptors(s); n = len(s.obs)
z = np.load(HERE / "rescore_ledger.npz", allow_pickle=False); ids = z["ids"]; A = z["A"]; BR = list(z["briefs"]); TT = list(z["terms"])
led = s._cols["canonical_j"][ids]; ok = np.isfinite(led)
print("scored", len(ids), "parity n", ok.sum(), "max|d|", np.nanmax(np.abs(A[ok, 0, 0] - led[ok])), "nan J", np.isnan(A[:, 0, 0]).sum())
col = lambda b, t="J": A[:, BR.index(b), TT.index(t)]
# ---- tier facts the snapshot lacks: brief name, throat radius, label
T = {t["tier_root"]: t for t in s.tiers}; cfg = {}
def facts(run):
    if run in cfg: return cfg[run]
    r = {"brief": None, "r": None, "mount": None, "name": (T.get(run) or {}).get("config_name") or ""}
    for p in (ROOT / run / "config.yaml", ROOT / run / ".." / "config.yaml"):
        if p.is_file():
            try:
                y = yaml.load(p.read_text(encoding="utf-8"), Loader=getattr(yaml, "CSafeLoader", yaml.SafeLoader)); b = y.get("brief") if isinstance(y.get("brief"), dict) else {}
                r.update(brief=b.get("name"), r=(b.get("driver") or {}).get("exit_radius_mm"), mount=bool(y.get("mounting")), name=y.get("name") or r["name"],
                         ext=float((y.get("seed_params") or {}).get("throat_ext_length_mm") or 0) > 0)
            except Exception: pass
            break
    cfg[run] = r; return r
F = [facts(s.obs[i]["run"]) for i in ids]
dims = np.array([s.obs[i]["dims_mm"] or [np.nan] * 3 for i in ids], float)
dist = np.array([(s.obs[i].get("features") or {}).get("distance_m") or np.nan for i in ids])
r14 = np.array([f["r"] is not None and 17.5 <= f["r"] <= 18.5 for f in F]); ext = np.array([bool(f.get("ext")) for f in F])
hashes = np.array([s.obs[i]["design_hash"] for i in ids]); tier = np.array([s.obs[i]["tier"] for i in ids])
def size(box, tol=.05):
    u = (dims / np.array(box)).max(1); return (np.maximum(0, u - 1) / tol) ** 2
HOME, C400 = (600, 480, 480), (400, 340, 250)
S = {"O0 default (ledger C, no size)": led, "O1 C all rows, no size": col("C"), "O2 C + size600": col("C") + size(HOME),
     "O3 H700pm5 + size600": col("H") + size(HOME),
     "O5 K400hconst + size400": col("K") + size(C400)}
ten = dist == 10
# ---- one row per design, then greedy diversity: at most 1 per cell of (H mean 4 deg, V mean 4 deg, W 50 mm, D 50 mm, family)
def ranked(v, mask): q = np.nonzero(np.isfinite(v) & mask)[0]; return q[np.argsort(v[q], kind="stable")]
def one_per_design(r):
    seen, o = set(), []
    for k in r:
        if hashes[k] not in seen: seen.add(hashes[k]); o.append(k)
    return np.array(o, int)
def shape_fam(k):
    nm = F[k]["name"]; return re.split(r"[_\d]", nm)[0] + ("+ext" if ext[k] else "")
I = {k: c[k][ids] for k in c}
def diverse(r, m=20):
    seen, o = set(), []
    for k in r:
        cell = (s.obs[ids[k]]["family"], round(I["h_mean"][k] / 6), round(I["v_mean"][k] / 6), round(dims[k, 0] / 75), round(dims[k, 2] / 75))
        if cell in seen: continue
        seen.add(cell); o.append(k)
        if len(o) == m: break
    return np.array(o, int)
fav = {fid: (np.nonzero(ids == s.by_key[fav_key(s, run, h)])[0].tolist() or [None])[0] for fid, h, t, run in favorites()}
noncd = np.array([bool(re.search(r"lecleach|iwata|tractrix|rollback_1|klangfilm|lame|exponential", f["name"] or "", re.I)) for f in F])
strict = (I["h_min"] >= 70) & (I["h_max"] <= 90) & (I["v_in"] >= .9) & (I["di_std"] <= 1)
print("label non-CD rows", noncd.sum(), "| strict CD rows (H 70-90 all bins, V in>=.9, DIsd<=1)", strict.sum(), "at 1.4in", (strict & r14).sum(), "in 600 box", (strict & (size(HOME) == 0)).sum(), "strict at 10 m", (strict & ten).sum(), "of strict ranked by default", (strict & ok).sum())
L = []; out = {}
for nm, v in S.items():
    r = one_per_design(ranked(v, ten)); t = r[:20]; pos = {int(k): p for p, k in enumerate(one_per_design(ranked(v, ten)))}; hp = {hashes[k]: p for p, k in enumerate(r)}
    d = diverse(r)
    f = lambda q: {k: round(float(np.nanmedian(I[k][q])), 2) for k in ("h_mean", "h_std", "v_mean", "v_std", "di_std", "di_slope", "rez_min_700_1000")}
    fr = {a: (hp[hashes[b]] + 1 if b is not None and hashes[b] in hp else None) for a, b in fav.items()}
    res = dict(n=len(r), top20=f(t), dims=[round(x) for x in np.nanmedian(dims[t], 0)], ext_throat=int(ext[t].sum()), not14=int((~r14[t]).sum()), runs=len({s.obs[ids[k]]["run"] for k in t}),
        over_600box=int((size(HOME)[t] > 0).sum()), strict_in_top100=int(strict[r[:100]].sum()), noncd_median_pct=round(100 * float(np.median([hp[h] for h in set(hashes[noncd & ten]) if h in hp] or [np.nan])) / len(r), 1),
        fav_rank=fr, diverse=f(d), diverse_families=len({(F[k]["name"] or "")[:12] for k in d}), diverse_ext=int(ext[d].sum()), diverse_J20=round(float(v[d[-1]]), 2), J1=round(float(v[r[0]]), 2), J20=round(float(v[t[-1]]), 2))
    out[nm] = res; print("\n" + nm, json.dumps(res))
    L.append(f"\n## {nm} (10 m, one row per design) n={len(r)}")
    for p, k in enumerate(t): L.append(f"{p+1:2d} {v[k]:.2f} {fmt_row(s, c, ids[k])} | {F[k]['name'][:34]} {'EXT' if ext[k] else ''} r={F[k]['r']}")
    L.append("-- diverse 20"); L += [f"   {v[k]:.2f} {fmt_row(s, c, ids[k])} | {F[k]['name'][:34]} {'EXT' if ext[k] else ''} r={F[k]['r']}" for k in d]
(HERE / "05_top20_by_option.txt").write_text("\n".join(L), encoding="utf-8")
# ---- noise: same design solved at screen and verify, 10 m
noise = {}
for b in BR:
    J = col(b); pr = []
    for h in set(hashes[ten & (tier == "verify")]):
        a = np.nonzero(ten & (hashes == h) & (tier == "screen"))[0]; e = np.nonzero(ten & (hashes == h) & (tier == "verify"))[0]
        if len(a) and len(e): pr.append((J[a[0]], J[e[0]]))
    pr = np.array(pr); dd = pr[:, 1] - pr[:, 0]
    noise[b] = dict(pairs=len(pr), median_shift=round(float(np.median(dd)), 2), sd=round(float(dd.std()), 2), mad_sd=round(float(1.4826 * np.median(np.abs(dd - np.median(dd)))), 2), p90_abs=round(float(np.quantile(np.abs(dd), .9)), 2), rho=round(float(spearmanr(pr[:, 0], pr[:, 1])[0]), 3))
print("\nNOISE screen->verify", json.dumps(noise))
# ---- same design at 2 m and 10 m
pr = [(np.nonzero((hashes == h) & (dist == 2))[0][0], np.nonzero((hashes == h) & ten)[0][0]) for h in set(hashes[dist == 2]) & set(hashes[ten])]
if pr:
    a, b = np.array(pr).T; print("2m vs 10m pairs", len(pr), {x: (round(float(np.median(col(x)[a] - col(x)[b])), 2), round(float(np.std(col(x)[a] - col(x)[b])), 2)) for x in BR}, "dH mean deg median", round(float(np.median(I["h_mean"][a] - I["h_mean"][b])), 2))
# ---- weight stability for H
W = {"cov_profile": 1, "constancy": 1, "rip": .5, "flat": .5, "flat_cv": .5, "load": 1, "dislope": .5, "di_roughness": .5, "cd_lw": 1.5, "cd_di_std": .75, "cd_nacc": .75, "offaxis_smooth": 1}
X = np.column_stack([col("H", k) for k in W]); w0 = np.array(list(W.values())); rec = X @ w0
print("H reconstruct max err", np.nanmax(np.abs(rec - col("H"))))
rng = np.random.default_rng(1); m = np.nonzero(ten & np.isfinite(rec) & np.isfinite(size(HOME)))[0]; base = m[np.argsort((rec + size(HOME))[m])]; kp = []; kc = []; r1 = one_per_design(base)[:20]
cnt = np.zeros(len(ids))
for _ in range(300):
    w = w0 * 2 ** rng.uniform(-1, 1, len(w0)); w *= w0.sum() / w.sum(); v = X @ w + size(HOME); o = one_per_design(m[np.argsort(v[m])[:200]])[:20]
    kp.append(len(set(o) & set(r1)) / 20); cnt[o] += 1
print("weight x0.5..2, 300 draws: top-20 kept mean", np.mean(kp), "p10", np.quantile(kp, .1), "in top20 in >=80% draws", int((cnt >= 240).sum()), "ever", int((cnt > 0).sum()))
out["noise"] = noise; (HERE / "05_options.json").write_text(json.dumps(out, indent=1))
print("missing dims", int(np.isnan(dims[:, 0]).sum()), "r14 rows", int((r14 & ten).sum()), "r unknown", sum(f["r"] is None for f in F))
from collections import Counter
bc = Counter(f["brief"] for f, i in zip(F, ids) if (T.get(s.obs[i]["run"]) or {}).get("objective_version") == 11); print("v11 rows by brief", bc.most_common(14))
