# Vision and options

For the owner. Plain language, no code needed. Written 2026-12-25 (UTC).
`E1` to `E13` are test results in the [evidence folder](../../evidence/boundary_lab_integration_2026-12-25/README.md).

**My pick:** don't fork Boundary Lab. Make HornFab its design layer: our brain on top, their engine underneath, one speaker file passed between
them. Start with an "Open in Boundary Lab" button, because most of that already works.

## The picture

```mermaid
flowchart TB
  HF["HornFab<br/>the designer and the memory<br/>goals, scores, search, horn library, archive"]
  BL["Boundary Lab<br/>the test bench<br/>air inside the box, drivers, foam, EQ, arrays"]
  BE["BEAT Engine<br/>the maths both stand on"]
  HF -- "a speaker to look at" --> BL
  BL -- "results to score and remember" --> HF
  HF -- "hundreds of solves a night" --> BE
  BL -- "one careful solve" --> BE
```

Boundary Lab answers **"what does this speaker do?"** HornFab answers **"what speaker should I build?"** Neither does the other's job.

- **On top** means you sit in Boundary Lab and HornFab helps you: goals, horn types and a live score in a panel.
- **Underneath** means you sit in HornFab, or you're asleep, and Boundary Lab's engine does the solving.
- You don't have to choose. Both use the same HornFab brain running in its own process.

## What it would feel like

| Step | What you do | Where | Works today? |
|---|---|---|---|
| 1 | Ask for a 10-inch two-way, 80 x 50, holding its angle from 900 Hz | HornFab | Yes |
| 2 | Go to bed. About 60 whole speakers get built and scored | HornFab | Yes on our engine. On theirs: tested on CPU with small horns (E5) |
| 3 | Look through five picks over coffee | HornFab Explorer | Yes |
| 4 | Click **Open in Boundary Lab** | Bridge | Almost. A whole speaker opens from a command in about 6 seconds (E13). The button itself is missing |
| 5 | Slice the box, spot the 370 Hz standing wave, add foam, solve again | Boundary Lab | Yes, by hand |
| 6 | Drag the crossover and EQ live, check max SPL | Boundary Lab | Yes. Our crossover answer is not written into it yet |
| 7 | Nudge the horn while the score updates beside the sliders | HornFab panel in Boundary Lab | Test version, one horn type (E9) |
| 8 | Press **Keep**. The result lands in your archive with its score | Bridge | Reading and scoring work (E5, E12). Saving does not exist yet |
| 9 | Export for arrays and for the shop | Both | Yes, separately |

Step 5 is the one HornFab can't do at all today. This is a HornFab horn on a ported box, solved by Boundary Lab during this review:

![A standing wave inside the box at 370 Hz, and waves leaving the horn at 1200 Hz](../../evidence/boundary_lab_integration_2026-12-25/images/slice_through_speaker.png)

## Five ways to do it

| | Option | What you'd see | Size of the job | Upkeep | Needs JW Sound? |
|---|---|---|---|---|---|
| **A** | **Good neighbours** | Two apps. One button each way: open a speaker in Boundary Lab, score what comes back | Small. The export, the bridge and the reader exist | Low | No |
| **B** | **HornFab on top** | A HornFab panel inside Boundary Lab: goal, horn type, sliders, live score, short searches | Medium. The test panel is 148 lines, a real one needs all horn types and an installer | Medium. Their plugin rules are young | Better with them |
| **C** | **Their engine underneath** | Nothing new on screen. Night runs use their engine, and can run on another computer | Medium. The adapter is about 80 lines, the proof is the work | Lower than now. We stop patching our own engine | No |
| **D** | **One shared speaker** | The whole table above. Box, port, foam, max SPL and cone travel become goals | Large, in steps | Medium | Better with them |
| **E** | **Move everything in (a fork)** | One app with your name on it | Very large | High, forever | Only their licence |

They stack. A is useful alone. B and C both build on A and don't depend on each other. D is A, B and C working together.

### What is already proven, and the catch

| | Proven | The catch |
|---|---|---|
| **A** | Our November export and bridge still work on today's version, unchanged (E2, E12). Their app opens the result from a command (E13) | You have two windows open |
| **B** | The panel searched for horns inside the real window, and refused a bad shape in plain words (E7, E9) | One solve at a time and the window must stay open, so never for nights. A plugin can't set its own frequencies or ask for sphere samples (E8) |
| **C** | 11 horn types, identical answers. Same speed on CPU (E1) | **Never tested on your RTX 4060.** Our fork is tuned for its 8 GB. One of our engine patches isn't in theirs, another is only in their older path |
| **D** | Horn, box, port, motor and inside air in one solve, about 7 s per frequency on a small CPU (E12) | Unknown GPU speed. We also don't know yet if the inside air changes which speaker wins |
| **E** | Nothing to prove. It is allowed by both licences | See below |

## What "move everything in" really means

You asked what it would look like. Honest answer: the guest is 3.7 times bigger than the house.

| HornFab part | Lines | What would happen inside a fork |
|---|---:|---|
| Shapes | 32,720 | Moves in as a horn library. Good fit, and the plugin does it without a fork |
| Brain and memory | 89,933 | Wants its own process, its own nights and its own database. Gains nothing from living in a desktop window |
| Solver and speaker physics | 57,559 | Mostly thrown away or redone on theirs |
| Browser app | 29,548 | Rewritten from scratch. Theirs is a different kind of app |
| **HornFab total** | **214,670** | |
| **Boundary Lab total** | **58,565** | It moves by about two commits a day: 136 since version 0.5.0 on 20 October |

A fork means you merge those two commits a day, build the Windows and Mac installers, and answer the bug reports. It buys you a name on
the window. **It makes sense only if** JW Sound stops working on it, blocks something we need, or you want to sell your own app.

## What I'd do, in order

1. **Talk to JW Sound first.** No record says anyone has. They work on evolutionary search themselves, so ask before building a search button.
2. **Option A** for whole speakers. Smallest job, first real win.
3. **One GPU test on your 4060**, at the same time as A. It decides C.
4. **B and C side by side.** They touch different files.
5. **D in steps**, starting with one question: does the air inside the box change which speaker wins?

### What would change my mind

| If this happens | Then |
|---|---|
| JW Sound ships an optimizer first | Good news. Plug our horns, scoring and memory into theirs. Skip our search button |
| Their engine is slower or doesn't fit on your 4060 | Keep our engine for nights. A, B and D still stand |
| They don't want plugin changes | Stay with A and C, and open speakers through a project file we write |
| The inside air doesn't change the ranking | Boundary Lab is a final check, not part of the search. D gets much cheaper |
| Boundary Lab goes quiet | Then a fork is worth discussing |

## New things neither tool can do alone

| Idea | What you'd get | What backs it so far |
|---|---|---|
| **Score anything** | Drop in any Boundary Lab result, someone's Ath waveguide for example. Get our score, the closest horns in your archive, and what to change | Scoring their results works (E5) |
| **Solve once, tune thousands** | One solve gives each driver alone. Our crossover search tries thousands of settings, then writes the winner into their channels | Both drivers come out of one solve (E12) |
| **Loud enough, as a goal** | Max SPL and cone travel in the score, so the search stops picking pretty horns that run out of woofer | Their numbers read back fine (E11) |
| **Fix the box too** | Search port, foam and box shape, not only the horn | Needs the GPU timing |
| **Phase plug search** | Their phase report becomes our goal | Their check exists, untested by us |
| **Array-aware horns** | Judge a horn by how four of them behave stacked | Needs their speaker packages |
| **Night shift elsewhere** | The same search on a rented GPU or a friend's machine | Ran through their server (E4, E5) |
| **Second opinion before printing** | One button, a fully independent solver, a warning if they disagree | `bempp` is already a backend here |
| **Learn from your hands** | When you nudge a horn and it gets better, that move is saved and taught to the search | Idea only |
| **The microphone loop** | Compare a measured speaker with the solve and correct the model. The only idea here that checks reality | Waits on their [#96](https://github.com/JWSound/boundary-lab/pull/96) |

## The people part

Our engine is JW Sound's engine plus patches. We have it because they gave it away. A fork of the whole app takes more and walks off.
Contributing puts the work back where every garage speaker builder can use it, and it costs less. So: give something first, then ask.

**Worth giving:** the CPU speed finding (E3), two engine patches they lack or only half have, and later our horn types as a free plugin.

**Message to JW Sound.** Nothing has been sent. This repo is public, so the draft is on your private page, not here. It asks three things:

1. Is an optimizer coming to Boundary Lab? If so, we bring horn shapes and scoring to it instead of building a second one.
2. Could a generator plugin set its own frequency list and turn on spherical sampling? Today it can turn on symmetry but not those (E8).
3. Why is `operator_matrices` the default on CPU, when `direct_system` ran 2.4 to 2.9 times faster with under 0.003 dB of change (E3)?

Tell Magnus too. The mesher and the package around our engine are their work, and moving engines affects them.

## Licences in one minute

Not legal advice. Read from the licence files on 2026-12-25 **[verified]**; the conclusions are mine **[inferred]**.

- HornFab is AGPL-3.0-or-later. Boundary Lab and BEAT are GPL-3.0. The two licences explicitly allow combining.
- If the thin panel and adapter are GPL-3.0-or-later, JW Sound could take them into Boundary Lab. The brain stays AGPL in its own process.
- Anything you pass on must come with its source. That fits: both projects are already public.
- The mesher belongs to Magnus. We can use it, not relicense it.

## What I need from you

| # | Decision | My pick | If you skip it |
|---|---|---|---|
| 1 | Partner with Boundary Lab, no fork. This un-parks the plugin that October's senior report parked (I found no record of you signing off on that) | Yes | Agents keep following the October report and build nothing inside Boundary Lab |
| 2 | Send the message to JW Sound | Yes, before we build a panel | We may build something they are about to release |
| 3 | One GPU test of their engine on your 4060, when no night is running | Yes | Option C stays unproven |
| 4 | If that test passes, new engine work goes to theirs and our fork is frozen, not deleted | Yes | We keep maintaining two engines |
| 5 | The thin panel and adapter may be GPL-3.0-or-later | Yes | They can't be adopted into Boundary Lab |
