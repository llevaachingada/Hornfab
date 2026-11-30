"""Does any CD-backbone loading verdict depend on where the loading window starts? (CPU, read-only)

The study rule (docs/evidence/cd_backbone_2026-11-25/analyze.py) takes min Re z over saved samples f >= 880 Hz, which
includes the 896.28 Hz sample; the v11 gate window starts at 900 Hz with a log-frequency interpolated edge value
(docs/evidence/throat_loading_coupling_2026-11-27/bb_h_case). This script recomputes every candidate's minimum under
three windows and reports any pass/fail flip against its own control's floor (control - 0.1).

    .venv\\Scripts\\python.exe docs/evidence/cd_backbone_hardening_2026-11-28/loading_windows.py
"""
import json
from pathlib import Path

import numpy as np

HERE = Path('docs/evidence/cd_backbone_hardening_2026-11-28')
SOURCES = {
    'cd_backbone (rolled)': ('docs/evidence/cd_backbone_2026-11-25/results.json', 'rolled', 'control'),
    'cd_backbone (Lame)': ('docs/evidence/cd_backbone_2026-11-25/results.json', 'lame', 'control'),
    'transfer (rolled body 2)': ('docs/evidence/cd_backbone_2026-11-25/results_transfer.json', None, 'rolled2_bb_control'),
}


def windows(freqs, re):
    f = np.asarray(freqs, float); r = np.asarray(re, float)
    a = float(r[f >= 880].min())
    b = float(r[f >= 900].min())
    lo = f[f < 900].max(); hi = f[f >= 900].min()
    rl, rh = r[f == lo][0], r[f == hi][0]
    edge = float(rl + (rh - rl) * (np.log(900) - np.log(lo)) / (np.log(hi) - np.log(lo)))
    c = min(edge, float(r[(f >= 900) & (f <= 5600)].min()))
    return {'ge880_samples': a, 'ge900_samples': b, 'v11_window_interp900_to_5600': c}


def runs_of(path, family):
    d = json.loads(Path(path).read_text(encoding='utf-8'))
    return d[family]['runs'] if family else d['runs']


def main():
    out, flips = {}, []
    groups = dict(SOURCES)
    v = Path('docs/evidence/cd_variants_2026-11-25/results.json')
    if v.exists():
        d = json.loads(v.read_text(encoding='utf-8'))
        for fam, block in d['runs'].items():
            ctl = next((k for k in block if k.endswith('parent') or k == 'control'), None)
            if ctl:
                groups[f'cd_variants ({fam})'] = (str(v), fam, ctl)
    for name, (path, fam, ctl) in groups.items():
        runs = runs_of(path, fam)
        if ctl not in runs:
            continue
        cw = windows(runs[ctl]['freqs'], runs[ctl]['re_z'])
        rows = {}
        for k, r in runs.items():
            if k == ctl or 'epw9' in k or 'control' in k:
                continue
            w = windows(r['freqs'], r['re_z'])
            verdict = {key: bool(w[key] >= cw[key] - 0.1) for key in w}
            rows[k] = {'min_re': {a: round(b, 4) for a, b in w.items()}, 'pass': verdict}
            if len(set(verdict.values())) > 1:
                flips.append((name, k, verdict, {a: round(b, 3) for a, b in w.items()}))
        out[name] = {'control': ctl, 'control_min_re': {a: round(b, 4) for a, b in cw.items()}, 'candidates': rows}
    out['flips'] = [{'group': g, 'candidate': k, 'pass_by_window': v, 'min_re': m} for g, k, v, m in flips]
    (HERE / 'loading_windows.json').write_text(json.dumps(out, indent=1) + '\n', encoding='utf-8')
    for name, block in out.items():
        if name == 'flips':
            continue
        print(f"{name}: control {block['control']} {block['control_min_re']}")
    print('FLIPS:', len(flips))
    for g, k, v, m in flips:
        print('  ', g, k, v, m)


if __name__ == '__main__':
    main()
