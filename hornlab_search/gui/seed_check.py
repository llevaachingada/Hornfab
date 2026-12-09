"""Child process for the GUI seed-shape gate (``gui/data.py`` -> ``list_configs(defer=True)``).

Usage::

    python -m hornlab_search.gui.seed_check REQUEST_JSON RESULT_JSON

``REQUEST_JSON`` is ``{"items": [{"id": 0, "path": "/abs/config.yaml"}, ...]}``;
``RESULT_JSON`` becomes ``{"results": [[id, disabled_bool], ...]}``.

Exit status is the contract: ``0`` means every requested item is in the result file; anything
else is a failure the parent reports (with this process's stderr tail) as a retryable error.
The work is the same in-process gate the synchronous path used
(``data._config_seed_materializes``), just outside the server's GIL: no solver, no mesh, no GPU.
"""
from __future__ import annotations

import json
import os
import sys
from pathlib import Path


def main(argv: list[str]) -> int:
    if len(argv) != 3:
        print("usage: python -m hornlab_search.gui.seed_check REQUEST_JSON RESULT_JSON",
              file=sys.stderr)
        return 2
    req_path, res_path = Path(argv[1]), Path(argv[2])
    req = json.loads(req_path.read_text(encoding="utf-8"))
    from .data import _config_seed_materializes

    results = []
    for item in req.get("items") or []:
        ok = _config_seed_materializes(Path(str(item["path"])))
        results.append([int(item["id"]), not ok])
    tmp = res_path.with_suffix(res_path.suffix + ".tmp")
    tmp.write_text(json.dumps({"results": results}), encoding="utf-8")
    os.replace(tmp, res_path)
    return 0


if __name__ == "__main__":
    sys.exit(main(sys.argv))
