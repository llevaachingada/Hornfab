"""Stage the full-horn render inputs + compose views_sheet.png for the vocab-pilot packet.

Step 1 (staging): builds scratch\\vocab_pilot_render\\manifest.json from the bank case.json descriptors
(E6 from the photo-screen staging manifest, same mesh bytes) so that
``scratch\\vizenv\\Scripts\\python.exe tools/geometry/directional_sculpt_v2_render.py scratch\\vocab_pilot_render``
renders all four meshes with ONE fixed camera scale (one group).  Meshes are copied by the shell step recorded
in README.md; this script only checks their SHA256 against case.json.

Step 2 (compose): reads scratch\\vocab_pilot_render\\<id>\\views\\{front,q34,curv}.png and writes
views_sheet.png here: owner photo reference on top (visual intent only), then one row per case.

    .venv\\Scripts\\python.exe docs\\evidence\\directional_sculpt_vocab_pilot_2026-11-29\\views_stage.py stage
    .venv\\Scripts\\python.exe docs\\evidence\\directional_sculpt_vocab_pilot_2026-11-29\\views_stage.py compose
"""
import hashlib
import json
import sys
from pathlib import Path

ROOT = Path(__file__).resolve().parents[3]
HERE = Path(__file__).resolve().parent
STAGE = ROOT / "scratch/vocab_pilot_render"
BANK = ROOT / "runs/directional_sculpt_throat_bank_2026-11-29_wave_vocab"
PHOTO = ROOT / "scratch/photo_render"
OWNER = ROOT / "docs/research/typologies/rx_freestanding_2026-11-28/references/01_owner_target.png"
CASES = ("E6_replay", "vw_aw60", "vw_ff_m0p6_r45", "vw_ff_p0p6_r0")


def sha(p: Path) -> str:
    return hashlib.sha256(p.read_bytes()).hexdigest()


def stage():
    row = {"E6_replay": json.loads((PHOTO / "manifest.json").read_text())["E6_replay"]}
    for c in CASES[1:]:
        cj = json.loads((BANK / c / "case.json").read_text())
        row[c] = {"status": cj["status"], "group": "vocab_pilot", "descriptors": cj["descriptors"]}
    row["E6_replay"]["group"] = "vocab_pilot"
    for c in CASES:
        msh = STAGE / c / "mesh" / "mesh.msh"
        want = json.loads((BANK / c / "case.json").read_text())["mesh_sha256"] if c != "E6_replay" \
            else "483d32688c2f9f55d4e28b9ef9074a593be4b1fda23aff0b61c0029faad0be4a"
        got = sha(msh)
        assert got == want, f"{c}: staged mesh {got} != {want}"
        print(c, "mesh ok", got[:16])
    (STAGE / "manifest.json").write_text(json.dumps(row, indent=1) + "\n")
    print("wrote", STAGE / "manifest.json")


def compose():
    from PIL import Image, ImageDraw, ImageFont

    def font(px):
        for f in ("C:/Windows/Fonts/DejaVuSansMono.ttf", "C:/Windows/Fonts/consola.ttf"):
            try:
                return ImageFont.truetype(f, px)
            except OSError:
                pass
        return ImageFont.load_default()

    title_f, lab_f = font(20), font(14)
    cols = [(c, v) for c in CASES for v in ("front", "q34", "curv")]
    first = Image.open(STAGE / CASES[0] / "views" / "front.png")
    tw, th = first.size
    pad, top_h = 8, 420
    W = 3 * (tw + pad) + pad
    row_h = th + 46
    H = top_h + len(CASES) * row_h + pad
    sheet = Image.new("RGB", (W, H), "white")
    d = ImageDraw.Draw(sheet)
    d.text((pad, 4), "owner reference photo (visual intent only)", fill="black", font=title_f)
    own = Image.open(OWNER)
    s = min(1.0, (top_h - 34) / own.size[1], (tw + pad) * 1.0 / own.size[0])
    own = own.resize((int(own.size[0] * s), int(own.size[1] * s)), Image.LANCZOS)
    sheet.paste(own, (pad, 30))
    y = top_h
    for c in CASES:
        for j, v in enumerate(("front", "q34", "curv")):
            x = pad + j * (tw + pad)
            d.text((x + 4, y + 2), f"{c} {v}", fill="black", font=lab_f)
            sheet.paste(Image.open(STAGE / c / "views" / f"{v}.png"), (x, y + 22))
        y += row_h
    out = HERE / "views_sheet.png"
    sheet.save(out)
    print("wrote", out, sheet.size)


if __name__ == "__main__":
    {"stage": stage, "compose": compose}[sys.argv[1]]()
