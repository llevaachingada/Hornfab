"""Run-directory helpers (01_CONTRACTS section 14), shared by ``run``, ``search`` and ``verify``.

    runs/<UTC timestamp>-<mode>-<short id>/
      run.json  config.yaml  search.ndjson  best.json  designs/<design_hash>/...  cma/  report.html
"""
from __future__ import annotations

import hashlib
import json
import os
import re
import uuid
from datetime import datetime, timezone
from pathlib import Path

import yaml

from ..dataset.record import to_jsonable

REPO = Path(__file__).resolve().parents[2]
TOOLCHAIN_MD = REPO / "TOOLCHAIN.md"


def utc_now() -> str:
    return datetime.now(timezone.utc).strftime("%Y-%m-%dT%H:%M:%SZ")


def new_run_dir(runs_root: Path, mode: str) -> Path:
    stamp = datetime.now(timezone.utc).strftime("%Y%m%dT%H%M%SZ")
    d = Path(runs_root) / f"{stamp}-{mode}-{uuid.uuid4().hex[:6]}"
    d.mkdir(parents=True, exist_ok=False)
    return d


def latest_run(runs_root: Path) -> Path | None:
    runs = sorted(p for p in Path(runs_root).glob("*") if p.is_dir() and (p / "run.json").exists())
    return runs[-1] if runs else None


def config_sha(raw: dict) -> str:
    blob = json.dumps(to_jsonable(raw), sort_keys=True, separators=(",", ":"))
    return hashlib.sha256(blob.encode()).hexdigest()[:12]


def write_config_snapshot(run_dir: Path, cfg) -> Path:
    """The effective config (after any ``--backend`` override) as YAML, loadable by load_config."""
    raw = json.loads(json.dumps(to_jsonable(cfg.raw)))
    raw.setdefault("solve", {})["backend"] = cfg.solve.backend
    p = Path(run_dir) / "config.yaml"
    p.write_text(yaml.safe_dump(raw, sort_keys=False), encoding="utf-8")
    return p


def toolchain_snapshot() -> dict:
    """The machine lines of TOOLCHAIN.md plus its hash, so a run records what it ran on."""
    snap: dict = {"present": TOOLCHAIN_MD.exists()}
    if not TOOLCHAIN_MD.exists():
        return snap
    text = TOOLCHAIN_MD.read_text(encoding="utf-8", errors="replace")
    snap["sha256"] = hashlib.sha256(text.encode()).hexdigest()[:16]
    for label, pat in (("os", r"^- OS:\s*(.+)$"), ("cpu", r"^- CPU:\s*(.+)$"),
                       ("ram", r"^- RAM:\s*(.+)$"), ("gpu", r"^- GPU:\s*(.+?)(?:\s+\*\*|$)"),
                       ("driver", r"^- NVIDIA driver:\s*(.+)$"), ("python", r"^- Python:\s*(.+)$"),
                       ("beat_status", r"^- `beat_engine_status\(\)`:\s*(.+)$")):
        m = re.search(pat, text, re.M)
        if m:
            snap[label] = m.group(1).strip()
    return snap


def package_source_fingerprint(module_name: str) -> dict:
    """Content identity of an installed package's source files (idea after Boundary Lab's BEAT run
    provenance): sha256 over sorted records ``relative/path NUL file_sha256 NEWLINE`` of every
    ``.py``/``.jl``/``.toml``/``.json`` file under the package directory. Distinguishes modified
    trees that share a git commit (hornlab-beat-bem vendors a patched engine). Best effort:
    ``{"module", "sha256", "n_files"}`` or ``{"module", "error"}``; never raises."""
    import importlib.util
    try:
        spec = importlib.util.find_spec(module_name)
        if spec is None or not spec.submodule_search_locations:
            return {"module": module_name, "error": "not installed"}
        root = Path(list(spec.submodule_search_locations)[0])
        files = sorted(p for p in root.rglob("*")
                       if p.is_file() and p.suffix in (".py", ".jl", ".toml", ".json")
                       and "__pycache__" not in p.parts)
        h = hashlib.sha256()
        for p in files:
            rel = p.relative_to(root).as_posix()
            h.update(f"{rel}\0{hashlib.sha256(p.read_bytes()).hexdigest()}\n".encode())
        return {"module": module_name, "sha256": h.hexdigest(), "n_files": len(files)}
    except Exception as exc:  # noqa: BLE001 - provenance is best effort
        return {"module": module_name, "error": f"{type(exc).__name__}: {exc}"}


def _run_quiet(cmd: list[str], timeout: float = 10.0) -> str | None:
    import subprocess
    try:
        r = subprocess.run(cmd, capture_output=True, text=True, timeout=timeout)
        return r.stdout.strip() if r.returncode == 0 and r.stdout.strip() else None
    except Exception:  # noqa: BLE001 - provenance is best effort
        return None


def runtime_provenance() -> dict:
    """What this run ACTUALLY ran on, queried live at start (``toolchain_snapshot`` only copies
    TOOLCHAIN.md text). GPU via ``nvidia-smi`` (name, driver, total memory; a read-only query),
    Julia version, Python, platform, and source fingerprints of the solver and mesher packages.
    Every field is best effort and may be None; never raises."""
    import platform
    import shutil
    import sys
    gpu = _run_quiet(["nvidia-smi", "--query-gpu=name,driver_version,memory.total",
                      "--format=csv,noheader"]) if shutil.which("nvidia-smi") else None
    julia = _run_quiet(["julia", "--version"]) if shutil.which("julia") else None
    return {
        "python": sys.version.split()[0],
        "platform": platform.platform(),
        "gpu": gpu.splitlines() if gpu else None,
        "julia": julia,
        "sources": [package_source_fingerprint(m) for m in
                    ("hornlab_beat_bem", "hornlab_mesher", "hornlab_bempp_bem")],
    }


def read_json(path: Path, default=None):
    try:
        return json.loads(Path(path).read_text(encoding="utf-8"))
    except (OSError, ValueError):
        return default


def write_json_atomic(path: Path, obj) -> None:
    path = Path(path)
    tmp = path.with_name(path.name + ".tmp")
    with open(tmp, "w", encoding="utf-8") as f:
        json.dump(to_jsonable(obj), f, indent=1, sort_keys=True)
        f.flush()
        os.fsync(f.fileno())
    os.replace(tmp, path)


def update_run_json(run_dir: Path, **fields) -> dict:
    p = Path(run_dir) / "run.json"
    cur = read_json(p, {}) or {}
    cur.update(fields)
    write_json_atomic(p, cur)
    return cur


# --------------------------------------------------------------- provenance sidecar (D-11, 2026-12-10)
#
# ``run.json`` is the frozen contract (01_CONTRACTS section 14); its keys do not change. Provenance
# that experiment tracking needs per start/resume (repository state, dirty paths, the exact module
# tree that was imported) lives beside it in ``provenance.json``. Every field is best effort: a
# missing git, a missing package or an unwritable directory never raises, never blocks a run.

PROVENANCE_SCHEMA = "hornfab-run-provenance-v1"
_PROVENANCE_SCOPES = ("hornlab_search/", "tools/", "examples/")
_PROVENANCE_DIRTY_CAP = 200


def _sha256_bytes(data: bytes) -> str:
    return hashlib.sha256(data).hexdigest()


def _sha256_text(text: str) -> str:
    return _sha256_bytes(text.encode("utf-8"))


def _git(args: list[str], cwd: Path) -> tuple[str | None, str | None]:
    """Run one read-only git command. Returns ``(stdout, None)`` or ``(None, reason)``; never raises."""
    import subprocess
    try:
        proc = subprocess.run(["git", *args], cwd=str(cwd), capture_output=True, text=True,
                              timeout=10.0, check=False)
    except Exception as exc:  # noqa: BLE001 - provenance is best effort
        return None, f"{type(exc).__name__}: {exc}"
    if proc.returncode != 0:
        detail = [line for line in (proc.stderr or proc.stdout or "").splitlines() if line.strip()]
        return None, (f"git {' '.join(args)} exited {proc.returncode}: "
                      f"{(detail[0].strip()[:200] if detail else '')}")
    return proc.stdout, None


def _dirty_paths(porcelain: str) -> tuple[list[str], bool]:
    """Tracked modifications under the runtime scopes, as ``"<XY> <path>"``; untracked excluded."""
    items: list[str] = []
    for line in porcelain.splitlines():
        if len(line) < 4:
            continue
        status = line[:2].strip()
        if status in ("", "??", "!!"):
            continue
        path = line[3:].strip()
        if path.startswith('"') and path.endswith('"'):
            path = path[1:-1]
        if " -> " in path:                       # rename: the destination is the live path
            path = path.split(" -> ", 1)[1].strip().strip('"')
        if path.startswith(_PROVENANCE_SCOPES):
            items.append(f"{status} {path}")
    items.sort()
    return items[:_PROVENANCE_DIRTY_CAP], len(items) > _PROVENANCE_DIRTY_CAP


def _generators_tree_sha256(root: Path) -> tuple[str | None, str | None]:
    """sha256 over sorted ``<relative path>\\0<file sha256>\\n`` of ``design/generators/**/*.py``."""
    base = Path(root) / "hornlab_search" / "design" / "generators"
    if not base.is_dir():
        return None, f"generators directory missing: {base}"
    digest = hashlib.sha256()
    try:
        for path in sorted(p for p in base.rglob("*.py") if p.is_file()):
            rel = path.relative_to(root).as_posix()
            digest.update(rel.encode("utf-8"))
            digest.update(b"\0")
            digest.update(_sha256_bytes(path.read_bytes()).encode("ascii"))
            digest.update(b"\n")
    except OSError as exc:
        return None, f"{type(exc).__name__}: {exc}"
    return digest.hexdigest(), None


def _family_digest(cfg) -> tuple[str | None, str | None]:
    """``implementation_digest()`` of the run's generator family, when a registered module has one."""
    gen = getattr(cfg, "generator", None)
    if not gen:
        return None, "config has no generator block"
    kinds: list[str] = []

    def walk(node) -> None:
        if isinstance(node, dict):
            kind = node.get("type")
            if isinstance(kind, str):
                kinds.append(kind)
            for value in node.values():
                walk(value)
        elif isinstance(node, (list, tuple)):
            for value in node:
                walk(value)

    walk(gen)
    try:
        from ..design.generators import family_registry
        modules = list(family_registry.grid_families())
    except Exception as exc:  # noqa: BLE001 - an unimportable registry is recorded, not raised
        return None, f"family registry unavailable: {type(exc).__name__}: {exc}"
    by_kind: dict[str, object] = {}
    for module in modules:
        kind = getattr(module, "KIND", None)
        if isinstance(kind, str):
            by_kind.setdefault(kind, module)
    for kind in kinds:
        module = by_kind.get(kind)
        fn = getattr(module, "implementation_digest", None) if module is not None else None
        if callable(fn):
            try:
                return str(fn()), None
            except Exception as exc:  # noqa: BLE001
                return None, (f"implementation_digest for {kind!r} failed: "
                              f"{type(exc).__name__}: {exc}")
    if not kinds:
        return None, "generator block names no family type"
    return None, f"no family module with implementation_digest for {kinds[:3]}"


def _brief_content_hash(cfg) -> tuple[str | None, str | None]:
    """Path-free brief identity (D-15). Uses the canonical helper when Phase 3.2 has landed."""
    brief = getattr(cfg, "brief", None)
    if isinstance(brief, dict):
        raw = brief
    else:
        raw = getattr(brief, "raw", None)
    try:
        from ..objective.replay import brief_content_hash as canonical
    except Exception:  # noqa: BLE001 - additive function; not present before Phase 3.2
        canonical = None
    if canonical is not None:
        for arg in (brief, raw):
            if arg is None:
                continue
            try:
                value = canonical(arg)
            except Exception:  # noqa: BLE001 - try the next accepted form
                continue
            if isinstance(value, str) and value:
                return value, None
    if not isinstance(raw, dict):
        return None, "config has no resolved brief"
    payload = {key: value for key, value in raw.items() if key != "path"}
    return _sha256_text(json.dumps(
        {"kind": "brief-content", "raw": to_jsonable(payload),
         "name": (brief.get("name") if isinstance(brief, dict)
                  else getattr(brief, "name", None)),
         "version": (brief.get("objective_version") if isinstance(brief, dict)
                     else getattr(brief, "objective_version", None))},
        sort_keys=True, separators=(",", ":"), ensure_ascii=False)), None


def _brief_source(cfg) -> dict:
    """Source location / source-file bytes identity, separate from the content hash (D-15)."""
    brief = getattr(cfg, "brief", None)
    raw = brief if isinstance(brief, dict) else getattr(brief, "raw", None)
    try:
        from ..objective.replay import brief_source_provenance as canonical
    except Exception:  # noqa: BLE001 - additive helper; older trees have no source split
        canonical = None
    if canonical is not None:
        for arg in (brief, raw):
            if arg is None:
                continue
            try:
                value = canonical(arg)
            except Exception:  # noqa: BLE001
                continue
            if isinstance(value, dict):
                return value
    path = raw.get("path") if isinstance(raw, dict) else None
    return {"path": path, "sha256": None,
            "reason": "canonical helper unavailable" if path else "config has no resolved brief"}


def write_run_provenance(run_dir: Path, cfg, *, event: str, root: Path | None = None) -> dict | None:
    """Append one provenance entry per start or resume to ``<run_dir>/provenance.json`` (D-11).

    Schema ``hornfab-run-provenance-v1``: ``{"schema": ..., "starts": [entry, ...]}``. ``run.json``
    is not touched. Best effort by contract: returns the entry, or ``None`` if the sidecar cannot
    be written; it never raises and never blocks a run.
    """
    try:
        import sys

        import hornlab_search

        run_dir = Path(run_dir)
        repo = Path(root) if root is not None else REPO
        status_out, status_reason = _git(["status", "--porcelain"], repo)
        head, head_reason = _git(["rev-parse", "HEAD"], repo)
        branch, branch_reason = _git(["rev-parse", "--abbrev-ref", "HEAD"], repo)
        git_errors = {name: reason for name, reason in
                      (("status", status_reason), ("head", head_reason),
                       ("branch", branch_reason)) if reason}
        dirty = None if status_out is None else bool(status_out.strip())
        dirty_paths, truncated = (([], False) if status_out is None
                                  else _dirty_paths(status_out))
        tree_hash, tree_reason = _generators_tree_sha256(repo)
        family_digest, family_reason = _family_digest(cfg)
        brief_hash, brief_reason = _brief_content_hash(cfg)
        brief_source = _brief_source(cfg)
        entry = {
            "utc": utc_now(),
            "event": str(event),
            "git_head": (head or "").strip() or None,
            "git_branch": (branch or "").strip() or None,
            "dirty": dirty,
            "porcelain_sha256": None if status_out is None else _sha256_text(status_out),
            "dirty_paths": dirty_paths,
            "dirty_paths_truncated": truncated,
            "hornlab_search_file": (str(getattr(hornlab_search, "__file__", "") or "") or None),
            "sys_executable": sys.executable,
            "sys_prefix": sys.prefix,
            "generators_tree_sha256": tree_hash,
            "generators_tree_reason": tree_reason,
            "family_digest": family_digest,
            "family_digest_reason": family_reason,
            "config_sha": config_sha(getattr(cfg, "raw", {}) or {}),
            "brief_content_hash": brief_hash,
            "brief_content_hash_reason": brief_reason,
            "brief_content_hash_schema": "brief-content-v1",
            "brief_source_path": brief_source.get("path"),
            "brief_source_sha256": brief_source.get("sha256"),
            "brief_source_reason": brief_source.get("reason"),
        }
        if git_errors:
            entry["git_error"] = "; ".join(f"{name}: {reason}"
                                           for name, reason in git_errors.items())
        path = run_dir / "provenance.json"
        payload = read_json(path, None)
        if not isinstance(payload, dict) or payload.get("schema") != PROVENANCE_SCHEMA:
            payload = {"schema": PROVENANCE_SCHEMA, "starts": []}
        starts = payload.get("starts")
        if not isinstance(starts, list):
            starts = []
        starts.append(entry)
        payload["starts"] = starts
        run_dir.mkdir(parents=True, exist_ok=True)
        write_json_atomic(path, payload)
        return entry
    except Exception:  # noqa: BLE001 - a provenance sidecar never breaks or blocks a run
        return None


def write_best(run_dir: Path, ev, mode: str, eval_no: int | None) -> None:
    write_json_atomic(Path(run_dir) / "best.json", {
        "design_hash": ev.design_hash, "family": ev.design.family, "params": ev.design.params,
        "objective": ev.objective, "terms": ev.terms, "ok": not ev.error, "mode": mode,
        "eval_no": eval_no, "written_utc": utc_now(),
        "di_source": None if ev.metrics is None else ev.metrics.di_source})
