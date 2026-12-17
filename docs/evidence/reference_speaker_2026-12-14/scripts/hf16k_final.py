"""HF16K final selection v1 (curated from selection_v1 + calibration cohort + aperture test). Each row: hash, group, reason, new information.
Curation rules applied to the algorithmic picks: (1) families whose HF is already measured as 36-44 deg at 16 kHz (v2p lineage: 31 designs; rolled: 3)
get at most 2-3 rows, chosen for geometry or size outside the measured ones; (2) canonical_record_v2 rows within 0.5 descriptor units of another
family's design are record-route aliases and are dropped; (3) kinds whose geometry record is refused are chosen on acoustics (best, best loading);
(4) all calibration designs are kept. Output data/hf16k/final_selection_v1.csv (+ full ledger fields via hf16k_ledger.row)."""
import sys, pandas as pd; from pathlib import Path
sys.path.insert(0, str(Path(__file__).resolve().parent)); import hf16k_ledger as L
D16 = Path(__file__).resolve().parents[1]/"data/hf16k"
SEL = [
 ("2c313fc0707c", "beak", "calibration: early H+V opening", "tests V-opening hypothesis"),
 ("ea3089c5fa31", "beak", "second beak root (other run), compact 456 mm", "within-family spread"),
 ("7f8f6b53cf36", "osse_rollback", "calibration: Nov Crowe-X-like root, best loading", "Crowe-X family beyond 7432"),
 ("4259b7673e63", "osse_rollback", "best midband in family (2.10), V 59.5 near-target", "HF of a steadier rollback"),
 ("8c2311eca47f", "osse_rollback", "449 mm, earliest V opening in family (18.4 deg @20 mm)", "V-opening dose within family"),
 ("a691ec8a6202", "osse_rollback", "narrow-H rollback (70.7), Nov root", "midband narrower: HF headroom"),
 ("e3225da2241d", "klangfilm", "calibration: installed 900 Hz robust leader", "HF of an installed leader"),
 ("16d1b116ee4c", "rolled", "calibration: best rolled midband", "rolled family check (known 36-37 deg)"),
 ("b2d354d3d0f6", "rolled", "newest rolled lineage (fav008_roll_v4)", "whether v4 changes rolled HF"),
 ("2a269fbccc61", "rolled_rect_bb", "distinct rectangular rolled, 651 mm", "large-aperture contrast"),
 ("633fd6ee2f61", "OSSE native", "calibration: best native OSSE", "native OSSE HF"),
 ("71672f1a54d7", "OSSE native", "native OSSE with early V opening (10.2 deg @20 mm)", "V-opening within OSSE"),
 ("560560538705", "rosse_rect", "calibration: best rect R-OSSE (record refused)", "rect R-OSSE HF"),
 ("c6843064e299", "rosse_rect", "second rect R-OSSE root, best loading (1.03)", "within-family spread"),
 ("1a98dfdd578f", "meridians", "calibration: best meridians", "meridians HF"),
 ("ccc60f071de0", "meridians", "wide-H meridians (78.7)", "wide plateau headroom"),
 ("acfaee51ab3e", "meridians", "575 mm meridians, distinct run", "large-size contrast"),
 ("422be87fde36", "v2", "compact 346 mm v2", "compact HF"),
 ("99cbf3fd8aca", "v2", "large 567 mm v2, best in family", "size contrast within v2"),
 ("294f44b9ff7d", "v2", "very wide H plateau (85.3)", "does a wider plateau hold more at 16 kHz"),
 ("429fb51658f1", "v2f", "calibration: v2f verify", "v2f HF"),
 ("fa3addc392d4", "v2f", "second v2f root, 500 mm", "within-family spread"),
 ("d4f1f08cb472", "v2p", "v2p at 417 mm, outside the measured 441-468 mm cluster", "size outside the known-collapse cluster"),
 ("ba9d5f4c1d70", "v2p", "v2p different run (c326f5), V 48.6", "lineage outside f95f7c"),
 ("a35f06dd73ee", "v2p_midbody", "midbody overlay, 370 mm", "compact overlay"),
 ("4d1a5a1a2bb0", "v2p_throat", "throat overlay, 370 mm (family HF median 38.9 at 441+ mm)", "compact throat variant"),
 ("20247d07ab7e", "v2p_wall", "calibration: control (alias dac2ade0096d)", "known-throat control"),
 ("2e92fec2ee09", "osse_rollback 25.4 mm", "aperture test, run 310ddd, band B only", "does a 1-inch exit hold H at 16 kHz"),
]
rows = []
for h, grp, why, info in SEL:
    try: r = L.row(h)
    except KeyError: r = {"hash": h}
    r.update(group=grp, reason=why, new_information=info); rows.append(r)
D = pd.DataFrame(rows); D.to_csv(D16/"final_selection_v1.csv", index=False)
print(len(D), "designs;", D.group.nunique(), "groups;", D.run.nunique(), "runs; max run share", round(D.run.value_counts().iloc[0]/len(D), 2))
print(D[["group", "hash", "run", "worst", "h_mean", "v_mean", "rez_900_5600", "W", "hf_evidence", "installed", "v_a20"]].round(2).to_string(index=False))
