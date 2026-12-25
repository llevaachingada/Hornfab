# The path: Boundary Lab is the main window, HornFab plugs into it

For the owner. Plain language, no code needed. Written 2026-12-25 (UTC).

**Owner direction, 2026-12-25:** Boundary Lab is the base software and the main window. HornFab is an extension of it. The browser app can stay, as long
as horns and solves pass smoothly between them. This replaces the five-option version of this page. Four of those options were really steps of
this one path, and the fifth was the fork.

**The answer:** build a HornFab plugin for Boundary Lab. No fork. Boundary Lab has a slot for exactly this, and a rough version already ran in their real
window. `E1` to `E17` are test results in the [evidence folder](../../evidence/boundary_lab_integration_2026-12-25/README.md).

## The picture

```mermaid
flowchart LR
  subgraph BL["Boundary Lab"]
    P["HornFab panel<br/>sliders, score"]
    W["Their box, woofer, foam,<br/>crossover, plots, Solve button"]
  end
  HF["HornFab, in the background<br/>browser app, library, goals,<br/>scoring, night runs"]
  HF -- "horns in" --> P
  P -- "solves back" --> HF
  P --- W
```

Three parts: **their app** (unchanged), **your app** (still yours, still in your repo), and **the plugin**, a thin cable between them.

![A HornFab horn on Boundary Lab's own ported box, both as live tabs in their window](../../evidence/boundary_lab_integration_2026-12-25/images/horn_and_box_one_project.png)

That is their real window. The box tab is theirs, the horn tab is yours, and it is one speaker.

## What you do, and what already ran

| You do this | What happens | Status |
|---|---|---|
| Click **Open in Boundary Lab** on a horn in your browser app | The horn is drawn in their open window about 3 seconds later, with its own named sliders | Ran (E14) |
| Press **their** Solve button | Their plots draw. Your score shows in the panel and in your browser app | Ran (E14) |
| Drag a slider and solve again | The edit comes home as a new horn with its own score | Ran (E14) |
| Add their box and woofer in a second tab | Horn and box solve together as one speaker, air inside included | Ran, coarse (E15) |
| Save, close, open again | One file holds the horn, the box and the solves. Both tabs are live again in under a second | Ran (E15) |
| Open a horn you solved before | Its beam map is already drawn, nothing is solved again | Ran, one horn (E16) |
| Send your best crossover along with the speaker | It lands in their Channels, ready to fine-tune | Not built |
| Wake up after a night run | The best horns are waiting in the panel | Not built |

The first three rows are now a finished feature you can install ([guide](../../guides/BOUNDARY_LAB_LINK.md)). "Ran" on the others means a rough test. Everything
so far ran on a small Linux machine.

## Who does what

| Boundary Lab | HornFab |
|---|---|
| Solving what's on screen, all the plots | Library: 53 horn types, 73,878 published solves |
| Box, port, foam, the air inside | Goals and the score |
| Woofer, impedance, max SPL | Searches and night runs |
| Crossover and EQ by hand | Finding a crossover automatically |
| Array files | Driver catalogue, STEP files for the shop |

**We stop building:** our own sound-field viewer, 3D box modelling and hand EQ. Theirs are better. Details: [02_WHAT_EACH_TOOL_HAS.md](02_WHAT_EACH_TOOL_HAS.md).

## Build it in four steps

Each step is useful on its own. You can stop after any of them.

| Step | What you get | Size |
|---|---|---|
| **1. The link** | One horn goes over, gets solved there, comes back scored and saved. Installed on your PC | **Built.** Windows test next |
| **2. The panel** | Pick horns, goals and all horn types inside their window. Short searches. Old solves open with plots drawn | Medium |
| **3. Whole speakers** | Horn, box, woofer and crossover go over as one file | Medium |
| **4. Nights feed it** | The best results of a night waiting in the panel | Small to medium |

**On the side, invisible to you:** one GPU test on your 4060. If their engine passes, nights can move to it and we stop patching our own copy. The four steps
don't wait for this.

## What isn't smooth yet

| Limit | What we do about it |
|---|---|
| Nothing was tested on Windows, on your RTX 4060, or against a microphone | Step 1 ends with you clicking the button on your PC |
| Two windows: their app and your browser. Putting the browser app inside their window crashed here (E17) | Step 2 puts the horn list in the panel, so you rarely need the browser. Retry the other way once on Windows |
| One solve at a time, with their window open | Nights stay in HornFab |
| The two apps sample the sphere differently, which moved scores by up to 0.1 (E14) | **Solved.** The sphere is rebuilt on our own points, scores now match (E18). No scoring change |
| Their window took about 90 seconds where HornFab took about 18 for the same horn, on a CPU | Their slow CPU setting. Your GPU is a different story, untested |
| A plugin can't set the frequency list or sphere sampling (E8) | We ship a starter project with both set, and ask JW Sound |
| Their plugin rules are young and may change | Lock to one version of Boundary Lab, check monthly |

## Why not a fork

You asked what it would look like if everything went into Boundary Lab. The guest is 3.7 times bigger than the house.

| HornFab part | Lines | What would happen inside a fork |
|---|---:|---|
| Shapes | 32,720 | Moves in as a horn library. Good fit, and the plugin does it without a fork |
| Brain and memory | 89,933 | Wants its own process, its own nights and its own database. Gains nothing from living in a desktop window |
| Solver and speaker physics | 57,559 | Mostly thrown away or redone on theirs |
| Browser app | 29,548 | Rewritten from scratch. Theirs is a different kind of app |
| **HornFab total** | **214,670** | |
| **Boundary Lab total** | **58,565** | It moves by about two commits a day: 136 since version 0.5.0 on 20 October |

A fork means you merge their changes every day, build the Windows and Mac installers, and answer the bug reports. The plugin gets you the same window without
any of that. **A fork only makes sense if** JW Sound stops working on it, blocks something we need, or you want to sell your own app.

### What would change the plan

| If this happens | Then |
|---|---|
| JW Sound ships an optimizer first | Good news. Plug our horns, scoring and memory into theirs. Skip our search button |
| They change or close the plugin slot | Pass project files instead. Opening ours in their app already works without a plugin (E13), and we can read their results (E12) |
| Their engine is slower or doesn't fit on your 4060 | Nights stay on our engine. Nothing else changes |
| The air inside the box doesn't change which speaker wins | Boundary Lab is a final check, not part of the search |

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

Our engine is JW Sound's engine plus patches. We have it because they gave it away. A plugin puts work back where every garage speaker builder can use it.
A fork takes it and walks off. So: give something first, then ask.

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

| # | Decision | My pick | When |
|---|---|---|---|
| 1 | Go ahead and build step 1, the link | Yes | **Done, built 2026-12-25** |
| **2** | **Send the message to JW Sound** | Yes | Before a search goes into the panel, so we don't build one they are about to release. Nothing else waits for it |
| 3 | One GPU test of their engine on your 4060, one hour at most, no night running. If it passes, new engine work goes to theirs and our copy is frozen, not deleted | Yes | Given by starting the local run |
| 4 | The thin plugin may be GPL-3.0-or-later, so JW Sound could adopt it. HornFab stays AGPL | Yes | Before it's shared |
