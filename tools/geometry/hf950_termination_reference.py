"""Fixed prebuilt-mesh HF950 termination A/B, CPU lane only. No scalar ranking."""
import argparse,json,hashlib
from pathlib import Path
from hornlab_search.config import load_config
from hornlab_search.design.space import DesignSpace
from hornlab_search.compare.hornfab_side import solve_reference,load_mesh_result
from hornlab_search.solve.base import get_backend
from hornlab_search.solve import worker
from hornlab_search.search.evaluate import metrics_from_response,metrics_to_json,make_context
from tools.geometry.hf950_termination_study import P
def main():
    p=argparse.ArgumentParser();p.add_argument('case',choices=['free_control','cab10','cab12','free_roll18','free_roll28']);a=p.parse_args()
    d=P/a.case
    m=json.loads((P/'manifest.json').read_text())[a.case]
    assert m['status']=='passed' and 2 in m['tags'] and 12 not in m['tags']
    cfg=load_config(d/'config.yaml');design=DesignSpace.from_config(cfg).seed
    path=d/'mesh.msh';sha=hashlib.sha256(path.read_bytes()).hexdigest()
    out=d/'reference_cpu_5f'
    if (out/'response.npz').exists():raise FileExistsError(out)
    freq=(643.33,900.,1763.18,2000.,4000.)
    kwargs=dict(cfg=cfg,design=design,out_dir=out,freqs_hz=freq,angle_count=73,balloon_points=1024,distance_m=10.,mesh_path=path,quadrants='14',max_dof=8900,label='hf950_termination_'+a.case,extra_meta={'mesh_sha256':sha,'geometry_identity':'prebuilt mesh SHA256; design hash describes protected FREEFORM parent only','case':a.case,'mounting':m['mounting'],'ribs':'absent','woofer':'rigid inactive cabinet proxy, no cone source'})
    _,info=solve_reference(**kwargs,dry_run=True)
    print(a.case,info,flush=True)
    backend=get_backend('beat_cpu',timeout_s=1800.,julia_threads=4)
    worker.warm(backend)
    resp,info=solve_reference(**kwargs,backend=backend)
    mr,_=load_mesh_result(path,'14')
    metrics=metrics_from_response(resp,make_context(cfg).target,mesh=mr)
    (out/'metrics.json').write_text(json.dumps(metrics_to_json(metrics),indent=2))
    print('completed',a.case,info,flush=True)
if __name__=='__main__':main()
