"""Read-only size backfill for Explorer observations whose ledger row has no ``dims_mm``.

The V11 common ledger carries 1,839 replayed observations (22 %, 1,556 ``osse_rollback``) whose
artifact directory has no ``mesh_meta.json``: the ledger's ``dims_from_meta`` returns
``"missing"`` and the Explorer shows their size as *unknown*. Their ``mesh.msh`` does exist, so
the solved surface's extent can be measured again without the solver, the mesher, a job or a
write of any kind.

Only existing readers are used, exactly as the ADR (section 7, item 2) requires:

* ``compare/mshio.py::read_msh``            -- ASCII MSH 2.x, ``Mesh.bbox()`` is (x0,y0,z0,x1,y1,z1) m
* ``design/size.py::full_bbox_extents_mm``  -- metres -> W/H/D mm mirrored by the declared plane
* ``mesh/sizing.py::SYMMETRY_PLANE``        -- the ONE quadrants -> symmetry-plane table

Symmetry is never guessed from a family name or from the sign of the bbox. It comes from a
recorded source, in this order (and any two recorded sources that disagree are a conflict, not a
choice):

1. ``<artifact>/mesh_meta.json`` ``result.symmetry_plane``, cross-checked against the recorded
   quadrants (``result.quadrants`` and, when present, ``mesher_config.mesh.quadrants``);
2. the run's ``search.ndjson`` row for this ``design_hash`` -> ``quadrants`` ->
   ``sizing.SYMMETRY_PLANE``.

The mirrored bbox is the **solve-domain surface** (the reduced mesh plus its symmetry images),
not a printed or manufacturing envelope, and never a product-fit statement. ``surface_scope`` is
taken from what the artifact recorded (``status.json`` ``size_feasibility.surface_scope``, then
the ``mounting`` echo in ``mesh_meta.json``) and is ``unknown`` when nothing was recorded --
it is never assumed from a family name, run name or bbox.

Sources are opened read-only (``open(..., "rb")`` / ``read_text``); this module writes nothing
and imports no solver, mesher, job or ``DatasetStore`` code.
"""
from __future__ import annotations

import hashlib
import json
import math
from pathlib import Path

from ..compare.mshio import read_msh
from ..design.size import full_bbox_extents_mm
from ..mesh.sizing import SYMMETRY_PLANE

#: ``dims_source`` value for dims measured back from a stored ``mesh.msh``.
BACKFILL_DIMS_SOURCE = "mesh_bbox_backfill"

SCOPE_MOUNTED = "mounted_solve_domain"
SCOPE_FREESTANDING = "freestanding_solve_domain"
SCOPE_UNKNOWN = "unknown"
_KNOWN_SCOPES = (SCOPE_MOUNTED, SCOPE_FREESTANDING)

STATUS_OK = "ok"
STATUS_UNAVAILABLE = "unavailable"
STATUS_CONFLICT = "conflict"

#: Symmetry-plane values ``SYMMETRY_PLANE`` can hold; anything else recorded is not interpretable.
_VALID_PLANES = frozenset(SYMMETRY_PLANE.values())

#: Default agreement tolerance for ``validate_against_metadata`` (mm). Both sides read the same
#: node coordinates through the same extent function, so a real agreement is bit-identical.
DEFAULT_TOL_MM = 1e-6


# ------------------------------------------------------------------ small read-only helpers

def _read_json(path: Path):
    """Parsed JSON or None. Read-only; an unreadable file is reported by the caller, not raised."""
    try:
        with open(path, "rb") as fh:
            return json.loads(fh.read().decode("utf-8"))
    except (OSError, ValueError, UnicodeDecodeError):
        return None


def _sha256_file(path: Path) -> str:
    h = hashlib.sha256()
    with open(path, "rb") as fh:
        for chunk in iter(lambda: fh.read(1 << 20), b""):
            h.update(chunk)
    return h.hexdigest()


def _rel(root: Path, path: Path) -> str:
    """Provenance path: root-relative POSIX when inside the root, absolute otherwise."""
    try:
        return path.resolve().relative_to(root).as_posix()
    except (ValueError, OSError):
        return str(path)


def _within(root: Path, path: Path) -> bool:
    try:
        path.resolve().relative_to(root)
        return True
    except (ValueError, OSError):
        return False


def _valid_dims(values) -> list[float] | None:
    """A 3-vector of finite, positive millimetres, else None. Never coerces junk into a size."""
    if not isinstance(values, (list, tuple)) or len(values) != 3:
        return None
    try:
        dims = [float(v) for v in values]
    except (TypeError, ValueError):
        return None
    if not all(math.isfinite(v) and v > 0.0 for v in dims):
        return None
    return dims


def _artifact_dir(root: Path, run: str, artifact: str | None,
                  design_hash: str) -> tuple[Path | None, str | None, str | None]:
    """(artifact dir, artifact locator, refusal reason). Mirrors ``build._locator``'s rule."""
    if artifact:
        path = root / artifact
        if not _within(root, path):
            return None, artifact, f"artifact {artifact!r} resolves outside the Explorer root"
        if path.is_dir():
            return path, artifact, None
        return None, artifact, f"artifact directory {artifact!r} does not exist"
    screen = root / run / "designs" / design_hash
    verify = root / run / "verify" / "designs" / design_hash
    if screen.is_dir():
        return screen, f"{run}/designs/{design_hash}", None
    if verify.is_dir():
        return verify, f"{run}/verify/designs/{design_hash}", None
    return None, None, (f"no artifact directory for {design_hash} under {run}/designs or "
                        f"{run}/verify/designs")


def _ndjson_rows(tier_dir: Path, cache: dict | None) -> dict[str, dict] | None:
    """{design_hash: first search.ndjson row} for one tier, or None when the file is absent.

    ``tier_dir`` is the directory that owns the row that produced the artifact (``<run>`` for
    ``<run>/designs/<hash>``, ``<run>/verify`` for ``<run>/verify/designs/<hash>``), so a verify
    observation is described by its own recorded tier instead of the screen rows. Rows are read
    once per tier (``cache`` is a per-call memo); a torn/unparseable line is skipped exactly as
    ``search.evaluate.read_ndjson`` does.
    """
    path = tier_dir / "search.ndjson"
    key = str(path)
    if cache is not None and key in cache:
        return cache[key]
    rows: dict[str, dict] | None = None
    if path.is_file():
        rows = {}
        try:
            with open(path, "rb") as fh:
                text = fh.read().decode("utf-8", errors="replace")
        except OSError:
            rows = {}
        else:
            for line in text.splitlines():
                line = line.strip()
                if not line:
                    continue
                try:
                    row = json.loads(line)
                except ValueError:
                    continue
                h = row.get("design_hash")
                if isinstance(h, str) and h not in rows:
                    rows[h] = row
    if cache is not None:
        cache[key] = rows
    return rows


def _quadrant_claim(label: str, quadrants, claims: list, problems: list) -> None:
    """Add the plane implied by one recorded ``quadrants`` value, or record why it cannot be used."""
    if quadrants is None or quadrants == "":
        return
    if not isinstance(quadrants, str) or quadrants not in SYMMETRY_PLANE:
        problems.append(f"{label}={quadrants!r} is not in hornlab_search.mesh.sizing.SYMMETRY_PLANE "
                        f"({list(SYMMETRY_PLANE)})")
        return
    claims.append((label, quadrants, SYMMETRY_PLANE[quadrants]))


def _valid_plane(value) -> bool:
    """True when ``value`` is None (no mirror) or one of ``SYMMETRY_PLANE``'s plane strings."""
    return value is None or (isinstance(value, str) and value in _VALID_PLANES)


def _recorded_symmetry(mesh_meta: dict | None, nd_row: dict | None
                       ) -> tuple[str | None, str | None, str | None, str | None, str | None, str | None]:
    """(plane, quadrants, source, conflict_reason, unavailable_reason, note).

    ``plane``/``quadrants``/``source`` are set only when one recorded source is authoritative and
    every other recorded source agrees with it.
    """
    claims: list[tuple[str, str | None, str | None]] = []
    problems: list[str] = []

    res = mesh_meta.get("result") if isinstance(mesh_meta, dict) else None
    res = res if isinstance(res, dict) else {}
    if "symmetry_plane" in res:
        plane = res.get("symmetry_plane")
        if not _valid_plane(plane):
            problems.append(f"mesh_meta.result.symmetry_plane={plane!r} is not a value of "
                            f"hornlab_search.mesh.sizing.SYMMETRY_PLANE ({sorted(map(str, _VALID_PLANES))})")
        else:
            claims.append(("mesh_meta.result", res.get("quadrants"), plane))
    _quadrant_claim("mesh_meta.result.quadrants", res.get("quadrants"), claims, problems)
    mcfg = mesh_meta.get("mesher_config") if isinstance(mesh_meta, dict) else None
    mesh_block = (mcfg or {}).get("mesh") if isinstance(mcfg, dict) else None
    if isinstance(mesh_block, dict):
        _quadrant_claim("mesh_meta.mesher_config.mesh.quadrants", mesh_block.get("quadrants"),
                        claims, problems)
    if isinstance(nd_row, dict):
        _quadrant_claim("search.ndjson.quadrants", nd_row.get("quadrants"), claims, problems)
        nd_plane = nd_row.get("symmetry_plane")
        if nd_plane is not None:
            if not _valid_plane(nd_plane):
                problems.append(f"search.ndjson.symmetry_plane={nd_plane!r} is not a value of "
                                f"hornlab_search.mesh.sizing.SYMMETRY_PLANE")
            else:
                claims.append(("search.ndjson", nd_row.get("quadrants"), nd_plane))

    if problems:
        return None, None, None, None, "recorded symmetry is not interpretable: " + "; ".join(problems), None

    planes = {c[2] for c in claims}
    if len(planes) > 1:
        detail = ", ".join(f"{label}: quadrants {quad!r} -> plane {plane!r}"
                           for label, quad, plane in claims)
        return (None, None, None,
                "recorded symmetry sources disagree (silent-killer #2): " + detail, None, None)
    if not claims:
        return (None, None, None, None,
                "no recorded symmetry: mesh_meta.json result.symmetry_plane absent and the owning "
                "tier's search.ndjson has no usable quadrants row for this design_hash", None)
    label, quadrants, plane = claims[0]
    source = "mesh_meta" if label.startswith("mesh_meta") else "search_ndjson"
    note = None if len(claims) == 1 else f"{len(claims)} recorded sources agree ({label} authoritative)"
    return plane, quadrants, source, None, None, note


def _surface_scope(mesh_meta: dict | None, status: dict | None) -> str:
    """mirrored-bbox scope from RECORDED evidence only; ``unknown`` when nothing recorded it."""
    sf = status.get("size_feasibility") if isinstance(status, dict) else None
    if isinstance(sf, dict) and sf.get("surface_scope") in _KNOWN_SCOPES:
        return str(sf["surface_scope"])
    if isinstance(mesh_meta, dict) and isinstance(mesh_meta.get("mounting"), dict):
        return SCOPE_MOUNTED
    return SCOPE_UNKNOWN


def _empty_provenance() -> dict:
    return {"mesh_sha256": None, "mesh_path": None, "symmetry_source": None, "quadrants": None,
            "symmetry_plane": None, "scope": SCOPE_UNKNOWN, "mesh_meta_present": False}


def _result(status: str, dims, dims_source, provenance: dict, reason: str) -> dict:
    return {"status": status, "dims_mm": None if dims is None else [float(v) for v in dims],
            "dims_source": dims_source, "provenance": dict(provenance), "reason": reason}


# ------------------------------------------------------------------ recovery

def _recover(root: Path, run: str, artifact: str | None, design_hash: str,
             ledger_dims, ledger_dims_source, cache: dict | None) -> dict:
    if ledger_dims is not None:
        dims = _valid_dims(ledger_dims)
        prov = _empty_provenance()
        prov["symmetry_source"] = "ledger_row"
        if dims is None:
            return _result(STATUS_UNAVAILABLE, None, ledger_dims_source,
                           prov, "ledger dims_mm is present but is not three finite positive "
                                 "millimetres; it is NOT overwritten and no mesh was read")
        return _result(STATUS_OK, dims, ledger_dims_source or "ledger", prov,
                       "ledger dims_mm already present; mesh not read and the value is not "
                       "overwritten (steady state)")

    art, locator, why = _artifact_dir(root, run, artifact, design_hash)
    if art is None:
        return _result(STATUS_UNAVAILABLE, None, None, _empty_provenance(), str(why))

    mesh_path = art / "mesh.msh"
    meta_path = art / "mesh_meta.json"
    mesh_meta = _read_json(meta_path) if meta_path.is_file() else None
    mesh_meta_present = meta_path.is_file()

    nd_row = None
    rows = _ndjson_rows(art.parent.parent, cache)
    if rows is not None:
        nd_row = rows.get(design_hash)

    plane, quadrants, sym_source, conflict, unavailable, sym_note = _recorded_symmetry(mesh_meta, nd_row)

    prov = _empty_provenance()
    prov["mesh_meta_present"] = mesh_meta_present
    prov["mesh_path"] = _rel(root, mesh_path)

    if conflict:
        return _result(STATUS_CONFLICT, None, None, prov, conflict)
    if unavailable:
        return _result(STATUS_UNAVAILABLE, None, None, prov, unavailable)

    if not mesh_path.is_file():
        return _result(STATUS_UNAVAILABLE, None, None, prov,
                       f"mesh.msh is missing at {prov['mesh_path']}; nothing to measure")

    try:
        mesh = read_msh(mesh_path)
        bbox_m = mesh.bbox()
    except (OSError, ValueError, IndexError) as exc:  # unreadable / not a gmsh ASCII 2.x mesh
        return _result(STATUS_UNAVAILABLE, None, None, prov,
                       f"mesh.msh at {prov['mesh_path']} could not be read: {type(exc).__name__}: {exc}"[:400])

    dims = _valid_dims(full_bbox_extents_mm(bbox_m, plane))
    if dims is None:
        return _result(STATUS_UNAVAILABLE, None, None, prov,
                       f"mesh bbox {tuple(round(v, 9) for v in bbox_m)} mirrored by plane {plane!r} "
                       f"is degenerate (needs three finite positive extents)")

    status_doc = _read_json(art / "status.json")
    prov.update(mesh_sha256=_sha256_file(mesh_path), symmetry_source=sym_source,
                quadrants=quadrants, symmetry_plane=plane,
                scope=_surface_scope(mesh_meta, status_doc))
    reason = (f"recovered solve-domain surface extents from {prov['mesh_path']} bbox mirrored by "
              f"recorded symmetry plane {plane!r} (quadrants {quadrants!r}, source {sym_source})")
    if sym_note:
        reason += f"; {sym_note}"
    if prov["scope"] == SCOPE_UNKNOWN:
        reason += ("; surface_scope is unknown because the artifact recorded no size_feasibility "
                   "or mounting block -- the mirrored bbox is a solve-domain measurement, NOT a "
                   "mounted/manufacturing envelope and NOT a product-fit claim")
    else:
        reason += ("; the mirrored bbox is a solve-domain measurement (surface_scope "
                   f"{prov['scope']}), NOT a manufacturing envelope and NOT a product-fit claim")
    return _result(STATUS_OK, dims, BACKFILL_DIMS_SOURCE, prov, reason)


def recover_observation_size(root: Path, run: str, artifact: str | None, design_hash: str, *,
                             ledger_dims=None, ledger_dims_source=None) -> dict:
    """Authoritative W/H/D mm for one observation, from its stored mesh and recorded symmetry.

    Returns ``{status, dims_mm, dims_source, provenance, reason}`` with

    * ``status`` ``"ok"`` (dims measured or already present in the ledger),
      ``"unavailable"`` (no mesh / no usable recorded symmetry / unreadable mesh) or
      ``"conflict"`` (two recorded symmetry sources disagree -- never resolved by picking one);
    * ``dims_mm`` three floats in millimetres, or None when refused;
    * ``dims_source`` ``"mesh_bbox_backfill"`` for a measurement, else the ledger's own source;
    * ``provenance`` ``{mesh_sha256, mesh_path, symmetry_source, quadrants, symmetry_plane,
      scope, mesh_meta_present}``;
    * ``reason`` a sentence naming the evidence or the exact refusal.

    ``ledger_dims`` (a row's existing ``dims_mm``) short-circuits the read: a present value is
    returned unchanged, so a backfill pass can never overwrite a recorded size.

    The symmetry cross-check reads the ``search.ndjson`` that owns the artifact's tier
    (``<run>/search.ndjson`` for a ``designs/`` artifact, ``<run>/verify/search.ndjson`` for a
    ``verify/designs/`` one) -- never a different tier's rows.
    """
    return _recover(Path(root).resolve(), run, artifact, design_hash, ledger_dims,
                    ledger_dims_source, None)


# ------------------------------------------------------------------ validation

def validate_against_metadata(root: Path, sample: list[tuple[str, str]], *, cap: int = 40,
                              tol_mm: float = DEFAULT_TOL_MM) -> dict:
    """Recover a sample of observations that DO have ``mesh_meta.json`` and compare the result.

    ``sample`` is ``[(run, design_hash), ...]``. The reference is ``mesh_meta.json``'s own
    ``result.bbox_m`` mirrored by ``result.symmetry_plane`` through the same
    ``full_bbox_extents_mm`` the backfill uses, i.e. the ledger's ``declared_symmetry`` math.
    Every entry is examined (at most ``cap``); mismatches and refusals are reported with their
    reason instead of being dropped.

    Returns ``{sampled, matched, mismatched, max_abs_diff_mm, tolerance_mm, failures}``.
    """
    root = Path(root).resolve()
    entries = list(sample)[: max(int(cap), 0)]
    cache: dict = {}
    failures: list[dict] = []
    matched = 0
    max_diff: float | None = None
    for run, design_hash in entries:
        art, locator, why = _artifact_dir(root, run, None, design_hash)
        meta = _read_json(art / "mesh_meta.json") if art is not None else None
        res = (meta or {}).get("result") if isinstance(meta, dict) else None
        bbox = res.get("bbox_m") if isinstance(res, dict) else None
        if not (isinstance(res, dict) and isinstance(bbox, (list, tuple)) and len(bbox) == 6
                and "symmetry_plane" in res):
            failures.append({"run": run, "design_hash": design_hash, "artifact": locator,
                             "status": STATUS_UNAVAILABLE,
                             "reason": "no mesh_meta.json result.bbox_m/symmetry_plane to compare "
                                       "against (not a validation sample)" if art is not None else str(why)})
            continue
        expected = _valid_dims(full_bbox_extents_mm(bbox, res.get("symmetry_plane")))
        if expected is None:
            failures.append({"run": run, "design_hash": design_hash, "artifact": locator,
                             "status": STATUS_UNAVAILABLE,
                             "reason": "mesh_meta.json result.bbox_m is degenerate"})
            continue
        got = _recover(root, run, locator, design_hash, None, None, cache)
        if got["status"] != STATUS_OK:
            failures.append({"run": run, "design_hash": design_hash, "artifact": locator,
                             "status": got["status"], "reason": got["reason"],
                             "expected_dims_mm": expected})
            continue
        diffs = [abs(a - b) for a, b in zip(got["dims_mm"], expected)]
        worst = max(diffs)
        max_diff = worst if max_diff is None else max(max_diff, worst)
        if worst <= tol_mm:
            matched += 1
        else:
            failures.append({"run": run, "design_hash": design_hash, "artifact": locator,
                             "status": "mismatch", "reason": f"dims differ by {worst:.6g} mm",
                             "expected_dims_mm": expected, "recovered_dims_mm": got["dims_mm"],
                             "provenance": got["provenance"]})
    return {"sampled": len(entries), "matched": matched,
            "mismatched": len(entries) - matched, "max_abs_diff_mm": max_diff,
            "tolerance_mm": float(tol_mm), "failures": failures}
