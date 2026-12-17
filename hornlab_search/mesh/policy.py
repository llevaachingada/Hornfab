"""Mesh policy for NEW freestanding horn campaigns (owner directive, 2026-12-16).

* outer shell 5 mm nominal, then 4 mm, then the config's own wall: the thickest that does not fold (owner, 20:59;
  the 8 mm first asked for turned inside out behind every rolled lip tested, and thickness itself saves only ~5 %);
* ``mesh.rear_res_factor: 3.0`` (outer shell and rear only; the bore keeps its 6 EPW);
* 16 kHz routine upper solve frequency; a screen with a lower top keeps sizing to its own top.

The absent-key defaults in ``config.py`` (factor 1.0) and in the generators (3 mm) are NOT changed: they are
the identity of every stored run. New configs get the policy written in explicitly, by :func:`apply` or
:func:`resolve_config`; :func:`deviations` is what campaign admission and ``search_preflight`` warn with.
Enclosure, CAD/STEP and MEH routes keep their own handling. Never apply this to a resume.

CLI (CPU): ``python -m hornlab_search.mesh.policy CONFIG [--out NEW.yaml]``
"""
from __future__ import annotations

import copy
import logging
from pathlib import Path

POLICY_ID = "freestanding_mesh_2026-12-16"
WALL_MM = 5.0
WALL_FALLBACK_MM = 4.0
REAR_RES_FACTOR = 3.0
ROUTINE_F_MAX_HZ = 16000.0
_OTHER_ROUTES = ("step", "cad", "meh")


def applies(raw: dict) -> bool:
    """True for a freestanding formula or point-grid config."""
    brief = raw.get("brief") if isinstance(raw.get("brief"), dict) else {}
    if raw.get("mounting") or brief.get("mounting"):
        return False
    family = str(raw.get("family") or "").lower()
    gen = raw.get("generator") if isinstance(raw.get("generator"), dict) else {}
    return not any(k in family or k in str(gen.get("name") or "").lower() for k in _OTHER_ROUTES)


def wall_of(raw: dict) -> float:
    """The wall the config asks for; absent = the historical 3 mm."""
    gen = raw.get("generator")
    if isinstance(gen, dict) and gen:
        return float(gen.get("wall_thickness_mm", 3.0))
    return float((raw.get("seed_params") or {}).get("wall_thickness_mm", 3.0))


def wall_candidates(existing_mm: float) -> tuple[float, ...]:
    """5, then 4, then the existing valid wall. A thicker existing wall is tried first."""
    keep = float(existing_mm)
    if keep >= WALL_MM:
        return tuple(dict.fromkeys((keep, WALL_MM, WALL_FALLBACK_MM)))
    return tuple(dict.fromkeys(w for w in (WALL_MM, WALL_FALLBACK_MM, keep) if w >= keep))


def apply(raw: dict, wall_mm: float | None = WALL_MM) -> dict:
    """A copy of a NEW campaign's config with the policy written in. ``wall_mm=None`` leaves the wall alone."""
    out = copy.deepcopy(raw)
    if not applies(out):
        return out
    out.setdefault("mesh", {})["rear_res_factor"] = REAR_RES_FACTOR
    if wall_mm is not None:
        gen = out.get("generator")
        target = gen if isinstance(gen, dict) and gen else out.setdefault("seed_params", {})
        target["wall_thickness_mm"] = float(wall_mm)
    return out


def deviations(raw: dict) -> list[str]:
    """Plain reasons a new config differs from the policy; empty when it follows it or is exempt."""
    if not applies(raw):
        return []
    found = []
    factor = float((raw.get("mesh") or {}).get("rear_res_factor", 1.0))
    if factor != REAR_RES_FACTOR:
        found.append(f"mesh.rear_res_factor {factor:g} (policy {REAR_RES_FACTOR:g})")
    wall = wall_of(raw)
    if wall > WALL_MM:
        found.append(f"wall_thickness_mm {wall:g} (policy {WALL_MM:g}; a thicker shell folds behind rolled lips)")
    grid = (raw.get("solve") or {}).get("screen_grid") or {}
    freqs = [float(f) for f in (grid.get("freqs_hz") or [])]
    if freqs and max(freqs) > ROUTINE_F_MAX_HZ:
        found.append(f"screen top {max(freqs):g} Hz (routine ceiling {ROUTINE_F_MAX_HZ:g} Hz)")
    return found


def warning(raw: dict) -> str | None:
    found = deviations(raw)
    return None if not found else (
        f"mesh-policy WARNING ({POLICY_ID}): " + "; ".join(found)
        + ". New campaigns: python -m hornlab_search.mesh.policy CONFIG --out NEW.yaml")


class _Folds(logging.Handler):
    """Counts the mesher's "outer wall self-intersects" warnings during one build."""

    def __init__(self):
        super().__init__(logging.WARNING)
        self.count = 0

    def emit(self, record):
        self.count += "outer wall self-intersects" in record.getMessage()


def resolve_config(path, out=None) -> tuple[dict, float, list[str]]:
    """Write the policy into a config, taking the thickest wall whose seed horn builds (CPU, real outer shell).

    Returns ``(raw, wall_mm, refused)``. The file is written next to its brief unless ``out`` is given.
    """
    import os
    import tempfile

    import yaml

    from .. import config as config_mod
    from ..design.space import DesignSpace
    from .build import build_mesh

    src = Path(path)
    raw = yaml.safe_load(src.read_text(encoding="utf-8"))
    if not applies(raw):
        return raw, wall_of(raw), ["not a freestanding formula/grid config; unchanged"]
    dest = Path(out) if out else None
    refused: list[str] = []
    best = None                     # least-folded wall, used only when every wall folds (as the old one did)
    for wall in wall_candidates(wall_of(raw)):
        cand = apply(raw, wall)
        fd, tmp = tempfile.mkstemp(suffix=".yaml", prefix="_mesh_policy_", dir=str((dest or src).parent))
        os.close(fd)
        try:
            Path(tmp).write_text(yaml.safe_dump(cand, sort_keys=False, allow_unicode=True), encoding="utf-8")
            cfg = config_mod.load_config(tmp)
            with tempfile.TemporaryDirectory() as work:     # the real production mesh, so the real outer shell
                folds = _Folds()
                log = logging.getLogger("hornlab_mesher")
                log.addHandler(folds)
                try:
                    build_mesh(DesignSpace.from_config(cfg).seed, config_mod.mesh_spec("screen", cfg), cfg,
                               Path(work), mode="screen")
                finally:
                    log.removeHandler(folds)
            # the mesher only warns about a folded outer wall; a thinner wall is used if it folds less
            if folds.count:
                refused.append(f"{wall:g} mm: outer wall folds at {folds.count} place(s)")
                if best is None or folds.count < best[0]:
                    best = (folds.count, wall, cand)
                continue
        except Exception as exc:  # noqa: BLE001 - the next thinner wall is the documented fallback
            refused.append(f"{wall:g} mm: {str(exc)[:160]}")
            continue
        finally:
            Path(tmp).unlink(missing_ok=True)
        if dest:
            dest.write_text(yaml.safe_dump(cand, sort_keys=False, allow_unicode=True), encoding="utf-8")
        return cand, wall, refused
    if best:
        _count, wall, cand = best
        if dest:
            dest.write_text(yaml.safe_dump(cand, sort_keys=False, allow_unicode=True), encoding="utf-8")
        return cand, wall, refused
    raise ValueError("no wall thickness builds: " + " | ".join(refused))


def main(argv=None) -> int:
    import argparse

    ap = argparse.ArgumentParser(description="Apply the freestanding mesh policy to a NEW config (CPU only).")
    ap.add_argument("config")
    ap.add_argument("--out", help="write the resolved config here; without it, report only")
    args = ap.parse_args(argv)
    _raw, wall, refused = resolve_config(args.config, args.out)
    print(f"{POLICY_ID}: wall {wall:g} mm, rear_res_factor {REAR_RES_FACTOR:g}"
          + (f"; thicker walls refused: {refused}" if refused else ""))
    return 0


if __name__ == "__main__":
    raise SystemExit(main())
