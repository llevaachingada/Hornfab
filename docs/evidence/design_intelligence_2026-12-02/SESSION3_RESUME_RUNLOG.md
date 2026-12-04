# Session 3 resumed terminal evidence

## session3_resume_full_targeted.log
~~~text
........................................................................ [ 15%]
........................................................................ [ 31%]
........................................................................ [ 46%]
........................................................................ [ 62%]
........................................................................ [ 78%]
........................................................................ [ 93%]
............................                                             [100%]
============================== warnings summary ===============================
tests/test_geometry_sensitivity.py::test_analyze_space_labels_and_effective_dimension
tests/test_geometry_sensitivity.py::test_space_card_and_proposal_round_trip
  C:\Users\hunte\Hrns\hornlab-search\hornlab_search\geometry\sensitivity.py:226: UserWarning: The balance properties of Sobol' points require n to be a power of 2.
    pts += list(qmc.Sobol(k, seed=seed).random(n))

-- Docs: https://docs.pytest.org/en/stable/how-to/capture-warnings.html
~~~

## session3_resume_close_gui.log
~~~text
........................................................................ [ 74%]
.........................                                                [100%]
~~~

## session3_resume_query_parity.log
~~~text
query equal excluding measured latency_ms True latency_ms [46.7, 44.6] manifest raw HTTP serialization equal True
~~~

## session3_resume_query_ab.log
~~~text
baseline=9a464d87:gui/server.py; current=working-tree; identical imported Explorer implementation; direct dispatcher, not network HTTP
manifest c7c69d40f4abf296ce0855899c2907d4359b72bd4eecc1bbfa3ac8271f7be915 c7c69d40f4abf296ce0855899c2907d4359b72bd4eecc1bbfa3ac8271f7be915 equal True
before result 66cb5161e41fefccbfcb09870b0e048ac93477896638c77ec65d7d5dad11cac9
after result 2d835a7daa6545ab86eb9e937efa9a2e5d3072feefbee925d91044729b63cf78
{"before": {"p50_ms": 51.052000002528075, "p95_ms": 100.1929000049131, "samples_ms": [43.84129999380093, 40.56370000762399, 45.41419999441132, 46.39970000425819, 44.679799990262836, 45.50980000931304, 45.729799996479414, 47.032900009071454, 55.071099995984696, 40.878300002077594, 43.838499987032264, 101.27319999446627, 99.70310000062454, 98.64529999322258, 95.65000000293367, 98.61479999381118, 97.33209999103565, 96.10790001170244, 97.8084999951534, 100.1929000049131]}, "after": {"p50_ms": 48.39635000098497, "p95_ms": 101.7474999971455, "samples_ms": [41.625700003351085, 44.014099999913014, 49.39109999395441, 46.977799996966496, 45.436200001859106, 47.096700000111014, 47.40160000801552, 46.34349999832921, 46.01599999296013, 40.668599991477095, 45.19669999717735, 67.93710000056308, 101.59970000677276, 106.69760000018869, 96.84500000730623, 98.31040000426583, 96.47050000785384, 96.15439998742659, 98.9382999978261, 101.7474999971455]}, "regression_pct": 1.5516069423643364, "manifest_byte_equal": true, "method": "paired in-process direct dispatch, same pinned archive, serialized JSON equality; no network timing"}
~~~

## session3_resume_route_perf.log
~~~text
{"pilot": 3, "route": "improve", "phase": "warm", "rep": 1, "status": 200, "ms": 4091.305, "error": null}
{"pilot": 3, "route": "precedents", "phase": "warm", "rep": 1, "status": 200, "ms": 4262.25, "error": null}
{"pilot": 3, "route": "plan", "phase": "warm", "rep": 1, "status": 200, "ms": 4714.08, "error": null}
{"pilot": 3, "route": "history", "phase": "warm", "rep": 2, "status": 200, "ms": 136.144, "error": null}
{"pilot": 3, "route": "improve", "phase": "warm", "rep": 2, "status": 200, "ms": 4487.948, "error": null}
{"pilot": 3, "route": "precedents", "phase": "warm", "rep": 2, "status": 200, "ms": 4397.424, "error": null}
{"pilot": 3, "route": "plan", "phase": "warm", "rep": 2, "status": 200, "ms": 4257.015, "error": null}
{"pilot": 3, "route": "history", "phase": "warm", "rep": 3, "status": 200, "ms": 138.192, "error": null}
{"pilot": 3, "route": "improve", "phase": "warm", "rep": 3, "status": 200, "ms": 4101.272, "error": null}
{"pilot": 3, "route": "precedents", "phase": "warm", "rep": 3, "status": 200, "ms": 4043.272, "error": null}
{"pilot": 3, "route": "plan", "phase": "warm", "rep": 3, "status": 200, "ms": 4114.895, "error": null}
{"pilot": 3, "route": "history", "phase": "warm", "rep": 4, "status": 200, "ms": 133.181, "error": null}
{"pilot": 3, "route": "improve", "phase": "warm", "rep": 4, "status": 200, "ms": 4254.877, "error": null}
{"pilot": 3, "route": "precedents", "phase": "warm", "rep": 4, "status": 200, "ms": 4205.032, "error": null}
{"pilot": 3, "route": "plan", "phase": "warm", "rep": 4, "status": 200, "ms": 4085.113, "error": null}
{"pilot": 3, "route": "history", "phase": "warm", "rep": 5, "status": 200, "ms": 173.727, "error": null}
{"pilot": 3, "route": "improve", "phase": "warm", "rep": 5, "status": 200, "ms": 4203.611, "error": null}
{"pilot": 3, "route": "precedents", "phase": "warm", "rep": 5, "status": 200, "ms": 2018.12, "error": null}
{"pilot": 3, "route": "plan", "phase": "warm", "rep": 5, "status": 200, "ms": 2529.862, "error": null}
{"history": {"cold_ms": [131.441, 89.467, 99.291], "warm_n": 20, "warm_p50_ms": 135.101, "warm_p95_ms": 156.984, "budgets_ms": [2000, 500], "pass": true}, "improve": {"cold_ms": [4940.325, 6705.497, 4437.72], "warm_n": 20, "warm_p50_ms": 4273.342500000001, "warm_p95_ms": 6884.695, "budgets_ms": [3000, 1000], "pass": false}, "precedents": {"cold_ms": [4405.303, 7358.353, 4386.24], "warm_n": 20, "warm_p50_ms": 4485.2685, "warm_p95_ms": 7139.313, "budgets_ms": [4000, 1500], "pass": false}, "plan": {"cold_ms": [4443.948, 7612.508, 4220.213], "warm_n": 20, "warm_p50_ms": 4436.308, "warm_p95_ms": 6859.205, "budgets_ms": [5000, 2000], "pass": false}, "method": "actual loopback HTTP handler; 3 isolated processes, one per pilot, first call per route after snapshot load; 20 warm rounds across 3 pilots; no background startup warming beyond snapshot; n/a retained"}
~~~

## session3_resume_authority_build.log
~~~text
      "runs/20261116T161157Z-turbo-0c9805",
      "runs/20261120T185416Z-verify-9d392f",
      "runs/20261120T185520Z-verify-fec2a6",
      "runs/20261120T185832Z-verify-e5de4a",
      "runs/20261124T035657Z-screen-11ff99",
      "runs/20261124T084536Z-screen-2d02b3",
      "runs/20261129T003650Z-sculpt-relief",
      "runs/20261202T015015Z-screen-5edd2c",
      "runs/20261202T015334Z-screen-5ed425",
      "runs/20261202T015710Z-screen-653dc3",
      "runs/20261202T020048Z-screen-a79f2e",
      "runs/20261202T020405Z-screen-6c17ca",
      "runs/20261202T020725Z-screen-e7f3ec",
      "runs/20261202T021042Z-screen-06a76f",
      "runs/ath_reference_2026-12-01/D254_A01_488_shell"
    ]
  },
  "snapshot_content_identity": "9eea76d0b9769b02d471a91d964735d87329b42cc86f97774539b5f6470de81c",
  "wall_s": 96.951
}
~~~

## session3_resume_matrix.log
~~~text
MATRIX {"width":390,"theme":"light","category":13,"tab":"improve","ms":2378,"scroll":390,"charts":[],"errors":[],"ok":true}
MATRIX {"width":390,"theme":"light","category":13,"tab":"history","ms":311,"scroll":390,"charts":[],"errors":[],"ok":true}
MATRIX {"width":390,"theme":"dark","category":1,"tab":"improve","ms":7705,"scroll":390,"charts":[],"errors":[],"ok":true}
MATRIX {"width":390,"theme":"dark","category":1,"tab":"history","ms":318,"scroll":390,"charts":[],"errors":[],"ok":true}
MATRIX {"width":390,"theme":"dark","category":6,"tab":"improve","ms":211,"scroll":390,"charts":[],"errors":[],"ok":true}
MATRIX {"width":390,"theme":"dark","category":6,"tab":"history","ms":203,"scroll":390,"charts":[],"errors":[],"ok":true}
MATRIX {"width":390,"theme":"dark","category":13,"tab":"improve","ms":1874,"scroll":390,"charts":[],"errors":[],"ok":true}
MATRIX {"width":390,"theme":"dark","category":13,"tab":"history","ms":215,"scroll":390,"charts":[],"errors":[],"ok":true}
MATRIX {"width":1440,"theme":"light","category":1,"tab":"improve","ms":8535,"scroll":1440,"charts":[],"errors":[],"ok":true}
MATRIX {"width":1440,"theme":"light","category":1,"tab":"history","ms":212,"scroll":1440,"charts":[],"errors":[],"ok":true}
MATRIX {"width":1440,"theme":"light","category":6,"tab":"improve","ms":200,"scroll":1440,"charts":[],"errors":[],"ok":true}
MATRIX {"width":1440,"theme":"light","category":6,"tab":"history","ms":216,"scroll":1440,"charts":[],"errors":[],"ok":true}
MATRIX {"width":1440,"theme":"light","category":13,"tab":"improve","ms":2371,"scroll":1440,"charts":[],"errors":[],"ok":true}
MATRIX {"width":1440,"theme":"light","category":13,"tab":"history","ms":201,"scroll":1440,"charts":[],"errors":[],"ok":true}
MATRIX {"width":1440,"theme":"dark","category":1,"tab":"improve","ms":7257,"scroll":1440,"charts":[],"errors":[],"ok":true}
MATRIX {"width":1440,"theme":"dark","category":1,"tab":"history","ms":206,"scroll":1440,"charts":[],"errors":[],"ok":true}
MATRIX {"width":1440,"theme":"dark","category":6,"tab":"improve","ms":204,"scroll":1440,"charts":[],"errors":[],"ok":true}
MATRIX {"width":1440,"theme":"dark","category":6,"tab":"history","ms":200,"scroll":1440,"charts":[],"errors":[],"ok":true}
MATRIX {"width":1440,"theme":"dark","category":13,"tab":"improve","ms":1912,"scroll":1440,"charts":[],"errors":[],"ok":true}
MATRIX {"width":1440,"theme":"dark","category":13,"tab":"history","ms":318,"scroll":1440,"charts":[],"errors":[],"ok":true}
~~~
