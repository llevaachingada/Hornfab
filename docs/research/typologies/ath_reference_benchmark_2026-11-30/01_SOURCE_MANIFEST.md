# WP0 — source acquisition and provenance

2026-11-30. Read-only web acquisition into the gitignored `reference/ath_benchmark_2026-11-30/`.
Nothing downloaded was executed before its bytes and hash were recorded; no archive was extracted
into a tracked path; no login or bot-challenge bypass was attempted.

## Method

1. `Downloads/HornFab_ATH_Reference_Benchmark/ath_benchmark/acquire_sources.py --out
   reference/ath_benchmark_2026-11-30 --archives` (standard library only). Full HTML preserved.
   Its candidate-block extractor found nothing on either source family: the author page uses
   `div.ath-code`, the forum posts use `<pre>` inside XenForo code blocks. Extraction was therefore
   done separately, from the archived bytes, with `tools/ath_benchmark/extract_core_scripts.py`
   and `extract_post_scripts.py`.
2. DiyAudio serves a ZeeBot/Cloudflare challenge ("Validating browser…") to non-browser clients;
   every saved `source.html` from that host is the 3,199-byte challenge page, not content. This is
   recorded as **blocked**, not as missing data.
3. The in-app browser can pass the challenge as an ordinary user browser. One post was acquired
   that way (Tritonia #12,088). Rapid successive navigations re-triggered the challenge, so the
   remaining posts are **not** acquired in this pass; retry is paced and stops on the challenge.

## Acquired (verbatim, hashed)

| Source | Bytes | SHA256 (16) | Status |
|---|---|---|---|
| `at-horns.eu/core.html` → `CORE_2026/source.html` | 14 066 | `ac3bcf5a11f11577` | acquired |
| CORE free-standing script → `CORE_2026/scripts/core_block_01.ath` | 1 294 | `6394d750f11179bf` | verbatim, author comments intact |
| CORE enclosure script → `CORE_2026/scripts/core_block_08.ath` | 1 203 | `4e5996410330452d` | verbatim |
| CORE page fragments 02–07 (OS-SE basics, s1/s2, morph, roundover, rear, mesh) | 59–553 each | see `CORE_2026/scripts/extract_index.json` | verbatim |
| diyAudio post #12,088 (Tritonia) → `TRITONIA_2021/post_12088.html` | 9 125 | `c3cbaec87661c698` | acquired via browser |
| Tritonia script → `TRITONIA_2021/scripts/tritonia_12088_block_01.ath` | 1 604 | `e0feb0ff31974175` | verbatim |
| `at-horns.eu/ext/sheeple-1inch.zip` → `SHEEPLE_CAD/original.zip` | 5 559 671 | `bdbcda86c9e7d67d` | archived, uninspected |
| `at-horns.eu/ext/ATH-TwinRay-25-31-266-step.zip` → `TWINRAY_CAD/original.zip` | 114 805 | `aa10e9583fec2dc4` | archived, uninspected |

Archive contents (listed with `System.IO.Compression`, nothing extracted into the repo):
`sheeple-1inch.step` 11 468 642 B, `sheeple-1inch.stl` 5 166 784 B;
`TwinRay 25-31-266.step` 408 048 B (the same STEP is already extracted in
`Downloads/ATH-TwinRay-25-31-266-step/`).

## Blocked sources (explicit)

| Source | Why |
|---|---|
| Tritonia-X #14,013, Slot #6,510/6,512, Tritonia-S #18,258, F #18,261/18,276, M (page 915), M Rev2 ABEC (page 919), Sheeple #16,155/16,158, Asymmetric #487/488, Gen2 notes #20,682/20,684, Tritonia system (page 1075) | diyAudio challenge; not bypassed |
| Attachment downloads (`slot.zip`, `Tritonia-M-rev2.txt`, `Tritonia-M-rev2-sample.zip`, `120degHorn.zip`, `Tritonia.7z`) | same challenge; ordinary account access required |
| Ath 4.9 (the version the Tritonia script was written for) | not present locally; the author's current download page offers only the current build |

`TRITONIA_2021/derived/tritonia_2026_syntax.ath` is our mapping of the published parameters to
2026 block syntax because V2026-09a refuses the 4.9 keys with `Parsing NULL expression!`. It is
**derived**, not the 2021 artefact. Its mouth measures 422.00 × 364.00 mm, matching the
"422 × 364 mm" waveguide quoted in the adjacent author post — corroboration, not proof of byte
equivalence.

## Ath executable

| Property | Value |
|---|---|
| Build | `V2026-09a` (banner: "Ath - horn mesh generator, freeware for personal non-commercial use, (C) Marcel Batik") |
| SHA256 | `4795B08E9B03F83489EC390CBBA8ABE0FA900AFF2D87862F8FCA5F014D003D8D` |
| Copies | `Downloads/ath-2026-09a/ath.exe`, `Github/boundary-lab/ath/ath202608.exe` (identical) |
| Runs | isolated per-case directories under `reference/…/ath_runs/`; never in the tracked tree; no network |

Invocation, established by experiment (no invented flags): the working directory must contain the
script as `ath.cfg`; the sole argument is a config-file path that must also exist and whose stem
names the output directory (`ath.exe case.cfg` → `case/`). A stem without a dot crashes with
0xC0000005. Output: `bem_mesh.geo`, `config.txt` (resolved script), ABEC project files. `ath.exe`
without arguments prints usage and exits 0.

## Licences and attribution

| Artefact | Author | Licence |
|---|---|---|
| ATH CORE scripts | Marcel Batík, 2026 | CC BY 4.0 |
| Tritonia script | Marcel Batík, 2021 | CC BY-NC-SA 4.0 |
| Sheeple / TwinRay CAD | Marcel Batík | unverified; keep private until checked |
| Ath executable | Marcel Batík | freeware, personal non-commercial; never redistribute |

All raw sources stay gitignored and private. No derived mesh is published without a licence
review. No proprietary AudioHorn replica is claimed.

## Refusal ledger (this pass)

- No bot-challenge bypass; no login; no archive extraction of unknown trees; no execution of
  downloaded files other than the designer's Ath binary, after hashing, in an isolated directory.
- CORE is not represented in our stack: see `03_PARITY.md`. Preserve Ath as authoritative.
