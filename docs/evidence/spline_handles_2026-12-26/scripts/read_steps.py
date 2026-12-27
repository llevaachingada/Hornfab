import json,sys,types,numpy as np,yaml
sys.path[:0]=['.','docs/evidence/spline_handles_2026-12-26/scripts']
from handle_search import *
from hornlab_search.design.generators import family_registry
from tools.horn_sections import check
N=sys.argv[1]; D=f'runs/spline_handles_2026-12-26/{N}/'; rows=[json.loads(l) for l in open(D+'ledger.jsonl')]; ks=json.load(open(D+'keys.json'))
c=yaml.safe_load(open(f'docs/evidence/spline_handles_2026-12-26/configs/{sys.argv[2] if len(sys.argv)>2 else N}.yaml')); P=np.array(c['generator']['rows']['points']); R=next(f for f in family_registry.mesh_build_families() if f.is_family_spec(c['generator'])); kn=c['generator']['rows']['knots']
z0=np.load(D+f"designs/{rows[0]['hash']}/response.npz",allow_pickle=True); dg=diagonal(z0); m=types.SimpleNamespace(f=z0['freqs_hz'],h=z0['h_angles_deg'],v=z0['v_angles_deg'])
print(len(rows),'solves, failed',sum(not r['ok'] for r in rows))
for r in rows:
    if r['kind'] in('host','step') and r['ok']:
        q=check(R.deform(P,dict(zip(ks,r['x'])),kn)); b,e=q['bulge_pct'],q['edge_mm']; z=np.load(D+f"designs/{r['hash']}/response.npz",allow_pickle=True)
        print(r['n'],'F %.3f pred %s H %.1f+-%.2f V %.1f+-%.2f w45 %.1f bulge %.1f load %.2f edge top %.0f corner %.0f side %.0f'%(r['F'],r['pred'] and round(r['pred'],3),r['w1_h_mean_deg'],r['w1_h_rms_deg'],r['w1_v_mean_deg'],r['w1_v_rms_deg'],wobble45(features(z,dg),m,dg),max(max(b['top']),max(b['side'])),r['fit_load'] or 0,e['top'],e['corner'],e['side']))
