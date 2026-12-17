"""The one test entry point: targeted runs, one locked full suite, changed-path mapping.

Wraps the canonical commands that AGENTS.md documents; it does not change pytest selection,
markers or paths. Stdlib only.

    .venv\\Scripts\\python.exe tools/agent/test_runner.py --help
    .venv\\Scripts\\python.exe tools/agent/test_runner.py --target list
    .venv\\Scripts\\python.exe tools/agent/test_runner.py --target core --dry-run
    .venv\\Scripts\\python.exe tools/agent/test_runner.py --full --dry-run
    .venv\\Scripts\\python.exe tools/agent/test_runner.py --full
    .venv\\Scripts\\python.exe tools/agent/test_runner.py --mapped --changed hornlab_search/mesh/build.py
    git diff --name-only | .venv\\Scripts\\python.exe tools/agent/test_runner.py --mapped
    .venv\\Scripts\\python.exe tools/agent/test_runner.py --lock-status

Modes
  --target NAME   targeted subsystem run, serial (no -n), thread caps set, --durations=10.
                  Names: core, gui, mesh, search, research, native (``--target list`` prints them).
  --full          the standard complete offline suite:
                  -m "not slow and not gpu and not crosscheck and not native", -n 6
                  --dist loadscope, --durations, JUnit XML under runs/junit/, exclusive lock.
  --mapped        map changed paths (arguments or stdin) to the smallest conservative set of
                  test files; prints NATIVE when the work belongs in the native category, FULL
                  when the change can affect anything (see the mapping in
                  docs/guides/TEST_TARGETING_2026-12-01.md). Never runs pytest.

Native category (owner direction 2026-12-01)
  Meshing / native-build / CAD / real-solve work is selected by the ``native`` marker and is NOT
  part of the standard offline selection above. It is a category separation, never a skip:
  ``--target native`` runs it serially with the same thread caps, and it is run separately when
  diagnosing those areas and before checkpoints/releases.

Safety
  * --full takes runs/.locks/test_runner_full.lock. A second --full (including --dry-run)
    refuses with exit code 3 while a live holder exists, so two full suites cannot overlap.
    A lock whose PID is gone is stale and is reclaimed with a printed note; --force overrides
    a live lock and is for an owner who has verified the other run is dead.
  * --dry-run prints the exact argv (and env caps) without running pytest, acquiring the lock
    beyond the refusal check, or creating runs/junit/.

Exit codes
  0  pytest passed / dry-run printed / mapping printed
  1  pytest failed or errored (pytest's own code is passed through when it is 1-5)
  3  refused: another full suite holds the lock
  2  usage error (argparse)
"""
from __future__ import annotations

import argparse
import ctypes
import json
import os
import socket
import subprocess
import sys
import time
import xml.etree.ElementTree as ET
from pathlib import Path

ROOT = Path(__file__).resolve().parents[2]
RUNS = ROOT / "runs"
LOCK_PATH = RUNS / ".locks" / "test_runner_full.lock"
JUNIT_DIR = RUNS / "junit"

SELECTION = "not slow and not gpu and not crosscheck and not native"
#: The native category is selected alone; it is deselected (not skipped) from SELECTION.
NATIVE_SELECTION = "native"
THREAD_CAPS = {
    "OMP_NUM_THREADS": "1",
    "OPENBLAS_NUM_THREADS": "1",
    "MKL_NUM_THREADS": "1",
    "NUMEXPR_NUM_THREADS": "1",
    "VECLIB_MAXIMUM_THREADS": "1",
}
DEFAULT_WORKERS = 6
#: Measured on this box: -n 8 was slower than -n 6 (TEST_SUITE_OPTIMIZATION_2026-11-13.md).
WARN_WORKERS_ABOVE = 6
LOCK_EXIT = 3
STALE_HOURS = 8.0

TARGETS: dict[str, dict] = {
    "core": {
        "desc": "config, contracts, dataset, targets, metrics, objective, brief replay",
        "globs": [
            "tests/test_config*.py",
            "tests/test_param_catalog.py",
            "tests/test_dataset_*.py",
            "tests/test_targets_*.py",
            "tests/test_metric*.py",
            "tests/test_objective*.py",
            "tests/test_brief_*.py",
            "tests/system/test_contracts.py",
            "tests/system/test_provenance.py",
        ],
    },
    "gui": {
        "desc": "GUI server/data, reports, explorer, b8 bounded-GUI, tests/system GUI+hardware",
        "globs": [
            "tests/test_gui_*.py",
            "tests/test_b8_*.py",
            "tests/test_explorer.py",
            "tests/test_report_html.py",
            "tests/system/test_gui_*.py",
            "tests/system/test_evidence_case.py",
        ],
    },
    "mesh": {
        "desc": "mesher adapters, CAD, design generators, mounting, mesh pins",
        "globs": [
            "tests/test_mesh_*.py",
            "tests/test_cad_*.py",
            "tests/test_design_*.py",
            "tests/test_crowe*.py",
            "tests/test_ath_surface_compare.py",
            "tests/test_mounting*.py",
        ],
    },
    "search": {
        "desc": "search pipeline, CMA/BO, solve workers, campaigns, studies, surrogate",
        "globs": [
            "tests/test_search_*.py",
            "tests/test_bo_*.py",
            "tests/test_solve_*.py",
            "tests/test_campaign*.py",
            "tests/test_studies_*.py",
            "tests/test_surrogate_*.py",
        ],
    },
    "research": {
        "desc": "analysis/geometry/bench tools, directional lanes, acoustic fields, agent tooling",
        "globs": [
            "tests/test_directional_*.py",
            "tests/test_tools_*.py",
            "tests/test_bench_*.py",
            "tests/test_acoustic_*.py",
            "tests/test_agent_*.py",
            "tests/test_s1a_driver_briefs.py",
            "tests/test_design_record_body_beak.py",
            "tests/test_brief_truth_replay.py",
            "tests/agent_bench/test_*.py",
        ],
    },
    "native": {
        "desc": "meshing / CAD / native-build / real-solve (marker-selected; run separately)",
        "marker": NATIVE_SELECTION,
        "globs": [],
    },
}

#: Shared core named by TEST_SUITE_OPTIMIZATION_2026-11-13.md section 7 item 3: any edit here
#: invalidates the targeted mapping and requires the full suite.
SHARED_CORE_FILES = {
    "hornlab_search/types.py",
    "hornlab_search/config.py",
    "hornlab_search/dataset/record.py",
    "hornlab_search/search/evaluate.py",
}

#: Root documents whose lint/skills checks live in test_agent_tooling.py.
AGENT_DOCS = {"AGENTS.md", "CONTRIBUTING.md", "CLAUDE.md", "README.md"}

#: Source areas whose validation is the ``native`` category (owner direction 2026-12-01): meshing
#: and CAD/native-build work must not be gated by the standard offline suite. The fast mesh units
#: are still available with --target mesh, but the changed-path gate for these paths is native.
NATIVE_ONLY_PREFIXES = ("hornlab_search/mesh/", "tools/cad/")
#: Real-solve code has offline fake-backend tests *and* real solves in the native category.
NATIVE_ALSO_PREFIXES = ("hornlab_search/solve/",)


# --------------------------------------------------------------------------- target expansion
def python_exe() -> Path:
    """The repo venv interpreter, or this interpreter with a warning (never silently pip-free)."""
    for rel in (".venv/Scripts/python.exe", ".venv/bin/python"):
        candidate = ROOT / rel
        if candidate.is_file():
            return candidate
    print(f"test_runner: warning: no repo venv python found under {ROOT / '.venv'}; "
          f"falling back to {sys.executable}", file=sys.stderr)
    return Path(sys.executable)


def expand(patterns: list[str]) -> list[str]:
    """Resolve repo-relative globs to sorted, unique, repo-relative posix paths."""
    found: set[str] = set()
    for pattern in patterns:
        for path in ROOT.glob(pattern):
            if path.is_file() and "__pycache__" not in path.parts:
                found.add(path.relative_to(ROOT).as_posix())
    return sorted(found)


def target_files(name: str) -> tuple[list[str], list[str]]:
    """(files, patterns that matched nothing). Marker targets select at pytest time, not here."""
    patterns = TARGETS[name].get("globs", [])
    files = expand(patterns)
    missing = [p for p in patterns if not expand([p])]
    return files, missing


def build_env() -> dict[str, str]:
    env = dict(os.environ)
    env.update(THREAD_CAPS)
    return env


def cmdline(argv: list[str]) -> str:
    """Windows-compatible quoting for display; matches what subprocess receives."""
    return subprocess.list2cmdline(argv)


def offline_argv(files: list[str], durations: int, workers: int = 1) -> list[str]:
    parallel = ["-n", str(workers), "--dist", "loadscope"] if workers > 1 else []
    return [str(python_exe()), "-m", "pytest", "-m", SELECTION, *parallel,
            "-p", "no:cacheprovider", f"--durations={durations}", *files]


def targeted_argv(name: str, durations: int, workers: int = 1) -> list[str]:
    if TARGETS[name].get("marker"):
        return native_argv(durations)
    files, _missing = target_files(name)
    return offline_argv(files, durations, workers)


def native_argv(durations: int) -> list[str]:
    """The native category alone: serial, thread caps, no path filter (pyproject testpaths=tests)."""
    return [str(python_exe()), "-m", "pytest", "-m", NATIVE_SELECTION,
            "-p", "no:cacheprovider", f"--durations={durations}"]


def full_argv(workers: int, durations: int, junit: Path) -> list[str]:
    return [str(python_exe()), "-m", "pytest", "-m", SELECTION,
            "-n", str(workers), "--dist", "loadscope",
            "-p", "no:cacheprovider", f"--durations={durations}",
            f"--junitxml={junit}"]


def junction_stamp() -> str:
    return time.strftime("%Y%m%dT%H%M%SZ", time.gmtime())


# --------------------------------------------------------------------------- lock
def _pid_alive(pid: int) -> bool:
    if pid <= 0:
        return False
    if sys.platform == "win32":
        from ctypes import wintypes

        process_query_limited_information = 0x1000
        still_active = 259
        error_access_denied = 5
        kernel32 = ctypes.WinDLL("kernel32", use_last_error=True)
        kernel32.OpenProcess.restype = wintypes.HANDLE
        kernel32.OpenProcess.argtypes = [wintypes.DWORD, wintypes.BOOL, wintypes.DWORD]
        kernel32.GetExitCodeProcess.argtypes = [wintypes.HANDLE, ctypes.POINTER(wintypes.DWORD)]
        kernel32.GetExitCodeProcess.restype = wintypes.BOOL
        kernel32.CloseHandle.argtypes = [wintypes.HANDLE]
        handle = kernel32.OpenProcess(process_query_limited_information, False, pid)
        if not handle:
            # An elevated process exists but cannot be inspected: treat it as alive, not stale.
            return ctypes.get_last_error() == error_access_denied
        try:
            code = wintypes.DWORD()
            if not kernel32.GetExitCodeProcess(handle, ctypes.byref(code)):
                return True
            return code.value == still_active
        finally:
            kernel32.CloseHandle(handle)
    try:
        os.kill(pid, 0)
    except OSError:
        return False
    return True


def read_lock() -> dict | None:
    try:
        return json.loads(LOCK_PATH.read_text(encoding="utf-8"))
    except (OSError, ValueError):
        return None


def describe_lock(lock: dict) -> str:
    pid = lock.get("pid")
    age = time.time() - float(lock.get("started_epoch", 0) or 0)
    alive = isinstance(pid, int) and _pid_alive(pid)
    return (f"pid={pid} host={lock.get('host', '?')} started={lock.get('started', '?')} "
            f"age={age / 60.0:.1f} min alive={alive}")


def live_holder() -> dict | None:
    """The lock's holder if it looks live; None when free, unreadable or stale."""
    lock = read_lock()
    if not lock:
        return None
    pid = lock.get("pid")
    age = time.time() - float(lock.get("started_epoch", 0) or 0)
    if age > STALE_HOURS * 3600:
        return None
    return lock if isinstance(pid, int) and _pid_alive(pid) else None


def acquire_lock() -> dict | None:
    """Claim the full-suite lock. Returns the blocking holder, or None when acquired."""
    LOCK_PATH.parent.mkdir(parents=True, exist_ok=True)
    holder = live_holder()
    if holder:
        return holder
    stale = read_lock()
    if stale:
        print(f"test_runner: stale full-suite lock reclaimed ({describe_lock(stale)})")
    payload = {
        "pid": os.getpid(),
        "host": socket.gethostname(),
        "started": time.strftime("%Y-%m-%dT%H:%M:%SZ", time.gmtime()),
        "started_epoch": time.time(),
        "argv": list(sys.argv),
    }
    try:
        fd = os.open(LOCK_PATH, os.O_CREAT | os.O_EXCL | os.O_WRONLY)
    except FileExistsError:
        # Raced with another starter between the read and the create: the other one wins.
        return read_lock() or {"pid": None, "host": "?", "started": "?"}
    with os.fdopen(fd, "w", encoding="utf-8") as fh:
        json.dump(payload, fh, indent=2)
        fh.write("\n")
    return None


def release_lock() -> None:
    lock = read_lock()
    if lock and lock.get("pid") == os.getpid():
        try:
            LOCK_PATH.unlink()
        except OSError:
            pass


def print_refusal(holder: dict) -> None:
    print("test_runner: REFUSED: a full test suite already holds the lock.", file=sys.stderr)
    print(f"  holder: {describe_lock(holder)}", file=sys.stderr)
    print(f"  lock:   {LOCK_PATH}", file=sys.stderr)
    print("  Only one full suite runs at a time on this machine. Wait for it, or verify it is "
          "dead and rerun with --force (never use --force while another suite is alive).",
          file=sys.stderr)


# --------------------------------------------------------------------------- mapped mode
def _rel(path: str) -> str | None:
    p = Path(path)
    if p.is_absolute():
        try:
            return p.resolve().relative_to(ROOT.resolve()).as_posix()
        except ValueError:
            return None
    return p.as_posix()


def _target_tests(name: str) -> list[str]:
    files, missing = target_files(name)
    if missing:
        print(f"test_runner: warning: target {name} has empty globs: {missing}", file=sys.stderr)
    return files


def map_path(path: str) -> tuple[str, list[str], str]:
    """(kind, tests, reason); kind is ``tests``, ``mixed``, ``native``, ``none`` or ``full``."""
    rel = _rel(path)
    if rel is None:
        return "full", [], "path is outside this checkout"
    rel = rel.removeprefix("./")
    name = rel.rsplit("/", 1)[-1]

    if rel in SHARED_CORE_FILES or rel.startswith("hornlab_search/objective/"):
        return "full", [], "shared core (full suite is the gate)"
    if rel == "pyproject.toml" or rel == "TOOLCHAIN.md" or rel.startswith(".github/"):
        return "full", [], "test selection/tooling config"
    if rel.startswith("examples/"):
        return "full", [], "example configs/briefs are shared fixtures for many tests"
    if rel == "docs/plan/01_CONTRACTS.md":
        return "full", [], "frozen contract"
    if rel.startswith("docs/reference/") or rel == "tools/gen_param_catalog.py":
        return "tests", ["tests/test_param_catalog.py"], "generated reference docs are byte-checked"
    if rel.startswith("docs/"):
        return "none", [], "documentation only"
    if rel in AGENT_DOCS:
        return "tests", ["tests/test_agent_tooling.py"], "agent docs/skills checks"
    if rel.startswith("runs/") or rel.startswith("dataset/") or rel.startswith("dataset_cpu/"):
        return "full", [], "gitignored local data path; cannot be committed"

    if rel.startswith(NATIVE_ONLY_PREFIXES):
        return "native", [], "meshing/CAD/native-build work (native category)"
    if rel.startswith(NATIVE_ALSO_PREFIXES):
        return ("mixed", _target_tests("search"),
                "real-solve code: native category plus offline pipeline tests")

    if rel.startswith("tests/"):
        if rel == "tests/conftest.py" or rel.startswith("tests/fixtures/"):
            return "full", [], "shared test fixture/helper"
        if name.startswith("test_") and name.endswith(".py"):
            return "tests", [rel], "changed test file"
        return "full", [], "test helper or unknown file under tests/"

    prefixes = {
        "hornlab_search/geometry/": "mesh",
        "hornlab_search/design/": "mesh",
        "hornlab_search/search/": "search",
        "hornlab_search/bo/": "search",
        "hornlab_search/studies/": "search",
        "hornlab_search/gui/": "gui",
        "hornlab_search/system/": "gui",
        "hornlab_search/targets/": "core",
        "hornlab_search/metrics/": "core",
        "hornlab_search/dataset/": "core",
        "hornlab_search/acoustic/": "core",
        "tools/analysis/": "research",
        "tools/bench/": "research",
        "tools/geometry/": "research",
        "tools/evidence/": "research",
    }
    for prefix, target in prefixes.items():
        if rel.startswith(prefix):
            return "tests", _target_tests(target), f"{target} subsystem"
    if rel.startswith("tools/agent/"):
        tests = expand(["tests/test_agent_*.py"])
        if not tests:
            return "full", [], "agent tooling tests are missing"
        return "tests", tests, "agent tooling"
    if rel.startswith("tools/"):
        return "full", [], "uncategorised tool"
    if rel.startswith("hornlab_search/"):
        return "full", [], "uncategorised package path"

    return "full", [], "no mapping rule matched (conservative fallback)"


def run_mapped(paths: list[str], durations: int, workers: int | None = None) -> int:
    if not paths:
        if sys.stdin.isatty():
            print("test_runner: --mapped needs paths (arguments or stdin)", file=sys.stderr)
            return 2
        paths = [line.strip() for line in sys.stdin if line.strip()]
    if not paths:
        print("test_runner: no changed paths given", file=sys.stderr)
        return 2

    ordered: list[str] = []
    full_reasons: list[str] = []
    native_paths: list[str] = []
    no_tests: list[str] = []
    for path in paths:
        kind, tests, reason = map_path(path)
        if kind == "full":
            full_reasons.append(f"{path}: {reason}")
            print(f"  {path} -> FULL ({reason})")
        elif kind == "none":
            no_tests.append(path)
            print(f"  {path} -> no tests ({reason})")
        elif kind == "native":
            native_paths.append(path)
            print(f"  {path} -> NATIVE ({reason})")
        else:
            if kind == "mixed":
                native_paths.append(path)
            for test in tests:
                if test not in ordered:
                    ordered.append(test)
            print(f"  {path} -> {', '.join(tests)} ({reason})"
                  + (" + NATIVE" if kind == "mixed" else ""))

    print()
    if full_reasons:
        print("FULL SUITE REQUIRED")
        for line in full_reasons:
            print(f"  - {line}")
        print()
        full_workers = workers if workers is not None else DEFAULT_WORKERS
        if full_workers > WARN_WORKERS_ABOVE:
            print(f"test_runner: warning: -n {full_workers} was measured slower than -n {DEFAULT_WORKERS} on this box", file=sys.stderr)
        command = [str(python_exe()), str(ROOT / "tools/agent/test_runner.py"), "--full", "--workers", str(full_workers)]
        print(f"command: {cmdline(command)}")
        return 0
    if workers is not None and workers > 4:
        print("test_runner: --workers must be <= 4 for mapped targeted tests", file=sys.stderr)
        return 2
    if native_paths and not ordered and workers is not None and workers > 1:
        print("test_runner: native tests remain serial; --workers must be 1", file=sys.stderr)
        return 2
    if native_paths:
        print("NATIVE CATEGORY REQUIRED")
        for path in native_paths:
            print(f"  - {path}")
        print()
        print(f"command: {cmdline(native_argv(durations))}")
        if ordered:
            print()
            print(f"offline test files ({len(ordered)}):")
            for test in ordered:
                print(f"  {test}")
            argv = offline_argv(ordered, durations, workers or 1)
            print(f"command: {cmdline(argv)}")
        return 0
    if not ordered:
        print("NO TESTS REQUIRED (documentation-only change)")
        return 0

    print(f"TEST FILES ({len(ordered)}):")
    for test in ordered:
        print(f"  {test}")
    print()
    argv = offline_argv(ordered, durations, workers or 1)
    print(f"command: {cmdline(argv)}")
    return 0


# --------------------------------------------------------------------------- run + report
def junit_summary(path: Path, top: int) -> None:
    if not path.is_file():
        print(f"test_runner: no JUnit XML at {path}", file=sys.stderr)
        return
    try:
        root = ET.parse(path).getroot()
    except ET.ParseError as exc:
        print(f"test_runner: cannot parse {path}: {exc}", file=sys.stderr)
        return
    cases: list[tuple[float, str, str]] = []
    failed = skipped = 0
    for case in root.iter("testcase"):
        try:
            seconds = float(case.get("time") or 0.0)
        except ValueError:
            seconds = 0.0
        cases.append((seconds, case.get("classname") or "", case.get("name") or ""))
        if case.find("failure") is not None or case.find("error") is not None:
            failed += 1
        if case.find("skipped") is not None:
            skipped += 1
    total = sum(c[0] for c in cases)
    print(f"junit: {len(cases)} cases, {failed} failed/errored, {skipped} skipped, "
          f"{total:.1f} s summed test time (xdist inflates this)")
    slowest = sorted(cases, reverse=True)[:top]
    if slowest:
        print(f"slowest {len(slowest)} cases:")
        for seconds, classname, name in slowest:
            print(f"  {seconds:8.2f} s  {classname}::{name}")


def run(argv: list[str], *, full: bool, junit: Path | None, top: int) -> int:
    print(f"cwd: {ROOT}")
    print(f"env: {' '.join(f'{k}={v}' for k, v in THREAD_CAPS.items())}")
    print(f"command: {cmdline(argv)}")
    start = time.monotonic()
    code = subprocess.call(argv, cwd=str(ROOT), env=build_env())
    wall = time.monotonic() - start
    print(f"\ntest_runner: pytest exit {code}; wall {wall:.1f} s")
    if full and junit is not None:
        junit_summary(junit, top)
    return code


# --------------------------------------------------------------------------- CLI
def print_targets() -> None:
    print(f"targets (root: {ROOT})")
    for name, spec in TARGETS.items():
        if spec.get("marker"):
            print(f"  {name:<9} marker   {spec['desc']}")
            continue
        files, missing = target_files(name)
        note = f" - WARNING empty globs: {missing}" if missing else ""
        print(f"  {name:<9} {len(files):>3} files  {spec['desc']}{note}")
    print("\nfull: the standard complete offline suite (-n 6, loadscope, thread caps, JUnit, lock;")
    print("      deselects native/GPU/crosscheck)")
    print("mapped: changed paths -> conservative test files, or NATIVE / FULL")


def main(argv: list[str] | None = None) -> int:
    argv = sys.argv[1:] if argv is None else argv
    parser = argparse.ArgumentParser(
        prog="test_runner.py",
        description="Targeted tests, one locked full suite, and changed-path -> test mapping.",
        formatter_class=argparse.RawDescriptionHelpFormatter,
        epilog=__doc__.split("Modes", 1)[1] if "Modes" in __doc__ else None,
    )
    mode = parser.add_mutually_exclusive_group()
    mode.add_argument("--target", choices=sorted(TARGETS) + ["list"],
                      help="targeted subsystem run (serial, thread caps, fast; native is marker-selected)")
    mode.add_argument("--full", action="store_true",
                      help="standard complete offline suite (excludes native/GPU/crosscheck) under an exclusive lock")
    mode.add_argument("--mapped", action="store_true",
                      help="map changed paths to test files, or NATIVE/FULL; never runs pytest")
    parser.add_argument("--changed", nargs="*", metavar="PATH",
                        help="changed paths for --mapped (stdin when omitted)")
    parser.add_argument("--workers", type=int, default=None,
                        help="workers: full defaults to 6; targeted/mapped default to 1 (max 4); native is serial")
    parser.add_argument("--durations", type=int, default=None,
                        help="pytest --durations N (default 10 targeted, 25 full)")
    parser.add_argument("--junit", metavar="PATH",
                        help="JUnit XML for --full (default runs/junit/test_runner_<UTC>.xml)")
    parser.add_argument("--dry-run", action="store_true",
                        help="print the exact command without running pytest")
    parser.add_argument("--force", action="store_true",
                        help="override a live full-suite lock (owner only, after verifying it is dead)")
    parser.add_argument("--lock-status", action="store_true",
                        help="show the full-suite lock holder and exit")
    args = parser.parse_args(argv)

    if args.workers is not None and args.workers < 1:
        parser.error("--workers must be >= 1")

    if args.lock_status:
        lock = read_lock()
        if not lock:
            print(f"full-suite lock: free ({LOCK_PATH})")
        else:
            holder = live_holder()
            state = "HELD (live)" if holder else "STALE (reclaimable)"
            print(f"full-suite lock: {state}; {describe_lock(lock)}")
            print(f"lock: {LOCK_PATH}")
        return 0

    if args.target:
        if args.target == "list":
            print_targets()
            return 0
        if args.changed:
            parser.error("--changed is only valid with --mapped")
        durations = args.durations if args.durations is not None else 10
        marker = TARGETS[args.target].get("marker")
        workers = args.workers or 1
        if marker and workers > 1:
            parser.error("native tests remain serial; --workers must be 1")
        if workers > 4:
            parser.error("--workers must be <= 4 for targeted tests")
        files, missing = target_files(args.target)
        for pattern in missing:
            print(f"test_runner: warning: no tests match {pattern}", file=sys.stderr)
        if not files and not marker:
            print(f"test_runner: target {args.target} selects no files", file=sys.stderr)
            return 2
        command = targeted_argv(args.target, durations, workers)
        if marker:
            print(f"target: {args.target} (marker {marker!r}, run separately)")
        else:
            print(f"target: {args.target} ({len(files)} files)")
        if args.dry_run:
            print(f"cwd: {ROOT}")
            print(f"env: {' '.join(f'{k}={v}' for k, v in THREAD_CAPS.items())}")
            print(f"command: {cmdline(command)}")
            if workers > 1:
                holder = live_holder()
                if holder:
                    print(f"test_runner: live full-suite holder; actual parallel run will refuse: {describe_lock(holder)}")
            return 0
        if workers > 1:
            holder = live_holder()
            if holder:
                print("test_runner: REFUSED: parallel targeted tests overlap a live full suite; use serial or defer.", file=sys.stderr)
                print(f"  holder: {describe_lock(holder)}", file=sys.stderr)
                return LOCK_EXIT
        return run(command, full=False, junit=None, top=durations)

    if args.full:
        if args.changed:
            parser.error("--changed is only valid with --mapped")
        args.workers = args.workers or DEFAULT_WORKERS
        if args.workers > WARN_WORKERS_ABOVE:
            print(f"test_runner: warning: -n {args.workers} was measured slower than "
                  f"-n {DEFAULT_WORKERS} on this box", file=sys.stderr)
        durations = args.durations if args.durations is not None else 25
        junit = Path(args.junit) if args.junit else JUNIT_DIR / f"test_runner_{junction_stamp()}.xml"
        if not junit.is_absolute():
            junit = ROOT / junit
        holder = live_holder()
        if holder and not args.force:
            print_refusal(holder)
            return LOCK_EXIT
        if args.force and read_lock():
            print(f"test_runner: --force overriding full-suite lock ({describe_lock(read_lock())})",
                  file=sys.stderr)
        command = full_argv(args.workers, durations, junit)
        if args.dry_run:
            print(f"lock: {LOCK_PATH} "
                  + ("HELD by another suite (forced)" if holder else "free"))
            print(f"junit: {junit}")
            print(f"cwd: {ROOT}")
            print(f"env: {' '.join(f'{k}={v}' for k, v in THREAD_CAPS.items())}")
            print(f"command: {cmdline(command)}")
            return 0
        if not junit.parent.is_dir():
            junit.parent.mkdir(parents=True, exist_ok=True)
        holder = acquire_lock()
        if holder:
            print_refusal(holder)
            return LOCK_EXIT
        try:
            return run(command, full=True, junit=junit, top=durations)
        finally:
            release_lock()

    if args.mapped:
        durations = args.durations if args.durations is not None else 10
        return run_mapped(args.changed or [], durations, args.workers)

    parser.error("one of --target, --full, --mapped or --lock-status is required")
    return 2


if __name__ == "__main__":
    sys.exit(main())
