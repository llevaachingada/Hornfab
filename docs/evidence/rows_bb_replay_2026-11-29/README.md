# rows_bb_v1 replay parity: family-registry move (2026-11-29)

**Owner decision (chat, 2026-11-29 ~01:05 EST):** "Registry + replay allow-list". This was needed to register the `directional_throat_v1` CMA family without orphaning saved CD-backbone designs.

## What changed

- The seven inline family tuples in `grid.py` (4), `mesh/build.py` (1) and `design/generated.py` (2) moved to `hornlab_search/design/generators/family_registry.py`. Membership and order were kept per site; `tests/test_family_registry_and_directional_throat.py` pins them.
- `rows_bb_v1` hashes all of `grid.py`, so its digest moved again. It now accepts an older digest only via `rows_bb_v1_replay_allowlist.json`.
  - That file is written solely by `tools/geometry/rows_bb_replay_parity.py --write-allowlist`.
  - The tool adds a digest only when **every** saved design with it rebuilds a byte-identical mesh.

## Measured `parity.json`

The tool rebuilt the meshes through `mesh.build._build_grid_mesh` (no cache), using each run's own `config.yaml` and mode.

| Digest | Saved designs | Byte-identical | Different | Failed |
|---|---:|---:|---:|---:|
| `344c386e…` | 14 | 14 | 0 | 0 |
| `3ce85c42…` | 181 | 181 | 0 | 0 |

Before this change HEAD (`ce140a67`, digest `d6fb8c3a…`) refused all 195 designs (`docs/evidence/cd_backbone_hardening_2026-11-28/rows_bb_replay_check.py`). After it, all 195 rebuild and are proven geometrically identical.

## Rule going forward

After **any** edit to `grid.py`, `profiles.py` or `throat_hv.py`, run:

```
.venv\Scripts\python.exe -B -m tools.geometry.rows_bb_replay_parity --write-allowlist
```

It lists the previous digest only on full parity. Never hand-edit the allow-list.
