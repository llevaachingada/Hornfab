"""Inspect the imported config object shape (read-only)."""

from __future__ import annotations

import dataclasses
import json
import sys
import tempfile
from pathlib import Path

from hornlab_mesher import config_parser as cp


def main(path: Path) -> None:
    raw = path.read_bytes()
    with tempfile.NamedTemporaryFile("wb", suffix=".cfg", delete=False) as fh:
        fh.write(raw)
        tmp = Path(fh.name)
    try:
        cfg = cp.load_config(tmp)
    finally:
        tmp.unlink(missing_ok=True)
    print("type:", type(cfg))
    if isinstance(cfg, dict):
        for key, value in cfg.items():
            text = repr(value)
            print(f"{key}: {text}"[:600])
        return
    if dataclasses.is_dataclass(cfg):
        for field in dataclasses.fields(cfg):
            value = getattr(cfg, field.name)
            text = repr(value)
            if len(text) > 400:
                text = text[:400] + "..."
            print(f"{field.name}: {text}")
    else:
        for name in dir(cfg):
            if not name.startswith("_"):
                value = getattr(cfg, name)
                if not callable(value):
                    print(f"{name}: {value!r}"[:400])


if __name__ == "__main__":
    main(Path(sys.argv[1]))
