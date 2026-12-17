"""Plot real pocket meshes and paired P3 signed surfaces. Run with HornLab vizenv."""
from pathlib import Path
import meshio
import numpy as np
import pyvista as pv
from PIL import Image, ImageDraw, ImageFont

base = Path(__file__).resolve().parents[1]
out = base.parents[2]/"runs/nest21_2026-12-16"
canvas=Image.new("RGB",(1440,930),"#f4f5f7")
draw=ImageDraw.Draw(canvas)
font=lambda n: ImageFont.truetype("C:/Windows/Fonts/segoeui.ttf",n)
draw.text((25,12),"P3   /   10-inch cabinet      220 mm centres     |     25.4 mm exit",font=font(30),fill="#1d3042")
for j,arm in enumerate(("saddle","flush")):
    name="nest21_P3_"+arm
    a=np.load(out/(name+".npz"))
    h,o=a["inner"],a["outer"]
    shift=[0,314,-max(h[...,2].max(),o[...,2].max())]
    b=meshio.read(out/(name+"_cabinet.msh"))
    t=b.cells_dict["triangle"]
    tags=b.cell_data_dict["gmsh:physical"]["triangle"]
    draw.text((26,62+j*430),("A    Natural front edge" if j==0 else "B    Full edge brought flush")+"    /    pocket with open seam",font=font(23),fill="#263d4d")
    for i,(d,up) in enumerate([((0,0,1),(0,1,0)),((.78,.34,1),(0,1,0)),((1,0,0),(0,1,0)),((0,1,0),(0,0,-1))]):
        pl=pv.Plotter(off_screen=True,window_size=(720,700))
        pl.set_background("#f4f5f7")
        for tag,col in [(2,"#cab89e"),(3,"#39434b"),(4,"#222932")]:
            tri=t[tags==tag]
            mesh=pv.PolyData(b.points*1000,np.c_[np.full(len(tri),3),tri])
            pl.add_mesh(mesh,color=col,smooth_shading=False)
        for s in (-1,1):
            for r in (h,o,np.stack([h[:,-1],o[:,-1]],axis=1)):
                q=r*[s,1,1]+shift
                pl.add_mesh(pv.StructuredGrid(*[q[...,k] for k in range(3)]),color="#6695a3",smooth_shading=True)
        f=np.array((0,209,-100 if i>1 else -15))
        pl.camera.position=f+np.array(d)*2500
        pl.camera.focal_point=f
        pl.camera.up=up
        pl.enable_parallel_projection()
        pl.camera.parallel_scale=220
        im=Image.fromarray(pl.screenshot(return_img=True))
        pl.close()
        canvas.paste(im.resize((360,350),Image.Resampling.LANCZOS),(360*i,100+j*430))
        draw.text((15+360*i,449+j*430),("Front","Angled","Side","Above")[i],font=font(18),fill="#334958")
canvas.save(base/"figures/nest21.png")
