"""tools/agent/docs_health.py: the start pages match the repository (offline, no solver)."""
from __future__ import annotations

import sys
from pathlib import Path

ROOT = Path(__file__).resolve().parents[1]
sys.path.insert(0, str(ROOT / "tools" / "agent"))
import docs_health  # noqa: E402


def _tree(tmp_path: Path) -> Path:
    for rel, text in {
        "README.md": "[ok](docs/ACTIVE_STATE.md) [gone](docs/nope.md) [web](https://example.com/x) [mine](runs/x) `[code](no.md)`\n",
        "docs/ACTIVE_STATE.md": "line\n" * (docs_health.STATE_LINES + 1),
        "docs/CODE_MAP.md": "`known.py`\n",
        "docs/TOOLS.md": "`tools/helper.py`\n",
        "docs/handoffs/README.md": "LIVE.md\n",
        "docs/handoffs/LIVE.md": "x\n",
        "docs/handoffs/LOST.md": "x\n",
        "docs/evidence/CATALOG.md": "found_2026\n",
        "docs/evidence/found_2026/README.md": "x\n",
        "docs/evidence/lost_2026/README.md": "x\n",
        "docs/research/README.md": "typologies/FOUND.md\n",
        "docs/research/typologies/FOUND.md": "x\n",
        "docs/research/lost_study/README.md": "x\n",
        "hornlab_search/known.py": "",
        "hornlab_search/unknown.py": "",
        "tools/helper.py": "",
        "tools/known_two.py": "",
    }.items():
        p = tmp_path / rel
        p.parent.mkdir(parents=True, exist_ok=True)
        p.write_text(text, encoding="utf-8")
    return tmp_path


def test_every_kind_of_problem_is_named(tmp_path):
    found = docs_health.problems(_tree(tmp_path))
    assert found["links"] == ["README.md -> docs/nope.md"]
    assert found["modules"] == ["hornlab_search/unknown.py"]
    assert found["tools"] == ["tools/known_two.py"]
    assert found["plans"] == ["docs/handoffs/LOST.md"]
    assert found["evidence"] == ["docs/evidence/lost_2026/"]
    assert found["research"] == ["docs/research/lost_study"]
    assert len(found["state"]) == 1


def test_only_strict_fails(tmp_path, capsys):
    root = str(_tree(tmp_path))
    assert docs_health.main(["--root", root]) == 0
    assert docs_health.main(["--root", root, "--strict"]) == 1
    assert "docs/nope.md" in capsys.readouterr().out
