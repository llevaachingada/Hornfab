# rows_bb_v1 nested parity inventory — 2026-12-10

**Status:** tooling extended and dry-run inventory complete; the mesh-parity run and allowlist write
remain gated on queue quiescence and native-execution authorization. No digest was allow-listed, no
provenance check was weakened, and no historical artifact was edited.

## What changed

`tools/geometry/rows_bb_replay_parity.py` now:

- scans `<runs-root>/**/designs/*/design.json` (default `<checkout>/runs`, overridable with
  `--runs-root`, read-only);
- collects every `rows_bb_v1` implementation digest in a design, including a **nested parent**
  under a wrapper (`beak_v1` today); a wrapper's own digest is never allow-listed here;
- reports a design with more than one `rows_bb_v1` digest as `ambiguous` instead of picking one;
- temporarily accepts all saved `rows_bb_v1` digests in the design for the rebuild, then restores
  the real gate;
- adds `--inventory`, which parses JSON only and never imports the mesher;
- writes `--write-allowlist` entries only when every design with that `rows_bb_v1` digest is
  byte-identical (no different, failed, missing-mesh or ambiguous rows).

## Inventory (canonical `runs/`, read-only)

Command (build-lane checkout, canonical interpreter):

```powershell
$env:PYTHONPATH="C:\Users\hunte\Hrns\hornfab-build-lane"
C:\Users\hunte\Hrns\hornlab-search\.venv\Scripts\python.exe -B `
  -m tools.geometry.rows_bb_replay_parity `
  --runs-root C:/Users/hunte/Hrns/hornlab-search/runs --inventory
```

```text
{
 "by_kind": {
  "beak_v1": 922,
  "rows_bb_v1": 195
 },
 "by_rows_bb_digest": {
  "344c386ea472cc15...": 14,
  "3c0e0079b926fcf4...": 32,
  "3ce85c423949e196...": 871,
  "d6fb8c3a1154be44...": 200
 },
 "designs": 1117,
 "multi_digest_designs": 0
}
```

This matches the 2026-12-10 release adjudication inventory exactly. The 32 `3c0e…` rows are the
preceding digest now restored as current; the 200 `d6fb…` rows are the pre-existing nested
`beak_v1` parent gap, not caused by the grid memory change.

## Tests

```text
$ pytest tests/test_rows_bb_replay_parity.py -o addopts="" -q -p no:cacheprovider
5 passed in 0.37s
```

The tests are CPU/JSON only: top-level and nested digest collection, a three-level wrapper chain,
inventory counts including an ambiguous two-digest design, nested run-config discovery, and the
read-only CLI path. No mesher, solve or archive write is used.

## Next executable step (gated)

When the queue is idle and native execution is authorized:

```powershell
C:\Users\hunte\Hrns\hornlab-search\.venv\Scripts\python.exe -B `
  -m tools.geometry.rows_bb_replay_parity --write-allowlist
```

Run it in the canonical checkout so the allowlist path is canonical. It must prove the 195
top-level designs and the 922 wrapper designs; it will add `d6fb…` only if every `d6fb…` design
rebuilds byte-identically. If any differ, the tool refuses that digest and the legacy group remains
a typed refusal. Do not hand-edit the allowlist.
