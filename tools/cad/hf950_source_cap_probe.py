"""HF950 research-only source-cap closure / labelled STEP admission test.
Uses existing physical short-rib STEP, exact bore wire, existing label writer.
Not a registered CAD recipe. Never overwrite physical STEP or V4 solves.
"""
from pathlib import Path
from types import SimpleNamespace
import argparse,json,math
from build123d import import_step,Face,extrude
from tools.cad.multicell import check_solid,face_labels,write_labelled_step
from hornlab_mesher.step_text import parse_styled_face_groups

def main():
    p=argparse.ArgumentParser();p.add_argument('--step',required=True);p.add_argument('--out',required=True);a=p.parse_args()
    out=Path(a.out);out.mkdir(parents=True,exist_ok=True)
    m=import_step(a.step);assert m.is_valid and len(m.solids())==1
    rear=[]
    for f in m.faces():
        b=f.bounding_box()
        if abs(b.min.Z+2.5)<1e-5 and abs(b.max.Z+2.5)<1e-5 and len(f.inner_wires())==1:rear.append(f)
    assert len(rear)==1,'expected exact rear bore wire'
    disk=Face(rear[0].inner_wires()[0]);area=disk.area;r=math.sqrt(area/math.pi)
    print('bore area / equiv radius',area,r,flush=True)
    # Preserve the native bore shape (not a circular approximation). The existing
    # multicell validator matches the measured bore area, not a nominal 18mm area.
    # Nominal coupling check separately: bounding box of the wire is 36 x 36 mm.
    plug=extrude(disk,amount=2.5,dir=(0,0,1))
    closed=m.fuse(plug)
    assert closed.is_valid and len(closed.solids())==1
    expected=SimpleNamespace(r_throat_mm=r)
    solid=check_solid(closed,expected);print('closed',solid,flush=True)
    labels=face_labels(closed,expected)
    assert sum(s=='driver' for f,s in labels)==1
    path=out/'hf950_source_closed_labelled.step'
    write_labelled_step(closed,labels,path)
    groups=parse_styled_face_groups(path)
    inventory={k:len(v) for k,v in groups.items()}
    assert inventory.get('driver')==1 and set(inventory)=={'driver','wall'}
    print('labels',inventory,flush=True)
    (out/'CAP_ADMISSION.json').write_text(json.dumps({'input':str(a.step),'nominal_r_mm':18.,'bore_area_mm2':area,'area_equivalent_r_mm':r,'cap_plane_z_mm':0.,'solid':solid,'labels':inventory,'status':'geometry-only labelled STEP; no acoustic solve or production registration'},indent=2))
if __name__=='__main__':main()
