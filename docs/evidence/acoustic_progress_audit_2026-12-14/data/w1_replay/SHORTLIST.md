# Rev 6.2 seed shortlist - W1 replay and speaker-use ranking

Official replay: `measure_home` / `HOME_POLICY_V1` (profile `816cb3e56efdf5dd`) on the raw
`spl_h_db`/`spl_v_db` cuts. Eligibility = W1 valid + H mean 75-85 + V mean 45-55.
Rank = worst-plane RMS (steadiness first, owner constant-angle rule), then lower outer
height, then loading. Loading = Re(z) min over 700-900 Hz and at 900 Hz (rho*c units).
`pick` is root_best (one per typology+brief lineage), pinned (named S1/Home seed), or
diversity_2nd/extra (the verify pool has fewer than 24 eligible roots, so extra picks are
labelled rather than silently added). J is the stored acoustic objective of the row.
Gate tier: home_gate <=3.0 deg, compact_gate <=4.0 deg (<=355.6 mm wide), above_gate otherwise.

Discovered 455 designs; W1 valid 451; eligible 52 (incomplete identity 15); deduped 37; roots 10; shortlisted 37; replay mismatches 0; no-response 1; shortlisted rows failing recipe replay parity 0.

| # | design | pick | tier | replay | typology | H mean/rms | V mean/rms | worst | W x H x D mm | Re z 700-900 min / at 900 | J | run |
|---|---|---|---|---|---|---|---|---|---|---|---|---|
| 1 | `e914a2d42736` | root_best | home_gate | ok | sculpted_rosse_dir_v2p | 76.4/1.79 | 50.3/1.70 | 1.791 | 466 x 311 x 286 | 0.638 / 0.876 | 0.5895967549759342 | `20261211T144842Z-screen-f95f7c` |
| 2 | `0e53d881a4a2` | diversity_extra | home_gate | ok | sculpted_rosse_dir_v2p | 76.5/1.82 | 51.0/1.72 | 1.824 | 466 x 311 x 280 | 0.609 / 0.849 | 0.5996828621555279 | `20261211T144842Z-screen-f95f7c` |
| 3 | `ad0f100fd1c8` | diversity_2nd | home_gate | ok | sculpted_rosse_dir_v2p | 77.4/1.83 | 50.4/1.80 | 1.832 | 466 x 310 x 280 | 0.615 / 0.857 | 0.607865301419684 | `20261211T144842Z-screen-f95f7c` |
| 4 | `2ce83d8cfd0d` | diversity_extra | home_gate | ok | sculpted_rosse_dir_v2p | 76.8/1.84 | 50.2/1.77 | 1.842 | 463 x 312 x 283 | 0.627 / 0.868 | 0.607792240570025 | `20261211T144842Z-screen-f95f7c` |
| 5 | `4086770a3c43` | diversity_extra | home_gate | ok | sculpted_rosse_dir_v2p | 76.8/1.87 | 50.8/1.89 | 1.891 | 457 x 314 x 279 | 0.452 / 0.837 | 0.6288988680390233 | `20261211T144842Z-screen-f95f7c` |
| 6 | `5f97d52b0b2d` | diversity_2nd | home_gate | ok | sculpted_rosse_dir_v2p | 77.6/1.86 | 51.1/1.90 | 1.903 | 457 x 310 x 273 | 0.432 / 0.812 | 0.6307800289409755 | `20261211T144842Z-screen-f95f7c` |
| 7 | `7b8c0a55d1f3` | diversity_2nd | home_gate | ok | sculpted_rosse_dir_v2p | 76.7/1.91 | 50.3/1.91 | 1.912 | 454 x 311 x 279 | 0.466 / 0.868 | 0.6372195444700733 | `20261211T144842Z-screen-f95f7c` |
| 8 | `4c5a95f9d130` | diversity_extra | home_gate | ok | sculpted_rosse_dir_v2p | 77.6/1.88 | 50.4/1.98 | 1.982 | 459 x 310 x 278 | 0.457 / 0.851 | 0.6519804607582966 | `20261211T144842Z-screen-f95f7c` |
| 9 | `04d3561b8b20` | root_best | home_gate | ok | sculpted_rosse_dir_v2p | 77.5/1.77 | 50.8/2.14 | 2.143 | 479 x 317 x 275 | 0.624 / 0.859 | 2.0026190772373136 | `20261210T081511Z-screen-cb8e6f` |
| 10 | `d18619ed243c` | root_best | home_gate | ok | sculpted_rosse_dir_v2p | 76.7/2.20 | 52.7/2.38 | 2.376 | 420 x 323 x 267 | 0.398 / 0.737 | 0.7773610020689758 | `20261211T022459Z-screen-c0ec91` |
| 11 | `d4f1f08cb472` | diversity_extra | home_gate | ok | sculpted_rosse_dir_v2p | 75.1/2.36 | 52.8/2.39 | 2.394 | 417 x 322 x 266 | 0.416 / 0.769 | 0.7954009693418497 | `20261211T022459Z-screen-c0ec91` |
| 12 | `89fa2e9d3956` | diversity_extra | home_gate | ok | sculpted_rosse_dir_v2p | 76.1/2.21 | 51.7/2.41 | 2.405 | 420 x 324 x 272 | 0.417 / 0.774 | 0.786185842538066 | `20261211T022459Z-screen-c0ec91` |
| 13 | `030bffb7f041` | root_best | home_gate | ok | sculpted_rosse_dir_v2p | 77.6/2.38 | 51.6/2.50 | 2.498 | 419 x 337 x 280 | 0.409 / 0.745 | 2.099161059119959 | `20261211T011003Z-screen-24eb2d` |
| 14 | `31fa70323106` | root_best | home_gate | ok | sculpted_rosse_dir_v2p | 77.3/2.17 | 52.5/2.50 | 2.499 | 419 x 337 x 276 | 0.408 / 0.740 | 0.8064659010977797 | `20261211T003653Z-screen-b5551e` |
| 15 | `c0c68e441525` | diversity_2nd | home_gate | ok | sculpted_rosse_dir_v2p | 76.4/2.50 | 50.2/2.51 | 2.508 | 419 x 314 x 278 | 0.463 / 0.867 | 1.8415529220887343 | `20261211T011003Z-screen-24eb2d` |
| 16 | `080becb5ae93` | diversity_2nd | home_gate | ok | sculpted_rosse_dir_v2p | 79.7/2.54 | 51.0/2.33 | 2.541 | 416 x 311 x 265 | 0.379 / 0.721 | 2.0528118102473187 | `20261211T011003Z-screen-24eb2d` |
| 17 | `caa48f47787e` | diversity_2nd | home_gate | ok | sculpted_rosse_dir_v2p | 76.8/2.39 | 50.8/2.57 | 2.574 | 420 x 330 x 291 | 0.427 / 0.784 | 0.8430065296346518 | `20261211T003653Z-screen-b5551e` |
| 18 | `0c6f6da4ab7c` | diversity_2nd | home_gate | ok | sculpted_rosse_dir_v2p | 76.9/2.36 | 51.5/2.59 | 2.594 | 420 x 322 x 279 | 0.400 / 0.747 | 0.845767817243756 | `20261211T003653Z-screen-b5551e` |
| 19 | `d5f665f17c37` | root_best | home_gate | ok | sculpted_rosse_dir_v2p | 76.7/2.61 | 52.5/2.42 | 2.607 | 415 x 342 x 286 | 0.437 / 0.785 | 2.4339375479415573 | `20261209T204746Z-screen-fad467` |
| 20 | `6c4a4467526a` | diversity_2nd | home_gate | ok | sculpted_rosse_dir_v2p | 76.8/2.70 | 51.6/2.40 | 2.700 | 411 x 345 x 293 | 0.453 / 0.808 | 2.3383799802726775 | `20261209T204746Z-screen-fad467` |
| 21 | `6d7363df342c` | diversity_extra | home_gate | ok | sculpted_rosse_dir_v2p | 76.6/2.22 | 52.1/2.74 | 2.736 | 420 x 318 x 263 | 0.420 / 0.781 | 1.852233711444374 | `20261211T011003Z-screen-24eb2d` |
| 22 | `f9e06f122c15` | root_best | home_gate | ok | sculpted_rosse_dir_v2p | 77.8/2.77 | 54.3/2.73 | 2.773 | 400 x 324 x 255 | 0.380 / 0.680 | 0.9209245026288624 | `20261211T015220Z-screen-0b19f9` |
| 23 | `79f7e0898c77` | diversity_extra | home_gate | ok | sculpted_rosse_dir_v2p | 77.9/2.81 | 54.6/2.80 | 2.807 | 398 x 330 x 253 | 0.375 / 0.664 | 0.935303575733565 | `20261211T015220Z-screen-0b19f9` |
| 24 | `355451e99708` | diversity_extra | home_gate | ok | sculpted_rosse_dir_v2p | 76.5/2.82 | 53.2/2.65 | 2.820 | 400 x 326 x 260 | 0.397 / 0.720 | 0.9261940539355074 | `20261211T015220Z-screen-0b19f9` |
| 25 | `571b328c6c2a` | diversity_2nd | home_gate | ok | sculpted_rosse_dir_v2p | 77.9/2.64 | 52.2/2.87 | 2.871 | 399 x 323 x 265 | 0.390 / 0.709 | 0.9382366644245188 | `20261211T015220Z-screen-0b19f9` |
| 26 | `b8d8b35a4016` | root_best | home_gate | ok | sculpted_rosse_dir_v2p | 77.6/2.87 | 54.7/2.72 | 2.873 | 415 x 348 x 276 | 0.394 / 0.706 | 3.037618730951504 | `20261210T110453Z-screen-4b1fea` |
| 27 | `9afacca84b7f` | diversity_extra | home_gate | ok | sculpted_rosse_dir_v2p | 78.3/2.88 | 51.8/2.22 | 2.878 | 410 x 323 x 280 | 0.401 / 0.743 | 2.424187202994122 | `20261209T204746Z-screen-fad467` |
| 28 | `a46ad85a9331` | diversity_2nd | home_gate | ok | sculpted_rosse_dir_v2p | 77.1/2.89 | 52.2/2.33 | 2.887 | 405 x 335 x 277 | 0.432 / 0.785 | 2.236592701162577 | `20261209T204746Z-screen-fad467` |
| 29 | `296434a0914f` | diversity_2nd | home_gate | ok | sculpted_rosse_dir_v2p | 77.6/2.60 | 54.0/2.89 | 2.889 | 419 x 338 x 264 | 0.411 / 0.735 | 2.547766279079907 | `20261210T110453Z-screen-4b1fea` |
| 30 | `df265ab25fb6` | diversity_2nd | home_gate | ok | sculpted_rosse_dir_v2p | 77.4/2.24 | 51.0/2.90 | 2.897 | 412 x 325 x 274 | 0.413 / 0.763 | 0.9145813886111827 | `20261211T003653Z-screen-b5551e` |
| 31 | `748aceaacb7c` | diversity_2nd | above_gate | ok | sculpted_rosse_dir_v2p | 75.3/3.02 | 51.3/2.53 | 3.021 | 400 x 343 x 289 | 0.474 / 0.844 | 2.2953651824983536 | `20261209T204746Z-screen-fad467` |
| 32 | `b6fdb43a81ee` | diversity_2nd | above_gate | ok | sculpted_rosse_dir_v2p | 77.4/3.06 | 53.8/2.51 | 3.063 | 410 x 338 x 262 | 0.422 / 0.759 | 2.4284400491358316 | `20261209T204746Z-screen-fad467` |
| 33 | `e0b5502dfdd8` | diversity_extra | above_gate | ok | sculpted_rosse_dir_v2p | 77.6/3.09 | 54.2/2.69 | 3.095 | 405 x 334 x 256 | 0.407 / 0.730 | 2.486992562398668 | `20261209T204746Z-screen-fad467` |
| 34 | `c020cc62e878` | diversity_extra | above_gate | ok | sculpted_rosse_dir_v2p | 80.7/2.82 | 54.0/3.15 | 3.148 | 415 x 340 x 267 | 0.383 / 0.679 | 2.99682608243796 | `20261210T110453Z-screen-4b1fea` |
| 35 | `b8675f98dee6` | root_best | above_gate | ok | sculpted_rosse_dir_v2p | 79.6/4.21 | 54.7/4.01 | 4.214 | 348 x 344 x 253 | 0.370 / 0.605 | 1.4274206032835421 | `20261212T033943Z-screen-e1d1be` |
| 36 | `0bd4e9795ca3` | diversity_extra | above_gate | ok | sculpted_rosse_dir_v2p | 79.6/4.24 | 54.6/4.17 | 4.237 | 347 x 346 x 253 | 0.374 / 0.611 | 1.4277832807882385 | `20261212T033943Z-screen-e1d1be` |
| 37 | `284dd1a741e9` | root_best | above_gate | ok | sculpted_rosse_dir_v2 | 77.8/5.02 | 54.4/4.64 | 5.022 | 346 x 279 x 213 | 0.388 / 0.523 | 1.6485613896725229 | `20261212T060645Z-screen-54599b` |
