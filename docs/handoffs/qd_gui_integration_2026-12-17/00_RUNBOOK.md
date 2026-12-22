# RUNBOOK: QD v2 shortlists in the GUI (for a cheap orchestrator with subagents)

*Start here. Read this file top to bottom once, then execute phase by phase. Design rationale:
[01_DESIGN.md](01_DESIGN.md). Paste-ready subagent briefs: [02_BRIEFS.md](02_BRIEFS.md). Written
2026-12-17 against HEAD `aa385c32` on branch `task/rev55-sci-2026-12-11`.*

## Files in this folder

| File | Use |
|---|---|
| `00_RUNBOOK.md` | this file: rules, phases, gates, commands, publication |
| `01_DESIGN.md` | screenshot findings, decisions, architecture, contracts, visual spec, backlog |
| `02_BRIEFS.md` | paste-ready subagent briefs (common preamble + one per lane) |
| `verify_steps.json` | Phase-4 screenshot script for `tools/gui/cdp_shot.mjs` |
| `03_EXISTING_GUI_MAP_2026-12-22.md` | factual evidence map recorded 2026-12-22: CMA-ME connectors, Explorer/DI layout and workflows, explore→select→improve exits, QD v2 data shapes, reusable seams, gaps/open questions (§7) — read before 01_DESIGN if the seams are unfamiliar |

Baseline screenshots of the GUI as it was on 2026-12-17 (before any change):
`scratch/gui_qd_screens_2026-12-17/shots/` with `SHOTLIST.md`, plus the capture tool
`scratch/gui_qd_screens_2026-12-17/cdp_shot.mjs` (Node ≥ 22, headless Chrome via CDP, no npm
dependencies; 2048 × 1120 CSS px at DPR 1.25 by default; `CDP_W/CDP_H/CDP_DPR` override).

## 0. Your role

- **You are the parent integrator.** You alone run `git add/commit/push`. Subagents edit only the
  files their brief owns, run tests and report back. They never run git mutations, never start the
  GUI server on port 8765, and never launch solves or jobs.
- Spawn one subagent per lane with the brief text from 02_BRIEFS.md **verbatim**, plus the
  "Common preamble" at the top of that file. Use model `sonnet` for code lanes (A, B, C, D1, D2, E)
  and `haiku` only for screenshot capture (V-shots). Do not give a lane a file another running lane
  owns (§3).
- Do not redesign. If a brief and the code disagree, the subagent reports the disagreement; you
  decide using 01_DESIGN.md. If still unclear, write it to `NOTES_FOR_SENIOR.md` (append-only) and
  continue with the other lanes.
- **Blocked twice on the same error → stop that lane**, append a dated block to
  `NOTES_FOR_SENIOR.md`, carry on with independent lanes (hard rule 8).

## 1. Rulebook (every lane, every phase)

1. GET routes are read-only and cheap: no solver/mesher/BEM import, no descriptor builds, no
   portfolio recomputation, no writes. Tests assert no `hornlab_search.solve*`/`mesh*` module
   gets imported (copy `tests/test_explorer.py:703`).
2. Generation pinning: an unknown pinned `gen` is a 404; never silently fall back. Unpinned uses
   published CURRENT for QD resolution.
3. Missing data is a typed status inside a 200 (`status:"missing"`, `reason`), never a zero, a blank
   or a dropped row. Unknown gap codes are shown raw.
4. No pooled rank. Curated members are grouped by context; J is always shown with
   `objective_version`; the copy says "comparable only inside this group".
5. Wording: "pick", "shortlist", "in its group", "provisional". Forbidden on curated views:
   "best overall", "winner", "top N", "ranked #k overall", "verified" (they are screen-only).
6. No new launch paths. Hand-offs reuse existing flows; batch = export or command preview only.
   The QD release has `authorizations.verification_proposal = not_authorized`, so batch drafts stay
   hidden for curated lists.
7. Writes: only `runs/explorer/shortlists/` (user shortlists, via POST) and the one committed
   `docs/evidence/qd_archive_elites_2026-12-16/QD_RELEASE.json` (via the builder CLI). Nothing
   else.
8. Never weaken a test, add skips, or widen an assertion (hard rule 7). If an existing test pins a
   shape you extend additively, update the pin to include the new field.
9. Interpreter: `.venv\Scripts\python.exe` always. Thread caps for any pytest run with `-n`:
   `$env:OMP_NUM_THREADS="1"; $env:OPENBLAS_NUM_THREADS="1"; $env:MKL_NUM_THREADS="1"; $env:NUMEXPR_NUM_THREADS="1"; $env:VECLIB_MAXIMUM_THREADS="1"`
10. Paste real terminal output in reports (hard rule 6): test counts lines, not summaries.
11. No GPU is needed anywhere in this plan. Do not touch GPU queues, nights or `runs/` solve data.

## 2. Preflight (you, before Phase 1)

```powershell
cd C:\Users\hunte\Hrns\hornlab-search
git status --short
git rev-parse --abbrev-ref HEAD
git fetch origin; git rev-list --left-right --count HEAD...origin/$(git rev-parse --abbrev-ref HEAD)
```
- Expected: branch `task/rev55-sci-2026-12-11` (or whatever the owner names), `0 0` ahead/behind,
  only the four known untracked files (`PR_BODY.md`, 3 evidence data files): leave them alone.
  This handoff folder must already be committed; if `git status` shows it untracked, commit it first
  as `docs(handoff): QD GUI integration plan` (with the CONTINUITY/ISSUES push rule).
- Other sessions commit campaign check-ins to this branch. Before every commit: `git fetch` and
  `git pull --rebase` only if behind and your tree is clean apart from your staged lane files;
  never force-push.
- Baseline focused tests (record pass counts to compare later):
```powershell
.venv\Scripts\python.exe -m pytest tests/test_explorer.py tests/test_explorer_improve_gui.py tests/test_di_service_api.py tests/test_di_qd_portfolio.py tests/test_gui.py -q -p no:cacheprovider
node tests/explorer_improve.mjs; node tests/explorer_visuals.mjs; node tests/explorer_live_strip.mjs
```
- GUI for manual checks: the Claude preview config `gui-verify-8766` in `.claude/launch.json`
  (port **8766**; never 8765).

## 3. Phases, lanes and file ownership

| Phase | Lanes (run in parallel within a phase) | Owns (only these files may be edited) |
|---|---|---|
| 1 | **A** QD release + routes (backend) | `tools/qd/build_release.py`, `hornlab_search/design_intelligence/qd_release.py`, `hornlab_search/design_intelligence/qd_http.py`, `docs/evidence/qd_archive_elites_2026-12-16/QD_RELEASE.json` (generated), `tests/test_qd_release.py`, `tests/test_qd_http.py`, `tests/data/qd/**` |
| 1 | **B** user shortlists (backend) | `hornlab_search/explorer/shortlists.py`, `tests/test_shortlists.py` |
| 1 | **D1** generation-scoped tray | `hornlab_search/gui/static/tray.js` (new), `hornlab_search/gui/static/explorer.js` (tray code only), `tests/tray_gen.mjs`, `tests/test_tray_gen_gui.py` |
| 1→2 | **W** server wiring (you or Lane A after A+B land) | `hornlab_search/gui/server.py` (route lines only), `tests/test_gui_qd_routes.py` |
| 2 | **C** Shortlists views + shell | `hornlab_search/gui/static/shortlists.js` (new), `hornlab_search/gui/static/app.js` (routes, nav, Home card only), `hornlab_search/gui/static/index.html`, `hornlab_search/gui/static/app.css`, `hornlab_search/gui/static/glossary.js`, `tests/shortlists_view.mjs`, `tests/test_shortlists_gui.py`, `tests/data/qd_dto/**` |
| 2 | **D2** Explorer + horn-page integration and fixes | `hornlab_search/gui/static/explorer.js`, `hornlab_search/gui/static/charts.js`, `hornlab_search/explorer/query.py` (additive `objective_version` on public rows only), `tests/explorer_shortlist_hooks.mjs`, `tests/test_explorer_shortlist_hooks.py` |
| 3 | **E** cross-page hardening | `hornlab_search/gui/static/app.js` (archive view, Elites, Compare), `hornlab_search/gui/static/speakers.js` (only if O5 says so; else report), `hornlab_search/gui/data.py` (only if a helper is needed for R1/R3), `tests/test_gui_hardening_links.py` |
| 4 | **V** verification (tests, screenshots, docs) | `tools/gui/cdp_shot.mjs` (copy), `docs/handoffs/qd_gui_integration_2026-12-17/VERIFY_*.md`, `docs/handoffs/qd_gui_integration_2026-12-17/verify_steps.json`; docs updates listed in §6 |

D1 and D2 both edit `explorer.js` but in **different phases**: D1 finishes and you commit before D2
starts. C and D2 run together: C owns `app.css`; D2 uses only the class names in 01_DESIGN §6.4
and lists any extra styling it needs in its report for you to hand to C (or apply after C lands).

## 4. Phase steps and gates

### Phase 1 (A, B, D1 in parallel)
1. Spawn A, B, D1 with their briefs.
2. Gate when all three report done. Run yourself:
```powershell
.venv\Scripts\python.exe -m pytest tests/test_qd_release.py tests/test_qd_http.py tests/test_shortlists.py tests/test_tray_gen_gui.py tests/test_explorer.py tests/test_explorer_improve_gui.py -q -p no:cacheprovider
node tests/tray_gen.mjs; node tests/explorer_improve.mjs; node tests/explorer_visuals.mjs
git status --short
```
   All green, and `git status` shows only files from the Phase-1 ownership rows (plus the four
   pre-existing untracked files).
3. **Wiring W** (small; do it yourself or re-task Lane A with the W brief): add the `qd` and
   `shortlists` heads in `gui/server.py`, then run `tests/test_gui_qd_routes.py`. Restart the
   preview server (`gui-verify-8766`) and hit, pasting the output:
```powershell
curl.exe -s "http://127.0.0.1:8766/api/qd/releases"
curl.exe -s "http://127.0.0.1:8766/api/qd/portfolio?release=qd-v2-2026-12-16&id=diverse_mechanisms" | .venv\Scripts\python.exe -c "import sys,json;d=json.load(sys.stdin);print(d['schema'],len(d['members']),{m['resolution']['status'] for m in d['members']})"
curl.exe -s "http://127.0.0.1:8766/api/qd/portfolio?release=qd-v2-2026-12-16&id=diverse_mechanisms&gen=nope" -o NUL -w "%{http_code}\n"
```
   Expect `qd-portfolio-view-v1 26 {'published','live_only'}` (or including `drifted`/`absent`
   with reasons) and `404`.
4. **Publication checkpoint P1** (§5).

### Phase 2 (C, D2 in parallel)
1. Give C the DTO examples Lane A produced (`tests/data/qd_dto/*.json`, see A's brief).
2. Gate:
```powershell
node tests/shortlists_view.mjs; node tests/explorer_shortlist_hooks.mjs; node tests/explorer_improve.mjs; node tests/explorer_visuals.mjs; node tests/explorer_live_strip.mjs
.venv\Scripts\python.exe -m pytest tests/test_shortlists_gui.py tests/test_explorer_shortlist_hooks.py tests/test_explorer.py tests/test_explorer_improve_gui.py tests/test_gui.py -q -p no:cacheprovider
```
3. Manual smoke on port 8766 (open in the preview browser): `#/shortlists`,
   `#/shortlists/qd/diverse_mechanisms`, a published member's View horn → horn page shows
   "From shortlist" and the Shortlists box; a live-only member shows the amber chip and its
   tools reason; tick 3 compare boxes in the Explorer → dock → Save as shortlist → it appears
   under Mine.
4. **Publication checkpoint P2**.

### Phase 3 (E)
1. Spawn E. Gate: `tests/test_gui_hardening_links.py` + Phase-2 gate commands.
2. **Publication checkpoint P3**.

### Phase 4 (V: verification and docs)
1. Spawn V-tests (sonnet) to run the full offline suite once:
```powershell
$env:OMP_NUM_THREADS="1"; $env:OPENBLAS_NUM_THREADS="1"; $env:MKL_NUM_THREADS="1"; $env:NUMEXPR_NUM_THREADS="1"; $env:VECLIB_MAXIMUM_THREADS="1"
.venv\Scripts\python.exe -m pytest -m "not slow and not gpu and not crosscheck and not native" -n 6 --dist loadscope -p no:cacheprovider
```
2. Spawn V-shots (**haiku**, capture only; it must not open images) with the V-shots brief: it runs
   `node tools/gui/cdp_shot.mjs docs/handoffs/qd_gui_integration_2026-12-17/verify_steps.json scratch/gui_qd_verify_<date>/shots`
   and writes `SHOTLIST.md`. **You** (or a sonnet reviewer) then look at the PNGs against
   01_DESIGN §6 and the acceptance list in V's brief, and write `VERIFY_<date>.md` with pass/fail
   per item.
3. Docs (V-docs, sonnet): update `docs/CODE_MAP.md` (new modules/routes), `docs/INDEX.md` (this
   handoff folder), `docs/ACTIVE_STATE.md` (one line: shortlists in GUI, status),
   `docs/knowledge/SCORING_REFERENCE.md` **only** to add a pointer that curated QD lists never
   rank across contexts (no policy change), plus the glossary terms if not done by C.
4. **Final publication checkpoint P4** and handback (§7).

## 5. Publication checkpoint (run at P1–P4)

```powershell
git status --short                       # review: only owned files + CONTINUITY/ISSUES
git add <exact paths reported by the lanes of this phase>
# Push rule: the same commit must update docs/CONTINUITY.md (new dated entry at top, status block)
# and docs/ISSUES.md (mirror open GitHub issues). Edit both, then:
git add docs/CONTINUITY.md docs/ISSUES.md
git commit -m "feat(gui): <phase summary>" -m "Validation: <test lines>. WIP: <what is not done>." -m "Co-Authored-By: Claude Opus 5.5 <noreply@anthropic.com>"
git fetch origin; git rev-list --left-right --count HEAD...origin/$(git rev-parse --abbrev-ref HEAD)
git push origin HEAD
git rev-parse HEAD; git ls-remote origin refs/heads/$(git rev-parse --abbrev-ref HEAD)   # SHAs must match
git status --short                       # report anything still dirty, and why
```
Use conventional scopes: `feat(gui)`, `feat(di)`, `feat(explorer)`, `test(gui)`, `docs(handoff)`.
WIP may be pushed with its validation status stated; never claim release readiness; never merge
to `main` from this plan.

## 6. Definition of done

- `#/shortlists` lists the three curated lists of release `qd-v2-2026-12-16` and the user's own
  lists; each curated page shows 26 picks grouped by context, gap bars, sparklines with target
  bands (or the stated reason), resolution chips, drawer with why / chosen over / gaps / identity.
- Every member links to the right horn (key + design_hash checked); live-only picks say so before
  the click; unknown `gen` gives 404; a tampered token gives `stale_identity`.
- Tray is generation-scoped with dock, legend, corridor bands and Save as shortlist; user
  shortlists persist across sessions; export works for curated and user lists.
- Horn page: unified header + source chip, Shortlists box, History additions, corridor-shaded
  coverage chart, equal isobar panels, `+ Shortlist`, gen kept on "Try with a woofer".
- Explorer cards: `QD pick` badge, `J … · v<version>`, mixed-identity banner.
- CMA-ME atlas cell → horn; Elites → Explorer link when exact; Compare has a Horns tab.
- Full offline suite green (pasted), node harnesses green, verification shots reviewed in
  `VERIFY_<date>.md`, docs updated, all pushed, remote SHA verified.

## 7. Handback message (what you report to the owner)

Branch, final SHA (local = remote), phases done, test lines pasted, the `VERIFY_<date>.md` link,
open items (O1–O5 decisions still pending, anything in `NOTES_FOR_SENIOR.md`), and remaining dirty
files with the reason each is left.
