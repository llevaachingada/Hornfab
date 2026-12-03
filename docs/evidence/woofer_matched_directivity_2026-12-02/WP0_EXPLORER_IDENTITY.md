# WP0 — Explorer raw identity evidence (lane B)

Date: 2026-12-02 · lane B (Explorer raw identity + target-profile compilation)
Repo: `C:/Users/hunte/Hrns/hornlab-search` · HEAD `238f8b9d` · branch `hornfab-all-2026-11-18`
Live generation used (discovered from `runs/explorer/CURRENT`, not assumed):
`20261202T041828Z-9eea76d0b9` (65,405 occurrences).

Scope: read-only. No archive/snapshot rebuild, no second database, no solver, no GPU.
Every command below was run in this checkout with the thread caps set; exit code is pasted.

Environment prefix for every Python command:

```powershell
$env:OMP_NUM_THREADS="1"; $env:OPENBLAS_NUM_THREADS="1"; $env:MKL_NUM_THREADS="1"; $env:NUMEXPR_NUM_THREADS="1"; $env:VECLIB_MAXIMUM_THREADS="1"
```

---

## 1. Generation and identity recomputation

Command:

```powershell
Get-Content runs/explorer/CURRENT
```

Output:

```
snapshot-20261202T041828Z-9eea76d0b9.json.gz
```

Command (recompute `content_identity` with the exact `build.py:395-406` tuple):

```powershell
.venv\Scripts\python.exe -B -c "... (see output)"
```

The command was the probe in §5. Output:

```
GENERATION 20261202T041828Z-9eea76d0b9
N_OBS 65405
CONTENT_IDENTITY 9eea76d0b9769b02d471a91d964735d87329b42cc86f97774539b5f6470de81c
RECOMPUTED_IDENTITY 9eea76d0b9769b02d471a91d964735d87329b42cc86f97774539b5f6470de81c
IDENTITY_MATCH True
IDENTITY_TUPLE_FIELDS key,metrics_sha256,dims_mm,physical_id,method,features
CURVES_SHA256_IN_SNAPSHOT []
CURVES_FILE_SHA256 65d77040893467919a235c1fa34e0ef5bcf89eb59e6a4cad60cf5ec32f1f3c4f
```

Exit code: `0`.

**Answer to (a): `content_identity` does NOT cover the curves payload (N11 confirmed).**

The recomputed tuple is exactly the one `build.py:400-402` hashes:

```
(r["key"], r["metrics_sha256"] or "", tuple(r["dims_mm"] or ()), r["physical_id"] or "",
 r["method"], json.dumps(r.get("features") or {}, sort_keys=True, default=str))
```

It binds `metrics.json` bytes, dimensions, physical id, method and the feature summary — **not**
the published `snapshot-*.curves.npz`. The curves file sha
`65d77040893467919a235c1fa34e0ef5bcf89eb59e6a4cad60cf5ec32f1f3c4f` appears nowhere in the
snapshot JSON, and `Snapshot.__init__` loads the curves file without verification
(`hornlab_search/explorer/query.py:129-136`). The adjudication's N11 model is correct: every ranked
number comes from that file and a tampered/truncated file re-ranks the archive silently.

---

## 2. Raw `response.npz` sha256 vs the index identity

The snapshot index carries `metrics_sha256`, `response_digest` (16 hex of the 4 curve arrays read
from `metrics.json`), and `physical_id`. It carries **no** `response.npz` sha256.

Command: the probe in §5. Pasted bytes:

```
OCC runs/20261013T123136Z-screen-ca15be/designs/0068a363ad91
  response.npz_sha256 861331ad9feaeac951bbaca1718ff309c2a23f47a05b7e4bcf55d4c0378cdecc
  metrics.json_sha256 5f63271a63ec017500c46234615d3b5e42d194669ee406198b25dac571c4f2b5
  snapshot.metrics_sha256 5f63271a63ec017500c46234615d3b5e42d194669ee406198b25dac571c4f2b5
  snapshot.response_digest 5892aa14e2c410e9 physical_id 6c8905c157562ee7 dup_of None
  features.status ok distance_m 2.0 conv_key a99e82fbac8e
OCC runs/20261022T225139Z-screen-1cdc1b/designs/0068a363ad91
  response.npz_sha256 861331ad9feaeac951bbaca1718ff309c2a23f47a05b7e4bcf55d4c0378cdecc
  metrics.json_sha256 33a06c19f54bf44ffd69f472406a8e6965dde333e9ce8c34bf0b731132935063
  snapshot.metrics_sha256 33a06c19f54bf44ffd69f472406a8e6965dde333e9ce8c34bf0b731132935063
  snapshot.response_digest 5892aa14e2c410e9 physical_id 6c8905c157562ee7 dup_of runs/20261013T123136Z-screen-ca15be/designs/0068a363ad91
  features.status None distance_m None conv_key None
OCC runs/20261013T053716Z-screen-d627d9/designs/8443a5763be5
  response.npz_sha256 fd7dd3e086a162ca457a0c8e13eb6a1e01c34022e7ebf8a7560a0b8d8e4c0ff5
  metrics.json_sha256 b34f0f91dd06049f89b1de542ba690bc93b5c0240559b9c8dc96e26ce2743607
  snapshot.metrics_sha256 b34f0f91dd06049f89b1de542ba690bc93b5c0240559b9c8dc96e26ce2743607
  snapshot.response_digest 3d8c4262dd09c886 physical_id 9a12cf49d3623afa dup_of None
  features.status ok distance_m 2.0 conv_key a99e82fbac8e
OCC runs/20261029T022908Z-verify-25e44e/designs/6d26c65b37ea
  response.npz_sha256 b0ae26688cf1ad7b1df523cbd7c1ab0f33948158fbadd430730772a23abfc452
  metrics.json_sha256 04f93cd3d55349bc09d1d017bcb1931ea474f556a7d5d51e34eec4827fdc46ca
  snapshot.metrics_sha256 04f93cd3d55349bc09d1d017bcb1931ea474f556a7d5d51e34eec4827fdc46ca
  snapshot.response_digest febe607079ae0c07 physical_id 247bba8eb61bcb70 dup_of None
  features.status ok distance_m 10.0 conv_key 04050540f2f7
```

Exit code: `0`.

**Answer to (b):** the index binds `metrics.json` bytes and a digest of four scalar curve arrays;
it does not bind the `response.npz` payload. The fold pair proves the distinction cleanly: the
two `response.npz` files are **byte-identical** (`861331ad…`) while their `metrics.json` bytes
differ (`5f63271a…` vs `33a06c19…`). The phase-only / same-size+same-mtime escapes in the
adjudication (S04) remain open; nothing in this generation closes them.

---

## 3. Two occurrences with the same 4-curve digest: is the fold genuine?

The fold rule in `build.py:309-347` is: same `physical_id` **and** same `response_digest`, where

```python
def _curve_digest(c):
    return hashlib.sha256(json.dumps([c.get(k) for k in
        ("freqs_hz", "bw_h_deg", "bw_v_deg", "di_db")]).encode()).hexdigest()[:16]
```

(`build.py:315-317`). It does **not** read `response.npz`. We independently read both stored
responses through the repository reader (`hornlab_search.solve.cache.load_response`):

```
FOLD_RESPONSE_EQUALITY runs/20261013T123136Z-screen-ca15be/designs/0068a363ad91 <> runs/20261022T225139Z-screen-1cdc1b/designs/0068a363ad91
  meta.distance_m 2.0 2.0
   freqs_hz shape (12,) maxabsdiff 0.0
   p_h shape (12, 73) maxabsdiff 0.0
   p_balloon shape (12, 512) maxabsdiff 0.0
   z_throat shape (12,) maxabsdiff 0.0
```

**Answer to (c):** for this pair the fold is genuine, but it is genuine **because we compared the
stored responses here** — the snapshot itself records only the 4-curve digest, not the response
equality. This matches adjudication N4 ("label the fold as verified by stored response equality
only where that was actually checked") and N3 (folded links carry `features.status = None`, i.e.
NaN feature vectors, so their distance/convention key is absent from the row).

---

## 4. Comparability key and the 2 m / 10 m cohorts

`features._CONV_KEYS` = `source_motion, spl_reference, z_throat_convention, distance_m,
balloon_layout, angle_convention` (`hornlab_search/explorer/features.py:30-31`). The snapshot
stores one full key per `conv_key` (`snapshot.conventions`).

2 m key `a99e82fbac8e`:

```json
{"angle_convention": "ascending -90..+90 deg; +angle = +X on horizontal, +Y on vertical",
 "balloon_layout": "theta-major; theta 0..180 from +Z, phi 0..360 from +X toward +Y; NOT equal-area: weight by sin(theta)",
 "distance_m": 2.0, "source_motion": null,
 "spl_reference": "absolute dB re 20 uPa for unit normal acceleration of tag 2",
 "z_throat_convention": "exp(-i*omega*t); z = Z_specific/(rho*c); mass-like loading has Im < 0"}
```

10 m key `04050540f2f7`:

```json
{"angle_convention": "ascending -90..+90 deg; +angle = +X on horizontal, +Y on vertical",
 "balloon_layout": "theta-major; theta 0..180 from +Z, phi 0..360 from +X toward +Y; NOT equal-area: weight by sin(theta)",
 "distance_m": 10.0, "source_motion": "normal",
 "spl_reference": "absolute dB re 20 uPa for unit normal acceleration of tag 2",
 "z_throat_convention": "exp(-i*omega*t); z = Z_specific/(rho*c); mass-like loading has Im < 0"}
```

The keys differ in `distance_m` (2 vs 10) and `source_motion` (`null` inferred `normal` vs
recorded `normal`); the other four fields are identical. A width/DI comparison therefore cannot
cross these keys.

Distance census (all 65,405 occurrences):

```
DISTANCE_COUNTS {2.0: 26323, None: 16183, 10.0: 22898, 8.0: 1}
```

2 m = 26,323 and 10 m = 22,898 reproduce adjudication N2. There is also **one 8.0 m occurrence**
(`runs/20261113T063913Z-verify-157284/designs/8fd082b5828d`, FREEFORM, verification,
conv_key `fb6a1a25c683`) that the adjudication's two-cohort table does not list. It is a third
cohort for comparability purposes.

Explorer query: a `distance=` filter exists (`query.py:363-366`, applied at `query.py:744-749`),
but it is opt-in. A mixed sort/corridor query ranks across both cohorts with a warning only:

```
counts {"total": 65405, "eligible": 34535, "ranked": 34520, "unranked_missing_sort_value": 15, "unknown": 14687, "excluded": 16183}
comparability {"distance_m": {"10.0": 22829, "2.0": 11691}, "warnings": ["ranked set mixes observation distances 10.0 m (22829), 2.0 m (11691); widths/DI are finite-radius pressures. Filter distance= for a like-for-like ranking."]}
pinned 2m comparability {"distance_m": {"2.0": 11691}, "warnings": []}
pinned 2m counts {"total": 65405, "eligible": 11706, "ranked": 11691, "unranked_missing_sort_value": 15, "unknown": 14687, "excluded": 39012}
```

Exit code: `0`.

**Answer to (d):** the key is recorded per occurrence and the filter works, but the default
ranking **does** cross cohorts (34,520 ranked rows across 2 m and 10 m with a warning). A
cohort-safe ranking must pass `distance=`. The eligible/unknown split at 700–6000 Hz
(34,535 evaluable / 14,687 unknown) reproduces adjudication N9 exactly. Source motion also mixes
within 2 m (3 `axial` vs the rest `normal`), so loading comparisons need `source_motion=` too.

---

## 5. Exact probe command (for reproduction)

```powershell
.venv\Scripts\python.exe -B -c "
import gzip,json,hashlib,collections
from pathlib import Path
import numpy as np
from hornlab_search.solve.cache import load_response
GEN='20261202T041828Z-9eea76d0b9'
p=f'runs/explorer/snapshot-{GEN}.json.gz'
s=json.load(gzip.open(p,'rt',encoding='utf-8'))
obs=s['observations']
print('GENERATION',s['generation']); print('N_OBS',len(obs)); print('CONTENT_IDENTITY',s['content_identity'])
ident={'snapshot_schema':s['schema'],'schema_version':s['schema_version'],
 'metric_content_schema':s['metric_content_schema'],
 'build_logic':'archive-v2;ledger-overlay-by-replayed-artifact;dedup=physical_id+response_digest;features-v1',
 'ledger':s['sources']['ledger'],'feature_schema':s['feature_stats'].get('schema'),
 'registries':s['sources']['registries'],
 'observations':sorted((r['key'],r['metrics_sha256'] or '',tuple(r['dims_mm'] or ()),r['physical_id'] or '',r['method'],json.dumps(r.get('features') or {},sort_keys=True,default=str)) for r in obs),
 'proposals':sorted((q['registry'],q['attempt_id'],q['state']) for q in s['proposals'])}
h=hashlib.sha256(json.dumps(ident,sort_keys=True,separators=(',',':'),default=str).encode()).hexdigest()
print('RECOMPUTED_IDENTITY',h); print('IDENTITY_MATCH',h==s['content_identity'])
print('IDENTITY_TUPLE_FIELDS','key,metrics_sha256,dims_mm,physical_id,method,features')
print('CURVES_SHA256_IN_SNAPSHOT',[k for k in s if 'curves_sha' in k.lower()])
print('CURVES_FILE_SHA256',hashlib.sha256(Path(f'runs/explorer/snapshot-{GEN}.curves.npz').read_bytes()).hexdigest())
print('DISTANCE_COUNTS',dict(collections.Counter((o.get('features') or {}).get('distance_m') for o in obs)))
for ck in ('a99e82fbac8e','04050540f2f7'):
    print('CONV',ck,json.dumps(s['conventions'][ck]['conventions'],sort_keys=True))
keys=['runs/20261013T123136Z-screen-ca15be/designs/0068a363ad91',
      'runs/20261022T225139Z-screen-1cdc1b/designs/0068a363ad91',
      'runs/20261013T053716Z-screen-d627d9/designs/8443a5763be5',
      'runs/20261029T022908Z-verify-25e44e/designs/6d26c65b37ea']
by={o['key']:o for o in obs}
for k in keys:
    o=by[k]; f=o.get('features') or {}
    print('OCC',k)
    print('  response.npz_sha256',hashlib.sha256((Path(k)/'response.npz').read_bytes()).hexdigest())
    print('  metrics.json_sha256',hashlib.sha256((Path(k)/'metrics.json').read_bytes()).hexdigest())
    print('  snapshot.metrics_sha256',o['metrics_sha256'])
    print('  snapshot.response_digest',o['response_digest'],'physical_id',o['physical_id'],'dup_of',o['dup_of'])
    print('  features.status',f.get('status'),'distance_m',f.get('distance_m'),'conv_key',f.get('conv_key'))
a,b=keys[0],keys[1]
ra,rb=load_response(Path(a)/'response.npz'),load_response(Path(b)/'response.npz')
print('FOLD_RESPONSE_EQUALITY',a,'<>',b)
print('  meta.distance_m',ra.meta.get('distance_m'),rb.meta.get('distance_m'))
for n in ('freqs_hz','p_h','p_balloon','z_throat'):
    xa=np.asarray(getattr(ra,n)); xb=np.asarray(getattr(rb,n))
    print('  ',n,'shape',xa.shape,'maxabsdiff',float(np.max(np.abs(xa-xb))))
"
Write-Output "EXIT=$LASTEXITCODE"
```

Exit code: `0`.

---

## 6. What could not be checked, and the exact failing command

* **No tamper replay was performed** (read-only lane). The N11 omission is proven from the
  identity tuple and the loader path, not by editing the live curves file. A tamper test belongs
  to the R2 owner and must write a copy, never the live snapshot.
* **No phase-only / same-stat swap was re-run.** The digest is over `[freqs,bw_h,bw_v,di]`, and no
  phase/response-bytes identity is stored; adjudication S04 stands by code inspection.
* **An attempted query of a non-existent occurrence** returns "not in snapshot"
  (`runs/20260401T000000Z-screen-unkn0wn/designs/missing`); this is a typed absence, not a
  fallback, and needs no further command.

No claim above depends on a solver, mesher, BEM or Boundary Lab run.
