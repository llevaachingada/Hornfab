"""PROBE. HornFab's REAL browser app, unchanged, plus a small link to Boundary Lab added from outside (no HornFab file is edited).
usage: link_service.py PORT RUNS_DIR SYSTEM_STORE
  POST /api/bl/send    {run, design}   browser button: hand this horn over
  GET  /api/bl/outbox  ?after=N        the panel inside Boundary Lab picks it up
  POST /api/bl/result  {..., npz_b64}  the panel hands back a finished solve: scored by HornFab's own code and saved
  GET  /api/bl/state                   what the browser page shows"""
import base64, io, json, sys, threading, time
from pathlib import Path
import numpy as np
from http.server import ThreadingHTTPServer
import hornlab_search.gui.server as S
from hornlab_search.objective.replay import brief_from_config, _dispatch
from hornlab_search.search.evaluate import metrics_from_response
from hornlab_search.types import Design, Response
import yaml
S.MAX_BODY = 64 * 1024 * 1024                                                     # a whole solve is bigger than the app's normal 64 KB limit
port, runs, store = int(sys.argv[1]), Path(sys.argv[2]), Path(sys.argv[3]); lock = threading.Lock(); outbox, state = [], {"seen": 0.0, "results": []}
CAT = json.loads((Path(S.__file__).parent/"static"/"param-catalog.v1.json").read_text())["typologies"]
JS = """<script>{let sent=null;const css='font:15px system-ui;margin:12px 0 4px;padding:13px 16px;border:1px solid #0d6e7a55;border-radius:8px;background:#0d6e7a0f;display:flex;gap:12px;align-items:center;flex-wrap:wrap';
const draw=async()=>{const u=document.querySelector('a[href*="hw/new?design="]');if(!u)return;const q=new URLSearchParams(u.getAttribute('href').split('?')[1]),design=q.get('design'),run=q.get('run');let s;try{s=await(await fetch('/api/bl/state')).json()}catch{return}
let b=document.getElementById('blsend');if(!b){b=document.createElement('button');b.id='blsend';b.className='btn primary';b.textContent='Open in Boundary Lab';b.onclick=async()=>{sent=Date.now();await fetch('/api/bl/send',{method:'POST',headers:{'Content-Type':'application/json'},body:JSON.stringify({run,design})});draw()};u.after(b)}b.disabled=!s.linked;
let c=document.getElementById('blcard');if(!c){c=document.createElement('div');c.id='blcard';c.style.cssText=css;u.parentElement.after(c)}const mine=s.results.filter(r=>r.parent===design),dot='<span style="width:10px;height:10px;border-radius:9px;background:'+(s.linked?'#0d8a5f':'#b45309')+'"></span>';
c.innerHTML=dot+'<span><b>Boundary Lab</b> '+(s.linked?'is open':'is not open')+'</span>'+(mine.length?mine.map(r=>'<span>'+(r.edited?'Your edit':'Solved there')+': <b>score '+r.J.toFixed(2)+'</b>, '+r.bw_h.toFixed(0)+' x '+r.bw_v.toFixed(0)+' degrees'+(r.edited?', saved as '+r.design:'')+'</span>').join(''):sent?'<span>Horn sent. Press Solve in Boundary Lab.</span>':'')};setInterval(draw,500)}</script>"""
def item(run, design):
    d = json.loads((runs/run/"designs"/design/"design.json").read_text()); text = (runs/run/"config.yaml").read_text(); c = yaml.safe_load(text); p = d["params"]; kn = p["grid"]["knobs"] if "grid" in p else p; t = min((x for x in CAT.values() if x["family"] == d["family"] and set(k["knob"] for k in x["knobs"]) >= set(kn)), key=lambda x: (len(x["knobs"]), x["name"] != "osse_baseline"), default=None)
    lab = {k["knob"]: (k["label"].replace(" (rows)", ""), k["unit"]) for k in (t or {"knobs": []})["knobs"]}; J = next(r["objective"] for r in map(json.loads, (runs/run/"search.ndjson").read_text().splitlines()) if r["design_hash"] == design)
    return {"run": run, "design": design, "type": (t["description"].split(";")[0].split(",")[0].removeprefix("HOME ") if t else d["family"]), "score": J, "family": d["family"], "params": p, "config": text, "epw": float(c["mesh"]["epw"]), "mesh_f_max_hz": float(np.load(runs/run/"designs"/design/"response.npz", allow_pickle=True)["freqs_hz"].max()),
            "knobs": [{"key": k, "label": lab.get(k, (k, ""))[0], "unit": {"deg": "°"}.get(lab.get(k, (k, ""))[1], lab.get(k, (k, ""))[1]), "lo": b["lo"], "hi": b["hi"]} for k, b in c["bounds"].items() if b.get("search", True) and k in kn and b["hi"] > b["lo"]]}
def score(run, raw):
    z = np.load(io.BytesIO(raw)); f = z["f"]; o = np.argsort(f); f = f[o]; a = z["ang"]; keep = np.abs(a) <= 90.001; a = a[keep]; br = brief_from_config(runs/run/"config.yaml")
    acc = lambda p: np.conj(p[o]) / (-2j * np.pi * f[:, None]); db = lambda p: 20 * np.log10(np.abs(p) / 20e-6); h, v, s = acc(z["h"][:, keep]), acc(z["v"][:, keep]), acc(z["s"]); th, ph = z["th"], z["ph"]
    r = Response(f, a, a.copy(), db(h), db(v), np.c_[np.sin(th)*np.cos(ph), np.sin(th)*np.sin(ph), np.cos(th)], db(s), None, h, v, s, "boundary_lab", None, {"distance_m": 10.0})
    m = metrics_from_response(r, br.target); J, _ = _dispatch(br.objective_version, m, r, br.target, br.weights, br.objective_params); inb = (f >= br.target.band_lo_hz) & (f <= br.target.band_hi_hz); mean = lambda x: float(np.nanmean(np.asarray(x)[inb]))
    return {"J": float(J), "n": len(f), "bw_h": mean(m.bw_h_deg), "bw_v": mean(m.bw_v_deg), "di": mean(m.di_db), "th": br.target.coverage_h_deg, "tv": br.target.coverage_v_deg}
class App(S.App):
    def get(self, path, q):
        if path == "/api/bl/outbox":
            with lock: state["seen"] = time.time(); n = int((q.get("after") or ["0"])[0]); return {"items": [x for x in outbox if x["seq"] > n]}
        if path == "/api/bl/state":
            with lock: return {"linked": time.time() - state["seen"] < 3, "results": state["results"]}
        return super().get(path, q)
    def post(self, path, body):
        if path == "/api/bl/send":
            x = item(body["run"], body["design"])
            with lock: outbox.append(x | {"seq": len(outbox) + 1}); print(f"{time.time():.3f} sent {x['design']} {x['type']} {len(json.dumps(x))} bytes", flush=True); return {"ok": True}
        if path == "/api/bl/result":
            raw = base64.b64decode(body.pop("npz_b64")); h = Design(body["family"], body["params"]).hash(); r = score(body["run"], raw) | {"design": h, "edited": h != body["parent"], "parent": body["parent"], "run": body["run"], "engine": body["engine"], "bl_run": body["bl_run"], "when": time.time()}
            keep = runs.parent/"from_boundary_lab"/h; keep.mkdir(parents=True, exist_ok=True); (keep/"field.npz").write_bytes(raw); (keep/"design.json").write_text(json.dumps({"family": body["family"], "params": body["params"]}, indent=1)); (keep/"score.json").write_text(json.dumps(r, indent=1))
            with lock: state["results"].append(r); print(f"{time.time():.3f} back {h} edited={r['edited']} J={r['J']:.4f} n={r['n']} saved to {keep.name}", flush=True); return r
        return super().post(path, body)
app = App(Path.cwd(), runs, runs.parent/"analysis", system_store=store); H = S.make_handler(app, port)
class Handler(H):
    def _send(self, code, body, ctype, cache=False):
        if ctype.startswith("text/html") and b"</body>" in body: body = body.replace(b"</body>", JS.encode() + b"</body>")
        return super()._send(code, body, ctype, cache)
if __name__ == "__main__": print("ready", port, flush=True); ThreadingHTTPServer(("127.0.0.1", port), Handler).serve_forever()
