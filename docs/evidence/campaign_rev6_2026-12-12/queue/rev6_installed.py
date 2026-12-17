"""Rev 6.2 Queue 1 entry script: installed (horn + cabinet + woofer + port) solves by design hash.

Bounded adapter over the existing system block. It re-uses, unchanged:

* ``docs/evidence/sys_block_2026-12-11/library_leaders.py`` for run/design resolution, EPW 8 horn /
  EPW 6 cabinet case staging, case identity and ``solve_case`` (which refuses without
  ``HORNLAB_GPU_LOCK=refuse`` and skips an already-solved identical case);
* ``tools/system/two_way_library.py`` for the merged cabinet mesh and the GPU solve.

It adds only a frozen table of the Rev 6 Queue-1 designs (§7.1 items 1 and 2) so a night job can name
one design hash instead of a leader id. No solver, mesher, generator or library code is edited.

Import guard (§5.1 step 4): the module refuses to run when ``hornlab_search`` resolves outside this
script's own repo root, so a frozen runtime copy can never silently solve with the main checkout's
imported code.
"""
from __future__ import annotations

import argparse
import importlib.util
import json
import sys
from pathlib import Path
from typing import Sequence

ROOT = Path(__file__).resolve().parents[4]

LEADERS_PATH = ROOT / "docs" / "evidence" / "sys_block_2026-12-11" / "library_leaders.py"

#: §7.1 item 1 — 12 inch installed solves. Order is the plan's order.
QUEUE1_12IN: tuple[tuple[str, str], ...] = (
    ("7b8c0a55d1f3", "20261211T144842Z-screen-f95f7c"),
    ("5f97d52b0b2d", "20261211T144842Z-screen-f95f7c"),
    ("4086770a3c43", "20261211T144842Z-screen-f95f7c"),
    ("0523bad3409d", "20261210T050931Z-screen-a7d662"),
    ("8cebebf89fe7", "20261210T110453Z-screen-4b1fea"),
    ("d18619ed243c", "20261211T022459Z-screen-c0ec91"),
    ("c0c68e441525", "20261211T011003Z-screen-24eb2d"),
    ("e3225da2241d", "20261126T053226Z-screen-8e286d"),
    ("9398657f75fe", "20261126T155225Z-screen-29584d"),
    ("bc883f25e3f6", "20261030T064105Z-screen-1206a5"),
    ("ffef21b39989", "20261209T204746Z-screen-fad467"),
    ("05fe12484ab9", "20261201T060740Z-screen-8cf3c4"),
    ("a6b3a35c9367", "20261130T224602Z-screen-e9a52b"),
)

#: §7.1 item 2 — the same designs at 10 inch where the plan lists them.
QUEUE1_10IN: tuple[tuple[str, str], ...] = (
    ("7b8c0a55d1f3", "20261211T144842Z-screen-f95f7c"),
    ("0523bad3409d", "20261210T050931Z-screen-a7d662"),
    ("ffef21b39989", "20261209T204746Z-screen-fad467"),
    ("05fe12484ab9", "20261201T060740Z-screen-8cf3c4"),
    ("a6b3a35c9367", "20261130T224602Z-screen-e9a52b"),
)

#: Shared EPW 8 / EPW 6 library root (system8 night). Reusing it keeps every installed case
#: comparable and makes an already-solved case a skip instead of a second solve.
LIBRARY_ROOT = ROOT / "system_runs" / "campaign_home_2026-12-11_epw8"
BASE_LIBRARY_ROOT = ROOT / "system_runs" / "two_way_library"


class ImportGuardError(RuntimeError):
    """``hornlab_search`` did not resolve inside this script's repo root."""


def _load_leaders():
    if str(ROOT) not in sys.path:
        sys.path.insert(0, str(ROOT))
    name = "rev6_library_leaders"
    if name in sys.modules:
        return sys.modules[name]
    spec = importlib.util.spec_from_file_location(name, LEADERS_PATH)
    if spec is None or spec.loader is None:
        raise ImportError(f"cannot load {LEADERS_PATH}")
    module = importlib.util.module_from_spec(spec)
    sys.modules[name] = module
    spec.loader.exec_module(module)
    return module


def assert_runtime_imports() -> Path:
    """Fail closed unless ``hornlab_search`` resolves inside ROOT (§5.1 step 4)."""
    import hornlab_search

    resolved = Path(hornlab_search.__file__).resolve()
    if ROOT.resolve() not in resolved.parents:
        raise ImportGuardError(
            f"import hornlab_search resolved to {resolved}, outside runtime root {ROOT}; "
            "refusing to solve with the wrong code")
    return resolved


def _table(box: str) -> tuple[tuple[str, str], ...]:
    if box == "12in":
        return QUEUE1_12IN
    if box == "10in":
        return QUEUE1_10IN
    raise ValueError(f"box must be 10in or 12in, got {box!r}")


def run_hint_under_runs(run_hint: str, runs_root: Path) -> str:
    """``--run`` as a path relative to ``runs/``, keeping nested parents.

    Accepts ``<run>``, ``runs/<run>``, ``runs/<group>/.../<run>`` or the absolute equivalent. The
    parents used to be dropped, so a smoke or benchmark run could never be found.
    """
    hint = str(run_hint).replace(chr(92), "/").rstrip("/")
    root = Path(runs_root).as_posix().rstrip("/") + "/"
    if hint.lower().startswith(root.lower()):
        return hint[len(root):]
    return hint[len("runs/"):] if hint.startswith("runs/") else hint


def entry_for(design_hash: str, box: str, run_hint: str | None = None):
    leaders = _load_leaders()
    if run_hint:
        # Protocol §5 fallback: a finished segment's top-4 design is solved as an installed case even
        # though it is not in the frozen Queue-1 table. The (run, hash) pair is explicit, so the
        # identity check below is the same recipe gate every queued design gets. `--run` may be a
        # bare basename or a path (`runs/<basename>`) so the night dry-run can validate it.
        hint = run_hint_under_runs(run_hint, leaders.RUNS_ROOT)
        resolved = leaders.resolve_run_design(
            leaders.RUNS_ROOT, hint, design_hash, verify_recipe=True, allow_nested=True)
        entry = leaders.library_entry(
            design_hash, resolved.run_name, design_hash, box,
            library_root=LIBRARY_ROOT, base_library_root=BASE_LIBRARY_ROOT)
        return entry, resolved
    for want, run_name in _table(box):
        if want != design_hash:
            continue
        resolved = leaders.resolve_run_design(
            leaders.RUNS_ROOT, run_name, design_hash, verify_recipe=True)
        entry = leaders.library_entry(
            design_hash, resolved.run_name, design_hash, box,
            library_root=LIBRARY_ROOT, base_library_root=BASE_LIBRARY_ROOT)
        return entry, resolved
    raise KeyError(f"{design_hash} is not in the frozen Queue-1 {box} table (pass --run to solve "
                   f"an arbitrary saved design)")


def _cmd_list(args: argparse.Namespace) -> int:
    rows = []
    for box in (("12in",) if args.box == "all" else (args.box,)):
        for design_hash, run_name in _table(box):
            rows.append({"box": box, "design_hash": design_hash, "run_name": run_name,
                         "case_dir": str(LIBRARY_ROOT / "cases" / f"{design_hash}__{box}")})
    print(json.dumps(rows, indent=2, sort_keys=True))
    return 0


def _cmd_verify(args: argparse.Namespace) -> int:
    entry, resolved = entry_for(args.design_hash, args.box, args.run)
    leaders = _load_leaders()
    lib = leaders._library_module()
    case_dir = entry.case_dir_for((0.0, 0.0))
    identity = leaders.verify_case_identity(
        case_dir, entry, (0.0, 0.0), expected_box_parameters=lib.BOXES[entry.box])
    print(json.dumps({"entry": entry.as_dict(), "resolved": resolved.as_dict(),
                      "identity": identity.as_dict()}, indent=2, sort_keys=True))
    return 0


def _cmd_solve(args: argparse.Namespace) -> int:
    import_guard = assert_runtime_imports()
    entry, resolved = entry_for(args.design_hash, args.box, args.run)
    leaders = _load_leaders()
    result = leaders.solve_case(entry, (0.0, 0.0))
    result["imported"] = str(import_guard)
    result["resolved"] = resolved.as_dict()
    print(json.dumps(result, indent=2, sort_keys=True))
    return 0


def main(argv: Sequence[str] | None = None) -> int:
    parser = argparse.ArgumentParser(description=__doc__.splitlines()[0])
    sub = parser.add_subparsers(dest="action", required=True)
    p_list = sub.add_parser("list")
    p_list.add_argument("--box", choices=("10in", "12in", "all"), default="all")
    p_list.set_defaults(func=_cmd_list)
    p_verify = sub.add_parser("verify")
    p_verify.add_argument("--design-hash", required=True)
    p_verify.add_argument("--box", choices=("10in", "12in"), required=True)
    p_verify.add_argument("--run", default=None, help="exact run basename for an arbitrary saved design")
    p_verify.set_defaults(func=_cmd_verify)
    p_solve = sub.add_parser("solve")
    p_solve.add_argument("--design-hash", required=True)
    p_solve.add_argument("--box", choices=("10in", "12in"), required=True)
    p_solve.add_argument("--run", default=None, help="exact run basename for an arbitrary saved design")
    p_solve.set_defaults(func=_cmd_solve)
    args = parser.parse_args(argv)
    return int(args.func(args))


if __name__ == "__main__":
    raise SystemExit(main())
