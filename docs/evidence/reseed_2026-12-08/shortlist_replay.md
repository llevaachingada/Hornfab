# Explorer shortlist and saved-response replay

Snapshot `20261208T232653Z-d7439f7996`; content identity `d7439f79967089c2f2a6b9e42941c0518791017f159c042418f43c5f7e86decf`. Width <=600 mm; measured observations, one per physical solve; home_fit_deg ranks H and V rms wobble about each plane’s log-frequency mean plus mean angle miss outside 75–85 / 45–55. The archived frequency grid must span <=900 to >=7500 Hz with at least five samples in each scoring band.

44601 eligible; 13243 lack home-fit coverage, and 15 have unknown width. These are not failed designs. Generator grouping is derived from each source config's `generator.rows.type` (or generator name/family fallback). Explorer `one_per=kind` folds by its broad family label, so we apply the same fold separately within each actual-generator group and take the first two; generic fallback labels are not proven distinct generators. Requested seeds are included separately.

Replay status counts: `{'exact_complete': 85, 'error': 4, 'incompatible_driver': 9}`. Each replay regenerates metrics from the selected stored response with `objective.replay.replay_run_dir`; no solve or mesh. 1.4-inch and 2-inch briefs are separate; see JSON for exact source paths, score IDs, physical setups, objective terms, driver compatibility, checksums and 800–1100 Hz resistance samples. Replay carries original saved size feasibility: do not treat J as the new product-box total. Exact-complete is computational completeness, not convergence or setup equivalence. Compare physical setup and grid before using scores. Screen grids can hide wobble between samples.

| Generator | Design | Size W×H×D mm | H mean ± rms ° | V mean ± rms ° | Fit ° | Replay |
|---|---|---|---|---|---:|---|
| rosse_rect | `0d74864c61c2` | 581×387×313 | 83.1 ± 1.8 | 52.9 ± 2.1 | 3.89 | exact_complete |
| rosse_rect | `560560538705` | 586×379×288 | 75.8 ± 1.9 | 53.2 ± 2.2 | 4.09 | exact_complete |
| sculpted_rosse_dir_v2p | `4f9521493af3` | 567×436×405 | 79.8 ± 2.2 | 50.6 ± 1.9 | 4.11 | exact_complete |
| sculpted_rosse_dir_v2p | `a0b888e57062` | 567×436×416 | 76.2 ± 2.6 | 46.5 ± 1.8 | 4.39 | exact_complete |
| sculpted_rosse_meridians_v1 | `10d3504fa3bd` | 579×401×397 | 75.2 ± 3.3 | 49.7 ± 2.6 | 5.83 | exact_complete |
| sculpted_rosse_dir_v2p | `48a606bb82e8` | 400×330×251 | 76.0 ± 3.6 | 54.0 ± 2.8 | 6.38 | exact_complete |
| sculpted_rosse_dir_v2f | `78aebda49ba6` | 567×436×416 | 75.9 ± 4.0 | 49.7 ± 2.4 | 6.40 | exact_complete |
| osse_rollback | `c3f2eb80fe0b` | 549×376×241 | 75.9 ± 3.8 | 55.7 ± 1.8 | 6.42 | exact_complete |
| fav008_roll_v2 | `9df2eed7d038` | 500×390×292 | 81.7 ± 2.7 | 53.0 ± 3.8 | 6.58 | exact_complete |
| sculpted_rosse_dir_v2 | `a17037bd56b3` | 567×436×385 | 78.2 ± 4.3 | 50.8 ± 2.3 | 6.65 | exact_complete |
| sculpted_rosse_meridians_v1 | `157851171a44` | 599×461×462 | 79.3 ± 3.4 | 51.7 ± 3.3 | 6.68 | exact_complete |
| sculpted_rosse_dir_v2p_throat_v1 | `a28ca5519000` | 400×330×253 | 75.8 ± 3.8 | 54.1 ± 2.9 | 6.72 | exact_complete |
| fav008_roll_v1 | `93bb1523c4e8` | 500×390×282 | 78.9 ± 3.1 | 54.8 ± 3.6 | 6.73 | exact_complete |
| sculpted_rosse_dir_v2p | `770578deb98f` | 360×337×258 | 76.8 ± 4.0 | 53.0 ± 2.8 | 6.75 | exact_complete |
| sculpted_rosse_dir_v2p_throat_v1 | `6bb9fa649900` | 371×344×256 | 75.3 ± 3.9 | 53.7 ± 2.9 | 6.80 | exact_complete |
| fav008_roll_v2 | `01738b509549` | 500×390×290 | 77.0 ± 3.2 | 52.1 ± 3.6 | 6.80 | exact_complete |
| osse_rollback | `e7bffa9aa9ed` | 559×369×242 | 75.9 ± 4.7 | 51.6 ± 2.1 | 6.87 | exact_complete |
| OSSE | `9340db40909e` | 580×394×260 | 77.5 ± 1.8 | 56.8 ± 3.3 | 6.97 | exact_complete |
| sculpted_rosse_dir_v2 | `a274da9db3ff` | 567×436×417 | 73.8 ± 3.7 | 47.5 ± 2.1 | 7.01 | exact_complete |
| sculpted_rosse_dir_v2f | `a493f6507d06` | 567×436×385 | 79.9 ± 4.3 | 47.3 ± 3.0 | 7.29 | exact_complete |
| fav008_roll_v2 | `521ba24f0c73` | 500×390×289 | 79.7 ± 2.9 | 56.1 ± 3.3 | 7.31 | exact_complete |
| OSSE | `c21b29bcfc69` | 592×324×267 | 80.6 ± 4.6 | 53.3 ± 2.9 | 7.50 | exact_complete |
| fav008_roll_v1 | `21a8b67ad666` | 500×390×282 | 75.2 ± 3.5 | 50.3 ± 4.1 | 7.60 | exact_complete |
| fav008_roll_v3 | `2041272abffd` | 500×390×288 | 77.4 ± 3.9 | 55.7 ± 3.1 | 7.72 | exact_complete |
| FREEFORM | `f4049ffebc8f` | 571×399×395 | 74.5 ± 4.1 | 49.1 ± 3.2 | 7.79 | error |
| sculpted_rosse_dir_v2p_midbody_v1 | `b48e95660d86` | 371×344×256 | 76.1 ± 4.9 | 54.1 ± 2.9 | 7.80 | exact_complete |
| sculpted_rosse_meridians_v1 | `29362ea758c4` | 567×436×416 | 77.0 ± 4.4 | 50.5 ± 3.5 | 7.98 | exact_complete |
| typology | `9d514b43a507` | 572×327×223 | 76.7 ± 3.0 | 53.9 ± 5.0 | 7.99 | exact_complete |
| FREEFORM | `5c7ca03552d6` | 500×390×286 | 76.0 ± 4.5 | 49.4 ± 3.8 | 8.26 | exact_complete |
| fav008_roll_v3 | `b13025f3cb8a` | 500×390×286 | 80.5 ± 3.4 | 56.4 ± 3.8 | 8.60 | exact_complete |
| typology | `3af017cf38bd` | 555×328×237 | 75.9 ± 3.2 | 52.1 ± 5.6 | 8.85 | exact_complete |
| directional_throat_v5 | `4363ae40f67f` | 411×292×209 | 74.3 ± 3.6 | 46.4 ± 6.7 | 11.01 | exact_complete |
| beak_v1 | `48effd9d69df` | 361×337×200 | 72.3 ± 4.6 | 52.3 ± 4.0 | 11.37 | exact_complete |
| directional_throat_v2 | `35cdbe2ba876` | 411×292×209 | 74.3 ± 4.1 | 47.7 ± 6.8 | 11.65 | exact_complete |
| directional_throat_v3 | `2a442f51b949` | 411×292×209 | 73.5 ± 3.7 | 47.8 ± 6.6 | 11.83 | exact_complete |
| beak_v1 | `f2c662eadae7` | 385×344×184 | 75.0 ± 5.9 | 56.4 ± 4.7 | 11.93 | exact_complete |
| beak_v1 | `ade407ab4ebf` | 449×319×216 | 71.6 ± 4.6 | 52.3 ± 4.0 | 12.02 | exact_complete |
| directional_throat_v1 | `f6c9b5fc4ca1` | 411×292×209 | 72.8 ± 3.5 | 48.3 ± 6.4 | 12.12 | exact_complete |
| directional_throat_v4 | `fecb435a29d1` | 411×292×209 | 74.9 ± 5.2 | 46.9 ± 7.5 | 12.84 | exact_complete |
| canonical_record_v2 | `035937f2e033` | 584×358×248 | 74.4 ± 4.7 | 54.9 ± 7.9 | 13.19 | exact_complete |
| klangfilm_lame_hv_core | `e3225da2241d` | 395×244×263 | 74.5 ± 6.8 | 52.7 ± 6.3 | 13.58 | exact_complete |
| rolled_family_rect_bb_v1 | `c15b49827a22` | 585×359×253 | 75.3 ± 3.8 | 57.5 ± 7.4 | 13.65 | exact_complete |
| directional_throat_v4 | `6173d44e4d86` | 411×292×209 | 71.9 ± 4.3 | 47.6 ± 6.6 | 14.04 | exact_complete |
| unresolved | `2cd2ac373f26` | 411×292×209 | 71.5 ± 4.0 | 48.9 ± 6.6 | 14.08 | error |
| rolled_family_rect_bb_v1 | `80ecda8d363f` | 597×376×275 | 73.3 ± 4.3 | 53.8 ± 8.1 | 14.10 | exact_complete |
| directional_throat_v2 | `cacfd23294dd` | 411×292×209 | 71.2 ± 4.5 | 47.9 ± 6.5 | 14.76 | exact_complete |
| klangfilm_lame_hv_core | `40f4af52f7b1` | 302×230×228 | 73.9 ± 6.6 | 56.0 ± 6.5 | 15.14 | exact_complete |
| canonical_record_v2 | `43b9b98a86b0` | 584×376×248 | 73.9 ± 4.4 | 56.7 ± 8.1 | 15.39 | exact_complete |
| directional_parent_v1 | `64d805b58ad1` | 411×292×209 | 70.9 ± 5.0 | 47.6 ± 6.6 | 15.64 | exact_complete |
| directional_parent_v1 | `6ad95d63aa01` | 369×330×181 | 84.3 ± 6.2 | 57.1 ± 9.6 | 17.89 | exact_complete |
| osse_rollback | `d5667867185e` | 492×442×258 | 63.0 ± 2.7 | 57.2 ± 1.1 | 18.11 | exact_complete |
| sculpted_rosse_throat_v1 | `547b07887830` | 500×390×288 | 87.8 ± 9.5 | 57.0 ± 5.5 | 19.91 | exact_complete |
| OSSE | `ce14b43d58c8` | 389×352×301 | 59.3 ± 3.5 | 54.0 ± 1.5 | 20.76 | exact_complete |
| rows_bb_v1 | `99af030557f0` | 418×228×165 | 70.9 ± 4.4 | 55.3 ± 12.7 | 21.39 | exact_complete |
| rows_bb_v1 | `38fab746a9be` | 599×257×282 | 68.0 ± 6.3 | 45.2 ± 8.5 | 21.77 | exact_complete |
| salmon_elliptical | `8447679f49ce` | 337×510×296 | 72.8 ± 9.4 | 54.9 ± 10.8 | 22.43 | incompatible_driver |
| salmon_elliptical | `293583ca457d` | 299×365×213 | 84.6 ± 15.7 | 56.0 ± 6.4 | 23.06 | incompatible_driver |
| R-OSSE | `12eaab2dee31` | 570×637×249 | 72.6 ± 4.4 | 71.3 ± 2.3 | 25.39 | exact_complete |
| rolled_rect_pucker | `0ed485be8f77` | 555×316×293 | 76.2 ± 13.3 | 53.1 ± 13.1 | 26.38 | exact_complete |
| rolled_rect_pucker | `6e0ca0582789` | 539×327×271 | 76.7 ± 14.8 | 55.2 ± 11.5 | 26.45 | exact_complete |
| R-OSSE | `60517b9a0ba0` | 598×637×258 | 76.6 ± 2.2 | 77.7 ± 1.8 | 26.76 | exact_complete |
| rolled_family_rect_v1 | `cd0eac5ad04c` | 569×346×271 | 74.4 ± 16.8 | 55.7 ± 8.8 | 26.90 | exact_complete |
| rolled_family_rect_v1 | `dbd7a1d57269` | 563×328×262 | 74.4 ± 16.1 | 55.1 ± 10.2 | 27.02 | exact_complete |
| meh | `23e7adfc1c33` | 406×406×380 | 77.3 ± 18.3 | 55.1 ± 8.9 | 27.30 | incompatible_driver |
| meh | `61ce3d33a636` | 406×406×380 | 76.9 ± 20.4 | 51.4 ± 7.7 | 28.05 | incompatible_driver |
| klangfilm_lame_hv_bb_v1 | `d21a20512042` | 490×281×210 | 71.4 ± 10.7 | 57.7 ± 11.5 | 28.52 | exact_complete |
| rolled_family_rect_cd_v1 | `380c20e9bd2e` | 576×344×242 | 86.8 ± 18.5 | 57.6 ± 7.1 | 29.91 | exact_complete |
| klangfilm_lame_v1 | `4e6004688a5f` | 589×256×196 | 73.4 ± 7.5 | 61.2 ± 14.8 | 30.16 | exact_complete |
| klangfilm_lame_v1 | `c15175a37eeb` | 566×253×194 | 73.4 ± 7.4 | 61.7 ± 14.9 | 30.58 | exact_complete |
| iwata_ar | `46285387b56e` | 376×245×218 | 63.6 ± 12.0 | 52.3 ± 8.0 | 31.46 | exact_complete |
| rolled_family_rect_cd_v1 | `41b907b78c40` | 581×366×217 | 82.4 ± 15.9 | 61.2 ± 9.4 | 31.47 | exact_complete |
| iwata_ar | `d9cc19af9d4b` | 254×212×129 | 69.8 ± 14.3 | 59.1 ± 8.4 | 32.04 | incompatible_driver |
| crowe_hv_area_aspect_v1 | `febde0373489` | 580×301×328 | 76.0 ± 19.0 | 57.6 ± 10.7 | 32.28 | exact_complete |
| klangfilm_lame | `fcca5d2f3dda` | 549×291×203 | 73.2 ± 14.3 | 55.4 ± 15.8 | 32.33 | exact_complete |
| klangfilm_lame | `6a6c43ef0fa5` | 590×363×261 | 74.7 ± 18.4 | 54.1 ± 13.6 | 32.36 | exact_complete |
| klangfilm_lame_hv_cd | `86e2e922edee` | 490×281×210 | 70.9 ± 12.4 | 55.7 ± 15.8 | 32.88 | exact_complete |
| klangfilm_lame_hv_cd | `f2054faaa9d4` | 541×261×234 | 72.0 ± 8.9 | 62.1 ± 14.5 | 33.56 | exact_complete |
| rolled_family_rect_term_v1 | `297d1ddc57c1` | 500×344×242 | 79.8 ± 18.4 | 59.9 ± 10.5 | 33.84 | exact_complete |
| crowe_hv_area_aspect_v1 | `0186ec78416b` | 580×302×340 | 72.1 ± 17.1 | 58.4 ± 11.0 | 34.25 | exact_complete |
| lecleach_ar | `25b277c2bf8a` | 500×285×184 | 70.7 ± 18.3 | 55.4 ± 11.9 | 34.91 | exact_complete |
| lecleach_ar | `a1eb65acef69` | 448×274×166 | 72.6 ± 18.8 | 57.5 ± 12.0 | 35.75 | exact_complete |
| rolled_family_section_v1 | `78d2df570986` | 598×293×297 | 70.8 ± 11.1 | 59.6 ± 16.0 | 35.82 | exact_complete |
| lecleach | `23ff9088d8fe` | 497×310×200 | 68.6 ± 18.5 | 54.8 ± 11.1 | 35.98 | exact_complete |
| rolled_family_section_v1 | `67eb2b32f261` | 599×263×282 | 71.7 ± 11.1 | 60.8 ± 15.8 | 36.02 | exact_complete |
| crowe_panel | `6014365a4047` | 583×229×256 | 73.6 ± 11.4 | 62.7 ± 15.9 | 36.44 | exact_complete |
| lecleach | `a09e46e1c8b2` | 582×275×204 | 69.3 ± 18.7 | 52.4 ± 12.1 | 36.55 | exact_complete |
| crowe_panel | `3c78d7dd6a23` | 572×278×285 | 72.5 ± 11.7 | 61.0 ± 16.4 | 36.64 | exact_complete |
| klangfilm_ellipse | `451084c8981e` | 580×257×216 | 75.0 ± 17.1 | 58.6 ± 16.8 | 37.53 | error |
| klangfilm_lame_hv_bb_v1 | `5356b7b8ff3b` | 490×281×210 | 66.1 ± 11.2 | 58.1 ± 14.3 | 37.56 | exact_complete |
| klangfilm_ellipse | `b9fe9f32b861` | 595×243×236 | 75.7 ± 17.9 | 57.0 ± 17.8 | 37.65 | error |
| lecleach_asym | `80e7eb7b8afa` | 334×334×189 | 68.1 ± 17.4 | 60.2 ± 12.1 | 41.61 | incompatible_driver |
| lecleach_asym | `ad6892d693ed` | 318×318×175 | 69.8 ± 17.7 | 61.9 ± 12.5 | 42.28 | incompatible_driver |
| section_pucker | `75a489825a07` | 417×203×207 | 75.9 ± 12.5 | 69.3 ± 18.4 | 45.26 | exact_complete |
| section_pucker | `ac2b6c877249` | 417×203×207 | 79.1 ± 14.3 | 71.0 ± 20.0 | 50.34 | exact_complete |
| grid | `3eccb9df12cc` | 347×307×205 | 61.5 ± 18.7 | 54.0 ± 18.2 | 50.39 | incompatible_driver |
| grid | `93a93dcf2a41` | 301×266×204 | 56.3 ± 16.7 | 46.5 ± 15.7 | 51.15 | incompatible_driver |
| rolled_rect | `ba3ac57e0ce0` | 542×299×249 | 95.6 ± 29.7 | 58.4 ± 14.2 | 57.85 | exact_complete |
| rolled_rect | `1c9b68ccbdd5` | 542×299×233 | 96.9 ± 30.9 | 60.1 ± 13.5 | 61.38 | exact_complete |

## Missing and incompatible evidence

The missing-grid count above covers the entire width-filtered eligible set, not just selected rows. Four candidate records have unreadable or schema-incompatible run configs and cannot establish replay physical identity; their exact errors are in the JSON. Other incompatible-driver records need a matching brief; the 2-inch favorite `d5667867185e` was replayed with the 2-inch sibling. No measurements establish behavior after shrinking. The `FREEFORM` and `unresolved` fallback groups need individual generator provenance before being treated as distinct families.

The strongest compact source leads are `48a606bb82e8` and `770578deb98f`, both sculpted_rosse_dir_v2p. `ade407ab4ebf` is a compact beak candidate with H mean below the desired range; `29362ea758c4` has good mean angles but exceeds 500 mm. `d5667867185e` is a 2-inch favorite with especially steady V, but its H mean is far below the target. These are starting points, not verified winners.

Acoustic applicability: [OSSE / ATH card](../../knowledge/typologies/osse_ath.md) distinguishes R-OSSE termination from OSSE and warns that a mouth outline alone does not establish acoustic performance. The archived responses apply to their stored source and mounting.
