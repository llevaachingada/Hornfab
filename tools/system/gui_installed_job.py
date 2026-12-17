"""Installed-speaker GUI job worker (handoff §7): one reviewed build or one deliberate solve.

Usage: ``gui_installed_job.py --runs-root <runs> build|solve <review_id>``

The review record is re-validated inside this child (source, pose, identity, digest); a solve
additionally requires the server-stamped approval record.  An exact stored assembly that
verifies is reused without dispatch.  Otherwise exactly one ``run_installed_session`` call is
made (``mode="build"`` CPU, or ``mode="auto"`` with the approval-bound ``authorized_by``).
The success receipt under ``<runs>/gui_installed/receipts/`` is written only after the session
verifies its own output; any refusal, drift or unverified output exits nonzero.
"""
from __future__ import annotations

import argparse
import json
import os
import sys
import time
import uuid
from pathlib import Path

ROOT = Path(__file__).resolve().parents[2]
if str(ROOT) not in sys.path:
    sys.path.insert(0, str(ROOT))

from hornlab_search.gui import data_installed as INS  # noqa: E402
from hornlab_search.gui import data_installed_plan as P  # noqa: E402
from hornlab_search.gui.data_installed_library import LibraryArgError, scan_case_rows  # noqa: E402
from hornlab_search.system import installed_session as S  # noqa: E402


def _receipts_dir(runs_root: Path) -> Path:
    return runs_root / "gui_installed" / "receipts"


def _write_receipt(runs_root: Path, receipt: dict) -> Path:
    folder = _receipts_dir(runs_root)
    folder.mkdir(parents=True, exist_ok=True)
    target = folder / f"{receipt['review_id']}.json"
    tmp = folder / f".{receipt['review_id']}.{uuid.uuid4().hex}.tmp"
    tmp.write_text(json.dumps(receipt, indent=1, default=str) + "\n", encoding="utf-8")
    os.replace(tmp, target)
    return target


def _stored_reuse_hit(root: Path, runs_root: Path, validated: dict) -> dict | None:
    """An already-verified stored case for this exact assembly (offset match), or None."""
    selection = validated["selection"]
    rows, _ = scan_case_rows(root, runs_root)
    offset = tuple(float(v) for v in selection.pose_offset_mm)
    for row in rows:
        if row["result_state"] != "solved" or row["horn_design"] != selection.design_hash \
                or row["box"] != selection.box:
            continue
        row_offset = row.get("pose_offset_mm")
        if not (isinstance(row_offset, list) and len(row_offset) == 3) \
                or any(abs(float(a) - b) > 1e-3 for a, b in zip(row_offset, offset)):
            continue
        case_dir = validated.get("_case_dir_for", {}).get(row["ref"])
        if case_dir is None:
            try:
                from hornlab_search.gui.data_installed_library import decode_ref
                case_dir = decode_ref(root, row["ref"], runs_root)
            except LibraryArgError:
                continue
        verified = INS.installed_case(root, {"dir": [str(case_dir)]})
        if verified.get("ok"):
            return {"ref": row["ref"], "case": verified["case"], "case_dir": str(case_dir)}
    return None


def execute_review(review_id: str, verb: str, runs_root: Path, root: Path = ROOT, runner=None) -> dict:
    """One reviewed build/solve.  ``runner`` is injectable for tests; production uses the session."""
    started = time.time()
    receipt: dict = {"review_id": review_id, "verb": verb, "started_at": time.strftime("%Y-%m-%dT%H:%M:%SZ", time.gmtime())}
    try:
        # solve=False here: the approval record (checked below) is this dispatch's authority;
        # validate_review(solve=True) would refuse it as an already-approved duplicate.
        validated = P.validate_review(root, runs_root, review_id, solve=False)
    except (LibraryArgError, ValueError) as exc:
        receipt.update(status="refused", error=str(exc))
        _write_receipt(runs_root, receipt)
        return receipt
    selection = validated["selection"]
    identity = validated["physical_identity"]
    receipt.update(physical_identity=identity, design_hash=selection.design_hash,
                   box=selection.box, grid=validated["grid"])
    hit = _stored_reuse_hit(root, runs_root, validated)
    if hit is not None:
        receipt.update(status="reused_existing", reused=True, result_ref=hit["ref"],
                       fields_sha256=hit["case"].get("fields_sha256"),
                       seconds=time.time() - started)
        _write_receipt(runs_root, receipt)
        return receipt
    approval = None
    if verb == "solve":
        approval_path = P.approval_path(runs_root, review_id)
        if not approval_path.is_file():
            receipt.update(status="refused", error="no stamped approval for this review")
            _write_receipt(runs_root, receipt)
            return receipt
        approval = json.loads(approval_path.read_text(encoding="utf-8"))
        if approval.get("digest") != validated["review"].get("digest"):
            receipt.update(status="refused", error="approval digest does not match the reviewed assembly")
            _write_receipt(runs_root, receipt)
            return receipt
    out_dir = P.case_out_dir(runs_root, identity, selection.design_hash)
    session_runs = runs_root
    source_record = validated["review"].get("source") or {}
    if source_record.get("kind") == "run_design" \
            and not (runs_root / str(source_record.get("run", ""))).is_dir():
        session_runs = root / "runs"
    kwargs = dict(out_dir=out_dir, source=validated["source"],
                  mode="build" if verb == "build" else "auto", grid=validated["grid"],
                  runs_root=session_runs)
    if verb == "solve":
        kwargs["authorized_by"] = approval.get("authorized_by") if approval else None
    try:
        result = (runner or S.run_installed_session)(selection, **kwargs)
    except S.SessionRefusal as exc:
        status = "busy" if "GPU" in exc.message or "lock" in exc.message.lower() else "refused"
        receipt.update(status=status, error=exc.message, code=exc.code, remedy=exc.remedy)
        _write_receipt(runs_root, receipt)
        return receipt
    except Exception as exc:  # noqa: BLE001 - any worker failure is a failed receipt, never a success
        receipt.update(status="failed", error=f"{type(exc).__name__}: {exc}")
        _write_receipt(runs_root, receipt)
        return receipt
    case_dir = Path(result.get("case_dir") or (out_dir / "case"))
    verified = None
    if verb == "solve":
        try:
            verified = INS.installed_case(root, {"dir": [str(case_dir)]})
        except Exception:  # noqa: BLE001 - missing/unreadable output is simply unverified
            verified = None
    if verb == "solve" and not (verified and verified.get("ok")):
        receipt.update(status="failed", error="solve output did not verify as a physical field case")
        _write_receipt(runs_root, receipt)
        return receipt
    from hornlab_search.gui.data_installed_library import encode_ref

    try:
        result_ref = encode_ref(root, case_dir)
    except ValueError:
        result_ref = None
    receipt.update(
        status="built" if verb == "build" else ("reused" if result.get("reused") else "solved"),
        reused=bool(result.get("reused")), result_ref=result_ref,
        fields_sha256=result.get("fields_sha256") or (verified or {}).get("case", {}).get("fields_sha256"),
        session_status=result.get("status"), seconds=time.time() - started)
    _write_receipt(runs_root, receipt)
    return receipt


def main(argv=None) -> int:
    parser = argparse.ArgumentParser(prog="gui_installed_job")
    parser.add_argument("--runs-root", required=True)
    parser.add_argument("verb", choices=("build", "solve"))
    parser.add_argument("review_id")
    args = parser.parse_args(argv)
    print(f"gui_installed_job argv: {args.verb} {args.review_id}", flush=True)
    receipt = execute_review(args.review_id, args.verb, Path(args.runs_root))
    print(f"gui_installed_job receipt: {receipt.get('status')} ({receipt.get('error', '')})", flush=True)
    return 0 if receipt.get("status") in ("built", "solved", "reused", "reused_existing") else 2


if __name__ == "__main__":
    raise SystemExit(main())
