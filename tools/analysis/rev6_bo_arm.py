"""Rev 6.2 section 4b: the BO arm runner (turns journal proposals into real solves).

``tools/analysis/rev6_bo_follow.py`` is the proposal half: it proves one strict cohort
identity, fits the locked GP and appends trust-region (TuRBO) proposals to the repository's
``BenchmarkJournal`` (``proposal_journal.jsonl``).  It never meshes, solves or takes the GPU
lock.  This is the missing solve half.

What it does
------------
1. Reads the proposal journal with ``BenchmarkJournal(path).recover()``.  Only ``unresolved``
   records are candidates; the journal is treated as **read-only** (no resolved record is
   appended, no proposal is re-journaled through ``Problem.solve``).
2. Rebuilds every proposal from its recorded ``params`` (``Design(family, params)``) and from
   its unit vector through the run's own space (``space.denormalize(x)``); both rebuilt
   ``design_hash`` values must equal the recorded one.  A mismatch is a typed refusal for
   that proposal, never a crash and never a fabricated solve.
3. Solves through the run's own evaluator: ``hornlab_search.search.evaluate.evaluate`` with
   the run's resolved config (``<run>/config.yaml``), the run's mode, ``run_dir``, dataset
   store and backend.  That call is what appends the standard ``search.ndjson`` row; the
   runner never hand-writes a row and never writes to a different run directory.
4. Resolution is by design hash: the proposal tool's next ``--resume`` finds the row
   (``_resolution``: ``ok`` + finite J -> ``measured``; a row but none measured -> ``refused``;
   no row -> ``pending``).  The runner's only job per proposal is to make that row appear.

Duplicate guard
---------------
The same ``design_hash`` appearing twice in one invocation is a typed refusal.  A row already
present for a hash is skipped and reported as ``already-solved`` (cached); nothing is re-solved
and nothing is fabricated to avoid a cache.

Outcomes vs infrastructure
--------------------------
A geometry/mesh refusal row (``ok: false``, a deterministic kind) is a normal outcome: the arm
continues.  A ``GpuBusyError``, a solve/metrics failure or an exception escaping the evaluator
is an infrastructure abort: the process stops with exit status 3 so an operator can clean up.

Commands
--------
    <venv python> tools/analysis/rev6_bo_arm.py list  --journal <proposal_journal.jsonl>
    <venv python> tools/analysis/rev6_bo_arm.py solve --journal <proposal_journal.jsonl> \\
        --run <run_dir> [--max N] [--dry-run]

``list`` prints every unresolved ``proposal_index``, ``design_hash`` and its ``params`` keys.
``solve --dry-run`` decodes and identity-checks the proposals and prints what it would solve;
it takes no GPU lock and writes nothing.

Interpreter and checkout (mandatory)
------------------------------------
Solves run in the production ``.venv`` with ``PYTHONPATH`` set to the proven runtime copy
(``docs/guides/BAYESIAN_STUDIES_RUNBOOK.md``); the Bayesian environment proposes, this one
solves.  The resolved ``hornlab_search.__file__`` is printed and a ``-wt``/``forks``/
``consolidation-backup``/``hf_stage_hunter`` import is refused (exit 2).  Thread caps and
``HORNLAB_GPU_LOCK`` are set by the caller: this tool sets no global environment.

Exit codes: 0 all resolved/skipped; 2 typed refusal (journal, identity, decode); 3
infrastructure/GPU abort.
"""
from __future__ import annotations

import argparse
import json
import sys
from dataclasses import dataclass
from pathlib import Path

import numpy as np

#: Repo root of THIS file.  Appended, never prepended: a runtime copy of ``hornlab_search``
#: already on PYTHONPATH (or installed editable) wins.
ROOT = Path(__file__).resolve().parents[2]
if str(ROOT) not in sys.path:
    sys.path.append(str(ROOT))

import hornlab_search  # noqa: E402  (path established above)
from hornlab_search.config import load_config  # noqa: E402
from hornlab_search.dataset.store import DatasetStore  # noqa: E402
from hornlab_search.design.space import DesignSpace  # noqa: E402
from hornlab_search.search import rundir  # noqa: E402
from hornlab_search.search.evaluate import (  # noqa: E402
    DETERMINISTIC_KINDS,
    error_kind,
    evaluate,
    make_context,
    read_ndjson,
)
from hornlab_search.search.gpulock import GpuBusyError, gpu_lock  # noqa: E402
from hornlab_search.types import Design  # noqa: E402
from tools.analysis.optimizer_benchmark import (  # noqa: E402
    BenchmarkJournal,
    BenchmarkJournalError,
)

TOOL = "tools/analysis/rev6_bo_arm.py"
REPORT_SCHEMA = "rev6-bo-arm-solve-v1"
MODES = ("screen", "verify", "final", "finalist")
WORKTREE_MARKERS = ("-wt", "forks", "consolidation-backup", "hf_stage_hunter")
EXIT_OK = 0
EXIT_REFUSED = 2
EXIT_ABORT = 3


class ArmRefusal(RuntimeError):
    """A typed refusal: bad journal, unprovable identity, or an undecodable proposal."""

    def __init__(self, message: str, *, kind: str = "refusal"):
        super().__init__(str(message))
        self.kind = str(kind)


class ArmAbort(RuntimeError):
    """An infrastructure abort (GPU busy, solver crash): stop the arm, exit 3."""


# --------------------------------------------------------------------------- small helpers


def imported_from() -> dict:
    """Which ``hornlab_search`` this process imported, and a worktree warning.

    The same check ``rev6_bo_follow.imported_from`` makes; kept here (five lines) so the solve
    path does not import the Bayesian proposal module.
    """
    path = Path(hornlab_search.__file__).resolve()
    text = str(path)
    marker = next((m for m in WORKTREE_MARKERS if m in text), None)
    return {"hornlab_search_file": text, "worktree_marker": marker,
            "warning": (f"hornlab_search imported from a worktree path ({marker}); the runner "
                        "must import the runtime copy via PYTHONPATH" if marker else None)}


def package_root() -> Path:
    """The checkout that owns the imported ``hornlab_search`` package."""
    return Path(hornlab_search.__file__).resolve().parents[1]


def _read_json(path: Path) -> dict:
    try:
        payload = json.loads(Path(path).read_text(encoding="utf-8"))
    except (OSError, ValueError) as exc:
        raise ArmRefusal(f"{path}: unreadable JSON ({type(exc).__name__}: {exc})") from None
    if not isinstance(payload, dict):
        raise ArmRefusal(f"{path}: JSON root is not an object")
    return payload


def _index_of(record: dict) -> int:
    try:
        return int(record.get("proposal_index"))
    except (TypeError, ValueError):
        return -1


# --------------------------------------------------------------------------- proposals


def load_candidates(journal_path) -> dict:
    """Read the proposal journal and return its unresolved records (read-only).

    ``BenchmarkJournal.recover()`` is the tool's own interface: a record without a resolution
    is a proposal awaiting a solve, keyed by ``proposal_index`` and ``design_hash``.  A torn
    tail is reported, never repaired here (the proposal tool owns the journal).
    """
    path = Path(journal_path)
    if not path.is_file():
        raise ArmRefusal(f"{path}: proposal journal not found")
    journal = BenchmarkJournal(path)
    try:
        recovery = journal.recover()
    except BenchmarkJournalError as exc:
        raise ArmRefusal(f"{path}: proposal journal refused: {exc}", kind="journal") from None
    pending = sorted(recovery.unresolved, key=lambda record: (_index_of(record),
                                                             str(record.get("record_id"))))
    return {"journal": str(path), "pending": pending,
            "proposed": len(recovery.proposed), "resolved": len(recovery.resolved),
            "incomplete_tail": bool(recovery.incomplete_tail)}


# --------------------------------------------------------------------------- run identity


@dataclass(frozen=True)
class RunSpec:
    """The run's own resolved solve target, read from the run directory."""

    run_dir: Path
    cfg: object
    space: object
    mode: str
    config_sha: str
    dataset_dir: Path

    @property
    def keys(self) -> tuple[str, ...]:
        return tuple(str(key) for key in self.space.keys())


def resolve_run(run_dir) -> RunSpec:
    """Load ``<run>/config.yaml`` and ``run.json`` and prove they are the same resolved task."""
    path = Path(run_dir).resolve()
    meta = _read_json(path / "run.json")
    if not (path / "config.yaml").is_file():
        raise ArmRefusal(f"{path}: config.yaml missing; the run's resolved task is required")
    if not (path / "search.ndjson").is_file():
        raise ArmRefusal(f"{path}: search.ndjson missing; not a readable screen run")
    try:
        cfg = load_config(path / "config.yaml")
    except Exception as exc:  # noqa: BLE001 - a config failure is a typed refusal
        raise ArmRefusal(f"{path}: config.yaml refused: {type(exc).__name__}: {exc}") from None
    mode = str(meta.get("mode") or "")
    if mode not in MODES:
        raise ArmRefusal(f"{path}: run.json mode {mode!r} is not one of {list(MODES)}")
    config_sha = rundir.config_sha(cfg.raw)
    if meta.get("config_sha") != config_sha:
        raise ArmRefusal(
            f"{path}: run.json config_sha {meta.get('config_sha')!r} != config.yaml "
            f"{config_sha!r}; the run's own resolved config cannot be proven")
    try:
        meta_version = int(meta.get("objective_version"))
    except (TypeError, ValueError):
        meta_version = None
    if meta_version != int(cfg.objective_version):
        raise ArmRefusal(
            f"{path}: score id mismatch: run.json objective_version "
            f"{meta.get('objective_version')!r} != resolved config {cfg.objective_version!r}")
    try:
        space = DesignSpace.from_config(cfg)
    except Exception as exc:  # noqa: BLE001 - a space failure is a typed refusal
        raise ArmRefusal(f"{path}: search space refused: {type(exc).__name__}: {exc}") from None
    dataset_dir = Path(meta.get("dataset_dir") or (package_root() / "dataset"))
    return RunSpec(run_dir=path, cfg=cfg, space=space, mode=mode, config_sha=config_sha,
                   dataset_dir=dataset_dir)


def prove_design(record: dict, spec: RunSpec) -> Design:
    """Rebuild a proposal and prove its recorded ``design_hash`` (section 4b R3).

    Two independent rebuilds through the run's own space: the recorded ``params`` must hash to
    the recorded design, and the recorded unit vector must decode to the same design.  Either
    mismatch is a typed refusal for this proposal.
    """
    expected = record.get("design_hash")
    if not isinstance(expected, str) or not expected:
        raise ArmRefusal("proposal record carries no design_hash", kind="journal")
    params = record.get("params")
    if not isinstance(params, dict) or not params:
        raise ArmRefusal(f"proposal {_index_of(record)}: record carries no params", kind="journal")
    vector = record.get("x")
    if not isinstance(vector, (list, tuple)) or not vector:
        raise ArmRefusal(f"proposal {_index_of(record)}: record carries no unit vector",
                         kind="journal")
    x = np.asarray(vector, dtype=float).reshape(-1)
    if x.size != len(spec.keys) or not np.all(np.isfinite(x)) \
            or np.any((x < 0.0) | (x > 1.0)):
        raise ArmRefusal(
            f"proposal {_index_of(record)}: x is not a finite [0, 1] vector of "
            f"{len(spec.keys)} searched controls (got {x.size})", kind="decode")
    rebuilt = Design(spec.space.family, dict(params))
    if rebuilt.hash() != expected:
        raise ArmRefusal(
            f"proposal {_index_of(record)}: params rebuild design {rebuilt.hash()} != recorded "
            f"{expected}", kind="identity")
    try:
        design = spec.space.denormalize(x)
    except Exception as exc:  # noqa: BLE001 - an undecodable proposal is a typed refusal
        raise ArmRefusal(
            f"proposal {_index_of(record)}: the run's space refused x: "
            f"{type(exc).__name__}: {exc}", kind="decode") from None
    if design.hash() != expected:
        raise ArmRefusal(
            f"proposal {_index_of(record)}: the run's space decodes x to {design.hash()} != "
            f"recorded {expected}", kind="identity")
    return design


# --------------------------------------------------------------------------- the run's evaluator


def backend_kwargs(cfg) -> dict:
    """The backend constructor keywords ``search/cma.py::_prepare`` uses (same run identity)."""
    kw: dict = {"timeout_s": float(cfg.solve.timeout_s)}
    if str(cfg.solve.backend) == "beat_cuda":
        kw["cuda_fused"] = bool(getattr(cfg.solve, "cuda_fused", False))
    threads = getattr(cfg.solve, "julia_threads", None)
    if threads is not None:
        kw["julia_threads"] = int(threads)
    batch = getattr(cfg.solve, "freq_batch_size", None)
    if batch is not None:
        kw["freq_batch_size"] = int(batch)
    return kw


class SolveSession:
    """The run's own solve path: ``evaluate`` with the run's config, store, backend and ctx."""

    def __init__(self, spec: RunSpec, *, store, backend, ctx):
        self.spec = spec
        self.store = store
        self.backend = backend
        self.ctx = ctx

    def evaluate(self, design: Design):
        return evaluate(design, self.spec.space, self.spec.cfg, self.spec.mode,
                        self.spec.run_dir, self.store, self.backend, ctx=self.ctx)

    def close(self) -> None:
        from hornlab_search.solve import worker
        if str(getattr(self.backend, "name", "")).startswith("beat"):
            worker.detach()


def open_session(spec: RunSpec) -> SolveSession:
    """Warm the run's backend and build the evaluator context over the run's own ndjson."""
    from hornlab_search.solve import worker
    from hornlab_search.solve.base import get_backend
    store = DatasetStore(spec.dataset_dir)
    backend = get_backend(spec.cfg.solve.backend, **backend_kwargs(spec.cfg))
    worker.warm(backend)
    ctx = make_context(spec.cfg, store, cache_dir=package_root() / "cache",
                       ndjson=spec.run_dir / "search.ndjson")
    return SolveSession(spec, store=store, backend=backend, ctx=ctx)


# --------------------------------------------------------------------------- the arm


def rows_by_design(run_dir) -> dict:
    """``{design_hash: [row, ...]}`` from the run's own ``search.ndjson`` (torn tail skipped)."""
    grouped: dict[str, list[dict]] = {}
    for row in read_ndjson(Path(run_dir) / "search.ndjson"):
        if not isinstance(row, dict):
            continue
        value = row.get("design_hash")
        if value:
            grouped.setdefault(str(value), []).append(row)
    return grouped


def solve_arm(*, journal, run_dir, max_solves: int | None = None, dry_run: bool = False,
              session_factory=None, print_fn=print) -> dict:
    """Solve every unresolved proposal in ``journal`` through the run's own evaluator."""
    import contextlib

    loaded = load_candidates(journal)
    spec = resolve_run(run_dir)
    existing = rows_by_design(spec.run_dir)
    # A proposal that already has a row is resolved; it must not consume the --max budget.
    all_pending = loaded["pending"]
    pending = [record for record in all_pending
               if not (isinstance(record.get("design_hash"), str)
                       and record["design_hash"] in existing)]
    already_solved = len(all_pending) - len(pending)
    if max_solves is not None:
        if int(max_solves) < 1:
            raise ArmRefusal(f"--max must be >= 1, got {max_solves}", kind="journal")
        pending = pending[:int(max_solves)]
    if loaded["incomplete_tail"]:
        print_fn(f"rev6_bo_arm: WARNING {loaded['journal']} has an incomplete tail; the "
                 "proposal tool repairs it, the runner never writes the journal")
    print_fn(f"rev6_bo_arm: {spec.run_dir}: {len(loaded['pending'])} unresolved proposal(s), "
             f"{len(pending)} candidate(s) this invocation, {already_solved} already solved; "
             f"mode={spec.mode} dataset={spec.dataset_dir}")

    seen: set[str] = set()
    indices: set[int] = set()
    results: list[dict] = []
    counts = {"candidates": len(pending), "solved": 0, "already_solved": already_solved,
              "refused": 0, "dry_run": 0}
    exit_code = EXIT_OK
    session = None
    stack = contextlib.ExitStack()

    def _session():
        """Open the run's evaluator on the first real solve (never for a dry run/skip-only arm)."""
        nonlocal session
        if session is None:
            if session_factory is not None:
                session = session_factory(spec)
            else:
                stack.enter_context(gpu_lock(
                    f"{TOOL} solve --journal {Path(journal)} --run {spec.run_dir}"))
                session = open_session(spec)
                stack.callback(session.close)
        return session

    try:
        for record in pending:
            index = record.get("proposal_index")
            digest = record.get("design_hash")
            if not isinstance(index, int):
                counts["refused"] += 1
                results.append({"proposal_index": index, "design_hash": digest,
                                "status": "refused",
                                "detail": "proposal_index is not an integer"})
                print_fn(f"rev6_bo_arm REFUSED: proposal_index {index!r} is not an integer")
                continue
            if index in indices:
                counts["refused"] += 1
                results.append({"proposal_index": index, "design_hash": digest,
                                "status": "refused",
                                "detail": "duplicate proposal_index in this invocation"})
                print_fn(f"rev6_bo_arm REFUSED: proposal {index} repeats a proposal_index")
                continue
            indices.add(index)
            if isinstance(digest, str) and digest in existing:
                counts["already_solved"] += 1
                results.append({"proposal_index": index, "design_hash": digest,
                                "status": "already-solved",
                                "detail": f"{len(existing[digest])} row(s) already in the run"})
                print_fn(f"rev6_bo_arm skip: proposal {index} {digest} already solved "
                         f"({len(existing[digest])} row(s) in {spec.run_dir / 'search.ndjson'})")
                continue
            if isinstance(digest, str) and digest in seen:
                counts["refused"] += 1
                results.append({"proposal_index": index, "design_hash": digest,
                                "status": "refused",
                                "detail": "duplicate design_hash in this invocation"})
                print_fn(f"rev6_bo_arm REFUSED: proposal {index} repeats design_hash {digest} "
                         "already solved in this invocation")
                continue
            try:
                design = prove_design(record, spec)
            except ArmRefusal as exc:
                counts["refused"] += 1
                results.append({"proposal_index": index,
                                "design_hash": digest if isinstance(digest, str) else None,
                                "status": "refused", "detail": str(exc)})
                print_fn(f"rev6_bo_arm REFUSED: {exc}")
                continue
            if isinstance(digest, str):
                seen.add(digest)
            if dry_run:
                counts["dry_run"] += 1
                results.append({"proposal_index": index, "design_hash": design.hash(),
                                "status": "dry-run", "detail": None,
                                "params_keys": sorted((design.params or {}).keys())})
                print_fn(f"rev6_bo_arm dry-run: proposal {index} {design.hash()} would solve "
                         f"with {len(spec.keys)} searched controls")
                continue
            try:
                ev = _session().evaluate(design)
            except GpuBusyError as exc:
                raise ArmAbort(f"GPU busy: {exc}") from None
            except Exception as exc:  # noqa: BLE001 - any escape is an infrastructure abort
                raise ArmAbort(f"evaluator raised {type(exc).__name__}: {exc}") from None
            kind = error_kind(str(getattr(ev, "error", "") or ""))
            if kind and kind not in DETERMINISTIC_KINDS:
                raise ArmAbort(
                    f"proposal {index} {design.hash()}: evaluator reported {kind!r} "
                    f"({getattr(ev, 'error', '')}); an infrastructure failure is not a refusal")
            status = "solved-cached" if bool(getattr(ev, "cached", False)) else "solved"
            if kind:
                status = "refused-geometry"
            counts["solved"] += 1
            results.append({"proposal_index": index, "design_hash": design.hash(),
                            "status": status, "detail": getattr(ev, "error", "") or None,
                            "objective": float(getattr(ev, "objective", float("nan"))),
                            "cached": bool(getattr(ev, "cached", False))})
            print_fn(f"rev6_bo_arm solve: proposal {index} {design.hash()} {status} "
                     f"J={float(getattr(ev, 'objective', float('nan'))):.6g} "
                     f"cached={bool(getattr(ev, 'cached', False))}")
    except ArmAbort as exc:
        exit_code = EXIT_ABORT
        results.append({"proposal_index": None, "design_hash": None, "status": "aborted",
                        "detail": str(exc)})
        print_fn(f"rev6_bo_arm ABORT: {exc}")
    finally:
        stack.close()
    if exit_code == EXIT_OK and counts["refused"]:
        exit_code = EXIT_REFUSED
    report = {
        "schema": REPORT_SCHEMA, "tool": TOOL,
        "journal": loaded["journal"], "run": str(spec.run_dir),
        "mode": spec.mode, "config_sha": spec.config_sha,
        "dry_run": bool(dry_run), "max": max_solves,
        "pending_total": len(loaded["pending"]),
        "results": results, "counts": counts,
        "rows_before": sum(len(rows) for rows in existing.values()),
        "rows_after": sum(len(rows) for rows in rows_by_design(spec.run_dir).values()),
        "imported": imported_from(), "exit_code": int(exit_code),
    }
    return report


# --------------------------------------------------------------------------- printing


def _print_list(loaded: dict, print_fn=print) -> None:
    for record in loaded["pending"]:
        params = record.get("params") if isinstance(record.get("params"), dict) else {}
        keys = ",".join(sorted(str(key) for key in params)) or "<none>"
        print_fn(f"proposal_index={_index_of(record)}  "
                 f"design_hash={record.get('design_hash')}  params_keys={keys}")
    print_fn(f"rev6_bo_arm list: {len(loaded['pending'])} unresolved proposal(s) of "
             f"{loaded['proposed']} proposed / {loaded['resolved']} resolved in "
             f"{loaded['journal']}")


def _print_solve(report: dict, print_fn=print) -> None:
    counts = report["counts"]
    print_fn(f"rev6_bo_arm: {counts['solved']} solved, {counts['already_solved']} already "
             f"solved, {counts['refused']} refused, {counts['dry_run']} dry-run; rows "
             f"{report['rows_before']} -> {report['rows_after']}; exit {report['exit_code']}")


# --------------------------------------------------------------------------- CLI


def main(argv=None) -> int:
    parser = argparse.ArgumentParser(
        description="Rev 6.2 section 4b BO arm runner (solves journal proposals)")
    sub = parser.add_subparsers(dest="command", required=True)
    p_list = sub.add_parser("list", help="print unresolved proposals (no solve, no GPU)")
    p_list.add_argument("--journal", type=Path, required=True,
                        help="proposal_journal.jsonl written by rev6_bo_follow.py")
    p_solve = sub.add_parser("solve", help="solve unresolved proposals in their own run")
    p_solve.add_argument("--journal", type=Path, required=True,
                         help="proposal_journal.jsonl written by rev6_bo_follow.py")
    p_solve.add_argument("--run", type=Path, required=True,
                         help="the run directory the proposals came from (same dir, same config)")
    p_solve.add_argument("--max", dest="max_solves", type=int, default=None,
                         help="process at most N unresolved proposals in this invocation")
    p_solve.add_argument("--dry-run", action="store_true",
                         help="decode and identity-check the proposals; write nothing")
    args = parser.parse_args(argv)
    imported = imported_from()
    print(f"rev6_bo_arm: hornlab_search = {imported['hornlab_search_file']}")
    if imported["worktree_marker"]:
        print(f"rev6_bo_arm REFUSED: {imported['warning']}", file=sys.stderr)
        return EXIT_REFUSED
    try:
        if args.command == "list":
            _print_list(load_candidates(args.journal))
            return EXIT_OK
        report = solve_arm(journal=args.journal, run_dir=args.run,
                           max_solves=args.max_solves, dry_run=args.dry_run)
        _print_solve(report)
        return int(report["exit_code"])
    except ArmRefusal as exc:
        print(f"rev6_bo_arm REFUSED: {exc}", file=sys.stderr)
        return EXIT_REFUSED


if __name__ == "__main__":
    raise SystemExit(main())
