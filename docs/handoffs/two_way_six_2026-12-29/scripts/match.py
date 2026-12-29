"""Does the horn spread sound like the woofer it hands over to, side to side AND up and down? CPU only, about 10 seconds.

    .venv\\Scripts\\python.exe -B docs/handoffs/two_way_six_2026-12-29/scripts/match.py            (writes data/match.json, data/match.md, data/woofer_hv_ref.npz)

Owner, 2026-12-29: a horn for a 12-inch must be scored on how well it matches the spread of a 12-inch, in both planes. Same rule as the goal page of
2026-12-08 (requirement 5: V follows the chosen woofer through the crossover) and the hand-over score of 2026-12-16 (home_handoff_12k7_r3v50).
What was wrong before:  home_w1_12k7_v1 (the J that `hornlab-search run` prints) holds one H angle from 900 Hz, so it punishes a horn for opening.
                        The speaker loss L has no term for the match at all. home_handoff_12k7_r3v50 matches H only, to the mean of a 10- and a 12-inch.
Here:
  own  = rms dB between horn and woofer in the SAME solve (box, position and all), 800-1500 Hz, 20-60 deg both ways, each level re its own axis. H and V.
  ref  = the same for the horn alone, against the mean installed 10- or 12-inch of the stored small-horn speakers (up and down averaged).
  score two_way_match_r1 = home_handoff_12k7_r3v50 with its H match (dB/2, mixed woofer) replaced by (H match + V match)/2 against the woofer actually used.
Everything else is r3v50 unchanged: one steady angle, H from 1500 Hz in 75-85 deg, V from 2000 Hz in 45-55, to 12.7 kHz, loading, no ringing throat.
Report measure of this handoff. Never rank it against J, F, L, r3v50 or home_w1."""
import json, sys, types
from pathlib import Path
import numpy as np
H = Path(__file__).resolve().parents[1]; R = H.parents[2]; sys.path[:0] = [str(Path(__file__).parent), str(R), str(R / "docs/evidence/reference_speaker_2026-12-14/scripts")]
F, A = np.geomspace(800, 1500, 24), np.array([20., 30., 40., 50., 60.])
CASES = R / "system_runs/campaign_home_2026-12-11_epw8/cases"


def here(p):
    """a path written on the owner's PC, in this checkout"""
    s = str(p).replace("\\", "/"); i = next((s.rfind(k) for k in ("/system_runs/", "/runs/") if k in s), -1); return R / s[i + 1:] if i >= 0 else Path(p)


def levels(f, a, L):
    """dB re axis at F x (+A, -A)"""
    k = np.argsort(a); a, L = np.asarray(a, float)[k], np.asarray(L, float)[:, k]; L = L - np.array([np.interp(0., a, r) for r in L])[:, None]; g = np.array([np.interp(np.r_[A, -A], a, r) for r in L]); return np.array([np.interp(np.log(F), np.log(f), c) for c in g.T]).T


def fold(x): return (x[:, :5] + x[:, 5:]) / 2


rms = lambda x: float(np.sqrt(np.mean(np.square(x))))


def fields(case, standalone):
    from hornlab_search.system import speaker_score as S
    q = (S._prepare_case(Path(case), horn_response=Path(standalone)) if standalone else S._prepare_case(Path(case)))["inst"]; f, a, o = np.asarray(q["freqs"], float), np.asarray(q["angles"], float), q["obs"]; db = lambda p, c: 20 * np.log10(abs(np.asarray(p)[:, np.asarray(c)]) + 1e-30)
    return {s + p: levels(f, a, db(q[n], c)) for s, n in (("h", "p_horn"), ("w", "p_woofer")) for p, c in (("H", o.horizontal), ("V", o.vertical))}


def references(speakers):
    """mean installed woofer, plain small horns only (a lip that hangs in front of the cone changes the woofer, so wrapped ones stay out)"""
    out = {}
    for w in ("10", "12"): X = [v for n, v in speakers.items() if v["woofer"] == w and v["plain_dec"]]; out |= {f"{p}{w}": np.mean([fold(v["lev"]["w" + p]) for v in X], 0) for p in "HV"} | {f"spread_{p}{w}": max(rms(fold(v["lev"]["w" + p]) - np.mean([fold(u["lev"]["w" + p]) for u in X], 0)) for v in X) for p in "HV"}
    return out


def alone(d, ref, w):
    """horn alone, from a solved design folder"""
    z = np.load(Path(d) / "response.npz"); return judge(types.SimpleNamespace(**{k: z[k] for k in ("freqs_hz", "h_angles_deg", "v_angles_deg", "spl_h_db", "spl_v_db", "z_throat")}), ref, w)


def judge(r, ref, w):
    """r3v50, home_w1 (the wrong one, for comparison) and two_way_match_r1 of one response. tune12.py scores its predictions with this too"""
    import handoff_cma as HC
    r3, t = HC.fitness(r, 0., fitness_id="home_handoff_12k7_r3v50"); old, _ = HC._orig(r, fitness_id=HC.BASE); f = np.asarray(r.freqs_hz, float); cuts = (("H", r.h_angles_deg, r.spl_h_db), ("V", r.v_angles_deg, r.spl_v_db))
    q = {p: fold(levels(f, a, S)) - ref[p + w] for p, a, S in cuts}; m, b = {p: rms(x) for p, x in q.items()}, {p: float(x.mean()) for p, x in q.items()}; ok = "handoff_rms_db" in t; top = {p: float(HC.width(f, np.asarray(a, float), S)[-1]) for p, a, S in cuts}
    return dict(home_w1=old, r3v50=r3, match=r3 - t["handoff_rms_db"] / 2 + (m["H"] + m["V"]) / 2 if ok else float("nan"), refH=m["H"], refV=m["V"], refbiasH=b["H"], refbiasV=b["V"], H=t.get("w1_h_mean_deg"), H_rms=t.get("w1_h_rms_deg"), V=t.get("w1_v_mean_deg"), V_rms=t.get("w1_v_rms_deg"), R830=t.get("rez_830"), H_top=top["H"], V_top=top["V"], top_hz=float(f[-1]))


def main():
    import two_way_set as T
    S = {}
    for lab, n in T.OLD.items(): c, st, _ = T.old_case(n); S[lab] = dict(case=c, standalone=st or R / "runs" / T.ALONE[n], given=st, woofer="12" if "_12" in lab else "10", plain_dec=lab[:2] in ("W1", "W2"))
    for l in (open(T.WORK / "results.ndjson") if (T.WORK / "results.ndjson").exists() else []): e = json.loads(l); S[e["name"]] = dict(case=e["case"], standalone=e["standalone"], given=e["standalone"], woofer=e.get("woofer", "10"), plain_dec=False)
    for f in sorted((R / "docs/handoffs/gpu_runs_2026-12-29/results").glob("spk_*.json")): e = json.loads(f.read_text(encoding="utf8")); S.setdefault(f.stem, dict(case=here(e["case"]), standalone=here(e["standalone"]), given=here(e["standalone"]), woofer="10", plain_dec=False))
    for v in S.values(): v["lev"] = fields(v["case"], v["given"])
    ref = references(S); np.savez(H / "data/woofer_hv_ref.npz", freqs_hz=F, angles_deg=A, **ref); out = {}
    for n, v in S.items(): L = v["lev"]; out[n] = dict(woofer=v["woofer"], ownH=rms(L["hH"] - L["wH"]), ownV=rms(L["hV"] - L["wV"]), biasH=float((L["hH"] - L["wH"]).mean()), biasV=float((L["hV"] - L["wV"]).mean()), **alone(v["standalone"], ref, v["woofer"]))
    for b in ("W3", "B1"):                                                             # solved alone only: read against the 12-inch
        d = R / "runs" / T.HORNS[b][0] / "designs" / T.HORNS[b][1]; out[b + " alone"] = dict(woofer="12", ownH=None, ownV=None, biasH=None, biasV=None, **alone(d, ref, "12"))
    (H / "data/match.json").write_text(json.dumps(out, default=float, indent=1) + "\n"); n1 = lambda x, k=2: "" if x is None or x != x else ">=500" if x >= 500 else f"{x:.{k}f}"
    way = lambda x: "" if x is None else " wide" if x > .5 else " narrow" if x < -.5 else ""
    t = ["| Speaker | Woofer | Match score (new) | H match to its own woofer, dB | V match to its own woofer, dB | H / V match, horn alone, dB | r3v50 | home_w1 (wrong target) | H from 1.5 kHz | V from 2 kHz | R at 830 Hz |", "|---|---|---:|---:|---:|---:|---:|---:|---:|---:|---:|"]
    for n, r in sorted(out.items(), key=lambda q: (q[1]["woofer"], q[1]["match"] if q[1]["match"] == q[1]["match"] else 99)): t.append(f"| {n} | {r['woofer']}-inch | {n1(r['match'])} | {n1(r['ownH'], 1)}{way(r['biasH'])} | {n1(r['ownV'], 1)}{way(r['biasV'])} | {n1(r['refH'], 1)}{way(r['refbiasH'])} / {n1(r['refV'], 1)}{way(r['refbiasV'])} | {n1(r['r3v50'])} | {n1(r['home_w1'])} | {n1(r['H'], 0)} +-{n1(r['H_rms'], 1)} | {n1(r['V'], 0)} +-{n1(r['V_rms'], 1)} | {n1(r['R830'])} |")
    (H / "data/match.md").write_text("\n".join(t) + "\n", encoding="utf8"); print("\n".join(t)); print({k: round(float(v), 2) for k, v in ref.items() if k.startswith("spread")})


if __name__ == "__main__": main()
