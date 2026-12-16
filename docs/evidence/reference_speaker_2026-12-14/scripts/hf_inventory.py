"""HF16K step 1-2: pinned inventory of EXISTING HF evidence (any stored response with a native frequency > 8.5 kHz). Read-only.
Roots: senior W1 replay table (runs/analysis/senior_review_2026-12-14/full.csv, generation = that file's sha256), plus a direct scan of
runs/analysis, the hf-research worktree research_runs, and the frozen runtimes' runs/ for response.npz files above 8.5 kHz.
Identity kept per observation: design hash (directory name, or the parent of 'bands'), file path, band, native frequencies, n_dof, meta digest.
The same hash with different source/response is kept as separate rows. Nothing is written outside data/hf16k/."""
import hashlib, json, os, sys, numpy as np, pandas as pd; from pathlib import Path
ROOT = Path(__file__).resolve().parents[4]; OUT = Path(__file__).resolve().parents[1]/"data/hf16k"
FULL = ROOT/"runs/analysis/senior_review_2026-12-14/full.csv"
SCAN = [ROOT/"runs/analysis", ROOT/".claude/worktrees/hf-research/research_runs", Path("C:/Users/hunte/Hrns/hornlab-runtime-rev6d/runs"), Path("C:/Users/hunte/Hrns/hornlab-runtime-rev6e/runs")]
def sha(p): return hashlib.sha256(open(p, "rb").read()).hexdigest()[:16]
def hid(p):
    parts = Path(p).parts
    if "bands" in parts: return parts[parts.index("bands")-1], parts[parts.index("bands")+1]
    return Path(p).parent.name, ""
rows = []
F = pd.read_csv(FULL, low_memory=False)
for _, r in F[F.fmax > 8500].iterrows():
    rows.append(dict(hash=r.path.split("/")[-1], band="", path=r.path, origin="full.csv", fmin=r.fmin, fmax=r.fmax, n_f=r.n_f, tier=r.tier, n_dof=None, source=None))
seen = set(F.path)
for root in SCAN:
    if not root.exists(): continue
    for dp, dn, fn in os.walk(root):
        if "response.npz" not in fn: continue
        p = Path(dp)/"response.npz"
        try:
            z = np.load(p, allow_pickle=False); f = z["freqs_hz"]
            if f.max() <= 8500: continue
            m = json.loads(str(z["meta"])) if "meta" in z.files else {}
            h, b = hid(p)
            rows.append(dict(hash=h, band=b, path=str(p.relative_to(ROOT)) if ROOT in p.parents else str(p), origin=root.name, fmin=float(f.min()), fmax=float(f.max()), n_f=len(f),
                             tier="", n_dof=int(z["n_dof"]) if "n_dof" in z.files else None, source=json.dumps(m.get("spl_reference", ""))[:60], freqs=" ".join(f"{x:.0f}" for x in f)))
        except Exception as e: print("unreadable", p, repr(e)[:80], file=sys.stderr)
D = pd.DataFrame(rows); D["has_16k"] = D.fmax >= 15900; D["has_12k7"] = D.fmax >= 12600
D.to_csv(OUT/"hf_inventory.csv", index=False)
g = D.groupby("hash").agg(n_obs=("path", "size"), fmax=("fmax", "max"), has_12k7=("has_12k7", "any"), has_16k=("has_16k", "any"), origins=("origin", lambda x: ",".join(sorted(set(x)))))
g.to_csv(OUT/"hf_inventory_by_hash.csv")
print(f"generation: full.csv sha256 {sha(FULL)}; observations {len(D)}; unique hashes {g.shape[0]}; with >=12.7 kHz {int(g.has_12k7.sum())}; with >=16 kHz {int(g.has_16k.sum())}")
print(D.groupby("origin").agg(obs=("path", "size"), hashes=("hash", "nunique")).to_string())
for h in ("f9e06f122c15", "c9c87b86c8b7", "b8675f98dee6", "cc281ea5e199", "dd78be3866b6", "e914a2d42736", "9b473a72c747", "058aa1746879", "7432736f593c", "4f9521493af3", "9dbd798a252a", "4086770a3c43"):
    print(h, g.loc[h].to_dict() if h in g.index else "NO HF EVIDENCE")
