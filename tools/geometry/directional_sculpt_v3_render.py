"""Render the corrected geometry comparison using the existing PyVista mesh renderer."""
from __future__ import annotations

import argparse
from pathlib import Path

import numpy as np
from PIL import Image, ImageDraw, ImageFont, ImageOps

import directional_sculpt_v2_render as render

CASES = ("E6", "E6_short", "E6_no_lobes", "RX4", "RX5", "R4_entry", "R5_entry", "R1")
VIEWS = ("front_open", "front", "q34", "rear", "side", "top", "curv")


def compose(out, items, columns, size):
    width, height = size
    result = Image.new("RGB", (columns * width, ((len(items) + columns - 1) // columns) * (height + 35)), "white")
    draw = ImageDraw.Draw(result)
    font = ImageFont.truetype("arial.ttf", 18)
    for i, (path, title) in enumerate(items):
        x = (i % columns) * width
        y = (i // columns) * (height + 35)
        with Image.open(path) as original:
            picture = ImageOps.contain(original.convert("RGB"), (width, height))
        result.paste(picture, (x + (width - picture.width) // 2, y + 30))
        draw.text((x + 10, y + 5), title, fill="#222222", font=font)
    result.save(out)


def main():
    parser = argparse.ArgumentParser(description=__doc__)
    parser.add_argument("archive", type=Path)
    parser.add_argument("controls", type=Path)
    parser.add_argument("--out", type=Path, required=True)
    parser.add_argument("--owner-photo", type=Path, required=True)
    args = parser.parse_args()
    args.out.mkdir(parents=True, exist_ok=False)
    for cid in CASES:
        bank = args.controls if (args.controls / cid).is_dir() else args.archive
        mesh = render.load_full(bank / cid / "mesh" / "mesh.msh")
        for view in VIEWS:
            visible = mesh
            if view == "front_open":
                # Remove just the physical source face for an illustration.
                visible = mesh.extract_cells(np.flatnonzero(mesh.cell_data["tag"] != 2))
            render.shot(visible, args.out / f"{cid}_{view}.png",
                        "front" if view == "front_open" else view, 210, cid)
        print(f"{cid}: {len(VIEWS)} mesh views", flush=True)
    compose(args.out / "owner_comparison.png", [
        (args.owner_photo, "Owner reference photo (unscaled)"),
        (args.out / "E6_front_open.png", "E6 projected opening (source face hidden)"),
        (args.out / "E6_front.png", "E6 with physical source face highlighted"),
        (args.out / "E6_q34.png", "E6 integrated return"),
    ], 2, (640, 480))
    compose(args.out / "front_comparison.png", [
        (args.out / f"{cid}_front_open.png", f"{cid} • projected opening") for cid in CASES
    ], 4, (415, 320))
    compose(args.out / "return_comparison.png", [
        (args.out / f"{cid}_{view}.png", f"{cid} • {view}")
        for cid in ("E6", "E6_short") for view in ("q34", "rear", "side", "top")
    ], 4, (415, 320))


if __name__ == "__main__":
    main()
