"""Compose views/*.png into throat_3d_sheet.png (project venv)."""
from pathlib import Path
import matplotlib; matplotlib.use("Agg")
import matplotlib.pyplot as plt, matplotlib.image as mpimg
HERE = Path(__file__).resolve().parent
CASES = ["B0s_station", "S_h10", "S_h20", "S_four30", "P20_h", "PA20_h", "P20_v", "X_bldlike_h", "X_bldfit_h"]
NOTE = {"B0s_station": "control (no sculpt)", "S_h10": "slot H 10 mm", "S_h20": "slot H 20 mm",
        "S_four30": "slot H+V 30 mm", "P20_h": "H pinch 0.80 (V pushed out)", "PA20_h": "same, area kept",
        "P20_v": "V pinch 0.80 (H pushed out)", "X_bldlike_h": "H pinch 0.55, area kept", "X_bldfit_h": "BLD harmonic fit"}
fig, axs = plt.subplots(2, len(CASES), figsize=(3.2 * len(CASES), 6.8), dpi=110)
for k, c in enumerate(CASES):
    for r, v in enumerate(("into", "cut")):
        axs[r, k].imshow(mpimg.imread(HERE / "views" / f"{c}__{v}.png")); axs[r, k].axis("off")
    axs[0, k].set_title(f"{c}\n{NOTE[c]}", fontsize=10)
fig.text(0.005, 0.73, "looking into\nthe throat\n(red = 36 mm\nsource circle)", fontsize=9)
fig.text(0.005, 0.27, "half cut-away\n(y>0 removed,\nz 0-70 mm)", fontsize=9)
fig.suptitle("Throat-sculpt pilot, BUILT verify meshes, first 70 mm (colour = z, same scale; H is left-right)", fontsize=13)
fig.tight_layout(rect=(0.05, 0, 1, 0.95)); fig.savefig(HERE / "throat_3d_sheet.png")
