"""UTF-8 byte-order marks: write JSON without one, read legacy ones.

``hornlab_search/search/evaluate.py`` and ``hornlab_search/studies/package.py`` both carried a
UTF-8 BOM on the source file (an editor-era artefact that made ``ast``/plain-utf-8 readers drop
them; ``tools/analysis/cache_producer_audit.py`` documents the historical blind spot). The source
BOMs are gone. Their JSON writers stay plain UTF-8, and every JSON *reader* now accepts a legacy
BOM instead of silently dropping the first ndjson row or demoting a recorded policy.

``_rolled_rect_terminal_v1.py`` is deliberately untouched: its bytes are hashed into
``rolled_terminal_family.implementation_digest()`` and stored in recipes.
"""
from __future__ import annotations

import json
from pathlib import Path

import pytest

from hornlab_search.search import evaluate as E
from hornlab_search.studies import package as P

REPO = Path(__file__).resolve().parents[1]
_BOM = b"\xef\xbb\xbf"


@pytest.mark.parametrize("rel", ["hornlab_search/search/evaluate.py",
                                 "hornlab_search/studies/package.py"])
def test_named_sources_have_no_bom(rel):
    assert not (REPO / rel).read_bytes().startswith(_BOM)


def test_the_digest_pinned_generator_keeps_its_bom():
    """Removing this BOM would change every stored rolled-terminal recipe digest."""
    assert (REPO / "hornlab_search/design/generators/_rolled_rect_terminal_v1.py"
            ).read_bytes().startswith(_BOM)


def test_read_ndjson_keeps_the_first_row_behind_a_legacy_bom(tmp_path):
    path = tmp_path / "search.ndjson"
    rows = [{"n": 1, "ok": True}, {"n": 2, "ok": False}]
    path.write_bytes(_BOM + "".join(json.dumps(r) + "\n" for r in rows).encode("utf-8"))
    assert E.read_ndjson(path) == rows


def test_mesh_meta_read_accepts_a_legacy_bom(tmp_path):
    mesh_dir = tmp_path / "mesh"
    mesh_dir.mkdir()
    payload = {"summary": {"area_m2": 0.25}, "mesher_config": {"mesh": {}}}
    # utf-8-sig is what emits the legacy BOM (only for this fixture; the writer is plain utf-8)
    (mesh_dir / "mesh_meta.json").write_text(json.dumps(payload), encoding="utf-8-sig")
    assert (mesh_dir / "mesh_meta.json").read_bytes().startswith(_BOM)
    area, grid = E._grid_info(mesh_dir)
    assert area == pytest.approx(0.25) and grid["available"] is True


def test_package_json_reader_accepts_a_legacy_bom():
    assert P._json_bytes(_BOM + b'{"proposal_policy": "scalar"}') == {
        "proposal_policy": "scalar"}


def test_package_writes_canonical_json_without_a_bom():
    assert P.canonical({"b": 1, "a": 2}).encode("utf-8") == b'{"a":2,"b":1}'
