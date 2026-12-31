"""Solve data of the two-way speakers, in the repo so that an agent without the owner's PC can work from it.

    python docs/evidence/two_way_solves_2026-12-29/solves.py restore [GROUP ...]    unpack into runs/ and system_runs/ (both ignored by git). Never overwrites a file that differs
    python docs/evidence/two_way_solves_2026-12-29/solves.py check                  every zip and every file against MANIFEST.json, nothing written
    python docs/evidence/two_way_solves_2026-12-29/solves.py list                   what is inside
    python docs/evidence/two_way_solves_2026-12-29/solves.py pack                   owner's PC only: build the zips from the local folders

Only the standard library is needed. After restore the scripts in docs/handoffs/two_way_six_2026-12-29/scripts run unchanged. Machine paths are stored as @REPO@ and become this checkout's path."""
import hashlib, io, json, re, sys, zipfile
from pathlib import Path
HERE = Path(__file__).resolve().parent; ROOT = HERE.parents[2]; TEXT = {".json", ".ndjson", ".yaml"}; MARK = "@REPO@"
SEP = r"(?:\\\\|\\|/)"; LOCAL = re.compile(r"[A-Za-z]:" + SEP + "Users" + SEP + r"[^\\/\"']+" + SEP + "Hrns" + SEP + r"hornlab-search((?:" + SEP + r"[^\\/\"'\s,}\]]+)*)"); HOME = re.compile(r"[A-Za-z]:" + SEP + "Users" + SEP + r"[^\\/\"']+")
sha = lambda b: hashlib.sha256(b).hexdigest()


def clean(rel, b):
    """stored form of a file: machine paths out of text files, everything else byte for byte"""
    if Path(rel).suffix not in TEXT: return b
    s = b.decode("utf8").replace("\r\n", "\n"); s = LOCAL.sub(lambda m: MARK + re.sub(SEP, "/", m[1]), s); return HOME.sub("@HOME@", s).encode("utf8")


def local(rel, b): return b.replace(MARK.encode(), ROOT.as_posix().encode()) if Path(rel).suffix in TEXT else b


def manifest(): return json.loads((HERE / "MANIFEST.json").read_text(encoding="utf8"))


def read(group, name):
    m = manifest()["zips"][f"{group}/{name}"]; b = (HERE / group / f"{name}.zip").read_bytes(); assert sha(b) == m["sha256"], f"{group}/{name}.zip is damaged"
    with zipfile.ZipFile(io.BytesIO(b)) as z:
        for rel, h in m["files"].items(): d = z.read(rel); assert sha(d) == h, f"{rel} is damaged"; yield rel, d


def restore(groups):
    n = same = 0; other = []
    for k in manifest()["zips"]:
        g, name = k.split("/")
        if groups and g not in groups: continue
        for rel, d in read(g, name):
            p = ROOT / rel; assert p.resolve().is_relative_to(ROOT) and rel.split("/")[0] in ("runs", "system_runs"), rel
            if p.exists(): ok = clean(rel, p.read_bytes()) == d; same += ok; other += [] if ok else [rel]; continue
            p.parent.mkdir(parents=True, exist_ok=True); p.write_bytes(local(rel, d)); n += 1
    print(f"{n} files written, {same} already there and equal"); [print("LEFT ALONE, differs from the stored one:", r) for r in other]


def contents():
    """group -> name -> files. Owner's PC only"""
    sys.path[:0] = [str(ROOT / "docs/handoffs/two_way_six_2026-12-29/scripts"), str(ROOT), str(ROOT / "docs/evidence/reference_speaker_2026-12-14/scripts")]; import two_way_set as T
    rel = lambda p: Path(re.split(r"hornlab-search[\\/]", str(p))[-1].replace("\\", "/")); pick = lambda d, *n: [d / x for x in n if (ROOT / d / x).is_file()]
    case = lambda c: pick(rel(c), "case.json", "fields.npz", "mesh.msh", "mesh_meta.json"); horn = lambda s, *extra: pick(rel(s), "design.json", "response.npz", "metrics.json", *extra); cfg = lambda s: pick(rel(s).parents[1], "config.yaml", "brief.yaml"); G = {k: {} for k in ("step2", "tune", "place", "december", "step1", "horns", "shared")}
    for l in open(T.WORK / "results.ndjson"):
        e = json.loads(l)
        if e["name"] in T.CASES: r = Path("runs") / f"sloop_tw_{e['name']}"; G["step2"][e["name"]] = case(e["case"]) + horn(e["standalone"], "mesh.msh", "mesh_meta.json") + cfg(e["standalone"]) + pick(r, "config.yaml", "brief.yaml", "horn_full.msh") + pick(rel(T.WORK) / "spec", f"{e['name']}.auto.json", f"{e['name']}.auto.done.json")
        elif e["name"].startswith("tune_"): r = Path("runs") / f"sloop_{e['name']}"; G["tune"][e["name"][5:]] = case(e["case"]) + horn(e["standalone"], "mesh.msh", "mesh_meta.json") + cfg(e["standalone"]) + pick(r, "config.yaml", "brief.yaml", "horn_full.msh")
    for l in open(T.WORK / "place.ndjson"):                                              # place.py: only the dense solves, the coarse ones are in the tables
        e = json.loads(l)
        if e["name"].endswith("/full"): G["place"]["".join(k if k.isalnum() else "_" for k in e["name"])] = case(e["case"]) + horn(e["standalone"]) + cfg(e["standalone"])
    for d in sorted((T.WORK / "tune").iterdir()):                                      # every tuning shape: wall, what was asked, prediction, both cuts of the horn alone; full answer and wall map only where a map was made
        import numpy as np; m = json.loads((d / "meta.json").read_text()); k = "shapes_" + d.name[:2]; G["tune"].setdefault(k, [])
        for q, n in (("standalone", "curves.npz"), ("fine", "curves_fine.npz")):
            if q in m and not (d / n).is_file(): z = np.load(Path(m[q]) / "response.npz"); np.savez_compressed(d / n, **{x: z[x] for x in ("freqs_hz", "h_angles_deg", "v_angles_deg", "spl_h_db", "spl_v_db", "z_throat")})
        G["tune"][k] += pick(rel(d), "wall.npy", "meta.json", "map.npz", "curves.npz", "curves_fine.npz") + (pick(rel(m["standalone"]), "response.npz") if (d / "map.npz").is_file() else [])
    for lab, n in T.OLD.items(): c, st, _ = T.old_case(n); st = st or ROOT / "runs" / T.ALONE[n]; G["december"][n] = case(c) + pick(rel(c).parent, "crossovers.json") + horn(st) + cfg(st)
    R = ROOT / "docs/handoffs/gpu_runs_2026-12-29/results"; seen = set()
    for f in sorted(R.glob("spk_*.json")): e = json.loads(f.read_text(encoding="utf8")); G["step1"][f.stem] = case(e["case"])
    for k, v in json.loads((R / "results.json").read_text(encoding="utf8")).items():
        if "path" in v: G["step1"]["horn_" + k.replace(":", "_")] = horn(Path(v["path"]).parent)
    for h, (run, d, _) in T.HORNS.items(): s = Path("runs") / run / "designs" / d; G["horns"][h] = horn(s) + cfg(s)
    G["shared"]["tables"] = pick(rel(T.WORK), "results.ndjson", "place.ndjson", "old_own_eq.json") + pick(Path("runs/pinched_cma_2026-12-16"), "positions.ndjson"); G["shared"]["cabinets"] = [Path("system_runs/two_way_library/cabinets") / b / "exterior.msh" for b in ("12in", "10in_28L")]; return G


def one(a):
    g, name, files = a; out = HERE / g / f"{name}.zip"; out.parent.mkdir(exist_ok=True); b = io.BytesIO(); F = {}
    with zipfile.ZipFile(b, "w", zipfile.ZIP_DEFLATED, compresslevel=9) as z:
        for f in sorted({Path(f).as_posix() for f in files}): d = clean(f, (ROOT / f).read_bytes()); i = zipfile.ZipInfo(f, (2026, 12, 29, 12, 0, 0)); i.compress_type = zipfile.ZIP_DEFLATED; z.writestr(i, d); F[f] = sha(d)
    out.write_bytes(b.getvalue()); return f"{g}/{name}", dict(sha256=sha(b.getvalue()), bytes=len(b.getvalue()), files=F)


def pack():
    from concurrent.futures import ProcessPoolExecutor
    J = [(g, n, [str(f) for f in v]) for g, q in contents().items() for n, v in q.items()]
    with ProcessPoolExecutor(8) as ex: Z = dict(ex.map(one, J))
    (HERE / "MANIFEST.json").write_text(json.dumps(dict(schema="two-way-solves-1", made="2026-12-29", zips=Z), indent=1) + "\n", encoding="utf8", newline="\n"); show()


def show():
    Z = manifest()["zips"]; t = 0
    for g in dict.fromkeys(k.split("/")[0] for k in Z): q = {k: v for k, v in Z.items() if k.startswith(g + "/")}; s = sum(v["bytes"] for v in q.values()) / 1e6; t += s; print(f"{g}: {len(q)} zips, {sum(len(v['files']) for v in q.values())} files, {s:.1f} MB: {', '.join(k.split('/')[1] for k in q)}")
    print(f"total {t:.1f} MB")


if __name__ == "__main__":
    a = sys.argv[1:] or ["list"]
    if a[0] == "restore": restore(a[1:])
    elif a[0] == "check": n = sum(1 for k in manifest()["zips"] for _ in read(*k.split("/"))); print(f"{n} files match MANIFEST.json")
    elif a[0] == "pack": pack()
    else: show()
