r"""H-only throat waist arms on the compact R-OSSE v04 (owner-directed 2026-12-01: fix top-octave H narrowing).

Family `sculpted_rosse_dir_v2p_throat_v1` (new, wraps the frozen v04 v2p recipe with the `_directional_throat_v1`
H-waist law). Writes, per arm: a scored screen config (run with --brief = the 80x50 H-priority brief) and a 4-16 kHz
extended-band diagnostic config (P2 recipe, EPW8, rear 1.5, not a score identity); plus H/V section plots vs the parent.
Waist starts at 14 mm (after the third meridian sample, so the outer source ring is untouched - the family guard).

    .venv\Scripts\python.exe -B docs/evidence/v04_hthroat_2026-12-01/make_arms.py
"""
from __future__ import annotations

import copy
import json
from pathlib import Path

import numpy as np
import yaml

ROOT = Path(__file__).resolve().parents[3]
HERE = Path(__file__).resolve().parent
OUT = ROOT / "examples" / "typologies" / "v04_hthroat_2026-12-01"
SRC = ROOT / "examples/typologies/directivity_rosse_v2_2026-11-30/home400B_w08/rd2c_B_v04.yaml"
PARENT = ROOT / "runs/20261201T025228Z-screen-b86d37/designs/5c54310f27b4/design.json"
BRIEF = ROOT / "examples/briefs/cd_v11_2026-11-20/room_400box_80x50_hconst_hf1440_v11cd_2026-12-01.yaml"
A_MM = 14.0
ARMS = {  # name: (waist z mm, waist H radius mm, extension amp mm or None)
    "z30_r17p5": (30.0, 17.5, None),
    "z30_r16": (30.0, 16.0, None),
    "z30_r14p5": (30.0, 14.5, None),
    "z30_r13": (30.0, 13.0, None),
    "z30_r16_ext1": (30.0, 16.0, 1.0),
    "z35_r16": (35.0, 16.0, None),
}
HF_GRID = {"lo_hz": 4000.0, "hi_hz": 16000.0, "points_per_octave": 12}


def terms(z, r, ext):
    t = {"h_waist": {"knots_mm": [A_MM, z, 75.0], "radius_mm": r, "curvature_per_mm": 0.008, "end_offset_mm": 0.0}}
    if ext is not None:
        t["h_extension"] = {"amp_mm": ext, "on_mm": z, "peak_mm": 75.0, "end_mm": 130.0}
    return t


def generator(t):
    from hornlab_search.design.generators import sculpted_rosse_dir_v2p_throat_family as T
    pspec = json.loads(PARENT.read_text())["params"]["grid"]
    return {"name": "grid", "seed_policy": "explicit", "n_phi": 49, "n_s": 96, "span": "quarter",
            "size_policy": "report_only", "wall_thickness_mm": 3.0,
            "rows": {"type": T.KIND, "parent_spec": pspec, "terms": t}}


def main() -> None:
    OUT.mkdir(parents=True, exist_ok=True)
    base = yaml.safe_load(SRC.read_text(encoding="utf-8"))
    made = {}
    for name, (z, r, ext) in ARMS.items():
        t = terms(z, r, ext)
        c = copy.deepcopy(base)
        c["generator"] = generator(t)
        c["bounds"] = {"g_dst_h_radius_mm": {"lo": r, "hi": r, "search": False}}
        c["seed_params"] = {"g_dst_h_radius_mm": r}
        if ext is not None:
            c["bounds"]["g_dst_ext_amp_mm"] = {"lo": ext, "hi": ext, "search": False}
            c["seed_params"]["g_dst_ext_amp_mm"] = ext
        c["name"] = f"v04_hthroat__{name}"
        c["description"] = (f"2026-12-01 H-only throat waist on compact R-OSSE v04 (5c54310f27b4): waist {r} mm H radius at "
                            f"z {z} mm (knots {A_MM}/{z}/75){'' if ext is None else f', H extension {ext} mm to 130 mm'}. "
                            "Source, 45-90 deg half and return byte-identical to v04 (family guard). Scored with "
                            "--brief room_400box_80x50_hconst_hf1440_v11cd_2026-12-01.")
        p = OUT / f"v04_hthroat__{name}.yaml"
        p.write_text(yaml.safe_dump(c, sort_keys=False), encoding="utf-8", newline="\n")
        h = copy.deepcopy(c)
        h["name"] = f"v04_hthroat__{name}__hf16_e8"
        h["mesh"]["epw"] = 8.0
        h["target"]["band_hi_hz"] = HF_GRID["hi_hz"]
        if isinstance(h.get("brief"), dict):
            h["brief"]["target"]["band_hi_hz"] = HF_GRID["hi_hz"]
            h["brief"]["name"] = f"{h['brief']['name']}__xband16k_diag"
        h.setdefault("solve", {})["freq_grid"] = dict(HF_GRID)
        h["description"] = "EXTENDED-BAND DIAGNOSTIC (not a score identity; J NOT comparable): " + c["description"]
        ph = OUT / f"v04_hthroat__{name}__hf16_e8.yaml"
        ph.write_text(yaml.safe_dump(h, sort_keys=False), encoding="utf-8", newline="\n")
        made[name] = {"screen": p.relative_to(ROOT).as_posix(), "hf": ph.relative_to(ROOT).as_posix(), "terms": t}
    (HERE / "arms.json").write_text(json.dumps(made, indent=1), encoding="utf-8")
    plot(made)
    print(f"{len(made)} arms -> {OUT.relative_to(ROOT).as_posix()}")


def plot(made) -> None:
    import matplotlib
    matplotlib.use("Agg")
    import matplotlib.pyplot as plt
    from hornlab_search.config import load_brief
    from hornlab_search.design.generators import sculpted_rosse_dir_v2p_family as V
    from hornlab_search.design.generators import sculpted_rosse_dir_v2p_throat_family as T
    brief = load_brief(BRIEF)
    pspec = json.loads(PARENT.read_text())["params"]["grid"]
    g0 = V.resolve_grid(copy.deepcopy(pspec), brief)
    fig, axs = plt.subplots(1, 3, figsize=(16, 5.2))
    rows = {"H (0 deg)": 0, "diagonal (45 deg)": 24, "V (90 deg)": 48}
    for ax, (lab, i) in zip(axs, rows.items()):
        inn = g0["inner_points"][i]
        ax.plot(inn[:, 2], np.linalg.norm(inn[:, :2], axis=1), "k-", lw=2.2, label="v04 parent")
        for name, m in made.items():
            gen = generator(m["terms"])
            blk = {**{k: gen[k] for k in ("rows", "span", "wall_thickness_mm", "n_phi", "n_s", "size_policy")}}
            blk["rows"] = dict(blk["rows"], schema=T.SCHEMA, implementation_sha256=T.implementation_digest())
            blk["knobs"] = {}
            g = T.resolve_grid(blk, brief)
            q = g["inner_points"][i]
            ax.plot(q[:, 2], np.linalg.norm(q[:, :2], axis=1), lw=1.1, label=name)
        ax.axhline(18.0, color="0.6", ls=":", lw=0.8)
        ax.set_xlim(0, 140)
        ax.set_ylim(0, 90)
        ax.set_title(f"{lab} inner radius vs axial z")
        ax.set_xlabel("z mm")
        ax.set_ylabel("radius mm")
        ax.grid(alpha=0.3)
    axs[0].legend(fontsize=7)
    fig.suptitle("v04 + H-only throat waist arms (throat region; dotted = 18 mm source radius). V and diagonal must be "
                 "identical to the parent.")
    fig.tight_layout()
    fig.savefig(HERE / "sections_throat.png", dpi=130)


if __name__ == "__main__":
    main()
