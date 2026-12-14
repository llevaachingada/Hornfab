"""B2 installed dry join: verified StagePlanV1 -> capability-checked dry run ledger.

Why this exists
---------------
`hornlab_search.system.preview_identity.inspect_stage_plan` proves that a stored
`StagePlanV1` packet still matches its own evidence (mesh bytes, driver geometry, pose,
spec) and returns `dispatch_allowed: False`.  Nothing consumed it: the inspector was only
called from its own unit test, so the B2 join ("map one verified plan to a
capability-checked dry run, output the exact join ledger and blockers") did not exist as a
callable artifact.

This tool is that join. It is CPU-only and never stages, solves, writes a case, imports
`blab`, touches a GPU or dispatches anything.

Per packet it records:
  * the plan identity (`plan_id`, `spec_id`) and the evidence digest from the inspector;
  * the per-file sha256 evidence and whether the inspector accepted it;
  * the local Boundary Lab capability token (`probe_boundarylab`, read-only);
  * whether a case directory for the plan exists (the join target), and if so whether it
    is a solved case - absent means a replay miss, not a guess;
  * every blocker that prevents dispatch.

`--selftest` runs the refusal controls the B2 packet names (malformed payload, missing
field, wrong plan_id, stale spec, changed/frozen request, missing mesh evidence, replay
miss). Each control names the exact exception type and reason substring it must produce
(or, for the replay miss, the exact blocker token). A control PASSES only when the join
produces that named refusal; a wrong exception type, a wrong reason, or an unexpected
success FAILS. Every control also asserts `dispatch_allowed is False`.

Case reuse
----------
A `case.json` status string is not reuse evidence. `_case_state` hashes the case files with
the same helper the stage inspector uses (`preview_identity._files_digest`), binds
`mesh.msh` bytes to the sha256 declared in `case.json`, and reports `reuse` as
`label-only, not verified reuse`: the packet carries no independently retained
`fields_sha256`, so field bytes cannot be bound to an independent expectation here. Reuse
is never claimed from the label alone, and the label is distinct from canonical physical
equivalence.

Tokens
------
`BL_CAPABILITY_OK` / `BL_CAPABILITY_MISSING` and
`BLOCKED_BY_FULL_DOMAIN_HORN_MESH_INPUT` are imported/echoed from the modules that own
them. The ledger-only tokens below are defined here because no module exports them yet;
they are ledger vocabulary, not config keys, contract fields or units:

    NO_CASE_FOR_PLAN            no case directory exists for the plan (replay miss)
    CASE_NOT_SOLVED             case exists but its solved status is not byte-backed
    CASE_DIR_ESCAPES_ROOT       case_dir resolves outside the approved root
    BL_PROJECT_NOT_VALIDATED    plan's own bl_validation says the BL project is not validated
    NO_DISPATCH_GRANT           no signed allocation/grant artifact is present
    DRY_EVIDENCE_ONLY           policy: the join never authorises dispatch

Usage:
    .venv\\Scripts\\python.exe tools/analysis/rev6_b2_join.py \
        --packets system_runs/stage_plans_2026-11-30 --out <evidence dir>
    .venv\\Scripts\\python.exe tools/analysis/rev6_b2_join.py --packets <dir> --selftest
"""
from __future__ import annotations

import argparse
import copy
import json
import sys
from pathlib import Path

ROOT = Path(__file__).resolve().parents[2]
if str(ROOT) not in sys.path:
    sys.path.append(str(ROOT))

from hornlab_search.system import contracts as C  # noqa: E402
from hornlab_search.system.boundarylab.probe import (  # noqa: E402
    BL_CAPABILITY_MISSING,
    BL_CAPABILITY_OK,
    probe_boundarylab,
)
from hornlab_search.system.boundarylab.stage import (  # noqa: E402
    BLOCKED_BY_FULL_DOMAIN_HORN_MESH_INPUT,
)
from hornlab_search.system.preview_identity import (  # noqa: E402
    _files_digest,
    inspect_stage_plan,
)

SCHEMA = "hornlab.system.b2_join_ledger.v1"
TOKEN_NO_CASE = "NO_CASE_FOR_PLAN"
TOKEN_NOT_SOLVED = "CASE_NOT_SOLVED"
TOKEN_CASE_ESCAPES = "CASE_DIR_ESCAPES_ROOT"
TOKEN_BL_UNVALIDATED = "BL_PROJECT_NOT_VALIDATED"
TOKEN_NO_GRANT = "NO_DISPATCH_GRANT"
TOKEN_DRY_ONLY = "DRY_EVIDENCE_ONLY"
REUSE_NONE = "none"
REUSE_LABEL_ONLY = "label-only, not verified reuse"
REUSE_REFUSED = "refused"


def _packet_paths(target: Path) -> list[Path]:
    """Only real StagePlanV1 packets (by declared kind); a dir holds other JSON too."""
    import json as _json
    from hornlab_search.system.stage_plan import STAGE_PLAN_KIND

    if target.is_file():
        return [target]
    out = []
    for path in sorted(target.glob("*.json")):
        try:
            if _json.loads(path.read_text(encoding="utf-8")).get("kind") == STAGE_PLAN_KIND:
                out.append(path)
        except (OSError, ValueError):
            continue
    return out


def _capability() -> dict:
    result = probe_boundarylab()
    return {
        "token": result.status,
        "found": bool(result.found),
        "reasons": list(result.capability_missing),
        "roots": [r.to_dict() for r in result.roots],
    }


def _case_state(root: Path, payload: dict, *, files_digest=None) -> dict:
    """Resolve the join target inside `root` and hash its bytes before trusting the label.

    The digest helper is the inspector's own (`preview_identity._files_digest`), so a case
    is judged by the same byte predicate as the stage evidence. `reuse` never says
    "verified": the packet retains no independent `fields_sha256`, so only the mesh binding
    and file presence can be checked here.
    """
    digest = files_digest or _files_digest
    root = Path(root).resolve()
    rel = payload.get("case_dir")
    if not rel:
        return {"path": None, "resolved": None, "exists": False, "contained": True,
                "status": None, "solved": False, "reuse": REUSE_NONE,
                "reuse_detail": "payload declares no case_dir", "byte_evidence": None}
    case_dir = (root / str(rel)).resolve()
    contained = case_dir.is_relative_to(root)
    state = {"path": rel, "resolved": str(case_dir), "exists": case_dir.is_dir(),
             "contained": contained, "status": None, "solved": False,
             "reuse": REUSE_NONE, "reuse_detail": None, "byte_evidence": None}
    if not contained:
        state.update(reuse=REUSE_REFUSED,
                     reuse_detail=f"case_dir resolves outside the approved root {root}")
        return state
    if not state["exists"]:
        state["reuse_detail"] = "no case directory for this plan (replay miss)"
        return state

    case_json = case_dir / "case.json"
    paths = [case_json, case_dir / "fields.npz", case_dir / "mesh.msh"]
    try:
        case = json.loads(case_json.read_text(encoding="utf-8"))
        if not isinstance(case, dict):
            raise ValueError("case.json is not an object")
        state["status"] = case.get("status")
        mesh = case.get("mesh")
        declared = mesh.get("sha256") if isinstance(mesh, dict) else None
        evidence = digest(root, paths)
        case_sha, fields_sha, mesh_sha = (item["sha256"] for item in evidence)
        state["byte_evidence"] = {
            "case_json": case_sha, "fields_npz": fields_sha, "mesh_msh": mesh_sha,
            "declared_mesh_sha256": declared if isinstance(declared, str) else None,
        }
        absent = [item["path"] for item in evidence if item["sha256"] is None]
        if absent:
            raise ValueError("case files missing: " + ", ".join(absent))
        if not paths[1].stat().st_size:
            raise ValueError("fields.npz is empty")
        state["solved"] = bool(state["status"] == "solved" and declared == mesh_sha)
        if state["solved"]:
            state["reuse"] = REUSE_LABEL_ONLY
            state["reuse_detail"] = (
                "case.json status=solved and mesh.msh bytes match its declared sha256; "
                "no independent fields_sha256 is retained in the packet, so field bytes "
                "are hashed but not bound to an independent expectation")
        else:
            state["reuse_detail"] = (
                "solved status is not byte-backed: status="
                f"{state['status']!r} declared mesh sha256 matched={declared == mesh_sha}")
    except (OSError, ValueError, TypeError, KeyError) as exc:
        state["reuse_detail"] = f"case evidence unreadable: {exc}"
    return state


def join_one(root: Path, payload: dict, expected_sha256: str | None = None) -> dict:
    """One packet -> ledger row. Raises only when the inspector refuses the evidence."""
    row: dict = {"source": None, "plan_id": payload.get("plan_id"),
                 "spec_id": payload.get("spec_id"), "candidate_id": payload.get("candidate_id"),
                 "blockers": [], "dispatch_allowed": False}
    inspected = inspect_stage_plan(root, payload, expected_sha256=expected_sha256)
    row["evidence_sha256"] = inspected["evidence_sha256"]
    row["files"] = inspected["files"]
    row["status"] = inspected["status"]
    cap = _capability()
    row["capability"] = cap
    if cap["token"] != BL_CAPABILITY_OK:
        row["blockers"].append(BL_CAPABILITY_MISSING)
    case = _case_state(root, payload)
    row["case"] = case
    if not case["contained"]:
        row["blockers"].append(TOKEN_CASE_ESCAPES)
    elif not case["exists"]:
        row["blockers"].append(TOKEN_NO_CASE)
    elif not case["solved"]:
        row["blockers"].append(TOKEN_NOT_SOLVED)
    validation = payload.get("bl_validation") or {}
    if isinstance(validation, dict) and validation.get("bl_project_validated") is not True:
        row["blockers"].append(TOKEN_BL_UNVALIDATED)
    row["blockers"].append(TOKEN_NO_GRANT)
    row["blockers"].append(TOKEN_DRY_ONLY)
    return row


def _refusal(payload: dict, *, expect: tuple[type, str] | None = None,
             expect_blocker: str | None = None,
             expected_sha256=None) -> tuple[str, bool]:
    """Run one control; PASS requires the exact named refusal.

    `expect` is ``(exception type, required reason substring)``. A different exception
    type or a different reason is a FAIL, and so is an unexpected success. Blocker
    controls pass only when `expect_blocker` is present and dispatch stays disallowed.
    """
    try:
        row = join_one(ROOT, payload, expected_sha256=expected_sha256)
    except Exception as exc:  # noqa: BLE001 - the refusal is the evidence, compared exactly
        if expect is None:
            return f"UNEXPECTED {type(exc).__name__}: {exc}"[:300], False
        want_type, want_reason = expect
        if type(exc) is not want_type:
            return (f"WRONG EXCEPTION {type(exc).__name__} "
                    f"(want {want_type.__name__}): {exc}")[:300], False
        if want_reason not in str(exc):
            return f"WRONG REASON {type(exc).__name__}: {exc}"[:300], False
        return f"refused {type(exc).__name__}: {exc}"[:300], True
    if expect is not None:
        return f"ACCEPTED (blockers {row['blockers']})", False
    if row.get("dispatch_allowed") is not False:
        return "DISPATCH ALLOWED", False
    if expect_blocker in row["blockers"]:
        return f"blocked: {expect_blocker}", True
    return f"NOT BLOCKED (blockers {row['blockers']})", False


def selftest(base: dict) -> list[dict]:
    """B2 refusal controls on a deep copy of one real packet.

    A control that changes the plan body has its declared plan_id recomputed first, so the
    control exercises the check it names instead of dying on the plan-id binding. Each
    control names the exact exception type and reason substring (or blocker token) it must
    produce; a wrong type, a wrong reason or an accepted packet FAILS.
    """
    from hornlab_search.system.stage_plan import StagePlanV1

    controls: list[dict] = []

    def rebind(payload: dict) -> None:
        # The declared plan_id must be removed first: from_dict refuses a stale one before
        # the control can reach the check it names.
        declared = payload.pop("plan_id", None)
        try:
            payload["plan_id"] = StagePlanV1.from_dict(payload).plan_id()
        except Exception:  # noqa: BLE001 - an invalid plan is the refusal we want
            if declared is not None:
                payload["plan_id"] = declared

    def add(name: str, mutate, *, expect=None, expect_blocker=None, expected_sha256=None,
            rebind_after=True):
        payload = copy.deepcopy(base)
        mutate(payload)
        if rebind_after and payload:
            rebind(payload)
        message, ok = _refusal(payload, expect=expect, expect_blocker=expect_blocker,
                               expected_sha256=expected_sha256)
        controls.append({"control": name, "ok": ok, "result": message})

    add("malformed: json is not a stage plan", lambda p: p.clear(), rebind_after=False,
        expect=(C.DataQualityError, "kind must be"))
    add("missing field: drop pose", lambda p: p.pop("pose", None),
        expect=(C.DataQualityError, "missing required key(s) ['pose']"))
    add("wrong plan_id", lambda p: p.__setitem__("plan_id", "0" * 16), rebind_after=False,
        expect=(C.DataQualityError, "declared plan_id"))
    add("stale spec: declared spec_id does not match the body",
        lambda p: p.__setitem__("spec_id", "0" * 16),
        expect=(ValueError, "stale stage spec"))
    add("changed/frozen request", lambda p: None, expected_sha256="0" * 64, rebind_after=False,
        expect=(ValueError, "stage evidence differs from frozen request"))
    add("missing mesh evidence",
        lambda p: p.__setitem__("horn_mesh_path", "scratch/does_not_exist/mesh.msh"),
        expect=(ValueError, "mesh evidence missing"))
    add("replay miss: no case dir",
        lambda p: p.__setitem__("case_dir", "system_runs/system/no_such_experiment/no_such_case"),
        expect_blocker=TOKEN_NO_CASE)
    return controls


def render(rows: list[dict], controls: list[dict]) -> str:
    lines = ["# B2 installed dry join ledger", "",
             "Zero dispatch: every row is `dispatch_allowed: false` by policy.", "",
             "Case reuse is never claimed from a status string: a case is labelled",
             "`label-only, not verified reuse` unless an independent `fields_sha256` is retained.",
             "",
             "| plan_id | spec_id | evidence sha16 | capability | case | reuse | blockers |",
             "|---|---|---|---|---|---|---|"]
    for row in rows:
        case = row.get("case") or {"exists": False, "solved": False, "reuse": "none"}
        if not case.get("contained", True):
            case_txt = "ESCAPES_ROOT"
        else:
            case_txt = "solved" if case.get("solved") else (
                "present" if case.get("exists") else "MISSING")
        lines.append("| `{p}` | `{s}` | `{e}` | {c} | {case} | {reuse} | {b} |".format(
            p=row.get("plan_id"), s=row.get("spec_id"),
            e=(row.get("evidence_sha256") or ""),
            c=(row.get("capability") or {}).get("token", "n/a"), case=case_txt,
            reuse=case.get("reuse", "none"),
            b=", ".join(row["blockers"])))
    if controls:
        lines += ["", "## Refusal controls", "",
                  "| control | result | ok |", "|---|---|---|"]
        for c in controls:
            lines.append(f"| {c['control']} | {c['result']} | {'PASS' if c['ok'] else 'FAIL'} |")
    return "\n".join(lines) + "\n"


def main(argv: list[str] | None = None) -> int:
    ap = argparse.ArgumentParser(
        description="B2 installed dry join: verified StagePlanV1 -> dry ledger (zero dispatch).",
        epilog=("Selftest (documented here so it needs no other source):\n"
                "  .venv\\Scripts\\python.exe tools/analysis/rev6_b2_join.py "
                "--packets system_runs/stage_plans_2026-11-30 --selftest\n"
                "Exit 0 only when every refusal control produced its exact named refusal."),
        formatter_class=argparse.RawDescriptionHelpFormatter)
    ap.add_argument("--packets", required=True, type=Path,
                    help="one StagePlanV1 packet file, or a directory holding packets")
    ap.add_argument("--out", type=Path, default=None,
                    help="write join_ledger.json and JOIN_LEDGER.md to this directory")
    ap.add_argument("--selftest", action="store_true",
                    help="run the B2 refusal controls; exit non-zero if any control FAILs")
    args = ap.parse_args(argv)

    root = ROOT
    paths = _packet_paths(args.packets)
    if not paths:
        print(f"no packets under {args.packets}", file=sys.stderr)
        return 2
    rows: list[dict] = []
    for path in paths:
        payload = json.loads(path.read_text(encoding="utf-8"))
        try:
            row = join_one(root, payload)
        except Exception as exc:  # noqa: BLE001 - a refused packet is a ledger row
            row = {"source": path.name, "plan_id": payload.get("plan_id"),
                   "spec_id": payload.get("spec_id"), "dispatch_allowed": False,
                   "blockers": ["REFUSED"], "refusal": f"{type(exc).__name__}: {exc}"[:400]}
        else:
            row["source"] = path.name
        row["source"] = row.get("source") or path.name
        rows.append(row)

    controls: list[dict] = []
    if args.selftest:
        base_payload = json.loads(paths[0].read_text(encoding="utf-8"))
        controls = selftest(base_payload)

    text = render(rows, controls)
    print(text)
    if args.out is not None:
        args.out.mkdir(parents=True, exist_ok=True)
        (args.out / "join_ledger.json").write_text(
            json.dumps({"schema": SCHEMA, "rows": rows, "controls": controls}, indent=1),
            encoding="utf-8")
        (args.out / "JOIN_LEDGER.md").write_text(text, encoding="utf-8")
        print(f"wrote {args.out / 'join_ledger.json'} and JOIN_LEDGER.md")
    failed = [c for c in controls if not c["ok"]]
    return 1 if failed else 0


if __name__ == "__main__":
    raise SystemExit(main())
