# Collaborator publication register (2026-12-16)

> **Finished, kept as history.** Everything is on `main` now. Status checked 2026-12-26: [register](README.md).

Development snapshot on `task/rev55-sci-2026-12-11`, PR #90. Not a release validation.
Initial preflight: main e8869c4f; canonical c8598eed (191 ahead of main, six ahead of remote branch).
Remaining unique branches: claude/hungry-sinoussi-4bc609 (4), research/hf-speed-2026-12-11 (11), docs/readme-refresh (2), fix/targeted-bo-preflight-2026-11-30 (1), task/08-home-reseed-2026-12-08 (1).
All 11 detached Rev6 runtime trees are clean ancestors; leave them untouched. Cleanup and Explorer already contained in main.

## Artifact policy
Preserve under-10 MB geometry recipes and selected evidence in Git. 127 files (3 oversized evidence files and 124 STEP files) uploaded to [Hugging Face archive directory](https://huggingface.co/datasets/chingadalleva/hornlab-search-data/tree/main/handoffs/2026-12-16-git-consolidation). [ZIP receipt](https://huggingface.co/datasets/chingadalleva/hornlab-search-data/commit/8738c3bae8a206dc31bc96c84b15db545f919737), [remote manifest receipt](https://huggingface.co/datasets/chingadalleva/hornlab-search-data/commit/c754141590f5ffa7aca7cc801739e7f088dcbb1b), [local-in-Git manifest](GIT_CONSOLIDATION_ARCHIVE_MANIFEST_2026-12-16.json). ZIP SHA-256 264751d56b5f0069aab039d6fb0aa8b5fc79eae24bd8faf7b0a19a849e9b269e; 120057295 bytes. Unzip entries prefixed canonical/ into the checkout and build-lane/ into the desired CAD archive root, checking hashes; originals remain locally intact. Root PR_BODY.md and transient .log files retained locally, not source deliverables. No raw solve caches or environments included.

## Validation
Preflight PR #90 docs/test CI failed. Snapshot publication precedes integration and required release validation. No tests claimed by this snapshot.

## Reconciliation by actual content (2026-12-16 18:10 ET)

- Snapshot 02bfac15 verified remote; 806 files captured.
- HF speed branch 7121bfab: 52 touched paths, 20 already identical, 26 absent evidence/research/FDTD files recovered without overwriting current code (six EOF whitespace-only cleanups), six divergent routing/ignore files retain newer canonical policy. HF core implementation/test files were already present identically. See [A10](../evidence/hf_speed_2026-12-11/laneA/A10_STATUS.md) and [B closeout](../evidence/hf_speed_2026-12-11/laneB/CLOSEOUT_2026-12-12.md); no promotion.
- README branch 6d857be3: Pages and screenshots already identical; current README is newer and corrects archive availability, GPU locking and installation details. Retain current text.
- Reseed branch 5d8831ba: all 35 non-routing paths identical; newer canonical logs retained.
- BO preflight fd63ac28: tool and test identical; existing newer guidance retained. Original dated documentation remains available on remote branch.
- Claude infrastructure af910ad5: 69 touched paths, 20 identical; 49 differ including active newer skills, agent tool, CI, and tests. The portability fix tools/data/system_cases.py is identical. Do not import older test skips, old generator source or overwrite newer contracts wholesale. Remaining CI deltas require review against current failures; branch remains available remotely.
- Concurrent QD edits detected after snapshot; left unstaged, untouched. No merge or branch switch performed. All remaining historical branch tips are already remotely accessible.
- GitHub PR #90 docs CI failed on five config tests: test_config.py required optional search.speaker_placement even though owner 2026-12-15 introduced it as opt-in (absent = historical flush placement). Corrected the contract test with explicit absence coverage, not the production default. Full CI and native validation still outstanding; do not merge main yet.

## Local targeted validation
Production .venv/Scripts/python.exe; imported canonical hornlab_search; thread caps 1.

```text
C:\Users\hunte\Hrns\hornlab-search\.venv\Scripts\python.exe
C:\Users\hunte\Hrns\hornlab-search\hornlab_search\__init__.py
.................................................                        [100%]
CONFIG_EXIT=0
.................                                                        [100%]
PLACEMENT_EXIT=0
```

Full CI/native not run locally; prior PR tests pending.

## Follow-up 2026-12-17 00:48 ET

Eight subsequent commits already pushed through 50aff16c. Captured two pending research handoffs, bounds census and scripts, FAV-016 and exact historical config/brief. All 127 archived originals still match manifest. Root PR_BODY.md and three transient logs remain local, oversized files/CAD remain remotely archived; no data deleted. Docs CI passed; full CI run 49984707047: 152 failed, 52 errors, 8681 passed, 114 skipped. Main not release-ready.

## Final evidence sweep 2026-12-17 00:50 ET

The 15 intended follow-up files were included in concurrent integrator commit 656027cc; 922f9e25 normalized trailing whitespace and was verified remote. All 13 named branches matched upstream. Three historical xo220 logs now included; the obsolete root PR_BODY.md remains local (superseded draft, not a deliverable). 127 external assets match manifest; do not delete local originals. CI also reports duplicate test_cli module collection; full/native validation remains open.
