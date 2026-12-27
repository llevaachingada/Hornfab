"""Write a finished sweep as one table, one row per shape. sweep_table.py SWEEPDIR LIST.json OUT.csv"""
import sys, json, csv; from pathlib import Path; sys.path.insert(0, str(Path(__file__).resolve().parent)); import numpy as np, polar_tools as pt
D=Path(sys.argv[1]); L=json.load(open(sys.argv[2])); W=csv.writer(open(sys.argv[3],'w',newline='')); F=None
for k in L:
    f=D/k/'fields.npz'; p=L[k]
    if not f.exists(): W.writerow([k,'not built: guide reaches the port']+['']*8); continue
    z=pt.load(f); b=json.loads((D/k/'body.json').read_text()); q=b['p']; w=pt.widths(z,1,0); h=pt.widths(z,0,0); v=pt.widths(z,1,1)
    if F is None: F=z['f']; W.writerow(['shape','box_width_mm','spacing_mm','cone_back_mm','guide_width_mm','guide_up_mm','guide_down_mm','lip_radius_mm','squareness','side_wall_deg','mismatch_H_dB_600_1200','mismatch_V_dB_600_1200']+[f'woofer_H_{x:.0f}' for x in F]+[f'horn_H_{x:.0f}' for x in F]+[f'woofer_V_{x:.0f}' for x in F])
    g=b['facts']['guide_wall_deg']; W.writerow([k,q['W'],q['S'],q['d'],2*q['gx'],q['gt'],q['gb'],q['rm'] if q['d'] else 0,q['gn'] if q['d'] else 0,g['side'] if g else '',round(pt.match(z,600,1200,0,40.),2),round(pt.match(z,600,1200,1,40.),2)]+[round(float(x),1) for x in np.r_[w,h,v]])
