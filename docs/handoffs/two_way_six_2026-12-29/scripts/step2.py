"""Step 2 result: hand-over plots in both planes and one table, sorted by the match with the woofer. CPU only, about 10 seconds.

    .venv\\Scripts\\python.exe -B docs/handoffs/two_way_six_2026-12-29/scripts/two_way_set.py table     (first, writes data/handover.json)
    .venv\\Scripts\\python.exe -B docs/handoffs/two_way_six_2026-12-29/scripts/match.py                 (second, writes data/match.json)
    .venv\\Scripts\\python.exe -B docs/handoffs/two_way_six_2026-12-29/scripts/step2.py [NAME ...]      (NAME = picks, marked in the picture)
    before and after tuning:  step2.py --only tune_pairs W2_12w tune_w2_1 ...   (writes figures/tune_pairs.png in the order given, two columns per pair)

Order of judgement (owner, 2026-12-29): first how well the horn spreads like the woofer it is used with, in H and V, together with one steady angle above
(match.py); the loss L only says whether the crossover itself works, it cannot see the match. Crossover shown = lowest loss with the horn on its own EQ, up to 1 kHz.
Writes data/step2.json, data/step2.md, figures/step2_12inch.png, figures/step2_10inch.png."""
import json, sys
from pathlib import Path
import numpy as np
H = Path(__file__).resolve().parents[1]; R = H.parents[2]; sys.path[:0] = [str(Path(__file__).parent), str(R), str(R / "docs/evidence/reference_speaker_2026-12-14/scripts")]
import two_way_set as T
BLUE, ORANGE, INK, SUB, GREEN = "#257de0", "#f47230", "#1c1c1c", "#6b6b6b", "#1d8a4e"


def sources():
    """name -> (case, standalone given to the solver code, standalone folder, solver record)"""
    S = {}
    for lab, n in T.OLD.items(): c, st, _ = T.old_case(n); S[lab] = (c, st, st or R / "runs" / T.ALONE[n], {})
    for l in (open(T.WORK / "results.ndjson") if (T.WORK / "results.ndjson").exists() else []): e = json.loads(l); S[e["name"]] = (e["case"], e["standalone"], e["standalone"], e)
    return S


def curves(case, given, s):
    """-6 dB widths of horn, woofer and both together in the box, H and V, at crossover setting s"""
    from hornlab_search.system import speaker_score as S; from hornlab_search.meh import dsp; from archive_map import widths
    q = (S._prepare_case(Path(case), horn_response=Path(given)) if given else S._prepare_case(Path(case)))["inst"]; f, a, o = np.asarray(q["freqs"], float), np.asarray(q["angles"], float), q["obs"]; hc = np.asarray(o.horizontal); H0, W0 = np.asarray(q["p_horn"]), np.asarray(q["p_woofer"]); on = int(hc[int(np.argmin(abs(a)))]); O = {"LR2": 2, "LR4": 4, "LR8": 8}
    k = int(np.argmin(abs(f - s["ref"]))); h = dsp.lr(f, s["fh"], O[s["sh"]], "hp") * 10 ** (s["g"] / 20) / abs(H0[k, on]); v = dsp.lr(f, s["fw"], O[s["sw"]], "lp") * s["pol"] * np.exp(-2j * np.pi * f * s["d"] * 1e-3) / abs(W0[k, on]); both = H0 * h[:, None] + W0 * v[:, None]; db = lambda p, c: 20 * np.log10(abs(p[:, np.asarray(c)]) + 1e-30)
    return dict(f=f.tolist(), **{n + p: widths(db(x, c), a).tolist() for n, x in (("horn", H0), ("woofer", W0), ("both", both)) for p, c in (("H", hc), ("V", o.vertical))})


def alone(p):
    from archive_map import widths
    z = np.load(Path(p) / "response.npz"); f = np.asarray(z["freqs_hz"], float); w = {k: widths(np.asarray(S, float), np.asarray(a, float)) for k, S, a in (("H", z["spl_h_db"], z["h_angles_deg"]), ("V", z["spl_v_db"], z["v_angles_deg"]))}
    return dict(f=f.tolist(), H=w["H"].tolist(), V=w["V"].tolist(), H_top=float(w["H"][-1]), V_top=float(w["V"][-1]))


def rows():
    D, M = (json.loads((H / f"data/{n}.json").read_text()) for n in ("handover", "match")); out = {}
    for n, (c, given, st, e) in sources().items():
        if n not in D or n not in M: print(n, "missing in handover.json or match.json"); continue
        eq = {int(k): v for k, v in D[n]["own_eq"].items()}; ok = [s for s in D[n]["sets"] if round(s["ref"]) in eq and s["ref"] < 1010] or D[n]["sets"]
        if not ok: print(n, "has no usable crossover"); continue
        b = min(ok, key=lambda s: eq.get(round(s["ref"]), 9)); out[n] = dict(M[n], fx=b["fx"], L_dec=b["L"], L_eq=eq.get(round(b["ref"]), float("nan")), bump=b["bump"], box=curves(c, given, b), alone=alone(st), size=[e.get(k) for k in ("w", "h", "depth")], warnings=e.get("warnings"))
    return out


def table(D):
    n1 = lambda x, k=2: "" if x is None or x != x else ">=500" if x >= 500 else f"{x:.{k}f}"; way = lambda x: "" if x is None else " wide" if x > .5 else " narrow" if x < -.5 else ""
    L = ["| Speaker | **Match score** | H match, dB | V match, dB | H, V angle and wobble | H / V at 12.7 kHz | R at 830 Hz | Loss, own EQ / December | Crossover, Hz | Step, deg | Size W x H x D, mm | Shape |", "|---|---:|---:|---:|---|---:|---:|---:|---:|---:|---:|---|"]
    for w in ("12", "10"):
        L.append(f"| **{w}-inch** | | | | | | | | | | | |")
        for n, r in sorted(((n, r) for n, r in D.items() if r["woofer"] == w), key=lambda q: q[1]["match"] if q[1]["match"] == q[1]["match"] else 99): L.append(f"| {n} | **{n1(r['match'])}** | {n1(r['ownH'], 1)}{way(r['biasH'])} | {n1(r['ownV'], 1)}{way(r['biasV'])} | {n1(r['H'], 0)} ±{n1(r['H_rms'], 1)}, {n1(r['V'], 0)} ±{n1(r['V_rms'], 1)} | {r['alone']['H_top']:.0f} / {r['alone']['V_top']:.0f} | {n1(r['R830'])} | {n1(r['L_eq'])} / {n1(r['L_dec'])} | {r['fx']:.0f} | {r['bump']:.0f} | {' x '.join(f'{x:.0f}' for x in r['size']) if r['size'][0] else ''} | {'; '.join(r['warnings']) if r['warnings'] else 'ok' if r['warnings'] is not None else ''} |")
    return "\n".join(L)


def picture(D, w, picks, c=5, only=None, out=None):
    import matplotlib; matplotlib.use("Agg"); import matplotlib.pyplot as plt
    N = only or sorted((n for n in D if D[n]["woofer"] == w and not n.startswith("tune_")), key=lambda n: D[n]["match"] if D[n]["match"] == D[n]["match"] else 99); lines = -(-len(N) // c); c = min(c, len(N)); fig, ax = plt.subplots(2 * lines, c, figsize=(3.9 * c, 5.6 * lines + .9), sharex=True, sharey=True, facecolor="white", squeeze=False); X = [600, 1000, 2000, 4000, 8000, 12700]
    [a.axis("off") for a in ax.flat]
    for i, n in enumerate(N):
        q, col = D[n], GREEN if n in picks else INK
        for j, (p, lo, hi, name) in enumerate((("H", 75, 85, "side to side"), ("V", 45, 55, "up and down"))):
            a = ax[2 * (i // c) + j, i % c]; a.axis("on"); b = q["box"]; g = np.array(b["f"]); f = np.array(q["alone"]["f"]); a.axhspan(lo, hi, color="#e9e9e9", lw=0); a.axvspan(800, 1500, color="#fdf3ea", lw=0, zorder=0); s = f >= 1500; a.semilogx(f[s], np.array(q["alone"][p])[s], color=INK, lw=1.7, ls=(0, (4, 2)), label="horn alone, 1.5 kHz up"); s = (g >= 560) & (g <= 1650); a.semilogx(g[s], np.array(b["horn" + p])[s], color=INK, lw=2, label="horn in the box"); a.semilogx(g[s], np.array(b["woofer" + p])[s], color=ORANGE, lw=2.4, label="its woofer in the same box"); s = (g >= 560) & (g <= 4000); a.semilogx(g[s], np.array(b["both" + p])[s], color=BLUE, lw=1.6, alpha=.75, label="both, at the crossover")
            m, bias = q["own" + p], q["bias" + p]; a.text(.97, .95, f"{name}\nmisses its woofer by {m:.1f} dB" + (" (too wide)" if bias > .5 else " (too narrow)" if bias < -.5 else ""), transform=a.transAxes, ha="right", va="top", fontsize=9, color=INK); a.set_ylim(35, 185); a.set_xlim(560, 13500); a.set_xticks(X, ["600", "1k", "2k", "4k", "8k", "12.7k"], fontsize=8); a.minorticks_off(); a.grid(color="#ececec", lw=.8); a.set_axisbelow(True); [a.spines[k].set_visible(False) for k in ("top", "right")]
            if j == 0: a.set_title(("PICK  " if n in picks else "") + f"{n}   {q['match']:.2f}", loc="left", fontsize=11, color=col, fontweight="bold" if n in picks else "normal")
            if n in picks: [a.spines[k].set(color=GREEN, linewidth=2.4) for k in ("left", "bottom")]
            if i % c == 0: a.set_ylabel("beam width, degrees", color=SUB, fontsize=9)
    fig.legend(*ax[0, 0].get_legend_handles_labels(), loc="upper left", ncol=4, frameon=False, fontsize=10, bbox_to_anchor=(.005, 1 - .45 / fig.get_figheight())); fig.suptitle(f"{w}-inch: the black line should lie on the orange one inside the shaded crossover band. " + ("Before and after tuning" if only else "Best match first"), x=.01, y=1 - .12 / fig.get_figheight(), va="top", ha="left", fontsize=13, color=INK); fig.tight_layout(rect=(0, 0, 1, 1 - .85 / fig.get_figheight())); (H / "figures").mkdir(exist_ok=True); fig.savefig(H / f"figures/{out or f'step2_{w}inch'}.png", dpi=95); plt.close(fig)


if __name__ == "__main__":
    D = rows(); (H / "data/step2.json").write_text(json.dumps(D, default=float) + "\n"); t = table(D); (H / "data/step2.md").write_text(t + "\n", encoding="utf8"); print(t); a = sys.argv[1:]
    if a and a[0] == "--only": picture(D, D[a[2]]["woofer"], set(), 2 if len(a) < 6 else len(a) - 2, a[2:], a[1])
    else: [picture(D, w, set(a)) for w in ("12", "10")]
