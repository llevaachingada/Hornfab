"""Digest guards for the cd-backbone kinds (senior review 2026-11-28,
docs/evidence/cd_backbone_hardening_2026-11-28/README.md).

Saved recipes of rolled_family_rect_bb_v1, klangfilm_lame_hv_bb_v1 and rows_bb_v1 refuse to rebuild when their
implementation digest moves, so any edit to these files silently orphans evidence runs and CMA resumes.

* The kernel and adapter FILE BYTES are pinned (not the absolute digests: the Lame parent folds numpy/scipy versions
  into its digest, so absolute values are environment-specific; same pattern as test_klangfilm_hv_digest_pin.py).
  If this fails, revert the edit or ship the change as a NEW versioned kernel/kind and leave these files alone.
* rows_bb_v1 hashes the whole of grid.py, profiles.py and throat_hv.py (cd_backbone_rows_family._sources). Any edit
  there -- including adding a family to the dispatch tuples, e.g. the staged throat_sculpt_v1 registration patch --
  moves the rows_bb_v1 digest. That coupling is recorded here so it is a reviewed decision, not a surprise: whoever
  changes those files must replay the saved rows_bb_v1 evidence designs in the same commit.
"""
import hashlib
from pathlib import Path

from hornlab_search.design.generators import _cd_backbone_v1 as kernel
from hornlab_search.design.generators import cd_backbone_family as fam
from hornlab_search.design.generators import cd_backbone_rows_family as rows_fam

KERNEL_CONTENT = "1784a85bcee903d70d5b87837cf1e299f7be820792fcc8129640d85bba9d5b58"
ADAPTER_CONTENT = "9a65ed690de6951057532ef7c2856119f5443ea85b9bea62ea9ff965ea821070"


def content_digest(path):
    return hashlib.sha256(Path(path).read_bytes().replace(b"\r\n", b"\n")).hexdigest()


def test_frozen_kernel_and_adapter_bytes():
    assert content_digest(kernel.__file__) == KERNEL_CONTENT
    assert content_digest(fam.__file__) == ADAPTER_CONTENT


def test_kind_digests_bind_own_files_and_parent_only():
    for kind in fam.KINDS:
        d = hashlib.sha256()
        for path in (Path(fam.__file__), Path(kernel.__file__)):
            data = path.read_bytes().replace(b"\r\n", b"\n")
            d.update(len(data).to_bytes(8, "big"))
            d.update(data)
        d.update(f"{kind};parent={fam.PARENTS[kind].implementation_digest()}".encode())
        assert fam.implementation_digest(kind) == d.hexdigest()


def test_rows_bb_digest_coupling_is_recorded():
    names = {Path(p).name for p in rows_fam._sources()}
    assert {"grid.py", "profiles.py", "throat_hv.py", "cd_backbone_family.py", "_cd_backbone_v1.py"} <= names
