"""Matched cold-start benchmark: plain random (Sobol) search, CMA-ES and TuRBO on real horn solves.

Every replicate starts with the same ``N_INIT`` random horns, charged to every arm. CMA-ES and TuRBO
then start from the best of them. All arms get the same number of valid solves. Earlier comparisons
gave TuRBO a large CMA archive and started CMA at a converged design, so they could not say which
method searches better.

TuRBO uses the repository's own GP, acquisition and trust-region code. CMA-ES is pycma with the same
box handling and redraw-on-refusal rule as ``search/cma.py``. Run it with the Bayesian environment:

    <bayes python> tools/analysis/optimizer_benchmark.py arm    --problem fav008 --rep 1 --arm cma
    <bayes python> tools/analysis/optimizer_benchmark.py noise  --problem fav008
    <bayes python> tools/analysis/optimizer_benchmark.py verify --problem fav008
    <bayes python> tools/analysis/optimizer_benchmark.py cohort --config RUN/config.yaml --run RUN_A RUN_B --out cohort.json
    <any python>   tools/analysis/optimizer_benchmark.py report

``noise`` solves 16 nearly identical horns along a short line: the scatter about a smooth curve is the
numerical noise an optimizer sees. ``verify`` re-solves each arm's winner plus a spread of other horns
on the finer frequency grid, to test whether the fast score ranks horns correctly.
"""
from __future__ import annotations

import argparse
import hashlib
import json
import os
import sys
import time
from dataclasses import dataclass
from pathlib import Path
from types import SimpleNamespace

import numpy as np

ROOT = Path(__file__).resolve().parents[2]
sys.path.insert(0, str(ROOT))
OUT = ROOT / "runs" / "optimizer_benchmark_home_goal_2026-12-08"
#: The owner's goal: hold one constant angle, H 75-85 and V 45-55, 500 mm wide. The first arms used the old 60-90 corridor.
BRIEF = ROOT / "examples/briefs/home_two_way_2026-12-08/home_two_way_80x50_xo900_w500_steady.yaml"
PROBLEMS = {"fav008": "examples/typologies/fav008_compact_xo1000_2026-11-29/fav008_roll_v2_size5_cont_s91354.yaml",
            "crowe_x": "examples/typologies/cd_v11_completion_2026-11-20/cd11c__crowe_x_osse_cd.yaml"}
ARMS = ("sobol", "cma", "turbo")
N_INIT, N_TOTAL, SIGMA0 = 20, 80, 0.2
MAX_DRAWS = 20 * N_TOTAL
VERIFY_SPREAD = 8


class Stop(Exception):
    """The arm's budget is spent."""


JOURNAL_SCHEMA = "optimizer-benchmark-journal-v1"
JOURNAL_NAME = "proposal_journal.jsonl"
JOURNAL_OUTCOMES = ("pending", "measured", "cached", "geometry_refusal",
                    "solver_failure", "interrupted", "unknown")


class BenchmarkHold(RuntimeError):
    """A typed, non-fabricated stop (currently a locked-model refusal)."""

    def __init__(self, reason: str, detail=None, diagnostics=None):
        super().__init__(f"{reason}: {detail}" if detail else str(reason))
        self.reason = str(reason)
        self.detail = None if detail is None else str(detail)
        self.diagnostics = dict(diagnostics or {})


class BenchmarkJournalError(RuntimeError):
    """The append-only evidence is unreadable or contradictory."""


class BenchmarkJournalConflict(BenchmarkJournalError):
    """Two different proposals/resolutions claim the same idempotency key."""


def _journal_default(value):
    if isinstance(value, np.ndarray):
        return value.tolist()
    if isinstance(value, np.generic):
        return value.item()
    raise TypeError(f"{type(value).__name__} is not JSON serializable")


def _journal_canonical(payload) -> str:
    return json.dumps(payload, sort_keys=True, separators=(",", ":"), allow_nan=False,
                      default=_journal_default)


@dataclass(frozen=True)
class JournalRecovery:
    """Typed recovery view; ``unresolved`` is never a measured row."""

    proposed: tuple
    resolved: tuple
    completed: tuple
    unresolved: tuple
    interrupted: tuple
    incomplete_tail: bool
    path: str

    @property
    def restorable_rows(self):
        return tuple(row for _proposal, row in self.completed)


class BenchmarkJournal:
    """Durable append-only proposal journal for the benchmark harness.

    One ``proposed`` record is fsynced **before** the evaluator is called and carries the
    exact unit-box vector, ordered free keys, bounds/transform identity, algorithm/policy,
    objective/fitness identity, source/fidelity, seed, proposal index and an explicit
    coordinate-status label.  A second ``resolved`` record is appended after the outcome.
    A crash between the two leaves a typed unresolved proposal; recovery never invents a
    measurement or treats the unknown evaluation as a failure penalty.
    """

    def __init__(self, path):
        self.path = Path(path)
        self.path.parent.mkdir(parents=True, exist_ok=True)

    def _read(self):
        if not self.path.exists():
            return [], False, 0
        data = self.path.read_bytes()
        if not data:
            return [], False, 0
        complete = data.endswith(b"\n")
        if complete:
            payload, offset = data, len(data)
        else:
            index = data.rfind(b"\n")
            payload = data[:index + 1] if index >= 0 else b""
            offset = len(payload)
        records = []
        try:
            text = payload.decode("utf-8")
        except UnicodeDecodeError as exc:
            raise BenchmarkJournalError(f"journal is not UTF-8: {exc}") from exc
        for line_number, line in enumerate(text.splitlines(), start=1):
            if not line.strip():
                continue
            try:
                record = json.loads(line)
            except ValueError as exc:
                raise BenchmarkJournalError(
                    f"journal line {line_number} is not valid JSON: {exc}") from exc
            if not isinstance(record, dict):
                raise BenchmarkJournalError(
                    f"journal line {line_number} is not a JSON object")
            if record.get("schema") != JOURNAL_SCHEMA:
                raise BenchmarkJournalError(
                    f"journal line {line_number} has an unknown schema")
            records.append(record)
        return records, (not complete and bool(data[offset:])), offset

    def records(self):
        return self._read()[0]

    def repair_incomplete_tail(self) -> bool:
        """Truncate an incomplete trailing line; complete records are never rewritten."""
        records, incomplete, offset = self._read()
        if not incomplete:
            return False
        with self.path.open("r+b") as handle:
            handle.truncate(offset)
            handle.flush()
            os.fsync(handle.fileno())
        return True

    def _append(self, record):
        line = (_journal_canonical(record) + "\n").encode("utf-8")
        descriptor = os.open(self.path, os.O_APPEND | os.O_CREAT | os.O_WRONLY, 0o666)
        try:
            written = 0
            while written < len(line):
                written += os.write(descriptor, line[written:])
            os.fsync(descriptor)
        finally:
            os.close(descriptor)

    def recover(self) -> JournalRecovery:
        records, incomplete, _offset = self._read()
        proposed = {}
        resolved = {}
        for record in records:
            event = record.get("event")
            record_id = record.get("record_id")
            if not isinstance(record_id, str) or not record_id:
                raise BenchmarkJournalError("journal record lacks record_id")
            if event == "proposed":
                if record_id in proposed:
                    raise BenchmarkJournalError(
                        f"duplicate proposal record {record_id}")
                proposed[record_id] = record
            elif event == "resolved":
                if record_id in resolved:
                    raise BenchmarkJournalError(
                        f"duplicate resolution record {record_id}")
                if record_id not in proposed:
                    raise BenchmarkJournalError(
                        f"resolution {record_id} has no proposal record")
                resolved[record_id] = record
            else:
                raise BenchmarkJournalError(f"unknown journal event {event!r}")
        completed = []
        unresolved = []
        interrupted = []
        for record_id, proposal in proposed.items():
            resolution = resolved.get(record_id)
            if resolution is None:
                unresolved.append(proposal)
            elif resolution.get("outcome") in ("measured", "cached"):
                completed.append((proposal, resolution))
            elif resolution.get("outcome") == "interrupted":
                interrupted.append((proposal, resolution))
        return JournalRecovery(
            proposed=tuple(proposed.values()), resolved=tuple(resolved.values()),
            completed=tuple(completed), unresolved=tuple(unresolved),
            interrupted=tuple(interrupted), incomplete_tail=bool(incomplete),
            path=str(self.path))

    def propose(self, *, x, ordered_keys, bounds, bounds_identity, transform_identity,
                algorithm, policy, objective_id, fitness_id, source, fidelity, seed,
                proposal_index, coordinate_status="exact", valid_count=None, arm=None,
                design_hash=None, params=None) -> str:
        vector = [float(v) for v in np.asarray(x, dtype=float).reshape(-1)]
        if not vector or not all(np.isfinite(vector)) or any(v < 0.0 or v > 1.0 for v in vector):
            raise BenchmarkJournalError("proposal x must be a finite unit-box vector")
        if coordinate_status not in ("exact", "reconstructed", "unverified"):
            raise BenchmarkJournalError(f"unknown coordinate status {coordinate_status!r}")
        payload = {
            "x": vector,
            "x_exact": coordinate_status == "exact",
            "coordinate_status": coordinate_status,
            "ordered_keys": [str(k) for k in ordered_keys],
            "bounds": bounds,
            "bounds_identity": str(bounds_identity),
            "transform_identity": str(transform_identity),
            "algorithm": str(algorithm),
            "policy": str(policy),
            "objective_id": str(objective_id),
            "fitness_id": str(fitness_id),
            "source": str(source),
            "fidelity": str(fidelity),
            "seed": int(seed),
            "proposal_index": int(proposal_index),
            "valid_count": None if valid_count is None else int(valid_count),
            "arm": None if arm is None else str(arm),
            "design_hash": None if design_hash is None else str(design_hash),
            "params": params,
        }
        record_id = hashlib.sha256(_journal_canonical(payload).encode("utf-8")).hexdigest()
        records = self.records()
        for record in records:
            if record.get("event") != "proposed":
                continue
            if record.get("record_id") == record_id:
                return record_id
            if (record.get("algorithm"), record.get("seed"), record.get("proposal_index")) == (
                    payload["algorithm"], payload["seed"], payload["proposal_index"]):
                raise BenchmarkJournalConflict(
                    "a different proposal already claims this algorithm/seed/index")
        self._append({"schema": JOURNAL_SCHEMA, "event": "proposed",
                      "record_id": record_id, "outcome": "pending", **payload})
        return record_id

    def resolve(self, record_id: str, *, outcome: str, J=None, design_hash=None,
                params=None, error=None):
        if outcome not in JOURNAL_OUTCOMES or outcome in ("pending",):
            raise BenchmarkJournalError(f"invalid resolution outcome {outcome!r}")
        if outcome in ("measured", "cached"):
            try:
                value = float(J)
            except (TypeError, ValueError) as exc:
                raise BenchmarkJournalError(
                    "a measured/cached resolution requires a finite J") from exc
            if not np.isfinite(value):
                raise BenchmarkJournalError(
                    "a measured/cached resolution requires a finite J")
        else:
            value = None
        resolution = {"schema": JOURNAL_SCHEMA, "event": "resolved",
                      "record_id": str(record_id), "outcome": str(outcome),
                      "J": value, "design_hash": None if design_hash is None else str(design_hash),
                      "params": params, "error": None if error is None else str(error)}
        records, _incomplete, _offset = self._read()
        proposed = [r for r in records
                    if r.get("event") == "proposed" and r.get("record_id") == record_id]
        if not proposed:
            raise BenchmarkJournalError(
                f"cannot resolve unknown proposal {record_id!r}")
        signature = (resolution["outcome"], resolution["J"], resolution["design_hash"],
                     resolution["error"])
        for record in records:
            if record.get("event") == "resolved" and record.get("record_id") == record_id:
                prior = (record.get("outcome"), record.get("J"),
                         record.get("design_hash"), record.get("error"))
                if prior == signature:
                    return
                raise BenchmarkJournalConflict(
                    "proposal was already resolved with a different outcome")
        self._append(resolution)

    def mark_interrupted(self, record_id: str, error=None):
        self.resolve(record_id, outcome="interrupted", error=error)

    def resume_rows(self):
        """Rows safely reconstructed from resolved measured/cached proposals."""
        recovery = self.recover()
        rows = []
        for proposal, resolution in recovery.completed:
            try:
                J = float(resolution["J"])
            except (TypeError, ValueError, KeyError):
                continue
            rows.append({
                "n": len(rows), "source": proposal.get("source"),
                "J": J, "design": resolution.get("design_hash"),
                "x": [float(v) for v in proposal["x"]],
                "x_exact": True, "coordinate_status": "exact",
                "record_id": proposal.get("record_id"),
            })
        return rows


class Problem:
    """Real evaluations through the production evaluator, with one budget counter."""

    def __init__(self, name: str, folder: Path, mode: str = "screen", budget: int = N_TOTAL,
                 cache: str = "shared", *, arm: str | None = None, seed: int = 0,
                 journal: BenchmarkJournal | None = None):
        from hornlab_search.config import load_config
        from hornlab_search.dataset.store import DatasetStore
        from hornlab_search.design.space import DesignSpace
        from hornlab_search.search import cma as search_cma
        self.cfg = load_config(ROOT / PROBLEMS[name], brief=BRIEF)
        self.space = DesignSpace.from_config(self.cfg)
        self.d, self.mode, self.budget = len(search_cma.free_search_keys(self.cfg)), mode, budget
        self.store = DatasetStore(ROOT / "dataset")
        # The Bayesian environment has no bempp, and an unknown SHA turns the shared solve cache off.
        # These solves use beat_cuda only, so say "not installed" and let the arms share their first horns.
        from hornlab_search.search.evaluate import collect_lib_shas
        shas = collect_lib_shas()
        if shas.get("hornlab_bempp_bem") == "unknown":
            shas["hornlab_bempp_bem"] = "not-installed"
        self.run_dir, self.backend, self.ctx = search_cma._prepare(
            self.cfg, folder, mode, None, self.store, OUT / "cache" / name / cache, 0.0, "optimizer_benchmark",
            ROOT / PROBLEMS[name], shas)
        self.rows: list[dict] = []
        self.draws = self.failures = 0
        self.arm = arm
        self.seed = int(seed)
        self.proposal_index = 0
        self.journal = journal if journal is not None else BenchmarkJournal(folder / JOURNAL_NAME)
        self.identity = self._identity()

    def _identity(self) -> dict:
        from hornlab_search.objective.replay import brief_content_hash
        from hornlab_search.search import rundir
        keys = [str(k) for k in self.space.keys()]
        bounds = {}
        for key, bound in sorted(self.space.bounds.items()):
            bounds[str(key)] = {"lo": float(bound.lo), "hi": float(bound.hi),
                                "log": bool(bound.log), "search": bool(bound.search)}
        config_sha = rundir.config_sha(self.cfg.raw)
        try:
            brief_content = brief_content_hash(self.cfg.brief) if self.cfg.brief else None
        except (TypeError, ValueError):
            brief_content = None
        brief_file_sha = None
        if BRIEF is not None and BRIEF.is_file():
            brief_file_sha = hashlib.sha256(BRIEF.read_bytes()).hexdigest()
        objective_version = int(self.cfg.objective_version)
        fitness = str(getattr(self.cfg.search, "fitness", "") or "")
        source = str(self.cfg.solve.backend)
        bounds_payload = {"ordered_keys": keys, "bounds": bounds, "config_sha": config_sha,
                          "space": type(self.space).__name__, "objective_version": objective_version,
                          "fitness": fitness}
        transform_payload = {"space": type(self.space).__name__, "config_sha": config_sha,
                             "generator": getattr(self.cfg, "generator", None),
                             "brief_content_hash": brief_content,
                             "objective_version": objective_version, "fitness": fitness}
        return {
            "ordered_keys": keys, "bounds": bounds,
            "bounds_identity": hashlib.sha256(
                _journal_canonical(bounds_payload).encode("utf-8")).hexdigest(),
            "transform_identity": hashlib.sha256(
                _journal_canonical(transform_payload).encode("utf-8")).hexdigest(),
            "config_sha": config_sha, "brief_content_hash": brief_content,
            "brief_file_sha256": brief_file_sha, "objective_version": objective_version,
            "fitness": fitness, "source": source, "fidelity": self.mode,
            "space": type(self.space).__name__,
        }

    def solve(self, x, source: str, *, algorithm: str | None = None, seed: int | None = None,
              proposal_index: int | None = None) -> float | None:
        """J of a valid horn, or None for a refused shape (refusals cost no budget).

        The exact proposal is fsynced in the durable journal **before** the evaluator is
        called; the outcome is appended afterwards.  An unresolved record is an explicit
        ``interrupted`` evaluation, never a fabricated measurement.
        """
        from hornlab_search.search.cma import _refusal
        from hornlab_search.search.evaluate import evaluate
        if len(self.rows) >= self.budget or self.draws >= MAX_DRAWS:
            raise Stop
        self.draws += 1
        index = int(self.proposal_index if proposal_index is None else proposal_index)
        self.proposal_index = max(self.proposal_index, index + 1)
        effective_seed = int(self.seed if seed is None else seed)
        effective_algorithm = algorithm or {
            "init": "sobol", "sobol": "sobol", "cma": "cma", "turbo": "turbo",
            "noise": "fixed", "verify": "fixed"}.get(str(source), "unknown")
        vector = np.clip(np.asarray(x, float), 0.0, 1.0)
        pre_design_hash = None
        pre_params = None
        try:
            pre_design = self.space.denormalize(vector)
            pre_design_hash = pre_design.hash()
            pre_params = dict(getattr(pre_design, "params", {}) or {})
        except (TypeError, ValueError, AttributeError):
            # The evaluator remains authoritative; a cheap pre-decode failure must not
            # prevent the exact proposal vector from being journaled.
            pass
        record_id = self.journal.propose(
            x=vector.tolist(), ordered_keys=self.identity["ordered_keys"],
            bounds=self.identity["bounds"],
            bounds_identity=self.identity["bounds_identity"],
            transform_identity=self.identity["transform_identity"],
            algorithm=effective_algorithm,
            policy=JOURNAL_POLICY_LABELS.get(effective_algorithm, "unknown"),
            objective_id=f"objective-v{self.identity['objective_version']}",
            fitness_id=f"objective-v{self.identity['objective_version']}:"
                       f"{self.identity['fitness'] or 'native'}",
            source=str(source), fidelity=self.identity["fidelity"],
            seed=effective_seed, proposal_index=index, coordinate_status="exact",
            valid_count=len(self.rows), arm=self.arm,
            design_hash=pre_design_hash, params=pre_params)
        try:
            for _ in range(2):
                ev = evaluate(self.space.denormalize(vector), self.space, self.cfg, self.mode,
                              self.run_dir, self.store, self.backend, ctx=self.ctx)
                if not ev.error or _refusal(ev):
                    break
        except Exception as exc:  # noqa: BLE001 - a dispatched evaluation with no resolution
            self.journal.resolve(record_id, outcome="unknown",
                                 error=f"{type(exc).__name__}: {exc}")
            raise
        if ev.error:
            if not _refusal(ev):
                self.failures += 1
                self.journal.resolve(record_id, outcome="solver_failure", error=ev.error)
                if self.failures >= 3:
                    raise RuntimeError(f"three solver failures; last: {ev.error[:300]}")
            else:
                self.journal.resolve(record_id, outcome="geometry_refusal", error=ev.error)
            return None
        J = float(ev.objective)
        if not np.isfinite(J):
            self.journal.resolve(record_id, outcome="unknown",
                                 error="evaluation returned a nonfinite objective")
            raise RuntimeError("evaluation returned a nonfinite objective")
        outcome = "cached" if bool(getattr(ev, "cached", False)) else "measured"
        self.journal.resolve(record_id, outcome=outcome, J=J, design_hash=ev.design_hash,
                             params=getattr(ev, "params", None))
        self.rows.append({"n": len(self.rows), "source": source, "J": J, "design": ev.design_hash,
                          "x": vector.tolist(), "x_exact": True, "coordinate_status": "exact",
                          "record_id": record_id})
        print(f"{len(self.rows)}/{self.budget} {source} J={J:.4f}", flush=True)
        return J

    def resume_from_journal(self) -> dict:
        """Restore measured rows and mark any unresolved proposal as typed ``interrupted``."""
        recovery = self.journal.recover()
        for proposal in recovery.unresolved:
            self.journal.mark_interrupted(
                proposal["record_id"],
                error="process restarted before an evaluation resolution was recorded")
        restored = self.journal.resume_rows()
        seen = {(row.get("design"), tuple(np.round(np.asarray(row["x"], dtype=float), 12)))
                for row in self.rows}
        added = 0
        initial = 0
        for row in restored:
            key = (row.get("design"), tuple(np.round(np.asarray(row["x"], dtype=float), 12)))
            if key in seen:
                continue
            seen.add(key)
            self.rows.append(row)
            added += 1
            if row.get("source") == "init":
                initial += 1
        if recovery.proposed:
            self.proposal_index = max(
                self.proposal_index,
                max(int(item.get("proposal_index", 0)) + 1 for item in recovery.proposed))
            self.draws = max(self.draws, self.proposal_index)
        return {"restored": added, "interrupted": len(recovery.unresolved),
                "initial": initial, "incomplete_tail": recovery.incomplete_tail}

    def best(self) -> dict:
        return min(self.rows, key=lambda r: r["J"])


#: Informational policy labels recorded in the journal.  The benchmark bypasses the
#: production provider/study dispatcher, so each label names what actually ran.
JOURNAL_POLICY_LABELS = {
    "turbo": "turbo_pool_v1",
    "cma": "cma",
    "sobol": "sobol",
    "fixed": "fixed",
}


def sobol(d: int, seed: int, n: int) -> np.ndarray:
    from scipy.stats import qmc
    return qmc.Sobol(d, scramble=True, seed=seed).random(n)


def run_sobol(p: Problem, points: np.ndarray, start: int, seed: int = 0) -> None:
    if hasattr(p, "seed"):
        p.seed = int(seed)
    for x in points[start:]:
        p.solve(x, "sobol")


def run_cma(p: Problem, seed: int) -> None:
    import cma
    if hasattr(p, "seed"):
        p.seed = int(seed)
    es = cma.CMAEvolutionStrategy(p.best()["x"], SIGMA0, {"bounds": [0.0, 1.0], "seed": seed, "verbose": -9,
                                                        "tolfun": 0.0, "tolfunhist": 0.0, "tolflatfitness": 10**9})
    while not es.stop():
        X, F = es.ask(), []
        for i, x in enumerate(X):
            J = p.solve(x, "cma")
            while J is None:                       # same rule as the product: redraw a refused shape
                X[i] = es.ask(1)[0]
                J = p.solve(X[i], "cma")
            F.append(J)
        es.tell(X, F)


def run_turbo(p: Problem, seed: int) -> None:
    from hornlab_search.bo import turbo
    from hornlab_search.bo.acquisition import build_acquisition, evaluate_candidates, stable_argmax
    from hornlab_search.bo.model import fit_with_retry

    if hasattr(p, "seed"):
        p.seed = int(seed)

    def data():
        X, J = np.array([r["x"] for r in p.rows]), np.array([[r["J"]] for r in p.rows])
        return SimpleNamespace(status="ok", d=p.d, n=len(X), X=X, J=J, Y=-J, n_min=0,
                               ids=tuple(f"{r['n']:04d}" for r in p.rows))
    state = turbo.initial_state(data())
    for k in range(MAX_DRAWS):
        fit = fit_with_retry(data(), seed=seed)
        if not fit.ok:
            raise BenchmarkHold(fit.reason or "model_unavailable", fit.detail, fit.to_dict())
        lo, hi = turbo.box_bounds(state, fit.hyperparameters["lengthscales"])
        pool = lo + (hi - lo) * sobol(p.d, 7919 * seed + k, turbo.LOCAL_SOBOL_N)
        scores = evaluate_candidates(build_acquisition(fit), pool)
        if not scores.ok:
            raise BenchmarkHold(scores.reason or "acquisition_unavailable", scores.detail)
        x = pool[stable_argmax(scores.values, [f"{i:04d}" for i in range(len(pool))])]
        J = p.solve(x, "turbo")
        outcome = turbo.OUTCOME_REFUSAL if J is None else turbo.OUTCOME_MEASURED
        state = turbo.update_state(state, outcome=outcome, candidate=x, J=J)
        if not state.active:                       # the product stops here too; unused budget is reported
            return


def run_arm(name: str, rep: int, arm: str, *, resume: bool = True):
    folder = OUT / name / f"rep{rep}_{arm}"
    if (folder / "arm.json").is_file():
        print(f"{folder.name}: already done")
        return "complete"
    p, start = Problem(name, folder, cache=f"rep{rep}", arm=f"rep{rep}_{arm}",
                       seed=100 + rep), time.time()
    resume_info = p.resume_from_journal() if resume else {"restored": 0, "interrupted": 0}
    if resume_info["restored"] or resume_info["interrupted"]:
        print(f"{folder.name}: journal resume {resume_info}", flush=True)
    points = sobol(p.d, 1000 + rep, 2048)
    used = int(resume_info.get("initial", 0))
    if hasattr(p, "seed"):
        p.seed = 1000 + rep
    try:
        while len(p.rows) < N_INIT:
            p.solve(points[used], "init")
            used += 1
        {"sobol": lambda: run_sobol(p, points, used, 1000 + rep),
         "cma": lambda: run_cma(p, 100 + rep),
         "turbo": lambda: run_turbo(p, 100 + rep)}[arm]()
    except Stop:
        pass
    except BenchmarkHold as exc:
        write(folder / "hold.json", {
            "status": "hold", "problem": name, "rep": rep, "arm": arm, "reason": exc.reason,
            "detail": exc.detail, "diagnostics": exc.diagnostics, "valid": len(p.rows),
            "draws": p.draws, "solver_failures": p.failures, "journal": str(p.journal.path),
            "identity": p.identity, "resume": resume_info})
        print(f"{folder.name}: HOLD {exc.reason}: {exc.detail}", flush=True)
        return "hold"
    write(folder / "arm.json", {"problem": name, "rep": rep, "arm": arm, "dimensions": p.d,
                                "valid": len(p.rows), "draws": p.draws,
                                "solver_failures": p.failures,
                                "hours": round((time.time() - start) / 3600, 2),
                                "journal": str(p.journal.path),
                                "coordinate_status": "exact",
                                "identity": p.identity, "resume": resume_info,
                                "rows": p.rows})
    return "complete"


def arms(name: str) -> list[dict]:
    return [json.loads(f.read_text(encoding="utf-8")) for f in sorted((OUT / name).glob("rep*_*/arm.json"))]


def run_noise(name: str) -> None:
    """Sixteen horns along a line of length 0.02 (2% of the box) through the best horn found so far."""
    done = arms(name)
    if not done:
        raise SystemExit("run at least one arm first")
    best = min((r for a in done for r in a["rows"]), key=lambda r: r["J"])
    p = Problem(name, OUT / name / "noise", budget=32, cache="noise")
    if hasattr(p, "seed"):
        p.seed = 0
    out = []
    for k in range(2):
        u = np.random.default_rng(k).normal(size=p.d)
        u /= np.linalg.norm(u)
        for t in np.linspace(-0.01, 0.01, 16):
            J = p.solve(np.asarray(best["x"]) + t * u, "noise")
            out.append({"line": k, "t": float(t), "J": J})
    write(OUT / name / "noise.json", {"problem": name, "center": best, "points": out})


def run_verify(name: str) -> None:
    """Each arm's winner, plus a spread of other horns over the whole score range."""
    done = arms(name)
    rows = {r["design"]: r for a in done for r in a["rows"]}
    winners = {min(a["rows"], key=lambda r: r["J"])["design"] for a in done}
    rest = sorted((r for d, r in rows.items() if d not in winners), key=lambda r: r["J"])
    spread = [rest[int(i)] for i in np.linspace(0, len(rest) * 0.6, VERIFY_SPREAD)]
    picks = [rows[d] for d in sorted(winners)] + spread
    p = Problem(name, OUT / name / "verify", mode="verify", budget=len(picks), cache="verify",
                arm="verify", seed=0)
    write(OUT / name / "verify.json", {"problem": name, "rows": [
        {"design": r["design"], "screen_J": r["J"], "winner": r["design"] in winners,
         "verify_J": p.solve(r["x"], "verify")} for r in picks]})


def run_cohort(config_path, run_dirs, out_path, *, min_rows: int = 100, seed: int = 0,
               do_fit: bool = True):
    """Census + strict admission + GPU-free GP fit for an archived cohort (Q-B evidence)."""
    from hornlab_search.bo.cohort import admit_observations
    from hornlab_search.config import load_config
    from hornlab_search.design.space import DesignSpace
    from hornlab_search.objective.replay import brief_content_hash
    from hornlab_search.search import rundir

    config_path = Path(config_path)
    cfg = load_config(config_path)
    space = DesignSpace.from_config(cfg)
    keys = [str(k) for k in space.keys()]
    config_sha = rundir.config_sha(cfg.raw)
    brief_content = brief_content_hash(cfg.brief) if cfg.brief else None
    fitness = (f"objective-v{int(cfg.objective_version)}:"
               f"{getattr(cfg.search, 'fitness', '') or 'native'}")
    rows = []
    sources = set()
    lib_shas_by_run = {}
    for run in (Path(p) for p in run_dirs):
        meta = json.loads((run / "run.json").read_text(encoding="utf-8"))
        lib_shas_by_run[str(run)] = dict(meta.get("lib_shas") or {})
        if meta.get("config_sha") != config_sha:
            raise SystemExit(f"{run}: config_sha {meta.get('config_sha')!r} != {config_sha!r}")
        if meta.get("mode") != "screen":
            raise SystemExit(f"{run}: cohort admission requires screen mode, got {meta.get('mode')!r}")
        if int(meta.get("objective_version", -1)) != int(cfg.objective_version):
            raise SystemExit(f"{run}: objective version differs from the resolved config")
        for line in (run / "search.ndjson").read_text(encoding="utf-8-sig").splitlines():
            if not line.strip():
                continue
            record = json.loads(line)
            if not record.get("ok"):
                continue
            generator = record.get("generator") or {}
            source_profile = (((generator.get("recipe_meta") or {}).get("source_cap") or {})
                              .get("source"))
            backend = record.get("backend") or meta.get("backend")
            source = f"{backend}|{source_profile}" if source_profile else str(backend)
            sources.add(source)
            rows.append({
                "observation_id": f"{run.name}:{record.get('n')}",
                "family": record.get("family"),
                "params": record.get("params"),
                "design": {"family": record.get("family"), "params": record.get("params")},
                "design_hash": record.get("design_hash"),
                "mesh_hash": record.get("mesh_hash"),
                "solve_hash": record.get("solve_hash"),
                "source": source,
                "fidelity": record.get("mode") or meta.get("mode"),
                "brief_content_hash": brief_content,
                "fitness": fitness,
                "objective_version": record.get("objective_version"),
                "J": record.get("objective"),
                "x_exact": False,       # historical rows store params, not the continuous vector
                "recorded_brief_hash": generator.get("brief_hash"),
                "run": str(run),
            })
    admission = admit_observations(
        rows, d=len(keys), space=space, objective_version=int(cfg.objective_version),
        min_rows=int(min_rows), seed=int(seed), fit=bool(do_fit))
    payload = admission.to_dict()
    payload.update({
        "config": str(config_path), "config_sha": config_sha,
        "runs": [str(Path(p)) for p in run_dirs], "ordered_keys": keys,
        "brief_content_hash": brief_content, "fitness": fitness,
        "sources": sorted(sources), "lib_shas_by_run": lib_shas_by_run,
        "min_rows": int(min_rows),
        "coordinate_note": ("historical rows do not store the continuous proposal vector; x is "
                            "reconstructed from saved params through the resolved space and is "
                            "labelled reconstructed/approximate"),
    })
    write(out_path, payload)
    print(json.dumps({
        "status": payload["status"], "counts": payload["counts"],
        "fit": (None if payload["fit"] is None else {
            "status": payload["fit"].get("status"), "reason": payload["fit"].get("reason"),
            "detail": payload["fit"].get("detail"), "n": payload["fit"].get("n"),
            "d": payload["fit"].get("d"),
            "lengthscales": (payload["fit"].get("hyperparameters") or {}).get("lengthscales"),
            "retry": payload.get("retry"),
        }),
        "fit_diagnostics": payload["fit_diagnostics"],
        "y_standardization": payload["y_standardization"],
        "refusals": payload["refusals"][:10],
        "out": str(out_path),
    }, indent=1))
    return admission


def write(path: Path, payload: dict) -> None:
    path.parent.mkdir(parents=True, exist_ok=True)
    tmp = path.with_suffix(".tmp")
    tmp.write_text(json.dumps(payload, indent=1), encoding="utf-8")
    tmp.replace(path)


def summarize(name: str) -> dict:
    out: dict = {"arms": [], "paired": {}}
    done = arms(name)
    best = {}
    for a in done:
        J = np.minimum.accumulate([r["J"] for r in a["rows"]])
        best[a["rep"], a["arm"]] = float(J[-1])
        out["arms"].append({"rep": a["rep"], "arm": a["arm"], "valid": a["valid"], "draws": a["draws"],
                            "best_at": {str(n): round(float(J[min(n, len(J)) - 1]), 4) for n in (20, 40, 60, 80)}})
    for one, two in (("cma", "sobol"), ("turbo", "sobol"), ("turbo", "cma")):
        diff = [best[r, one] - best[r, two] for r in sorted({k[0] for k in best}) if (r, one) in best and (r, two) in best]
        if diff:
            out["paired"][f"{one} minus {two}"] = {"per_replicate": np.round(diff, 4).tolist(), "median": round(float(np.median(diff)), 4),
                                                   f"{one}_better_in": f"{sum(x < 0 for x in diff)}/{len(diff)}"}
    noise = OUT / name / "noise.json"
    if noise.is_file():
        pts = json.loads(noise.read_text(encoding="utf-8"))["points"]
        sd = []
        for k in (0, 1):
            t, J = np.array([(q["t"], q["J"]) for q in pts if q["line"] == k and q["J"] is not None]).T
            fit = np.polyval(np.polyfit(t, J, 2), t)
            sd.append(round(float(np.sqrt(((J - fit) ** 2).sum() / (len(J) - 3))), 5))
        out["noise_sd_J"] = sd
    verify = OUT / name / "verify.json"
    if verify.is_file():
        from scipy.stats import kendalltau
        rows = [r for r in json.loads(verify.read_text(encoding="utf-8"))["rows"] if r["verify_J"] is not None]
        s, v = np.array([(r["screen_J"], r["verify_J"]) for r in rows]).T
        out["screen_vs_verify"] = {"horns": len(rows), "kendall_tau": round(float(kendalltau(s, v).statistic), 3),
                                   "mean_shift": round(float((v - s).mean()), 4), "sd_shift": round(float((v - s).std(ddof=1)), 4)}
    return out


def main() -> int:
    ap = argparse.ArgumentParser(description=__doc__.splitlines()[0])
    ap.add_argument("action", choices=("arm", "noise", "verify", "report", "cohort"))
    ap.add_argument("--problem", choices=sorted(PROBLEMS))
    ap.add_argument("--rep", type=int)
    ap.add_argument("--arm", choices=ARMS)
    ap.add_argument("--config", type=Path)
    ap.add_argument("--run", type=Path, nargs="+", action="append")
    ap.add_argument("--out", type=Path)
    ap.add_argument("--min-rows", type=int, default=100)
    ap.add_argument("--no-fit", action="store_true")
    a = ap.parse_args()
    if a.action == "report":
        result = {name: summarize(name) for name in PROBLEMS if arms(name)}
        write(OUT / "report.json", result)
        print(json.dumps(result, indent=1))
        return 0
    if a.action == "cohort":
        if a.config is None or not a.run:
            ap.error("cohort requires --config and at least one --run")
        runs = [path for group in a.run for path in group]
        out = a.out or (OUT / "cohort.json")
        admission = run_cohort(a.config, runs, out, min_rows=a.min_rows,
                               do_fit=not a.no_fit)
        return 0 if admission.ok else 2
    os.environ.setdefault("HORNLAB_GPU_LOCK", "refuse")
    from hornlab_search.search.gpulock import GpuBusyError, gpu_lock
    from hornlab_search.solve import worker
    try:
        with gpu_lock(f"optimizer_benchmark {a.action} {a.problem}", runs_root=ROOT / "runs", policy="refuse"):
            worker.install_handlers()
            status = None
            if a.action == "arm":
                status = run_arm(a.problem, a.rep, a.arm)
            else:
                {"noise": run_noise, "verify": run_verify}[a.action](a.problem)
            worker.detach()
    except GpuBusyError as exc:
        print(exc, file=sys.stderr)
        return 3
    return 4 if status == "hold" else 0


if __name__ == "__main__":
    raise SystemExit(main())
