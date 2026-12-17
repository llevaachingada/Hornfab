# 05 - Acceptance templates

Every worker returns one of these, filled with real bytes. The orchestrator copies it into the
phase evidence file and into the CONTINUITY entry of the commit that lands the work. Label every
number `[measured]`, `[derived]` or `[inferred]` (skill `hornlab-evidence`).

## Evidence step (read-only or tool run)

```text
Step:            <phase.step> <title>
Decision(s):     D-xx
Interpreter:     <full path>   Imported checkout: <hornlab_search.__file__>
HEAD / dirty:    <sha> / <git status --porcelain line count>
Command:         <exact command, reconstructed if run by a script: say so>
Started/ended:   <UTC> / <UTC>
Exit code:       <n>
Output (bytes):  <pasted, decoded; elisions marked [... N lines elided ...]>
Result:          <counts / verdict>
Stop rule hit?:  no | yes -> NOTES_FOR_SENIOR.md <date heading>
```

## Code step

```text
Step / decision: <phase.step> / D-xx / R-xx
Owned files changed: <list>   Files outside ownership: none | patch in NOTES_FOR_SENIOR.md
Failing test first:  <test id> failed with <bytes>   (required for a bug fix)
Focused tests:       <command> -> <N passed, M failed, K skipped in T s>
Mapped tests:        tools/agent/test_runner.py --mapped output -> <targets run and results>
Identity impact:     none | <which digest moved, and the parity/version evidence>
Production default changed: no   (versions.py diff: empty)
```

## GPU / native job

```text
Job:               <id>  config <path> sha256 <...>
Pre-job block:     gpu free / cpu free / no full-suite lock  (pasted)
VRAM baseline:     <MiB>   peak: <MiB>   shared usage: <MiB>
HORNLAB_GPU_LOCK:  refuse
Run dir:           runs/<...>   provenance.json present: yes/no
Result:            evals <n> valid <n>; best design <hash>; per-plane angle +/- RMS (W1)
Post-job:          gpu-clean done; VRAM back to <MiB>
```

## Gate checkpoint (orchestrator)

```text
Gate G<n>:  PASS | FAIL | BLOCKED
Lines:      <each gate bullet -> PASS/FAIL with evidence path>
Verifier:   Agent X verdicts pasted (required for G1, G3, G4)
Commit:     <sha> touches CONTINUITY.md and ISSUES.md: yes
Next:       <phase.step>
```

## Owner-reserved request (ask in chat, one line)

```text
Owner action needed: <action>. Evidence: <path>. Effect if yes: <one line>. Reversible: <yes/no as the tool shows it>.
```
