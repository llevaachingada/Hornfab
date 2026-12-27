# SAWMOD Rev 1.03 in HornFab and Boundary Lab: plan, state, how to get it on the PC

2026-12-27. **Status: phases 1 to 4 done, phase 5 waits for the owner's PC.** Parent integrator: the session that opened the pull request
for `claude/busy-keller-e915ln`. Research and sources: [dossier](../../research/typologies/SAWMOD_REV103_2026-12-27.md).
Numbers: [evidence](../../evidence/sawmod_rev103_2026-12-27/README.md).

## Get it on the PC

In PowerShell. Commit or stash your own work first if `git status` lists any.

```powershell
cd C:\Users\hunte\Hrns\hornlab-search
git status
git fetch origin claude/busy-keller-e915ln
git switch claude/busy-keller-e915ln
.venv\Scripts\python.exe tools\cad\sawmod.py all
```

After the pull request is merged: `git switch main`, `git pull`, then the last line.

The last line downloads JW Sound's guide and CAD pack (about 200 MB) from his own links, checks each file is exactly Rev 1.03, builds the
Boundary Lab project and ends with `OK` and the path. Files go to `third_party\sawmod_v103\`, which git ignores.
If he publishes a newer revision, it stops and says so instead of using it silently.

| Then | Do this |
|---|---|
| Whole speaker | Boundary Lab, **File > Open**, `third_party\sawmod_v103\boundary_lab\SAWMOD_Rev103.blab.json`. Set the solver to CUDA. Start with 20 frequencies, 200 Hz to 6 kHz. **Solve** |
| Horn only | HornFab panel in Boundary Lab, **New horn**, *Sawmod Rev 1.03 horn* |
| Printable parts, cut lists, Fusion files | `third_party\sawmod_v103\cad\` |

## Plan

| Phase | Work | Done when | State |
|---|---|---|---|
| 1 Research | Official page, guide, CAD pack, whitepaper, Boundary Lab example, forums | Version named, sources hashed | Done. Forums not readable by us |
| 2 Horn | Author's Ath values in `examples/typologies/sawmod_v103_waveguide.yaml` | Wall within 1 mm of his printable part | Done, median 0.36 mm |
| 3 Speaker | `tools/cad/sawmod.py` builds the Rev 1.03 box, bays, slots and sealed chamber round his own throat mesh | Right size, 22 l, closed, all joins exact | Done |
| 4 Proof | Boundary Lab validates it, opens it in its window, solves it on the processor | A solve without errors, looked at against his measurements | Done, see evidence |
| 5 PC | Run the block above, solve on the graphics card | `OK`, and the sound maps look like guide p.5 | **Owner** |
| 6 Tune | Delays, levels and EQ for this box, then a 200-point solve | Sum has no hole at 350 and 1600 Hz | Open |
| 7 Use it | Reference speaker for our own designs, or a search on the knuckle shape | Owner picks | Open |

Publication: tool, config, tests, dossier, evidence and log entries go in one commit, pushed to the branch, remote SHA checked, draft pull request
opened, no dirty files left. JW Sound's files and meshes made from them are never committed.

## Choices made

- **Rebuilt the box instead of using Boundary Lab's example.** The example has an earlier box: 401 mm deep, 31.5 l.
- **Reversed the woofer polarity.** With the example's setting, woofers and mids cancel at 350 Hz. You can flip it back under **Channels**.
- **Kept his throat mesh.** It matches the Rev 1.03 part within 0.28 mm, better than anything we would redraw.
- **Old SAWMOD configs stay.** Stored runs point at them. The new config says it replaces them.
- **No search.** This is a reference. A search on it needs a brief with one constant angle per plane first.

## Owner

1. Fine to keep the SAWMOD whitepaper PDF in this public repo? It was committed in November. His page gives personal use, not redistribution. Nothing was removed.
2. Contacting JW Sound is already on the [list](../../ACTIVE_STATE.md#waiting-for-the-owner). Ask about reuse in the same message.
