"""Do saved rows_bb_v1 designs still rebuild at the current checkout? (CPU, read-only)

    .venv\\Scripts\\python.exe docs/evidence/cd_backbone_hardening_2026-11-28/rows_bb_replay_check.py
"""
import glob, json, sys
from pathlib import Path

import yaml

sys.path.insert(0, str(Path.cwd()))
from hornlab_search.config import brief_for_envelope_adapter  # noqa: E402
from hornlab_search.design.generators import cd_backbone_rows_family as R  # noqa: E402

print('rows_bb_v1 digest now', R.implementation_digest()[:16])
seen = 0
for dj in sorted(glob.glob('runs/*/designs/*/design.json')):
    try:
        g = json.load(open(dj, encoding='utf-8'))['params']['grid']
    except Exception:
        continue
    if not isinstance(g, dict) or (g.get('rows') or {}).get('type') != 'rows_bb_v1':
        continue
    run = Path(dj).parents[2]
    cfg = yaml.safe_load((run / 'config.yaml').read_text(encoding='utf-8'))
    try:
        R.resolve_grid(g, brief_for_envelope_adapter(cfg['brief']))
        verdict = 'REBUILDS'
    except Exception as exc:
        verdict = 'REFUSED: ' + str(exc)[:70]
    print(run.name, g['rows']['implementation_sha256'][:16], verdict)
    seen += 1
    if seen >= 4:
        break
