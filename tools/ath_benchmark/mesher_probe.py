"""Probe an Ath script through the pinned hornlab_mesher importer (read-only).

Reports whether `load_config` accepts the file, and -- when it does -- the resolved
numeric fields that matter for parity (L, r0, a0, s, s1/s2, slot length, morph). It never
builds a mesh and never edits the installed package.

Usage:
  .venv/Scripts/python.exe tools/ath_benchmark/mesher_probe.py FILE [FILE ...]
"""

from __future__ import annotations

import json
import sys
from pathlib import Path

from hornlab_mesher import config_parser as cp


def describe(cfg: object) -> dict:
    out: dict = {}
    for name in dir(cfg):
        if name.startswith("_"):
            continue
        try:
            value = getattr(cfg, name)
        except Exception:
            continue
        if callable(value) or value is None:
            continue
        if isinstance(value, (int, float, str, bool)):
            out[name] = value
        elif isinstance(value, (list, tuple)) and len(value) <= 16:
            out[name] = [v if isinstance(v, (int, float, str, bool)) else str(type(v)) for v in value]
        elif isinstance(value, dict) and len(value) <= 32:
            simple = {
                k: v
                for k, v in value.items()
                if isinstance(v, (int, float, str, bool, type(None)))
            }
            if simple:
                out[name] = simple
    return out


def main(argv: list[str]) -> int:
    rows = []
    for raw in argv:
        path = Path(raw)
        row: dict = {"file": str(path), "sha256": None}
        import hashlib

        raw_bytes = path.read_bytes()
        row["sha256"] = hashlib.sha256(raw_bytes).hexdigest()
        # The importer dispatches on suffix; probe the exact bytes through a .cfg view.
        import tempfile

        with tempfile.NamedTemporaryFile("wb", suffix=".cfg", delete=False) as fh:
            fh.write(raw_bytes)
            probe_path = Path(fh.name)
        try:
            try:
                cfg = cp.load_config(probe_path)
            finally:
                probe_path.unlink(missing_ok=True)
        except Exception as exc:  # refusal is the finding, not an error to hide
            row["status"] = "refused"
            row["error_type"] = type(exc).__name__
            row["error"] = str(exc)
            rows.append(row)
            continue
        row["status"] = "parsed"
        row["resolved"] = describe(cfg)
        rows.append(row)
    print(json.dumps(rows, indent=2, default=str))
    return 0


if __name__ == "__main__":
    if len(sys.argv) < 2:
        print(__doc__)
        raise SystemExit(2)
    raise SystemExit(main(sys.argv[1:]))
