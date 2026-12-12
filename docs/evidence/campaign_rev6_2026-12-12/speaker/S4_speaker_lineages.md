# S4 — speaker lineage configs (Rev 6.2 §7.2): spec for A to land

Status: **spec only, not landed.** `examples/typologies/campaign_rev6_2026-12-12/**` is Lane B's write
area and only A lands queue work, so this file states the exact deltas; A/B instantiate them.

Prerequisite: S3 (`search/speaker_fitness.py`) is green on CPU (16 tests) and its dispatch line is in
`search/evaluate.py`. The in-loop installed solve is **not yet GPU-measured** (S1 item (c) is waiting on a
slot), so "seconds per candidate" and the half-model error bar are still NOT TESTED.

## What every speaker config changes, relative to its horn feeder

Take the matching feeder config and change exactly three things:

1. `search.fitness: speaker_v1` (was `home_w1_v1`). Opt-in research fitness, not an objective version.
   `J_v11` and `F` stay in `terms`; never rank `speaker_v1` against `J` or `F`.
2. Height bounds free within the plan's range: **250–340 mm** Home, **250–355 mm** Compact (§7.2).
   Every other horn knob and bound is copied from that feeder unchanged.
3. `search.budget: 60` for the first segment (§7.2), then 100 per continuation segment.

Cabinet and woofer come from the engine, not the YAML: `HORNLAB_SPEAKER_BOX=12in` (12PR300) or
`10in` (10PR320) in the job environment, because the `search` block is a validated dataclass and a new
key is a contract amendment, not a code change. Nothing else in the config selects the box.

## The four lineages and their parent decision

| ID | Feeder to copy | Box | Parent | Status of the parent decision |
|---|---|---|---|---|
| SPK-12H | `hl2_child_7b8c.yaml` | 12in | `7b8c0a55d1f3` | **keep.** Plan's default parent; S2 puts it 3rd of the four campaign horns |
| SPK-12L | `hl3_child_0523.yaml` | 12in | `0523bad3409d` | **keep.** The 800 Hz loading-rich route; S2 puts it 4th (2.733) |
| SPK-12C | the best CL feeder that solves | 12in | best compact horn | **blocked on CL-1..3** — no compact horn has a speaker score yet |
| SPK-10C | same compact parent | 10in | best compact horn | **blocked on CL-1..3** |

Parent challenge, recorded but **not acted on**: on the installed score the four campaign horns rank
`5f97d52b0b2d` 2.510 < `4086770a3c43` 2.606 < `7b8c0a55d1f3` 2.621 < `0523bad3409d` 2.733. The gap
that would justify switching SPK-12H to `5f97` is **0.111 L_spk**, and §9 requires a "better speaker"
claim to beat the *measured* error. The half-model error is unmeasured (S1 (c) pending), so the parent
does not move on 0.111. Revisit after the S1 accuracy numbers; switching is a one-line `seed_policy`
change, so nothing is lost by waiting.

## Two open items that are not mine to decide

- **Size policy.** The feeders carry `size_policy: report_only`. Size also enters through `F`
  (`fit_size` inside `home_w1_fitness`), so a speaker config that changes the size policy changes κ·F's
  meaning. A/B must pick one policy for Queue 2 and run
  `python -m hornlab_search.search.campaign_size_policy --config <path>` on the resolved config.
- **Delay nominal.** §3.2's "+-0.25 ms" has no defined nominal and the S2 probe shows 4/6 optima outside
  it (penalty up to +0.50 L_spk, larger than the runner-up gap). Any speaker number produced today is a
  zero-nominal number. If A adopts a nominal, every speaker run must be re-baselined before its
  "better speaker" claim is made; do not mix zero-nominal and nominal runs in one comparison.

## Continuation rule (§8.3)

Continue a lineage while its best `speaker_v1` improves over the last two segments by more than the
measured half-model error, or it finds a clearly different speaker that passes the promotion gate
(both angle windows valid, worst-plane wobble <= 3.0 deg Home / 4.0 deg Compact, full-model installed
check). Otherwise stop it and give its hours to the best lineage.
