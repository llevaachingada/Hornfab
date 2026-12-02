# A/B compact replay: room_landscape_80x50_700_hf1440_v11cd_home400A vs room_landscape_80x60_700_hf1440_v11cd_home400B

Same 3329 stored responses, CPU replay, no solve. Box [400.0, 340.0, 250.0] (hard 1.1x). J_ac = replayed acoustic J; size cost = ((u-1)/0.05)^2 over the box, separate.

J_ac(B) - J_ac(A): median +0.037, p10 -0.003, p90 +0.147; Spearman rank agreement 0.999

## Best per family/campaign (by J_ac under each brief; size u vs the 400x340x250 box)

| family / campaign | n | best A J_ac | its u | best B J_ac | its u | best in-ceiling A J_total | best in-ceiling B J_total | smallest u in group |
|---|---|---|---|---|---|---|---|---|
| OSSE|home_ext_throat_v11_open | 179 | 3.097 | 1.77 | 3.143 | 1.77 | - | - | 1.26 |
| osse_rollback|r3_fav | 184 | 3.308 | - | 3.323 | - | - | - | - |
| OSSE|cd11c | 318 | 3.290 | 1.45 | 3.324 | 1.45 | - | - | 1.30 |
| OSSE|r3_v11_fold | 290 | 3.429 | 1.69 | 3.454 | 1.69 | - | - | 1.31 |
| OSSE|home_fold_a_v11_port | 30 | 3.471 | 1.45 | 3.503 | 1.45 | - | - | 1.30 |
| OSSE|home_morph_v11_port | 189 | 3.429 | 1.60 | 3.508 | 1.60 | - | - | 1.40 |
| OSSE|home_core_petal_v11_open | 179 | 3.759 | 1.64 | 3.795 | 1.71 | - | - | 1.38 |
| OSSE|cd11 | 135 | 3.801 | 1.51 | 3.831 | 1.51 | - | - | 1.23 |
| osse_rollback|favSC | 212 | 3.834 | - | 3.834 | - | - | - | - |
| osse_rollback|favP1 | 142 | 3.981 | - | 3.979 | - | - | - | - |
| OSSE|home_twinray_v11_open | 180 | 3.936 | 1.82 | 4.018 | 1.82 | - | - | 1.44 |
| sculpted_rosse_meridians_v1|dt_parent_fav010_home700 | 1 | 4.073 | 1.67 | 4.094 | 1.67 | - | - | 1.67 |
| osse_rollback|fav | 122 | 4.199 | - | 4.206 | - | - | - | - |
| sculpted_rosse_meridians_v1|dt_parent_fav008_home700 | 1 | 4.199 | 1.58 | 4.215 | 1.58 | - | - | 1.58 |
| osse_rollback|favP1s | 1 | 4.561 | - | 4.541 | - | - | - | - |
| osse_rollback|favL1 | 1 | 4.651 | - | 4.643 | - | - | - | - |
| osse_rollback|favk | 3 | 4.797 | - | 4.799 | - | - | - | - |
| osse_rollback|favSCs | 1 | 4.851 | - | 4.830 | - | - | - | - |
| osse_rollback|fav8 | 80 | 4.837 | - | 4.839 | - | - | - | - |
| osse_rollback|gpu8_crowe | 4 | 4.880 | - | 4.848 | - | - | - | - |
| osse_rollback|cd11c | 50 | 4.995 | - | 5.000 | - | - | - | - |
| osse_rollback|cd11 | 18 | 5.291 | - | 5.294 | - | - | - | - |
| osse_rollback|favSW | 30 | 6.147 | 1.43 | 6.102 | 1.43 | - | - | 1.35 |
| osse_rollback|favSWs | 4 | 6.457 | 1.39 | 6.423 | 1.39 | - | - | 1.39 |
| directional_throat_v2|dt_A2_v2 | 169 | 6.846 | 1.03 | 6.942 | 1.03 | 7.16 | 7.26 | 1.03 |
| directional_throat_v3|calib_v3 | 1 | 6.875 | 1.03 | 6.971 | 1.03 | 7.19 | 7.29 | 1.03 |
| klangfilm_lame_hv_core|cd11c | 50 | 6.997 | - | 7.053 | - | - | - | - |
| directional_throat_v1|dt_A_honly_diag | 58 | 6.967 | 1.03 | 7.060 | 1.03 | 7.28 | 7.38 | 1.03 |
| klangfilm_lame_hv_core|cd11 | 32 | 7.135 | - | 7.181 | - | - | - | - |
| directional_throat_v1|dt_A_honly | 349 | 7.324 | 1.03 | 7.418 | 1.03 | 7.64 | 7.73 | 1.03 |
| directional_throat_v4|dt_A4_e6 | 181 | 7.404 | 1.03 | 7.491 | 1.03 | 7.72 | 7.81 | 1.03 |
| directional_throat_v4|calib_v4 | 4 | 7.583 | 1.03 | 7.674 | 1.03 | 7.90 | 7.99 | 1.03 |
| FREEFORM|cd11 | 61 | 7.707 | 1.42 | 7.777 | 1.42 | - | - | 1.32 |
| directional_throat_v5|dt_A5_e6 | 3 | 7.765 | 1.03 | 7.870 | 1.03 | 8.08 | 8.19 | 1.03 |
| directional_parent_v1|dt_parent_E6 | 1 | 7.804 | 1.03 | 7.897 | 1.03 | 8.12 | 8.21 | 1.03 |
| directional_throat_v4|dt_A4_bld_l4b | 33 | 10.394 | 0.98 | 10.570 | 0.98 | 10.39 | 10.57 | 0.98 |
| directional_parent_v1|dt_parent_bld_l4b | 1 | 11.176 | 0.98 | 11.367 | 0.98 | 11.18 | 11.37 | 0.98 |
| directional_throat_v4|dt_A4_bld_l3 | 31 | 13.147 | 0.97 | 13.360 | 0.97 | 13.15 | 13.36 | 0.97 |
| directional_parent_v1|dt_parent_bld_l3 | 1 | 14.024 | 0.97 | 14.252 | 0.97 | 14.02 | 14.25 | 0.97 |

## Term contributions of selected designs (A | B); terms are the brief's normalized term values

### ec561c920d47 home_ext_throat_v11_open (OSSE) 708x475x408 mm u 1.77
J_ac A 3.097 | B 3.143; size cost 236.74; J_total A 239.84 | B 239.88; V onset (in corridor to 8k) A 3311; V bw @1.2k 57; H waist 62; V pinch/rebound -7 deg; lfp50 461 Hz
| term | cov_profile | load | flat | flat_cv | rip | dislope | di_roughness | cd_lw | cd_di_std | cd_nacc | offaxis_smooth |
|---|---|---|---|---|---|---|---|---|---|---|---|
| A | 0.000 | 0.000 | 0.548 | 0.475 | 0.295 | 0.037 | 0.415 | 0.465 | 0.392 | 0.455 | 0.879 |
| B | 0.018 | 0.000 | 0.548 | 0.475 | 0.352 | 0.037 | 0.415 | 0.465 | 0.392 | 0.455 | 0.879 |

### 5987a94e99c0 r3_fav (osse_rollback) -x-x- mm u -
J_ac A 3.308 | B 3.323; size cost -; J_total A - | B -; V onset (in corridor to 8k) A -; V bw @1.2k 61; H waist 61; V pinch/rebound -6 deg; lfp50 760 Hz
| term | cov_profile | load | flat | flat_cv | rip | dislope | di_roughness | cd_lw | cd_di_std | cd_nacc | offaxis_smooth |
|---|---|---|---|---|---|---|---|---|---|---|---|
| A | 0.000 | 1.011 | 0.535 | 0.506 | 0.260 | 0.094 | 0.149 | 0.304 | 0.283 | 0.334 | 0.607 |
| B | 0.002 | 1.011 | 0.535 | 0.506 | 0.286 | 0.094 | 0.149 | 0.304 | 0.283 | 0.334 | 0.607 |

### e85cdd7c61f6 cd11c__ext_throat_hvlaw (OSSE) 579x411x353 mm u 1.45
J_ac A 3.290 | B 3.324; size cost 79.83; J_total A 83.12 | B 83.15; V onset (in corridor to 8k) A 3756; V bw @1.2k 62; H waist 62; V pinch/rebound 6 deg; lfp50 506 Hz
| term | cov_profile | load | flat | flat_cv | rip | dislope | di_roughness | cd_lw | cd_di_std | cd_nacc | offaxis_smooth |
|---|---|---|---|---|---|---|---|---|---|---|---|
| A | 0.000 | 0.000 | 0.635 | 0.689 | 0.251 | 0.115 | 0.604 | 0.487 | 0.613 | 0.489 | 0.585 |
| B | 0.007 | 0.000 | 0.635 | 0.689 | 0.303 | 0.115 | 0.604 | 0.487 | 0.613 | 0.489 | 0.585 |

### 606abb301970 r3_v11_fold (OSSE) 522x445x423 mm u 1.69
J_ac A 3.429 | B 3.454; size cost 191.92; J_total A 195.35 | B 195.37; V onset (in corridor to 8k) A -; V bw @1.2k 54; H waist 62; V pinch/rebound 2 deg; lfp50 467 Hz
| term | cov_profile | load | flat | flat_cv | rip | dislope | di_roughness | cd_lw | cd_di_std | cd_nacc | offaxis_smooth |
|---|---|---|---|---|---|---|---|---|---|---|---|
| A | 0.213 | 0.000 | 0.179 | 0.121 | 0.236 | 0.526 | 0.414 | 0.359 | 0.666 | 0.438 | 1.112 |
| B | 0.213 | 0.000 | 0.179 | 0.121 | 0.286 | 0.526 | 0.414 | 0.359 | 0.666 | 0.438 | 1.112 |

### 6d9e8c874827 home_fold_a_v11_port (OSSE) 512x426x362 mm u 1.45
J_ac A 3.471 | B 3.503; size cost 80.46; J_total A 83.93 | B 83.96; V onset (in corridor to 8k) A 2919; V bw @1.2k 59; H waist 59; V pinch/rebound -2 deg; lfp50 528 Hz
| term | cov_profile | load | flat | flat_cv | rip | dislope | di_roughness | cd_lw | cd_di_std | cd_nacc | offaxis_smooth |
|---|---|---|---|---|---|---|---|---|---|---|---|
| A | 0.017 | 0.000 | 0.326 | 0.100 | 0.240 | 0.139 | 0.534 | 0.365 | 0.561 | 0.464 | 1.468 |
| B | 0.017 | 0.000 | 0.326 | 0.100 | 0.302 | 0.139 | 0.534 | 0.365 | 0.561 | 0.464 | 1.468 |

### 57eb6cacd3dd home_morph_v11_port (OSSE) 579x425x400 mm u 1.60
J_ac A 3.429 | B 3.508; size cost 144.41; J_total A 147.84 | B 147.91; V onset (in corridor to 8k) A -; V bw @1.2k 59; H waist 61; V pinch/rebound -7 deg; lfp50 531 Hz
| term | cov_profile | load | flat | flat_cv | rip | dislope | di_roughness | cd_lw | cd_di_std | cd_nacc | offaxis_smooth |
|---|---|---|---|---|---|---|---|---|---|---|---|
| A | 0.063 | 0.000 | 0.221 | 0.039 | 0.275 | 0.468 | 0.429 | 0.215 | 0.668 | 0.492 | 1.458 |
| B | 0.115 | 0.000 | 0.221 | 0.039 | 0.327 | 0.468 | 0.429 | 0.215 | 0.668 | 0.492 | 1.458 |

### 07632a4e162b home_core_petal_v11_open (OSSE) 686x515x404 mm u 1.71
J_ac A 3.769 | B 3.795; size cost 204.47; J_total A 208.24 | B 208.26; V onset (in corridor to 8k) A -; V bw @1.2k 56; H waist 60; V pinch/rebound -6 deg; lfp50 540 Hz
| term | cov_profile | load | flat | flat_cv | rip | dislope | di_roughness | cd_lw | cd_di_std | cd_nacc | offaxis_smooth |
|---|---|---|---|---|---|---|---|---|---|---|---|
| A | 0.027 | 0.013 | 0.328 | 0.210 | 0.290 | 0.529 | 0.412 | 0.268 | 0.678 | 0.288 | 1.718 |
| B | 0.030 | 0.013 | 0.328 | 0.210 | 0.336 | 0.529 | 0.412 | 0.268 | 0.678 | 0.288 | 1.718 |

### 6ff2d4a3bef0 cd11__ext_throat_hvlaw (OSSE) 586x403x378 mm u 1.51
J_ac A 3.801 | B 3.831; size cost 105.30; J_total A 109.10 | B 109.13; V onset (in corridor to 8k) A 3756; V bw @1.2k 61; H waist 59; V pinch/rebound 6 deg; lfp50 456 Hz
| term | cov_profile | load | flat | flat_cv | rip | dislope | di_roughness | cd_lw | cd_di_std | cd_nacc | offaxis_smooth |
|---|---|---|---|---|---|---|---|---|---|---|---|
| A | 0.004 | 0.000 | 0.719 | 0.753 | 0.251 | 0.093 | 0.579 | 0.616 | 0.601 | 0.583 | 0.788 |
| B | 0.009 | 0.000 | 0.719 | 0.753 | 0.301 | 0.093 | 0.579 | 0.616 | 0.601 | 0.583 | 0.788 |

### cd7a1a1617d7 dt_A2_v2_s21 (directional_throat_v2) 411x292x209 mm u 1.03
J_ac A 6.846 | B 6.942; size cost 0.32; J_total A 7.16 | B 7.26; V onset (in corridor to 8k) A -; V bw @1.2k 94; H waist 81; V pinch/rebound -14 deg; lfp50 834 Hz
| term | cov_profile | load | flat | flat_cv | rip | dislope | di_roughness | cd_lw | cd_di_std | cd_nacc | offaxis_smooth |
|---|---|---|---|---|---|---|---|---|---|---|---|
| A | 0.003 | 0.794 | 0.983 | 0.919 | 0.146 | 3.432 | 0.576 | 0.225 | 1.672 | 1.162 | 0.557 |
| B | 0.081 | 0.794 | 0.983 | 0.919 | 0.183 | 3.432 | 0.576 | 0.225 | 1.672 | 1.162 | 0.557 |

### 9db1611ca54d dt_A2_v2_s21 (directional_throat_v2) 411x292x209 mm u 1.03
J_ac A 6.850 | B 6.946; size cost 0.32; J_total A 7.17 | B 7.26; V onset (in corridor to 8k) A -; V bw @1.2k 94; H waist 81; V pinch/rebound -14 deg; lfp50 834 Hz
| term | cov_profile | load | flat | flat_cv | rip | dislope | di_roughness | cd_lw | cd_di_std | cd_nacc | offaxis_smooth |
|---|---|---|---|---|---|---|---|---|---|---|---|
| A | 0.003 | 0.804 | 0.997 | 0.954 | 0.146 | 3.363 | 0.592 | 0.227 | 1.661 | 1.162 | 0.560 |
| B | 0.081 | 0.804 | 0.997 | 0.954 | 0.183 | 3.363 | 0.592 | 0.227 | 1.661 | 1.162 | 0.560 |

### e19165b81eb8 dt_A2_v2_s21 (directional_throat_v2) 411x292x209 mm u 1.03
J_ac A 6.851 | B 6.947; size cost 0.32; J_total A 7.17 | B 7.26; V onset (in corridor to 8k) A -; V bw @1.2k 94; H waist 81; V pinch/rebound -14 deg; lfp50 836 Hz
| term | cov_profile | load | flat | flat_cv | rip | dislope | di_roughness | cd_lw | cd_di_std | cd_nacc | offaxis_smooth |
|---|---|---|---|---|---|---|---|---|---|---|---|
| A | 0.003 | 0.805 | 0.985 | 0.905 | 0.145 | 3.484 | 0.573 | 0.218 | 1.687 | 1.138 | 0.550 |
| B | 0.081 | 0.805 | 0.985 | 0.905 | 0.181 | 3.484 | 0.573 | 0.218 | 1.687 | 1.138 | 0.550 |

