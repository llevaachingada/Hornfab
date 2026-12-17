# Lane A — A1 HELIOS-style objective guards (CPU audit)

2026-12-11 · read-only over the canonical runs root `C:/Users/hunte/Hrns/hornlab-search/runs`. No GPU, no solve, no write inside any run dir.

## Command (real terminal bytes)

```powershell
& $PY tools/hf/objective_guards.py --runs-root C:\Users\hunte\Hrns\hornlab-search\runs --since 2026-12-09 --out research_runs/hf_speed_2026-12-11/laneA/guards
```

```
objective_guards OK: 180 run(s), 107 with a dominant term, 17 with a scored regression, 153 not assessable -> research_runs/hf_speed_2026-12-11/laneA/guards
```

## Rules and caveats [measured]

- Dominant term: any additive term share > 40% of the generation-best fitness. Scored regression: a term worse by > 10% between the first and last *populated* generation best rows.
- Generation grouping is a deterministic row block (`n // popsize`) because `search.ndjson` stores no per-row generation boundary; the basis is recorded per run (`config.search.popsize` -> strict last-generation length -> 1). Empty (no scorable row) generations are skipped explicitly and listed in the JSON/Markdown, never scored.
- `not_assessable` is almost entirely single-row verify runs and short arms with < 2 populated generations; their per-generation dominant shares are still measured when one generation exists.
- A1-only fitness rows legitimately show both `A1_worst` and `A1_sym` above 40 % by construction (41–50 % each); the tool reports both.

## Runs included: 180 (skipped: 1398)

| run | started | rows | gens | populated | model | dominant terms | scored regression terms | status |
|---|---|---:|---:|---:|---|---|---|---|
| `20261209T031550Z-screen-fd61c9` | 2026-12-09T03:16:20Z | 100 | 10 | 10 | v11 | constancy | cov_profile | ok |
| `20261209T200205Z-screen-43e8c1` | 2026-12-09T20:02:23Z | 90 | 90 | 90 | v11 | constancy, size_penalty | - | ok |
| `20261209T204746Z-screen-fad467` | 2026-12-09T20:48:05Z | 102 | 12 | 12 | v11 | constancy | cd_di_std, cd_lw | ok |
| `20261209T214122Z-screen-85fc28` | 2026-12-09T21:41:41Z | 30 | 30 | 30 | v11 | constancy, size_penalty | constancy, cov_profile | ok |
| `20261209T215726Z-screen-365927` | 2026-12-09T21:57:44Z | 31 | 31 | 30 | v11 | constancy, size_penalty | constancy, load | ok |
| `20261209T221230Z-screen-042322` | 2026-12-09T22:12:48Z | 65 | 65 | 65 | v11 | constancy, size_penalty | cd_di_std, cd_nacc, flat | ok |
| `20261209T224138Z-screen-b9bc90` | 2026-12-09T22:41:55Z | 35 | 35 | 32 | v11 | constancy | cov_profile, offaxis_smooth | ok |
| `20261209T224740Z-screen-e3f217` | 2026-12-09T22:47:57Z | 68 | 68 | 68 | v11 | constancy | cd_di_std, cd_lw, cd_nacc, flat, offaxis_smooth, rip | ok |
| `20261209T230747Z-screen-cc188d` | 2026-12-09T23:08:06Z | 106 | 12 | 12 | v11 | size_penalty | cov_profile | ok |
| `20261210T031103Z-screen-a40838` | 2026-12-10T03:11:24Z | 30 | 30 | 30 | v11 | constancy | - | ok |
| `20261210T034712Z-screen-b81d1d` | 2026-12-10T03:47:34Z | 30 | 30 | 30 | v11 | constancy | - | ok |
| `20261210T041749Z-screen-89b33a` | 2026-12-10T04:18:26Z | 30 | 3 | 3 | v11 | - | cov_profile | ok |
| `20261210T050931Z-screen-a7d662` | 2026-12-10T05:09:52Z | 112 | 112 | 112 | v11 | constancy, size_penalty | - | ok |
| `20261210T070823Z-screen-daa70b` | 2026-12-10T07:08:43Z | 32 | 32 | 30 | v11 | constancy | offaxis_smooth | ok |
| `20261210T071704Z-verify-cde65f` | 2026-12-10T07:17:18Z | 1 | 1 | 1 | v11 | - | - | not_assessable |
| `20261210T071840Z-verify-b1292e` | 2026-12-10T07:18:54Z | 1 | 1 | 1 | v11 | - | - | not_assessable |
| `20261210T072022Z-verify-dd7591` | 2026-12-10T07:20:36Z | 1 | 1 | 1 | v11 | - | - | not_assessable |
| `20261210T072234Z-screen-a27aaa` | 2026-12-10T07:22:48Z | 1 | 1 | 1 | v11 | - | - | not_assessable |
| `20261210T072505Z-screen-a8a958` | 2026-12-10T07:25:19Z | 1 | 1 | 1 | v11 | - | - | not_assessable |
| `20261210T072740Z-screen-e50629` | 2026-12-10T07:27:54Z | 1 | 1 | 1 | v11 | - | - | not_assessable |
| `20261210T073013Z-screen-b43c36` | 2026-12-10T07:30:27Z | 1 | 1 | 1 | v11 | - | - | not_assessable |
| `20261210T073257Z-screen-4c4e09` | 2026-12-10T07:33:12Z | 1 | 1 | 1 | v11 | constancy | - | not_assessable |
| `20261210T073548Z-screen-02117d` | 2026-12-10T07:36:02Z | 1 | 1 | 1 | v11 | constancy | - | not_assessable |
| `20261210T081511Z-screen-cb8e6f` | 2026-12-10T08:15:29Z | 164 | 164 | 164 | v11 | - | cd_lw, cd_nacc, cov_profile, rip | ok |
| `20261210T110453Z-screen-4b1fea` | 2026-12-10T11:05:11Z | 139 | 139 | 139 | v11 | constancy, size_penalty | cd_lw, rip | ok |
| `20261210T133758Z-screen-b98929` | 2026-12-10T13:38:13Z | 1 | 1 | 1 | v11 | constancy | - | not_assessable |
| `20261210T133925Z-screen-a9a476` | 2026-12-10T13:39:38Z | 1 | 1 | 1 | v11 | constancy | - | not_assessable |
| `20261210T134055Z-screen-881374` | 2026-12-10T13:41:10Z | 1 | 1 | 1 | v11 | constancy | - | not_assessable |
| `20261210T134235Z-screen-7af53b` | 2026-12-10T13:42:56Z | 1 | 1 | 1 | v11 | constancy | - | not_assessable |
| `20261210T134437Z-screen-a7b973` | 2026-12-10T13:45:05Z | 1 | 1 | 1 | v11 | constancy | - | not_assessable |
| `20261210T134650Z-screen-09bdbf` | 2026-12-10T13:47:16Z | 108 | 12 | 12 | v11 | - | size_penalty | ok |
| `20261210T151343Z-screen-a366c9` | 2026-12-10T15:13:58Z | 1 | 1 | 1 | v11 | - | - | not_assessable |
| `20261210T151443Z-screen-4cd59a` | 2026-12-10T15:14:58Z | 1 | 1 | 1 | v11 | - | - | not_assessable |
| `20261210T151543Z-screen-0094de` | 2026-12-10T15:15:57Z | 1 | 1 | 1 | v11 | - | - | not_assessable |
| `20261210T151642Z-screen-e5b55e` | 2026-12-10T15:16:56Z | 1 | 1 | 1 | v11 | - | - | not_assessable |
| `20261210T151741Z-screen-24bca3` | 2026-12-10T15:17:55Z | 1 | 1 | 1 | v11 | - | - | not_assessable |
| `20261210T151839Z-screen-e242f9` | 2026-12-10T15:18:53Z | 1 | 1 | 1 | v11 | - | - | not_assessable |
| `20261210T151938Z-screen-ca025d` | 2026-12-10T15:19:52Z | 1 | 1 | 1 | v11 | constancy | - | not_assessable |
| `20261210T152036Z-screen-406dc2` | 2026-12-10T15:20:50Z | 1 | 1 | 1 | v11 | - | - | not_assessable |
| `20261210T152135Z-screen-619e73` | 2026-12-10T15:21:49Z | 1 | 1 | 1 | v11 | - | - | not_assessable |
| `20261210T152233Z-screen-ec6361` | 2026-12-10T15:22:47Z | 1 | 1 | 1 | v11 | - | - | not_assessable |
| `20261210T152332Z-screen-fd0b80` | 2026-12-10T15:23:45Z | 1 | 1 | 1 | v11 | constancy | - | not_assessable |
| `20261210T152429Z-screen-8fb357` | 2026-12-10T15:24:43Z | 1 | 1 | 1 | v11 | - | - | not_assessable |
| `20261210T152527Z-screen-517222` | 2026-12-10T15:25:41Z | 1 | 1 | 1 | v11 | - | - | not_assessable |
| `20261210T152626Z-screen-ecb42c` | 2026-12-10T15:26:40Z | 1 | 1 | 1 | v11 | - | - | not_assessable |
| `20261210T152724Z-screen-dfa841` | 2026-12-10T15:27:38Z | 1 | 1 | 1 | v11 | - | - | not_assessable |
| `20261210T152823Z-screen-9ac3fa` | 2026-12-10T15:28:37Z | 1 | 1 | 1 | v11 | constancy | - | not_assessable |
| `20261210T152923Z-screen-4cb82d` | 2026-12-10T15:29:37Z | 1 | 1 | 1 | v11 | constancy | - | not_assessable |
| `20261210T153022Z-screen-8eb91d` | 2026-12-10T15:30:36Z | 1 | 1 | 1 | v11 | constancy | - | not_assessable |
| `20261210T153120Z-screen-2467bf` | 2026-12-10T15:31:34Z | 1 | 1 | 1 | v11 | - | - | not_assessable |
| `20261210T153219Z-screen-53aa4f` | 2026-12-10T15:32:34Z | 1 | 1 | 1 | v11 | - | - | not_assessable |
| `20261210T153317Z-screen-7438b3` | 2026-12-10T15:33:31Z | 1 | 1 | 1 | v11 | - | - | not_assessable |
| `20261210T153416Z-screen-21e103` | 2026-12-10T15:34:30Z | 1 | 1 | 1 | v11 | - | - | not_assessable |
| `20261210T153515Z-screen-0dbdd6` | 2026-12-10T15:35:28Z | 1 | 1 | 1 | v11 | - | - | not_assessable |
| `20261210T153612Z-screen-e3baa6` | 2026-12-10T15:36:26Z | 1 | 1 | 1 | v11 | - | - | not_assessable |
| `20261210T153711Z-screen-242f04` | 2026-12-10T15:37:25Z | 1 | 1 | 1 | v11 | - | - | not_assessable |
| `20261210T153809Z-screen-1420e9` | 2026-12-10T15:38:23Z | 1 | 1 | 1 | v11 | - | - | not_assessable |
| `20261210T153907Z-screen-226da2` | 2026-12-10T15:39:21Z | 1 | 1 | 1 | v11 | constancy | - | not_assessable |
| `20261210T154006Z-screen-337841` | 2026-12-10T15:40:20Z | 1 | 1 | 1 | v11 | - | - | not_assessable |
| `20261210T154104Z-screen-393538` | 2026-12-10T15:41:18Z | 1 | 1 | 1 | v11 | - | - | not_assessable |
| `20261210T154203Z-screen-5b37ae` | 2026-12-10T15:42:17Z | 1 | 1 | 1 | v11 | - | - | not_assessable |
| `20261210T154302Z-screen-0501dd` | 2026-12-10T15:43:16Z | 1 | 1 | 1 | v11 | constancy | - | not_assessable |
| `20261210T154400Z-screen-cc746a` | 2026-12-10T15:44:15Z | 1 | 1 | 1 | v11 | - | - | not_assessable |
| `20261210T154458Z-screen-e96121` | 2026-12-10T15:45:12Z | 1 | 1 | 1 | v11 | - | - | not_assessable |
| `20261210T154557Z-screen-da85d6` | 2026-12-10T15:46:11Z | 1 | 1 | 1 | v11 | - | - | not_assessable |
| `20261210T154656Z-screen-af3e2a` | 2026-12-10T15:47:10Z | 1 | 1 | 1 | v11 | - | - | not_assessable |
| `20261210T154755Z-screen-ff10cf` | 2026-12-10T15:48:09Z | 1 | 1 | 1 | v11 | constancy | - | not_assessable |
| `20261210T154854Z-screen-9401b5` | 2026-12-10T15:49:09Z | 1 | 1 | 1 | v11 | constancy | - | not_assessable |
| `20261210T154955Z-screen-d7c81c` | 2026-12-10T15:50:09Z | 1 | 1 | 1 | v11 | constancy | - | not_assessable |
| `20261210T155054Z-screen-02fc28` | 2026-12-10T15:51:08Z | 1 | 1 | 1 | v11 | - | - | not_assessable |
| `20261210T155153Z-screen-6ef105` | 2026-12-10T15:52:07Z | 1 | 1 | 1 | v11 | constancy | - | not_assessable |
| `20261210T155253Z-screen-1cf447` | 2026-12-10T15:53:07Z | 1 | 1 | 1 | v11 | - | - | not_assessable |
| `20261210T155414Z-screen-16b62f` | 2026-12-10T15:54:29Z | 1 | 1 | 1 | v11 | - | - | not_assessable |
| `20261210T155537Z-screen-bebbdd` | 2026-12-10T15:55:53Z | 1 | 1 | 1 | v11 | constancy | - | not_assessable |
| `20261210T155701Z-screen-3c89cb` | 2026-12-10T15:57:16Z | 1 | 1 | 1 | v11 | - | - | not_assessable |
| `20261210T155824Z-screen-b6de8d` | 2026-12-10T15:58:39Z | 1 | 1 | 1 | v11 | - | - | not_assessable |
| `20261210T155948Z-screen-af4ada` | 2026-12-10T16:00:03Z | 1 | 1 | 1 | v11 | constancy | - | not_assessable |
| `20261210T160112Z-screen-49ab2c` | 2026-12-10T16:01:27Z | 1 | 1 | 1 | v11 | constancy | - | not_assessable |
| `20261210T160235Z-screen-539629` | 2026-12-10T16:02:51Z | 1 | 1 | 1 | v11 | - | - | not_assessable |
| `20261210T160359Z-screen-0ba9c8` | 2026-12-10T16:04:14Z | 1 | 1 | 1 | v11 | - | - | not_assessable |
| `20261210T160523Z-screen-16289a` | 2026-12-10T16:05:38Z | 1 | 1 | 1 | v11 | constancy | - | not_assessable |
| `20261210T160647Z-screen-9d6d28` | 2026-12-10T16:07:02Z | 1 | 1 | 1 | v11 | constancy | - | not_assessable |
| `20261210T160809Z-screen-2f63b7` | 2026-12-10T16:08:25Z | 1 | 1 | 1 | v11 | constancy | - | not_assessable |
| `20261210T160932Z-screen-9081f3` | 2026-12-10T16:09:47Z | 1 | 1 | 1 | v11 | - | - | not_assessable |
| `20261210T161055Z-screen-3853cc` | 2026-12-10T16:11:10Z | 1 | 1 | 1 | v11 | - | - | not_assessable |
| `20261210T161217Z-screen-43a971` | 2026-12-10T16:12:31Z | 1 | 1 | 1 | v11 | constancy | - | not_assessable |
| `20261210T161340Z-screen-bb286e` | 2026-12-10T16:13:55Z | 1 | 1 | 1 | v11 | constancy | - | not_assessable |
| `20261210T161503Z-screen-30b1b7` | 2026-12-10T16:15:18Z | 1 | 1 | 1 | v11 | constancy | - | not_assessable |
| `20261210T161625Z-screen-a3f894` | 2026-12-10T16:16:40Z | 1 | 1 | 1 | v11 | constancy | - | not_assessable |
| `20261210T161748Z-screen-82c527` | 2026-12-10T16:18:03Z | 1 | 1 | 1 | v11 | constancy | - | not_assessable |
| `20261210T161911Z-screen-7c8bb5` | 2026-12-10T16:19:27Z | 1 | 1 | 1 | v11 | constancy | - | not_assessable |
| `20261210T162027Z-screen-7afb48` | 2026-12-10T16:20:41Z | 1 | 1 | 1 | v11 | - | - | not_assessable |
| `20261210T162138Z-screen-0b7a63` | 2026-12-10T16:21:52Z | 1 | 1 | 1 | v11 | - | - | not_assessable |
| `20261210T162249Z-screen-222aa7` | 2026-12-10T16:23:03Z | 1 | 1 | 1 | v11 | - | - | not_assessable |
| `20261210T162359Z-screen-9377ba` | 2026-12-10T16:24:13Z | 1 | 1 | 1 | v11 | - | - | not_assessable |
| `20261210T162510Z-screen-72b912` | 2026-12-10T16:25:24Z | 1 | 1 | 1 | v11 | - | - | not_assessable |
| `20261210T162621Z-screen-a4f731` | 2026-12-10T16:26:35Z | 1 | 1 | 1 | v11 | - | - | not_assessable |
| `20261210T162732Z-screen-38fea3` | 2026-12-10T16:27:46Z | 1 | 1 | 1 | v11 | - | - | not_assessable |
| `20261210T162843Z-screen-b5045e` | 2026-12-10T16:28:57Z | 1 | 1 | 1 | v11 | - | - | not_assessable |
| `20261210T162954Z-screen-1c7809` | 2026-12-10T16:30:08Z | 1 | 1 | 1 | v11 | - | - | not_assessable |
| `20261210T163104Z-screen-e3c36d` | 2026-12-10T16:31:18Z | 1 | 1 | 1 | v11 | - | - | not_assessable |
| `20261210T163215Z-screen-e2fcb3` | 2026-12-10T16:32:29Z | 1 | 1 | 1 | v11 | constancy | - | not_assessable |
| `20261210T163326Z-screen-e99d8c` | 2026-12-10T16:33:40Z | 1 | 1 | 1 | v11 | - | - | not_assessable |
| `20261210T163437Z-screen-78ee91` | 2026-12-10T16:34:51Z | 1 | 1 | 1 | v11 | - | - | not_assessable |
| `20261210T163549Z-screen-ca596d` | 2026-12-10T16:36:02Z | 1 | 1 | 1 | v11 | - | - | not_assessable |
| `20261210T163700Z-screen-38be16` | 2026-12-10T16:37:14Z | 1 | 1 | 1 | v11 | - | - | not_assessable |
| `20261210T163813Z-screen-6027af` | 2026-12-10T16:38:27Z | 1 | 1 | 1 | v11 | constancy | - | not_assessable |
| `20261210T163925Z-screen-0d4d9a` | 2026-12-10T16:39:39Z | 1 | 1 | 1 | v11 | constancy | - | not_assessable |
| `20261210T164036Z-screen-5e141a` | 2026-12-10T16:40:50Z | 1 | 1 | 1 | v11 | constancy | - | not_assessable |
| `20261210T164146Z-screen-d01203` | 2026-12-10T16:42:00Z | 1 | 1 | 1 | v11 | - | - | not_assessable |
| `20261210T164257Z-screen-90be26` | 2026-12-10T16:43:11Z | 1 | 1 | 1 | v11 | constancy | - | not_assessable |
| `20261210T164407Z-screen-30f349` | 2026-12-10T16:44:20Z | 1 | 1 | 1 | v11 | constancy | - | not_assessable |
| `20261210T164451Z-screen-f0496d` | 2026-12-10T16:45:05Z | 1 | 1 | 1 | v11 | constancy | - | not_assessable |
| `20261210T164536Z-screen-f44b36` | 2026-12-10T16:45:50Z | 1 | 1 | 1 | v11 | constancy | - | not_assessable |
| `20261210T164621Z-screen-5edb3c` | 2026-12-10T16:46:34Z | 1 | 1 | 1 | v11 | constancy | - | not_assessable |
| `20261210T164705Z-screen-a53bf8` | 2026-12-10T16:47:19Z | 1 | 1 | 1 | v11 | constancy | - | not_assessable |
| `20261210T164749Z-screen-2a78bf` | 2026-12-10T16:48:03Z | 1 | 1 | 1 | v11 | constancy | - | not_assessable |
| `20261210T164833Z-screen-a7dc7f` | 2026-12-10T16:48:47Z | 1 | 1 | 1 | v11 | constancy | - | not_assessable |
| `20261210T164918Z-screen-f08cf7` | 2026-12-10T16:49:32Z | 1 | 1 | 1 | v11 | constancy | - | not_assessable |
| `20261210T165003Z-screen-b55336` | 2026-12-10T16:50:18Z | 1 | 1 | 1 | v11 | constancy | - | not_assessable |
| `20261210T165049Z-screen-8675c5` | 2026-12-10T16:51:02Z | 1 | 1 | 1 | v11 | constancy | - | not_assessable |
| `20261210T165133Z-screen-11da98` | 2026-12-10T16:51:47Z | 1 | 1 | 1 | v11 | constancy | - | not_assessable |
| `20261210T165218Z-screen-7c24ca` | 2026-12-10T16:52:31Z | 1 | 1 | 1 | v11 | constancy | - | not_assessable |
| `20261210T165301Z-screen-21536b` | 2026-12-10T16:53:15Z | 1 | 1 | 1 | v11 | constancy | - | not_assessable |
| `20261210T165344Z-screen-f889e3` | 2026-12-10T16:53:58Z | 1 | 1 | 1 | v11 | constancy | - | not_assessable |
| `20261210T165429Z-screen-00325e` | 2026-12-10T16:54:43Z | 1 | 1 | 1 | v11 | constancy | - | not_assessable |
| `20261210T165514Z-screen-b87e9b` | 2026-12-10T16:55:28Z | 1 | 1 | 1 | v11 | constancy | - | not_assessable |
| `20261210T165600Z-screen-e8494d` | 2026-12-10T16:56:14Z | 1 | 1 | 1 | v11 | constancy | - | not_assessable |
| `20261210T165645Z-screen-b0d50e` | 2026-12-10T16:56:58Z | 1 | 1 | 1 | v11 | constancy | - | not_assessable |
| `20261210T165729Z-screen-e942ab` | 2026-12-10T16:57:43Z | 1 | 1 | 1 | v11 | constancy | - | not_assessable |
| `20261210T165814Z-screen-7988cc` | 2026-12-10T16:58:28Z | 1 | 1 | 1 | v11 | constancy | - | not_assessable |
| `20261211T002017Z-screen-ad8ae2` | 2026-12-11T00:20:58Z | 2 | 2 | 2 | home_w1_v1 | A1_sym, A1_worst | A1_sym, A1_worst | ok |
| `20261211T003653Z-screen-b5551e` | 2026-12-11T00:37:13Z | 161 | 15 | 15 | home_w1_v1 | A1_sym, A1_worst | - | ok |
| `20261211T011003Z-screen-24eb2d` | 2026-12-11T01:10:21Z | 172 | 16 | 16 | v11 | - | cov_profile, rip | ok |
| `20261211T013215Z-screen-07c25c` | 2026-12-11T01:32:29Z | 1 | 1 | 1 | v11 | constancy | - | not_assessable |
| `20261211T013344Z-screen-8a646a` | 2026-12-11T01:33:58Z | 1 | 1 | 1 | v11 | constancy | - | not_assessable |
| `20261211T013521Z-screen-31309e` | 2026-12-11T01:35:36Z | 1 | 1 | 1 | v11 | constancy | - | not_assessable |
| `20261211T013703Z-screen-65dd69` | 2026-12-11T01:37:18Z | 1 | 1 | 1 | v11 | constancy | - | not_assessable |
| `20261211T013856Z-screen-e2a689` | 2026-12-11T01:39:10Z | 1 | 1 | 1 | v11 | constancy | - | not_assessable |
| `20261211T014048Z-screen-d921a8` | 2026-12-11T01:41:02Z | 1 | 1 | 1 | v11 | constancy | - | not_assessable |
| `20261211T014213Z-screen-b75ba6` | 2026-12-11T01:42:30Z | 1 | 1 | 1 | v11 | constancy | - | not_assessable |
| `20261211T014352Z-screen-2709d2` | 2026-12-11T01:44:06Z | 1 | 1 | 1 | v11 | constancy | - | not_assessable |
| `20261211T014532Z-screen-d67d15` | 2026-12-11T01:45:46Z | 1 | 1 | 1 | v11 | constancy | - | not_assessable |
| `20261211T014717Z-screen-23be51` | 2026-12-11T01:47:30Z | 1 | 1 | 1 | v11 | constancy | - | not_assessable |
| `20261211T014902Z-screen-5e0490` | 2026-12-11T01:49:16Z | 1 | 1 | 1 | v11 | constancy | - | not_assessable |
| `20261211T015045Z-screen-5467b1` | 2026-12-11T01:51:01Z | 1 | 1 | 1 | v11 | constancy | - | not_assessable |
| `20261211T015220Z-screen-0b19f9` | 2026-12-11T01:52:38Z | 161 | 15 | 15 | home_w1_v1 | A1_sym, A1_worst | - | ok |
| `20261211T022459Z-screen-c0ec91` | 2026-12-11T02:25:17Z | 161 | 15 | 15 | home_w1_v1 | A1_sym, A1_worst | - | ok |
| `20261211T124014Z-screen-2f6350` | 2026-12-11T12:40:36Z | 1 | 1 | 1 | home_w1_v1 | A1_sym, A1_worst | - | not_assessable |
| `20261211T140952Z-screen-eefbbb` | 2026-12-11T14:10:12Z | 30 | 30 | 30 | home_w1_v1 | A1_sym, A1_worst, MISS | LOAD/3, MISS | ok |
| `20261211T142129Z-screen-fcaaa2` | 2026-12-11T14:21:48Z | 120 | 12 | 12 | home_w1_v1 | A1_sym, A1_worst | LOAD/3 | ok |
| `20261211T144842Z-screen-f95f7c` | 2026-12-11T14:49:03Z | 151 | 14 | 14 | home_w1_v1 | A1_sym, A1_worst | - | ok |
| `20261211T160728Z-screen-b0a825` | 2026-12-11T16:07:47Z | 40 | 4 | 4 | home_w1_v1 | MISS | - | ok |
| `20261211T162622Z-screen-d7304f` | 2026-12-11T16:26:39Z | 40 | 5 | 5 | home_w1_v1 | MISS | - | ok |
| `20261211T165722Z-screen-6116d8` | 2026-12-11T16:57:36Z | 1 | 1 | 1 | v11 | constancy | - | not_assessable |
| `20261211T165803Z-screen-046fa0` | 2026-12-11T16:58:17Z | 1 | 1 | 1 | v11 | constancy | - | not_assessable |
| `20261211T165843Z-screen-903b97` | 2026-12-11T16:58:57Z | 1 | 1 | 1 | v11 | constancy | - | not_assessable |
| `20261211T165921Z-screen-3521ae` | 2026-12-11T16:59:35Z | 1 | 1 | 1 | v11 | constancy | - | not_assessable |
| `20261211T170003Z-screen-92c45a` | 2026-12-11T17:00:16Z | 1 | 1 | 1 | v11 | - | - | not_assessable |
| `20261211T170045Z-screen-5c63a9` | 2026-12-11T17:00:59Z | 1 | 1 | 1 | v11 | constancy | - | not_assessable |
| `20261211T170130Z-screen-04004e` | 2026-12-11T17:01:44Z | 1 | 1 | 1 | v11 | - | - | not_assessable |
| `20261211T170225Z-screen-72d774` | 2026-12-11T17:02:39Z | 1 | 1 | 1 | v11 | constancy | - | not_assessable |
| `20261211T170317Z-screen-6f735c` | 2026-12-11T17:03:31Z | 1 | 1 | 1 | v11 | constancy | - | not_assessable |
| `20261211T170415Z-screen-c32a4a` | 2026-12-11T17:04:29Z | 1 | 1 | 1 | v11 | constancy | - | not_assessable |
| `20261211T170458Z-screen-8fa002` | 2026-12-11T17:05:11Z | 1 | 1 | 1 | v11 | constancy | - | not_assessable |
| `20261211T170538Z-screen-36fb27` | 2026-12-11T17:05:52Z | 1 | 1 | 1 | v11 | constancy | - | not_assessable |
| `20261211T170618Z-screen-464c09` | 2026-12-11T17:06:32Z | 1 | 1 | 1 | v11 | - | - | not_assessable |
| `20261211T170651Z-screen-19a994` | 2026-12-11T17:07:05Z | 1 | 1 | 1 | v11 | - | - | not_assessable |
| `20261211T170724Z-screen-d72dac` | 2026-12-11T17:07:38Z | 1 | 1 | 1 | v11 | - | - | not_assessable |
| `20261211T170757Z-screen-bf712d` | 2026-12-11T17:08:11Z | 1 | 1 | 1 | v11 | - | - | not_assessable |
| `20261211T170831Z-screen-24b840` | 2026-12-11T17:08:45Z | 1 | 1 | 1 | v11 | - | - | not_assessable |
| `20261211T170943Z-screen-5150f7` | 2026-12-11T17:09:57Z | 1 | 1 | 1 | v11 | constancy | - | not_assessable |
| `20261211T171054Z-screen-e29a7f` | 2026-12-11T17:11:08Z | 1 | 1 | 1 | v11 | constancy | - | not_assessable |
| `20261211T171205Z-screen-55a5a2` | 2026-12-11T17:12:19Z | 1 | 1 | 1 | v11 | constancy | - | not_assessable |
| `20261211T184601Z-verify-450595` | 2026-12-11T18:46:17Z | 1 | 1 | 1 | v11 | - | - | not_assessable |
| `20261211T184649Z-verify-b052f9` | 2026-12-11T18:47:04Z | 1 | 1 | 1 | v11 | - | - | not_assessable |
| `20261211T184729Z-screen-c7b777` | 2026-12-11T18:47:44Z | 1 | 1 | 1 | v11 | constancy | - | not_assessable |
| `20261211T184811Z-screen-429ac9` | 2026-12-11T18:48:26Z | 1 | 1 | 1 | v11 | constancy | - | not_assessable |
| `20261211T184852Z-screen-7f249d` | 2026-12-11T18:49:06Z | 1 | 1 | 1 | v11 | - | - | not_assessable |
| `20261211T185003Z-screen-eb797f` | 2026-12-11T18:50:21Z | 1 | 1 | 1 | v11 | constancy | - | not_assessable |

## Offending runs (dominant > 40 % and/or regression > 10 %)

- `20261209T031550Z-screen-fd61c9` — dominant: `constancy` (46% max); regression: `cov_profile` (+25.4%)
- `20261209T200205Z-screen-43e8c1` — dominant: `size_penalty` (67% max), `constancy` (61% max)
- `20261209T204746Z-screen-fad467` — dominant: `constancy` (48% max); regression: `cd_di_std` (+35.0%), `cd_lw` (+30.4%)
- `20261209T214122Z-screen-85fc28` — dominant: `size_penalty` (86% max), `constancy` (44% max); regression: `constancy` (+15.7%), `cov_profile` (+78.3%)
- `20261209T215726Z-screen-365927` — dominant: `size_penalty` (86% max), `constancy` (47% max); regression: `constancy` (+11.5%), `load` (+364.1%)
- `20261209T221230Z-screen-042322` — dominant: `size_penalty` (77% max), `constancy` (75% max); regression: `cd_di_std` (+93.3%), `cd_nacc` (+10.6%), `flat` (+17.1%)
- `20261209T224138Z-screen-b9bc90` — dominant: `constancy` (62% max); regression: `cov_profile` (+14.4%), `offaxis_smooth` (+15.2%)
- `20261209T224740Z-screen-e3f217` — dominant: `constancy` (81% max); regression: `cd_di_std` (+55.9%), `cd_lw` (+56.3%), `cd_nacc` (+156.5%), `flat` (+14.7%), `offaxis_smooth` (+20.7%), `rip` (+26.9%)
- `20261209T230747Z-screen-cc188d` — dominant: `size_penalty` (49% max); regression: `cov_profile` (+163.8%)
- `20261210T031103Z-screen-a40838` — dominant: `constancy` (62% max)
- `20261210T034712Z-screen-b81d1d` — dominant: `constancy` (71% max)
- `20261210T041749Z-screen-89b33a` — regression: `cov_profile` (+12.2%)
- `20261210T050931Z-screen-a7d662` — dominant: `size_penalty` (67% max), `constancy` (58% max)
- `20261210T070823Z-screen-daa70b` — dominant: `constancy` (63% max); regression: `offaxis_smooth` (+12.6%)
- `20261210T073257Z-screen-4c4e09` — dominant: `constancy` (42% max)
- `20261210T073548Z-screen-02117d` — dominant: `constancy` (43% max)
- `20261210T081511Z-screen-cb8e6f` — regression: `cd_lw` (+16.9%), `cd_nacc` (+23.5%), `cov_profile` (+82.1%), `rip` (+26.5%)
- `20261210T110453Z-screen-4b1fea` — dominant: `size_penalty` (75% max), `constancy` (53% max); regression: `cd_lw` (+41.4%), `rip` (+44.8%)
- `20261210T133758Z-screen-b98929` — dominant: `constancy` (71% max)
- `20261210T133925Z-screen-a9a476` — dominant: `constancy` (75% max)
- `20261210T134055Z-screen-881374` — dominant: `constancy` (69% max)
- `20261210T134235Z-screen-7af53b` — dominant: `constancy` (74% max)
- `20261210T134437Z-screen-a7b973` — dominant: `constancy` (72% max)
- `20261210T134650Z-screen-09bdbf` — regression: `size_penalty` (+108982.0%)
- `20261210T151938Z-screen-ca025d` — dominant: `constancy` (43% max)
- `20261210T152332Z-screen-fd0b80` — dominant: `constancy` (48% max)
- `20261210T152823Z-screen-9ac3fa` — dominant: `constancy` (46% max)
- `20261210T152923Z-screen-4cb82d` — dominant: `constancy` (55% max)
- `20261210T153022Z-screen-8eb91d` — dominant: `constancy` (41% max)
- `20261210T153907Z-screen-226da2` — dominant: `constancy` (41% max)
- `20261210T154302Z-screen-0501dd` — dominant: `constancy` (49% max)
- `20261210T154755Z-screen-ff10cf` — dominant: `constancy` (53% max)
- `20261210T154854Z-screen-9401b5` — dominant: `constancy` (57% max)
- `20261210T154955Z-screen-d7c81c` — dominant: `constancy` (41% max)
- `20261210T155153Z-screen-6ef105` — dominant: `constancy` (41% max)
- `20261210T155537Z-screen-bebbdd` — dominant: `constancy` (44% max)
- `20261210T155948Z-screen-af4ada` — dominant: `constancy` (42% max)
- `20261210T160112Z-screen-49ab2c` — dominant: `constancy` (44% max)
- `20261210T160523Z-screen-16289a` — dominant: `constancy` (40% max)
- `20261210T160647Z-screen-9d6d28` — dominant: `constancy` (57% max)
- `20261210T160809Z-screen-2f63b7` — dominant: `constancy` (46% max)
- `20261210T161217Z-screen-43a971` — dominant: `constancy` (41% max)
- `20261210T161340Z-screen-bb286e` — dominant: `constancy` (54% max)
- `20261210T161503Z-screen-30b1b7` — dominant: `constancy` (59% max)
- `20261210T161625Z-screen-a3f894` — dominant: `constancy` (45% max)
- `20261210T161748Z-screen-82c527` — dominant: `constancy` (47% max)
- `20261210T161911Z-screen-7c8bb5` — dominant: `constancy` (59% max)
- `20261210T163215Z-screen-e2fcb3` — dominant: `constancy` (51% max)
- `20261210T163813Z-screen-6027af` — dominant: `constancy` (46% max)
- `20261210T163925Z-screen-0d4d9a` — dominant: `constancy` (60% max)
- `20261210T164036Z-screen-5e141a` — dominant: `constancy` (46% max)
- `20261210T164257Z-screen-90be26` — dominant: `constancy` (47% max)
- `20261210T164407Z-screen-30f349` — dominant: `constancy` (44% max)
- `20261210T164451Z-screen-f0496d` — dominant: `constancy` (44% max)
- `20261210T164536Z-screen-f44b36` — dominant: `constancy` (50% max)
- `20261210T164621Z-screen-5edb3c` — dominant: `constancy` (46% max)
- `20261210T164705Z-screen-a53bf8` — dominant: `constancy` (44% max)
- `20261210T164749Z-screen-2a78bf` — dominant: `constancy` (47% max)
- `20261210T164833Z-screen-a7dc7f` — dominant: `constancy` (40% max)
- `20261210T164918Z-screen-f08cf7` — dominant: `constancy` (41% max)
- `20261210T165003Z-screen-b55336` — dominant: `constancy` (48% max)
- `20261210T165049Z-screen-8675c5` — dominant: `constancy` (50% max)
- `20261210T165133Z-screen-11da98` — dominant: `constancy` (51% max)
- `20261210T165218Z-screen-7c24ca` — dominant: `constancy` (45% max)
- `20261210T165301Z-screen-21536b` — dominant: `constancy` (42% max)
- `20261210T165344Z-screen-f889e3` — dominant: `constancy` (48% max)
- `20261210T165429Z-screen-00325e` — dominant: `constancy` (48% max)
- `20261210T165514Z-screen-b87e9b` — dominant: `constancy` (52% max)
- `20261210T165600Z-screen-e8494d` — dominant: `constancy` (63% max)
- `20261210T165645Z-screen-b0d50e` — dominant: `constancy` (54% max)
- `20261210T165729Z-screen-e942ab` — dominant: `constancy` (48% max)
- `20261210T165814Z-screen-7988cc` — dominant: `constancy` (53% max)
- `20261211T002017Z-screen-ad8ae2` — dominant: `A1_worst` (54% max), `A1_sym` (48% max); regression: `A1_sym` (+38.6%), `A1_worst` (+52.1%)
- `20261211T003653Z-screen-b5551e` — dominant: `A1_worst` (54% max), `A1_sym` (50% max)
- `20261211T011003Z-screen-24eb2d` — regression: `cov_profile` (+103.2%), `rip` (+16.4%)
- `20261211T013215Z-screen-07c25c` — dominant: `constancy` (58% max)
- `20261211T013344Z-screen-8a646a` — dominant: `constancy` (61% max)
- `20261211T013521Z-screen-31309e` — dominant: `constancy` (61% max)
- `20261211T013703Z-screen-65dd69` — dominant: `constancy` (63% max)
- `20261211T013856Z-screen-e2a689` — dominant: `constancy` (65% max)
- `20261211T014048Z-screen-d921a8` — dominant: `constancy` (59% max)
- `20261211T014213Z-screen-b75ba6` — dominant: `constancy` (61% max)
- `20261211T014352Z-screen-2709d2` — dominant: `constancy` (62% max)
- `20261211T014532Z-screen-d67d15` — dominant: `constancy` (66% max)
- `20261211T014717Z-screen-23be51` — dominant: `constancy` (65% max)
- `20261211T014902Z-screen-5e0490` — dominant: `constancy` (62% max)
- `20261211T015045Z-screen-5467b1` — dominant: `constancy` (62% max)
- `20261211T015220Z-screen-0b19f9` — dominant: `A1_worst` (53% max), `A1_sym` (50% max)
- `20261211T022459Z-screen-c0ec91` — dominant: `A1_worst` (54% max), `A1_sym` (50% max)
- `20261211T124014Z-screen-2f6350` — dominant: `A1_worst` (52% max), `A1_sym` (48% max)
- `20261211T140952Z-screen-eefbbb` — dominant: `MISS` (76% max), `A1_worst` (50% max), `A1_sym` (43% max); regression: `LOAD/3` (+61.8%), `MISS` (+10.1%)
- `20261211T142129Z-screen-fcaaa2` — dominant: `A1_worst` (44% max), `A1_sym` (41% max); regression: `LOAD/3` (+11.3%)
- `20261211T144842Z-screen-f95f7c` — dominant: `A1_worst` (52% max), `A1_sym` (50% max)
- `20261211T160728Z-screen-b0a825` — dominant: `MISS` (55% max)
- `20261211T162622Z-screen-d7304f` — dominant: `MISS` (53% max)
- `20261211T165722Z-screen-6116d8` — dominant: `constancy` (51% max)
- `20261211T165803Z-screen-046fa0` — dominant: `constancy` (54% max)
- `20261211T165843Z-screen-903b97` — dominant: `constancy` (49% max)
- `20261211T165921Z-screen-3521ae` — dominant: `constancy` (59% max)
- `20261211T170045Z-screen-5c63a9` — dominant: `constancy` (46% max)
- `20261211T170225Z-screen-72d774` — dominant: `constancy` (47% max)
- `20261211T170317Z-screen-6f735c` — dominant: `constancy` (60% max)
- `20261211T170415Z-screen-c32a4a` — dominant: `constancy` (49% max)
- `20261211T170458Z-screen-8fa002` — dominant: `constancy` (57% max)
- `20261211T170538Z-screen-36fb27` — dominant: `constancy` (51% max)
- `20261211T170943Z-screen-5150f7` — dominant: `constancy` (55% max)
- `20261211T171054Z-screen-e29a7f` — dominant: `constancy` (56% max)
- `20261211T171205Z-screen-55a5a2` — dominant: `constancy` (58% max)
- `20261211T184729Z-screen-c7b777` — dominant: `constancy` (54% max)
- `20261211T184811Z-screen-429ac9` — dominant: `constancy` (58% max)
- `20261211T185003Z-screen-eb797f` — dominant: `constancy` (54% max)

## Full per-generation detail

`guards.json` and the generated `GUARDS.md` under the gitignored `research_runs/hf_speed_2026-12-11/laneA/guards/` hold every generation row; this evidence file is the summary and the offender list.
