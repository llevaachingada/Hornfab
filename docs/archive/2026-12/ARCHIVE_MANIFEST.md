# Archive manifest — 2026-12 integration pass

Evidence policy (`docs/evidence/README.md`): commit evidence *about* the data, never the data itself.
The artifacts below are regenerable bulk data or derived caches. They were **not deleted**: their
bytes remain in the working tree and in the pre-edit snapshot
`C:/Users/hunte/AppData/Local/Temp/opencode/hornfab-integration-backup-20261201-204129` (verified:
291 files hash-matched, 58 directories copied recursively). Targeted `.gitignore` lines keep them
out of future commits without hiding configs, research manifests or tests.

| Source path | Bytes | SHA-256 | Why archived |
|---|---:|---|---|
| `docs/evidence/directional_sculpt_photo_screen_2026-11-28/field_planes/field_planes.npz` | 2,340,536 | `61740d5224d22b392b0751df855895531b3cb1a9fda257110de0daaf8869f4cf` | raw field-plane array; sibling `field_planes.png` is the committed evidence |
| `.../field_planes/videos/E6_replay_horizontal.mp4` | 3,939,337 | `30d90134791d2c353b694b901055075c3486e91793211e346102e9718e1b821b` | generated media |
| `.../field_planes/videos/E6_replay_vertical.mp4` | 3,555,965 | `aa06117460850aeb81f32fd88dbb2ffd763a799a1086b055d56645a4b191d6f4` | generated media |
| `.../field_planes/videos/V_channel_H_round_horizontal.mp4` | 3,972,757 | `ff8a987b96a7ddc3dec531ca4f64fb6e12c63e8b321ec3ef154705484c41c2ee` | generated media |
| `.../field_planes/videos/V_channel_H_round_vertical.mp4` | 3,571,440 | `46d55c3301d20925ce10204d368f820b04e318954412ba9387f0ec2524079e2c` | generated media |
| `docs/evidence/compact_home_2026-11-30/replay_A/replay.jsonl` | 5,182,797 | `747b0439d97bf5a8ca305d13b9d7417bb4df4f38d6993f253b6f913151aa8f71` | 3,329-row replay dump, regenerable from gitignored `runs/` |
| `docs/evidence/compact_home_2026-11-30/replay_B/replay.jsonl` | 5,177,863 | `193c69f5639a06a97e0a0737ab72b5e7070d11c7fe2aed5cec1bd141be5c9c54` | same, case B |
| `docs/evidence/directional_campaign_2026-11-30/descriptor_cache.json` | 265,622 | `72258707a9bb24889d09334079ce7a2f11e3d757295380f02e202b5089ba2ebf` | cache; `ledger.jsonl` is the kept source |
| `docs/evidence/directional_campaign_2026-11-30/ledger.csv` | 300,612 | `60e5fc4e7c32234f1f77085220235d724a55ff947f09dd3ea3453be3097799e9` | flatten of the kept `ledger.jsonl` (341 rows) |
| `docs/system_data_2026-11-30_sprint/system_cases.json` | 242,334 | `520ac1e2c8467769d509b1b15f56054c38ed156f605f7484c788ea166d62001e` | catalog dump with no README/provenance note |

Total: 28.6 MB across 10 files. No unique research result is archived: every folder's README,
summary/manifest and analysis scripts stay committed.
