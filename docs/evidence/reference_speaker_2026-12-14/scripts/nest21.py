"""CPU only. Rebuild true-size matched lower-mouth trials from retained quarter arrays."""
import csv
import hashlib
from pathlib import Path

import numpy as np
import yaml

from pull_up import ROOT, WOOF, half, pull
from pull_fit import fit
from hornlab_search.config import load_config, mode_freqs
from hornlab_search.design.generators import grid, record_body
from hornlab_search.geometry.record import SurfaceRecord
from tools.shape_check import DesignSpace

BASE = Path(__file__).resolve().parents[1]
TEMPLATE = ROOT / "docs/evidence/crowex_1in_loading_2026-12-14/configs"
OUT = ROOT / "runs/nest21_2026-12-16"
HZ = [250,500,643,826,900,1065,1200,1370,1550,2000,2269,2573,3311,4260,5500,7000,8000,9000,10079,11314,12699]
PARENTS = {"P1":"land/P1", "P3":"land/P3", "N19":"lean/N19_ath_side32"}


def config(name, h):
    y = yaml.safe_load((TEMPLATE / "X08_kv1_ah39p6_av25_L190.yaml").read_text())
    rec = SurfaceRecord(inner=h, arc_length_mm=np.zeros(h.shape[:2]), route="pull_up", meta={"edit":name})
    spec = record_body.spec_from_record(rec, wall_thickness_mm=3., source_auto_angle_deg=2., row_span="half")
    y.update(name=name, brief_file="brief.yaml", description="True size, signed vertical. Screen only.",
             generator=dict(spec,seed_policy="explicit"), seed_params={}, bounds={})
    y["mesh"]["quadrants"] = "14"
    y["solve"]["screen_grid"] = {"freqs_hz":HZ}
    y["search"].pop("fitness")  # 12k7 W1 expects 12699.21, and this is not the 16k scorer
    path = OUT / (name+".yaml")
    path.write_text(yaml.safe_dump(y,sort_keys=False))
    cfg = load_config(path)
    from hornlab_search.search.campaign_size_policy import require_new_campaign
    require_new_campaign(cfg)
    assert list(mode_freqs("screen",cfg)) == HZ
    return DesignSpace.from_config(cfg).seed.hash()


def working(row):
    r = np.linalg.norm(row[:,:2],axis=1)
    a = np.degrees(np.arctan2(np.diff(r),np.diff(row[:,2])))
    hits = np.flatnonzero(a>=60)
    return float(r[hits[0]]) if hits.size else None


def build():
    OUT.mkdir(exist_ok=True)
    br = yaml.safe_load((TEMPLATE/"brief_r12p7_a2.yaml").read_text())
    br["name"] = "nest21_80x50_20261216"
    br["target"]["band_hi_hz"] = HZ[-1]
    for axis in "hv":
        br["target"]["coverage_profile"][axis][-1]["hz"] = HZ[-1]
    (OUT/"brief.yaml").write_text(yaml.safe_dump(br,sort_keys=False))
    rows = []
    for key, src in PARENTS.items():
        file = BASE/"geometry_pinch"/(src+".npz")
        z = np.load(file)
        q = z["inner"]
        assert np.min(q[:,:,:2]) >= -1e-7 and np.allclose(np.linalg.norm(q[[0,-1],0,:2],axis=1),12.7)
        h0 = half(q)
        m = len(q)-1
        for arm,t,cut in [("base",0,0),("pull",.65,0),("return",0,.35),("saddle",1,0),("flush",1,0),("upper",1,0)]:
            if arm in ("saddle","flush","upper") and key != "P3":
                continue  # P1 full saddle failed shell guard. Keep N19 on modest dose.
            name = f"nest21_{key}_{arm}"
            radius = WOOF["10"]["R"] + (16 if arm in ("saddle","flush","upper") else 0)
            h, _ = pull(h0,WOOF["10"]["S"],radius,t,u0=.55,cut=0)
            assert np.array_equal(h[m:],h0[m:]) and np.array_equal(h[:,0],h0[:,0])
            if arm=="base":
                assert np.array_equal(h,h0)
            if cut:
                # Retain parent station sampling through mid-wall, even when curl is shortened.
                # Reparameterize only the tail of the original polyline.
                for i in range(m):
                    p = h0[i]
                    s = np.r_[0,np.linalg.norm(np.diff(p,axis=0),axis=1).cumsum()]
                    j = int(p[:,2].argmax())  # start of rollback, not lowest y (a no-op on these parents)
                    if j >= len(p)-2:
                        h[i] = p
                        continue
                    end = s[-1] - (s[-1]-s[j])*cut*np.sin((m-i)/m*np.pi/2)**3
                    start = j
                    u = s[start:]
                    new = u-(u-s[start])/(s[-1]-s[start])*(s[-1]-end)
                    h[i,:start] = p[:start]
                    h[i,start:] = np.column_stack([np.interp(new,s,a) for a in p.T])
            assert np.array_equal(h[:,:3],h0[:,:3])
            if arm=="upper":
                # Test 1/4 compensation, mirrored late y displacement moves the upper wall out.
                h[m+1:,:,1] += .25*(h[:m,:,1]-h0[:m,:,1])[::-1]
            if arm=="flush":
                from recess import flatten
                h = flatten(h)
                assert np.array_equal(h[:,0],h0[:,0])
            if arm!="base" and np.array_equal(h,h0):
                print(name,"NO CHANGE",flush=True)
                continue
            from hornlab_search.design.generators.registry import GeneratorError
            try:
                o = grid.grid_outer_points(h,3.,half=True)
            except GeneratorError as error:
                print(name, "REFUSED", error, flush=True)
                continue
            f = OUT/(name+".npz")
            np.savez_compressed(f,inner=h,outer=o)
            proj,gap,ahead = fit(f,"10")
            lip = h[:,:,2].max(1)
            shell = np.concatenate([h,o],axis=1)
            row = dict(name=name,parent=str(z["hash"]) if "hash" in z else src,
                       parent_sha256=hashlib.sha256(file.read_bytes()).hexdigest(),
                       design=config(name,h),ring_error=np.max(abs(np.linalg.norm(h[:,0,:2],axis=1)-12.7)),w=2*shell[:,:,0].max(),height=np.ptp(shell[:,:,1]),depth=np.ptp(shell[:,:,2]),
                       work_w=2*working(h[m]),work_h=working(h[0])+working(h[-1]),
                       side=lip[m],diag=lip[m+m//2],top=lip[-1],bottom=lip[0],
                       centre=-shell[0,:,1].min(),frame_radial=np.hypot(shell[:,:,0],shell[:,:,1]+220).min()-130.5,
                       front_spread=np.ptp(shell[:,:,2].max(1)),lower_tail=h[0,-1,2],
                       projection=proj,box_gap=gap,frame_ahead=None if ahead==999 else ahead)
            print(name,row["design"],*[round(float(x),2) if x is not None else None for x in list(row.values())[4:]],flush=True)
            rows.append(row)
    with (BASE/"data/nest21.csv").open("w",newline="") as f:
        writer = csv.DictWriter(f,fieldnames=rows[0])
        writer.writeheader()
        writer.writerows(rows)


if __name__=="__main__":
    build()




