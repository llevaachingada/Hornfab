from pathlib import Path
import csv, json, hashlib
import numpy as np

ROOT = Path(__file__).resolve().parents[4]
BASE = ROOT / 'runs/analysis/owner_batch_2026-12-16'
OUT = Path(__file__).resolve().parents[1] / 'data/replay_signed_hf.csv'

def edges(angles, db):
    axis = int(np.where(np.isclose(angles, 0))[0][0]); threshold = db[axis] - 6
    result=[]
    for step in (-1, 1):
        prev=axis
        for i in range(axis+step, len(angles) if step == 1 else -1, step):
            if db[i] <= threshold:
                t=(threshold-db[prev])/(db[i]-db[prev])
                result.append(float(angles[prev]+t*(angles[i]-angles[prev])))
                break
            prev=i
        else: result.append(float('nan'))
    return result

rows=[]
for folder in sorted(BASE.glob('hfabs_*')):
    reports=list(folder.glob('*/hf_report.json'))
    if not reports: continue
    report=reports[0]; design=report.parent
    arrays={band: np.load(design / 'bands' / band / 'response.npz') for band in ('A','B')}
    seam={}
    for plane in ('h','v'):
        a,b=arrays['A'],arrays['B']; seam[plane]=float(np.max(np.abs((a['spl_'+plane+'_db'][-1]-a['spl_'+plane+'_db'][-1,36])-(b['spl_'+plane+'_db'][0]-b['spl_'+plane+'_db'][0,36]))))
    sub=[]
    for band in ('A','B'):
        a=arrays[band]; meta=json.loads(a['meta'].item())
        for i,f in enumerate(a['freqs_hz']):
            if band == 'A' and i == len(a['freqs_hz'])-1: continue # B owns seam
            hm,hp=edges(a['h_angles_deg'],a['spl_h_db'][i]); vm,vp=edges(a['v_angles_deg'],a['spl_v_db'][i])
            sub.append(dict(arm=folder.name,design=design.name,band=band,hz=float(f),h_minus=hm,h_plus=hp,h_width=hp-hm,v_minus=vm,v_plus=vp,v_width=vp-vm,v_center=(vp+vm)/2, seam_h_max_normalized_db=seam['h'],seam_v_max_normalized_db=seam['v'], source_tag2_area_m2=meta['physical_tag_areas_m2']['2'],source_motion=meta['source_motion'],symmetry=meta['symmetry_plane'],response_sha256=hashlib.sha256((design/'bands'/band/'response.npz').read_bytes()).hexdigest()))
    for row in sub:
        for p in ('h','v'):
            vals=np.array([x[p+'_width'] for x in sub if x['hz'] <= 16000]); row[p+'_mean_8_16']=float(np.mean(vals)); row[p+'_rms_8_16']=float(np.std(vals))
    rows.extend(sub)
OUT.parent.mkdir(parents=True,exist_ok=True)
with OUT.open('w',newline='') as f:
    w=csv.DictWriter(f,fieldnames=rows[0]); w.writeheader(); w.writerows(rows)
for r in rows:
    if r['hz']==16000: print(r['arm'], 'H,V,center',*(round(r[k],2) for k in ('h_width','v_width','v_center')), 'mean/rms',*(round(r[k],2) for k in ('h_mean_8_16','h_rms_8_16','v_mean_8_16','v_rms_8_16')),'seam',round(r['seam_v_max_normalized_db'],2),'area',r['source_tag2_area_m2'])
print(OUT)

