"""YAML -> Config.

Wave 0 keeps the design space and target as raw dicts (03_TASK_SCAFFOLD step 4, "the dict
approach"). The only Wave-1 import is `mesh.sizing` (a pure numpy/math module) so the triangle
ceiling has a single source of truth (senior ruling 2026-10-13); the pipeline (task 08) builds
the typed DesignSpace and Target from `bounds_raw` and `target_raw`.
"""
from __future__ import annotations

import hashlib
import json
import logging
import math
from dataclasses import dataclass
from pathlib import Path

import numpy as np
import yaml

from .mesh import sizing
from .types import MeshSpec, Mode, ObservationSpec, SolveSpec

log = logging.getLogger("hornlab_search.config")

# 01_CONTRACTS section 6: max_triangles = ceil(2 * dof_cap * quadrant_factor * 1.15)
QUADRANT_FACTOR = sizing.QUADRANT_FACTOR  # one source (silent-killer rule)

# 01_CONTRACTS section 8: frozen grid shape per mode (f_low, f_high, points).
FREQ_GRIDS: dict[str, tuple[float, float, int]] = {
    "screen": (500.0, 10_000.0, 12),
    "verify": (300.0, 16_000.0, 25),
    "final": (250.0, 20_000.0, 36),
    # WP 2.1 (fidelity ladder, 2026-11-17): the FINALIST tier. >= 29 frequencies on the verify band,
    # solved on a mesh at FINALIST_DOF_FACTOR x the screen DOF cap. It is a separate mode so the
    # screen/verify/final specs, hashes and config_sha stay byte-identical.
    "finalist": (300.0, 16_000.0, 36),
}

MODES = ("screen", "verify", "final", "finalist")

# WP 2.1: default ratio of the finalist DOF cap to the screen DOF cap. A config overrides the whole
# cap with ``mesh.dof_cap_finalist`` (absent = FINALIST_DOF_FACTOR x ``mesh.dof_cap_screen``).
FINALIST_DOF_FACTOR = 2

# WP11b: the search algorithms this config knows how to run. The CLI entry (``search.cma.search``)
# dispatches on this value; anything else is refused at load time with a ``search.algorithm`` prefix.
SEARCH_ALGORITHMS = ("cma", "cma_me")

# WP11b: the descriptor functions shipped for CMA-ME quality-diversity runs. Names are part of the
# ``search.qd`` schema; extend here and in search/cma_me.py together. Two archive identities exist:
#   * ``mean_bw_h_deg`` / ``mean_bw_v_deg`` - the legacy MetricSet beamwidth means over the brief's
#     in-band frequencies (NaN-safe), archived on the fixed 0-180 deg range;
#   * ``w1_h_mean_deg`` / ``w1_v_mean_deg`` - the opt-in Home (HOME_POLICY_V1) log-frequency mean
#     angle from the raw stored cuts, archived on the inclusive H 75-85 / V 45-55 deg range.
# The pair selects the archive protocol; a mixed pair is refused by ``_validate_qd``.
QD_DESCRIPTORS = ("mean_bw_h_deg", "mean_bw_v_deg", "w1_h_mean_deg", "w1_v_mean_deg")

# WP4 (senior pass 2026-10-24): the verify grid's HF-density extension starts at 5 kHz — below
# that the frozen 25-point verify grid is already dense enough for every measured epw decision.
HF_VERIFY_LO_HZ = 5000.0


def freq_grid(lo: float, hi: float, n: int) -> tuple[float, ...]:
    return tuple(round(float(f), 2) for f in np.geomspace(lo, hi, n))


# ------------------------------------------------------------------ screen policy profiles
# 2026-11-23 (HF screen pass): ``solve.screen_grid`` overrides ONLY the ``screen`` mode grid.
# ``solve.freq_grid`` is left byte-identical (it replaces every mode's grid, and the meh_* configs
# rely on that). A named profile is a frozen explicit list, so the solved frequencies record is
# independent of float rounding in a config's ppo arithmetic. ``min_band_hi_hz`` is the promise the
# profile makes to the scorer: a profile that solves to 12 kHz on a brief that stops at 10 kHz
# would spend GPU time on samples the objective masks out, so the loader refuses it instead.
SCREEN_GRID_PROFILES: dict[str, dict] = {
    "hf12k_screen_v1": {
        "freqs_hz": freq_grid(500.0, 12_000.0, 19),
        "min_band_hi_hz": 12_000.0,
        "description": "HF screen profile v1: 500-12000 Hz, 19 log-spaced points (~4/oct), "
                       "mesh f_max 12000 Hz",
    },
}


# ------------------------------------------------------------------ settings

@dataclass
class MeshSettings:
    epw: float
    quadrants: str
    dof_cap_screen: int
    dof_cap_verify: int
    dof_cap_final: int
    dof_per_triangle: float
    max_triangle_slack: float = 1.15
    rear_res_factor: float = 1.0       # WP7: scale ONLY the outer shell/rear-cap resolution
    band_split: dict | None = None     # WP8: {"edges_hz": [...]} -> one mesh per band (absent = today)
    curvature_npts: float = 0.0        # WP4 (throughput): Gmsh Mesh.MeshSizeFromCurvature for the CAD
                                       # route; 0 = off = today's meshes and hashes exactly
    dof_cap_finalist: int = 0          # WP 2.1: 0 (absent) = FINALIST_DOF_FACTOR x dof_cap_screen

    def dof_cap(self, mode: str) -> int:
        if mode == "finalist":
            if int(self.dof_cap_finalist) > 0:
                return int(self.dof_cap_finalist)
            return int(FINALIST_DOF_FACTOR * int(self.dof_cap_screen))
        return int(getattr(self, f"dof_cap_{mode}"))


@dataclass
class SolveSettings:
    backend: str
    distance_m: float
    angle_count: int
    balloon: bool
    balloon_points_screen: int
    balloon_points_verify: int
    gmres_tol: float
    timeout_s: float
    cuda_fused: bool = False   # WP15: opt-in fused CUDA Burton-Miller assembly (beat_cuda only)
    source_motion: str = "normal"   # WP5: 'normal' (breathing cap, today) | 'axial' (rigid piston)
    # WP14: CPU-validation knobs that mirror hornlab_beat_bem's own SolveConfig field names
    # (config.py: near_correction/cutoff/order/solve_precision). None = absent = today, bit-for-bit.
    # near_correction + solve_precision='double' are BEAT CPU features; the library refuses every
    # accelerator (NEAR_CORRECTION_REFUSALS) and double precision off the CPU backend.
    near_correction: bool | None = None
    near_correction_cutoff: float | None = None
    near_correction_order: int | None = None
    solve_precision: str | None = None
    # WP16: J0 source-profile angle (radians), mirroring hornlab_beat_bem's own SolveConfig field
    # name. None = absent = today. 0.0 is an explicit no-op; the sign flips the profile phase.
    # The library validates the rest and REFUSES every path but fused CUDA
    # (source_profile_alpha is a fused-CUDA-only feature).
    source_profile_alpha: float | None = None
    # CPU second lane (2026-11-12): Julia/BLAS thread count for this run's BEAT host. It changes
    # ONLY how the host is scheduled, never the physics, so it is deliberately NOT part of the
    # solve-spec hash (two configs differing only here share a solve hash and a warm host).
    # None = absent = the library's own "auto". Validated as a positive integer.
    julia_threads: int | None = None
    # C3 (speed program E8): opt-in frequency-sweep batch size, mirroring the backend's own
    # ``freq_batch_size``. It rides in ``raw`` so the choice is provenanced in ``config_sha``.
    # None = absent = today's grouping (per-frequency on CUDA/Metal, one call on CPU) and every
    # existing hash; the HORNLAB_FREQ_BATCH_SIZE env fallback still governs when this is unset.
    freq_batch_size: int | None = None

    def balloon_points(self, mode: str) -> int:
        if not self.balloon:
            return 0
        # WP 2.1: the finalist tier is a verify-class solve (verify balloon density).
        return int(self.balloon_points_screen if mode == "screen" else self.balloon_points_verify)


@dataclass
class SearchSettings:
    algorithm: str
    sigma0: float
    seed: int
    budget: int
    popsize: int | None
    tolfun: float
    infeasible_penalty: str = "flat"   # WP3: 'flat' (default, today) | 'graded' | 'resample' (B.6)
    restarts: dict | None = None       # WP11a: {"mode": ipop|bipop, "max": N} (absent = today)
    qd: dict | None = None             # WP11b: CMA-ME descriptors/bins (absent = today)
    pipeline_prefetch: int = 0         # WP2: build this many candidates' meshes ahead (0 = serial, today)
    budget_counts: str = "new"         # B.4 (day 2026-11-12): 'new' (default, today) | 'valid'
    max_attempts: int | None = None    # B.4: hard ceiling on NEW attempts; unset 'valid' mode
                                       # defaults to 4 x budget so an all-refusing box still stops
    links: dict | None = None          # B.2: {<knob>: {from, scale, offset, min, max}} (B.5 gate
                                       # aside, knobs are removed from the CMA dimension); absent
                                       # = today's dimensions
    warm_start: dict | None = None     # B.1: {from_runs, top_k, sigma_from_spread,
                                       # allow_cross_brief}; absent = today's mean/sigma0
    surrogate: str | None = None       # B.7: 'lq' (pycma lq-CMA-ES surrogate); absent = plain CMA
    error_policy: str = "legacy"       # F0: 'legacy' (default) | 'retry_same_then_stop'
                                       # (same-candidate infrastructure retry then resumable stop;
                                       # used by cma and, for infrastructure only, cma_me)
    record_gate: str = ""              # WP 3.3 (2026-11-17): '' (default, today) | 'shadow'
                                       # (record margin + agreement row keys) | 'resample'
                                       # (outside-record candidates replaced before evaluation)
    fitness: str = ""                  # close-out D-21 (2026-12-10): '' (default: optimise the
                                       # objective J) | 'home_w1_v1' (research Home fitness from
                                       # the W1 measurement, search/home_fitness.py; J kept as
                                       # terms['J_v11'])
    speaker_placement: dict | None = None  # owner amendment 2026-12-15 (spacing-first), opt-in:
                                       # {spacing_mm, projection_mm} for speaker_v1 installed
                                       # evaluations; absent = historical flush placement,
                                       # byte-identical replay. Parsed/validated in
                                       # search/speaker_fitness.speaker_placement_of.


@dataclass
class Config:
    name: str
    family: str
    seed_params: dict
    bounds_raw: dict            # key -> {lo, hi, search, log}
    target_raw: dict
    weights: dict
    mesh: MeshSettings
    solve: SolveSettings
    search: SearchSettings
    raw: dict
    brief: dict | None = None        # design brief (docs/TYPOLOGY_PLAN.md s3), if one was applied
    generator: dict | None = None    # typology generator block (s4); family is then FREEFORM
    objective_version: int = 1       # WP1: brief/config `objective: {version: 2}` -> v2 objective
    grid: dict | None = None         # WP4: brief `grid: {verify_points_per_octave: N}` -> HF verify grid
    mounting: dict | None = None     # WP12: brief `mounting` (normalized); absent = freestanding
    objective_params: dict | None = None  # v4: the normalised objective block (tolerances...)


# ------------------------------------------------------------------ briefs

BRIEF_SYMMETRY = ("hv", "axisymmetric")

# WP12: the SEARCH-side ``mounting`` block. The only mounting model this build supports is the
# mesher's rear enclosure; the only plan token is the rounded rectangle, because that is the ONLY
# plan with a watertight enclosure builder on closed/reduced domains (plan_type 2/3 are refused by
# hornlab_mesher). The normalized dict this module stores/broadcasts carries the mesher's own
# defaults for absent optional keys (margins 25 mm, edge 18 mm), so downstream code never invents
# a default of its own.
MOUNTING_TYPES = ("enclosure",)
MOUNTING_PLANS = {"rounded_rectangle": 1}
MOUNTING_KEYS = ("type", "depth_mm", "margins_mm", "edge_mm", "plan")
MOUNTING_MARGIN_SIDES = ("l", "t", "r", "b")
MOUNTING_DEFAULT_MARGIN_MM = 25.0    # hornlab_mesher HornEnclosure.space_*_mm default
MOUNTING_DEFAULT_EDGE_MM = 18.0      # hornlab_mesher HornEnclosure.edge_mm default


def _resolve_path(p, *bases, input_hashes: dict[Path, str | None] | None = None) -> Path:
    p = Path(p)
    if p.is_absolute():
        return p
    for candidate in (p, *(Path(base) / p for base in bases if base is not None)):
        if candidate.exists():
            return candidate
        if input_hashes is not None:
            if input_hashes.setdefault(candidate.absolute(), None) is not None:
                raise ConfigError(f"configuration input disappeared while loading: {candidate}")
    return p


def _deep_merge(base: dict, child: dict) -> dict:
    """Child wins; nested mappings merge recursively; lists and scalars are replaced whole."""
    out = dict(base)
    for k, v in child.items():
        if isinstance(v, dict) and isinstance(out.get(k), dict):
            out[k] = _deep_merge(out[k], v)
        else:
            out[k] = v
    return out


def _load_yaml_extends(path, _chain: tuple = (), *, input_hashes: dict[Path, str | None] | None = None):
    """Read a YAML file and resolve its ``extends:`` (a path or list of paths, relative to the
    file that names them) recursively. Bases merge in list order (later wins), then the file's
    own keys win over all bases. The ``extends`` key never survives, so a config written with
    ``extends:`` and its flat copy give the same ``raw`` and therefore the same config_sha and
    solve hash. Raises ConfigError on a cycle or a missing base, naming the chain."""
    path = Path(path)
    key = path.resolve()
    chain = _chain + (key,)
    show = " -> ".join(str(c) for c in chain)
    if key in _chain:
        raise ConfigError(f"extends cycle: {show}")
    if _chain and not path.is_file():
        raise ConfigError(f"extends: file not found: {path} (chain: {show})")
    data = path.read_bytes()
    if input_hashes is not None:
        digest = hashlib.sha256(data).hexdigest()
        if input_hashes.setdefault(path.absolute(), digest) != digest:
            raise ConfigError(f"configuration input changed while loading: {path}")
    text = data.decode("utf-8").replace("\r\n", "\n").replace("\r", "\n")
    raw = yaml.safe_load(text)
    if not isinstance(raw, dict):
        if _chain:
            raise ConfigError(f"extends: {path} top level must be a mapping (chain: {show})")
        return raw
    if "extends" not in raw:
        return raw
    ext = raw.pop("extends")
    ext = [] if ext is None else [ext] if isinstance(ext, str) else ext
    if not isinstance(ext, list) or not all(isinstance(e, str) for e in ext):
        raise ConfigError(f"{path.name}: extends must be a path or a list of paths")
    merged: dict = {}
    for e in ext:
        merged = _deep_merge(merged, _load_yaml_extends(path.parent / e, chain, input_hashes=input_hashes))
    return _deep_merge(merged, raw)


#: Owner decision 2026-11-22: with ``envelope.enforce: false`` the brief's build box stops being a
#: search refusal; only this absolute per-dimension sanity ceiling remains so nothing grows to ~5 ft.
DEFAULT_ENVELOPE_SANITY_MAX_MM = 1200.0
ENVELOPE_AXES = ("max_mouth_w_mm", "max_mouth_h_mm", "max_depth_mm")
ENVELOPE_LEGACY_TOLERANCE_MM = (0.5, 0.5, 15.0)
ENVELOPE_PRODUCT_TOLERANCE_MM = 0.5


@dataclass(frozen=True)
class EnvelopePolicy:
    """Candidate limits and product dimensions, held outside design and solve keys."""

    mode: str
    product_limits_mm: tuple[float, float, float]
    candidate_limits_mm: tuple[float, float, float]
    sanity_max_mm: float
    max_utilization: float | None = None

    @property
    def mesh_limits_mm(self) -> tuple[float, float, float]:
        if self.mode == "production":
            return tuple(min(limit + tol, self.sanity_max_mm) for limit, tol in
                         zip(self.candidate_limits_mm, ENVELOPE_LEGACY_TOLERANCE_MM))
        return self.candidate_limits_mm

    def _identity_fields(self) -> dict:
        return {"version": 1, "axes": ["width", "height", "depth"], "mode": self.mode,
                "product_limits_mm": self.product_limits_mm,
                "candidate_limits_mm": self.candidate_limits_mm,
                "mesh_limits_mm": self.mesh_limits_mm, "sanity_max_mm": self.sanity_max_mm,
                "max_utilization": self.max_utilization,
                "product_tolerance_mm": ENVELOPE_PRODUCT_TOLERANCE_MM}

    @property
    def policy_id(self) -> str:
        payload = json.dumps(self._identity_fields(), sort_keys=True, separators=(",", ":"))
        return "envelope-v1-" + hashlib.sha256(payload.encode()).hexdigest()[:16]

    def as_dict(self) -> dict:
        return {**self._identity_fields(), "policy_id": self.policy_id}


def envelope_policy(brief: dict | None) -> EnvelopePolicy:
    """Resolve legacy production, bounded exploration or open discovery from one brief."""
    env = (brief or {}).get("envelope") or {}
    product = tuple(float(env.get(key, 1e9)) for key in ENVELOPE_AXES)
    if not env:
        return EnvelopePolicy("unspecified", product, product, 1e9)
    sanity = float(env.get("sanity_max_mm", DEFAULT_ENVELOPE_SANITY_MAX_MM))
    if env.get("enforce", True):
        return EnvelopePolicy("production", product, tuple(min(v, sanity) for v in product), sanity)
    if env.get("max_utilization") is not None:
        utilization = float(env["max_utilization"])
        candidate = tuple(min(v * utilization, sanity) for v in product)
        return EnvelopePolicy("exploration", product, candidate, sanity, utilization)
    return EnvelopePolicy("discovery", product, (sanity, sanity, sanity), sanity)


def effective_envelope_limits(brief: dict | None) -> tuple[float, float, float, bool]:
    """Compatibility interface for callers using nominal candidate dimensions."""
    policy = envelope_policy(brief)
    return (*policy.candidate_limits_mm, policy.mode in ("production", "unspecified"))


def brief_for_envelope_adapter(brief: dict) -> dict:
    """Pass effective maxima to versioned adapters whose input contract uses raw limits.

    The adapter view is never used to hash a brief or to persist a design recipe.
    """
    policy = envelope_policy(brief)
    if policy.mode in ("production", "unspecified") and (
            policy.candidate_limits_mm == policy.product_limits_mm):
        return brief
    return {**brief, "envelope": {**(brief.get("envelope") or {}),
                                 **dict(zip(ENVELOPE_AXES, policy.candidate_limits_mm))}}


def _validate_envelope(env, where: str) -> None:
    if not isinstance(env, dict):
        raise ConfigError(f"{where}: envelope must be a mapping")
    for key in ENVELOPE_AXES:
        val = env.get(key)
        if (not isinstance(val, (int, float)) or isinstance(val, bool)
                or not math.isfinite(val) or val <= 0):
            raise ConfigError(f"{where}: envelope.{key} must be a positive finite number")
    if "enforce" in env and not isinstance(env["enforce"], bool):
        raise ConfigError(f"{where}: envelope.enforce must be true or false")
    if "sanity_max_mm" in env:
        val = env["sanity_max_mm"]
        if (not isinstance(val, (int, float)) or isinstance(val, bool)
                or not math.isfinite(val) or val <= 0):
            raise ConfigError(f"{where}: envelope.sanity_max_mm must be a positive finite number")
    if "max_utilization" in env:
        val = env["max_utilization"]
        if (not isinstance(val, (int, float)) or isinstance(val, bool)
                or not math.isfinite(val) or val < 1 or env.get("enforce", True)):
            raise ConfigError(f"{where}: envelope.max_utilization requires enforce: false "
                              "and must be a finite number >= 1")
    if "soft_penalty" in env:
        # Opt-in soft size cost on J (objective/size_penalty.py, owner 2026-11-25).
        from .objective.size_penalty import validate_soft_penalty
        try:
            validate_soft_penalty(env["soft_penalty"], where, enforce=bool(env.get("enforce", True)))
        except ValueError as exc:
            raise ConfigError(str(exc)) from None


def load_brief(path, *, input_hashes: dict[Path, str | None] | None = None) -> dict:
    """A design brief: driver exit, size envelope, symmetry class, source cap, target and weights
    (docs/TYPOLOGY_PLAN.md s3). It makes J comparable across typologies. Raises ConfigError."""
    path = Path(path)
    raw = _load_yaml_extends(path, input_hashes=input_hashes)
    where = f"brief {path.name}"
    if not isinstance(raw, dict):
        raise ConfigError(f"{where}: top level must be a mapping")
    allowed = {"name", "description", "driver", "envelope", "symmetry", "source", "target", "weights",
               "verify_only", "objective", "grid", "mounting", "meh", "gates"}
    unknown = set(raw) - allowed
    if unknown:
        raise ConfigError(f"{where}: unknown key(s) {sorted(unknown)}")
    for k in ("name", "driver", "envelope", "symmetry", "target", "weights"):
        _require(raw, k, where)
    if "gates" in raw and raw["gates"] is not None:
        _validate_gates_block(raw["gates"], f"{where}:gates")
    drv, env = raw["driver"], raw["envelope"]
    for k in ("exit_radius_mm", "exit_angle_deg"):
        if not isinstance(drv.get(k), (int, float)):
            raise ConfigError(f"{where}: driver.{k} must be a number")
    if not 0 < float(drv["exit_radius_mm"]) < 100 or not 0 <= float(drv["exit_angle_deg"]) < 45:
        raise ConfigError(f"{where}: driver exit radius must be in (0, 100) mm and angle in [0, 45) deg")
    pol = drv.get("throat_angle_policy")
    if pol is not None and pol not in ("pin", "free"):
        raise ConfigError(f"{where}: driver.throat_angle_policy must be 'pin' or 'free', got {pol!r}")
    if "objective" in raw and raw["objective"] is not None:
        _validate_objective_block(raw["objective"], where)
        _require_v9_coverage_profile(raw["objective"], raw.get("target"), where)
    if "grid" in raw and raw["grid"] is not None:
        _validate_grid_block(raw["grid"], where)
    if "mounting" in raw and raw["mounting"] is not None:
        _validate_mounting_block(raw["mounting"], where)
    meh_cfg = None
    if "meh" in raw and raw["meh"] is not None:
        meh_cfg = _validate_meh_block(raw["meh"], f"{where}:meh")
    _validate_envelope(env, where)
    if not isinstance(raw.get("verify_only", False), bool):
        raise ConfigError(f"{where}: verify_only must be true or false")
    if raw["symmetry"] not in BRIEF_SYMMETRY:
        raise ConfigError(f"{where}: symmetry must be one of {list(BRIEF_SYMMETRY)}")
    cap = (raw.get("source") or {}).get("cap", "auto")
    if not (cap == "auto" or (isinstance(cap, (int, float)) and float(cap) > 0)):
        raise ConfigError(f"{where}: source.cap must be 'auto' or a positive radius in mm")
    from .targets.spec import Target
    try:
        t = Target.from_dict(dict(raw["target"]))
    except ValueError as exc:
        raise ConfigError(f"{where}: {exc}") from None
    if raw["symmetry"] == "axisymmetric" and t.coverage_h_deg != t.coverage_v_deg:
        raise ConfigError(f"{where}: an axisymmetric brief needs coverage_h_deg == coverage_v_deg")
    out = dict(raw)
    out["source"] = {"cap": cap}
    out["path"] = str(path)
    if meh_cfg is not None:
        out["meh"] = meh_cfg
    return out


# ------------------------------------------------------------------ loading

class ConfigError(ValueError):
    """A YAML config is missing a required key or has an illegal value."""


#: B.5 (day 2026-11-12): brief ``gates:`` block. ``round_throat`` (default false) opts every
#: objective version into the C4 round-throat refusal that v7 always applies; v7 itself never
#: needs the key. Extendable later with more gate names; unknown names are refused.
GATE_KEYS = ("round_throat", "v11_full_balloon")


def _validate_gates_block(block, where: str) -> dict:
    """Brief ``gates: {round_throat: true}`` (B.5): exact keys, strict booleans."""
    if not isinstance(block, dict):
        raise ConfigError(f"{where}: gates must be a mapping")
    unknown = set(block) - set(GATE_KEYS)
    if unknown:
        raise ConfigError(f"{where}: gates unknown key(s) {sorted(unknown)} "
                          f"(allowed: {list(GATE_KEYS)})")
    for key, value in block.items():
        if not isinstance(value, bool):
            raise ConfigError(f"{where}: gates.{key} must be true or false, got {value!r}")
    return block


def _require(section: dict, key: str, where: str):
    if key not in section or section[key] is None:
        raise ConfigError(f"{where}: missing required key '{key}'")
    return section[key]


# ------------------------------------------------------------------ WP1/WP4 blocks (senior pass)

def _validate_objective_block(block, where: str) -> dict:
    """Brief/config ``objective: {version: 2|3|4|5|6|7}`` (WP1; v3 = the 2026-10-25 owner-approved
    K-law-masked coverage scoring - see objective/scalar_v2.py objective_v3; v4 = the 2026-10-27
    tolerance-normalised objective, whose block also carries ``tolerances`` and the optional
    ``cov_narrow_ratio`` / ``cov_below_f0`` / ``diag_reference`` - see objective/scalar_v4.py;
    v5 = the MEH system objective, whose block is v4's shape with the C11 defaults when
    ``tolerances`` is omitted - see objective/scalar_meh.py;
    v6 = loading_smooth for Le Cléac'h / rollback - see objective/scalar_v6.py;
    v7 = the 2026-10-29 loading/flat_cv/8 kHz-floor/signed-V objective ("v5" on the hardened branch),
    whose block adds ``loaded_re_z`` / ``lfp_re_z`` / ``lfp_crossover_ratio`` / ``bw8k_floor`` -
    see objective/scalar_v7.py;
    v9 = the non-CD profile objective (cov_profile / di_roughness / optional hf_floor), which
    REFUSES ``bw8k_floor`` and requires ``target.coverage_profile`` - see objective/scalar_v9.py).
    Default 1.
    Unknown keys are refused so a YAML typo is never silent."""
    if not isinstance(block, dict):
        raise ConfigError(f"{where}: objective must be a mapping")
    v = block.get("version", 1)
    if isinstance(v, bool) or not isinstance(v, int) or v not in (1, 2, 3, 4, 5, 6, 7, 9, 10, 11):
        raise ConfigError(f"{where}: objective.version must be 1, 2, 3, 4, 5, 6 or 7 "
                          f"(or 9 for the non-CD profile objective, 10 for v9 with an explicit "
                          f"ripple_region, 11 for v10 plus the objective.cd CD matrix), got {v!r}")
    if v == 4:
        from .objective.scalar_v4 import V4Params
        try:
            return V4Params.from_block(block).to_block()
        except ValueError as e:
            raise ConfigError(f"{where}: {e}") from None
    if v == 5:
        from .objective.scalar_meh import MehParams
        try:
            return MehParams.from_block(block).to_block()
        except ValueError as e:
            raise ConfigError(f"{where}: {e}") from None
    if v == 6:
        from .objective.scalar_v6 import V6Params
        try:
            return V6Params.from_block(block).to_block()
        except ValueError as e:
            raise ConfigError(f"{where}: {e}") from None
    if v == 7:
        from .objective.scalar_v7 import V7Params
        try:
            return V7Params.from_block(block).to_block()
        except ValueError as e:
            raise ConfigError(f"{where}: {e}") from None
    if v == 9:
        from .objective.scalar_v9 import V9Params
        try:
            return V9Params.from_block(block).to_block()
        except ValueError as e:
            raise ConfigError(f"{where}: {e}") from None
    if v == 10:
        from .objective.scalar_v10 import V10Params
        try:
            return V10Params.from_block(block).to_block()
        except ValueError as e:
            raise ConfigError(f"{where}: {e}") from None
    if v == 11:
        from .objective.scalar_v11 import V11Params
        try:
            return V11Params.from_block(block).to_block()
        except ValueError as e:
            raise ConfigError(f"{where}: {e}") from None
    unknown = set(block) - {"version"}
    if unknown:
        raise ConfigError(f"{where}: objective unknown key(s) {sorted(unknown)} (allowed: version)")
    return {"version": int(v)}


def _target_has_coverage_profile(target) -> bool:
    """True when the raw target block carries a coverage profile in either accepted form."""
    if not isinstance(target, dict):
        return False
    profile = target.get("coverage_profile")
    if isinstance(profile, dict) and profile:
        return True
    # Defensive: a caller may pass the flattened Target field names directly.
    return (target.get("coverage_profile_h") is not None
            or target.get("coverage_profile_v") is not None)


def _require_v9_coverage_profile(objective, target, where: str) -> None:
    """v9 is profile-driven: refuse a version-9 block with no ``target.coverage_profile``."""
    if not isinstance(objective, dict) or objective.get("version") not in (9, 10, 11):
        return
    version = objective.get("version")
    if not _target_has_coverage_profile(target):
        raise ConfigError(f"{where}: objective.version {version} requires target.coverage_profile "
                          f"(corridor or target mode); absent")
    if version in (10, 11):
        region = objective.get("ripple_region")
        mode = region if isinstance(region, str) else (region or {}).get("mode")             if isinstance(region, dict) else None
        profile = target.get("coverage_profile") if isinstance(target, dict) else None
        pmode = profile.get("mode") if isinstance(profile, dict) else None
        if mode in ("min_edge", "max_edge") and pmode != "corridor":
            raise ConfigError(f"{where}: objective.ripple_region {mode} needs a corridor-mode "
                              f"target.coverage_profile (min_deg/max_deg), got mode {pmode!r}")


GRID_KEYS = ("verify_points_per_octave", "screen_extra_hz")


def _positive_grid_number(block: dict, key: str, where: str) -> float:
    v = block.get(key)
    if isinstance(v, bool) or not isinstance(v, (int, float)) or not np.isfinite(float(v)) \
            or not float(v) > 0:
        raise ConfigError(f"{where}: grid.{key} must be a positive number")
    return float(v)


def _screen_extra_points(value, where: str) -> list[float]:
    """``grid.screen_extra_hz``: a non-empty list of positive finite numbers (bools refused)."""
    if not isinstance(value, (list, tuple)) or isinstance(value, (str, bytes)):
        raise ConfigError(f"{where}: grid.screen_extra_hz must be a non-empty list of positive "
                          f"finite numbers, got {value!r}")
    if not value:
        raise ConfigError(f"{where}: grid.screen_extra_hz must not be empty")
    points = []
    for i, x in enumerate(value):
        if isinstance(x, bool) or not isinstance(x, (int, float)) \
                or not np.isfinite(float(x)) or not float(x) > 0:
            raise ConfigError(f"{where}: grid.screen_extra_hz[{i}] must be a positive finite "
                              f"number, got {x!r}")
        points.append(float(x))
    return points


def _validate_grid_block(block, where: str) -> dict:
    """Brief ``grid:`` block (exact keys; a YAML typo is never silent).

    - ``verify_points_per_octave`` (WP4): build the verify grid as the frozen grid PLUS extra log
      points in [5 kHz, band_hi] at that density. That is a NEW grid group: records carry it via
      their own solve.freqs_hz, and comparisons against runs with a different grid refuse.
    - ``screen_extra_hz`` (2026-10-28, opt-in): an explicit list of extra SCREEN frequencies,
      merged into the frozen 12-point grid after the band_hi clip (``mode_freqs``). The approved
      points are 250, 315, 400 (LFP/loading gate, below band_lo and intentionally not clipped) and
      2573, 3311, 4260 (mid-band). Absent = the old 12-point screen grid, byte-for-byte.
    """
    if not isinstance(block, dict):
        raise ConfigError(f"{where}: grid must be a mapping")
    unknown = set(block) - set(GRID_KEYS)
    if unknown:
        raise ConfigError(f"{where}: grid unknown key(s) {sorted(unknown)} "
                          f"(allowed: {', '.join(GRID_KEYS)})")
    if not block:
        raise ConfigError(f"{where}: grid must set at least one of {list(GRID_KEYS)}")
    out: dict = {}
    if "verify_points_per_octave" in block:
        out["verify_points_per_octave"] = _positive_grid_number(block, "verify_points_per_octave",
                                                                where)
    if "screen_extra_hz" in block:
        out["screen_extra_hz"] = _screen_extra_points(block["screen_extra_hz"], where)
    return out


# ------------------------------------------------------------------ WP12 mounting block


def _mounting_mm(value, where: str, *, positive: bool) -> float:
    """One finite number from a mounting block. ``positive`` -> strictly > 0, else >= 0."""
    if isinstance(value, bool) or not isinstance(value, (int, float)) \
            or not np.isfinite(float(value)):
        bound = "> 0" if positive else ">= 0"
        raise ConfigError(f"{where} must be a finite number {bound} (mm), got {value!r}")
    v = float(value)
    if (positive and v <= 0.0) or (not positive and v < 0.0):
        bound = "> 0" if positive else ">= 0"
        raise ConfigError(f"{where} must be a finite number {bound} (mm), got {value!r}")
    return v


def _validate_mounting_block(block, where: str) -> dict:
    """Brief ``mounting: {type: enclosure, depth_mm, margins_mm, edge_mm, plan}`` (WP12).

    The block is the SEARCH-side schema; it is translated onto the mesher's own top-level
    ``enclosure`` keys in ``design/families.to_mesher_config`` (one shared helper, no invented
    mesher keys). Exact keys, so a YAML typo is never silent:

    * ``type`` is REQUIRED and must be ``enclosure``. An absent block is freestanding (today);
      there is deliberately no ``type: freestanding`` spelling.
    * ``depth_mm`` is REQUIRED and > 0 (mm); <= 0 would mean "no enclosure" to the mesher, which
      is exactly what an absent block already says.
    * ``margins_mm`` is a positive scalar OR a mapping with any subset of ``l/t/r/b`` (each > 0);
      omitted sides are the mesher's own 25 mm default. It is always normalized to
      ``{"l": x, "t": y, "r": z, "b": w}`` here.
    * ``edge_mm`` >= 0 (0 = sharp), defaulting to the mesher's 18 mm.
    * ``plan`` is a token from ``MOUNTING_PLANS`` (only ``rounded_rectangle``): the mesher refuses
      plan_type 2/3 on closed/reduced domains, so a search brief never silently picks one.

    The returned dict is the normalized block stored on ``Config.mounting`` and echoed in run
    provenance/config.yaml + the mesh cache key.
    """
    if not isinstance(block, dict):
        raise ConfigError(f"{where}: mounting must be a mapping")
    unknown = set(block) - set(MOUNTING_KEYS)
    if unknown:
        raise ConfigError(f"{where}: mounting unknown key(s) {sorted(unknown)} "
                          f"(allowed: {list(MOUNTING_KEYS)})")
    kind = block.get("type")
    if kind not in MOUNTING_TYPES:
        raise ConfigError(
            f"{where}: mounting.type must be one of {list(MOUNTING_TYPES)} (omit the block for a "
            f"freestanding horn), got {kind!r}")
    if "depth_mm" not in block:
        raise ConfigError(f"{where}: missing required key 'mounting.depth_mm'")
    depth_mm = _mounting_mm(block["depth_mm"], f"{where}: mounting.depth_mm", positive=True)

    margins_raw = block.get("margins_mm", MOUNTING_DEFAULT_MARGIN_MM)
    if isinstance(margins_raw, dict):
        unknown = set(margins_raw) - set(MOUNTING_MARGIN_SIDES)
        if unknown:
            raise ConfigError(f"{where}: mounting.margins_mm unknown side(s) {sorted(unknown)} "
                              f"(allowed: {list(MOUNTING_MARGIN_SIDES)})")
        margins = {
            side: _mounting_mm(margins_raw.get(side, MOUNTING_DEFAULT_MARGIN_MM),
                              f"{where}: mounting.margins_mm.{side}", positive=True)
            for side in MOUNTING_MARGIN_SIDES
        }
    else:
        v = _mounting_mm(margins_raw, f"{where}: mounting.margins_mm", positive=True)
        margins = {side: v for side in MOUNTING_MARGIN_SIDES}

    edge_mm = _mounting_mm(block.get("edge_mm", MOUNTING_DEFAULT_EDGE_MM),
                           f"{where}: mounting.edge_mm", positive=False)
    plan = block.get("plan", "rounded_rectangle")
    if not isinstance(plan, str) or plan not in MOUNTING_PLANS:
        raise ConfigError(
            f"{where}: mounting.plan must be one of {sorted(MOUNTING_PLANS)} (the only enclosure "
            f"plan hornlab_mesher builds on closed/reduced domains), got {plan!r}")
    return {
        "type": "enclosure",
        "depth_mm": depth_mm,
        "margins_mm": margins,
        "edge_mm": edge_mm,
        "plan": plan,
    }


# ------------------------------------------------------------------ MEH brief block (C10)

#: The C10 ``meh:`` brief block: every key is required (M7's inner optimiser and limits read all
#: of them, and a missing one has no honest default at the brief level).
MEH_KEYS = ("groups", "hp_hz", "xo_hz", "xo_orders", "delay_ms", "v_front_fill", "v_rear_l",
            "amp_v_rms", "port_air_mps_max", "max_boost_db", "spl_target", "listening_window")
MEH_GROUP_KEYS = ("cd", "mid")
#: C3: the only MEH tags this build knows. ``cd`` is the driver tag, ``mid`` the entry_mid tag.
MEH_GROUP_TAGS = {"cd": 2, "mid": 10}
#: C8: the driver-file kind each group must reference (M1 creates those files).
MEH_GROUP_KINDS = {"cd": "compression_meh", "mid": "cone"}
MEH_XO_ORDERS = (2, 4, 8)


def _meh_number(value, where: str, lo: float | None = None, hi: float | None = None) -> float:
    """One finite number, optionally inside the inclusive [lo, hi] range."""
    if isinstance(value, bool) or not isinstance(value, (int, float)) \
            or not np.isfinite(float(value)):
        raise ConfigError(f"{where} must be a finite number, got {value!r}")
    v = float(value)
    if lo is not None and v < float(lo):
        raise ConfigError(f"{where} must be >= {lo:g}, got {v!r}")
    if hi is not None and v > float(hi):
        raise ConfigError(f"{where} must be <= {hi:g}, got {v!r}")
    return v


def _meh_range(block, key: str, where: str, lo: float, hi: float, *,
               strict: bool = False) -> dict:
    """A ``{lo, hi}`` sub-block, both endpoints in [lo, hi], with ``lo`` < (or <=) ``hi``."""
    sub = block.get(key)
    if not isinstance(sub, dict):
        raise ConfigError(f"{where}.{key} must be a mapping with keys lo and hi")
    unknown = set(sub) - {"lo", "hi"}
    if unknown:
        raise ConfigError(f"{where}.{key} unknown key(s) {sorted(unknown)} (allowed: lo, hi)")
    for edge in ("lo", "hi"):
        if edge not in sub:
            raise ConfigError(f"{where}.{key} missing required key '{edge}'")
    a = _meh_number(sub["lo"], f"{where}.{key}.lo", lo, hi)
    b = _meh_number(sub["hi"], f"{where}.{key}.hi", lo, hi)
    if (a >= b) if strict else (a > b):
        cmp = "lo < hi" if strict else "lo <= hi"
        raise ConfigError(f"{where}.{key} needs {cmp}, got lo={a:g}, hi={b:g}")
    return {"lo": a, "hi": b}


def _meh_driver_files(block: dict, where: str, drivers_dir) -> None:
    """Check every driver stem's file and kind. A MISSING file is a warning until M1 lands."""
    root = Path(drivers_dir) if drivers_dir is not None \
        else Path(__file__).resolve().parents[1] / "examples" / "drivers"
    for group_name, group in block.items():
        expected = MEH_GROUP_KINDS[group_name]
        for stem in group["drivers"]:
            stem_path = Path(str(stem))
            candidates = ([stem_path] if stem_path.is_absolute()
                          else [root / f"{stem_path}.yaml", root / f"{stem_path}.yml"])
            found = next((p for p in candidates if p.exists()), None)
            if found is None:
                # M1 runs in parallel with M6: a missing stem must not make every MEH brief
                # unloadable while the driver files have not landed yet.  The warning names the
                # exact path so a typo is still visible in the log.
                log.warning("%s.groups.%s: driver file %s is missing; MEH validation continues "
                            "(M1 has not landed)", where, group_name, candidates[0])
                continue
            try:
                raw = yaml.safe_load(found.read_text(encoding="utf-8"))
            except (OSError, yaml.YAMLError) as exc:
                raise ConfigError(f"{where}.groups.{group_name}: cannot read driver file "
                                  f"{found}: {exc}") from None
            kind = raw.get("kind") if isinstance(raw, dict) else None
            if kind != expected:
                raise ConfigError(
                    f"{where}.groups.{group_name}: driver file {found.name!r} has kind {kind!r}, "
                    f"expected {expected!r} for the {group_name} group")


def _validate_meh_block(block, where: str, drivers_dir=None) -> dict:
    """Validate the C10 ``meh:`` brief block. Exact keys, types and ranges; unknown keys refuse.

    Ranges are the task's (M6 brief): hp_hz 60-250; xo lo < hi inside 300-3000; xo_orders a
    subset of {2, 4, 8}; delay -3..3 ms; fill 0..0.9; rear chamber 0.2..20 L; amp 5..200 V RMS;
    port air 5..40 m/s; boost 0..12 dB; spl_target sorted by frequency with dB 80..140.  Driver
    stems are checked against ``examples/drivers/`` (kind from C8); a missing file is a warning,
    never a failure, while M1 has not landed.
    """
    if not isinstance(block, dict):
        raise ConfigError(f"{where} must be a mapping")
    unknown = set(block) - set(MEH_KEYS)
    if unknown:
        raise ConfigError(f"{where} unknown key(s) {sorted(unknown)} (allowed: {list(MEH_KEYS)})")
    missing = [k for k in MEH_KEYS if k not in block or block[k] is None]
    if missing:
        raise ConfigError(f"{where} missing required key(s) {missing}")

    # groups: cd (tag 2, exactly one driver) and mid (tag 10, count >= 1, one or more candidates).
    groups = block["groups"]
    if not isinstance(groups, dict):
        raise ConfigError(f"{where}.groups must be a mapping with keys cd and mid")
    unknown = set(groups) - set(MEH_GROUP_KEYS)
    if unknown:
        raise ConfigError(f"{where}.groups unknown key(s) {sorted(unknown)} "
                          f"(allowed: {list(MEH_GROUP_KEYS)})")
    missing = [k for k in MEH_GROUP_KEYS if k not in groups]
    if missing:
        raise ConfigError(f"{where}.groups missing required key(s) {missing}")
    clean_groups = {}
    for name in MEH_GROUP_KEYS:
        g = groups[name]
        if not isinstance(g, dict):
            raise ConfigError(f"{where}.groups.{name} must be a mapping")
        allowed = {"tag", "drivers"} if name == "cd" else {"tag", "count", "drivers"}
        unknown = set(g) - allowed
        if unknown:
            raise ConfigError(f"{where}.groups.{name} unknown key(s) {sorted(unknown)} "
                              f"(allowed: {sorted(allowed)})")
        for key in allowed:
            if key not in g:
                raise ConfigError(f"{where}.groups.{name} missing required key '{key}'")
        tag = g["tag"]
        expected_tag = MEH_GROUP_TAGS[name]
        if isinstance(tag, bool) or not isinstance(tag, int) or tag != expected_tag:
            raise ConfigError(f"{where}.groups.{name}.tag must be {expected_tag} "
                              f"(C3's only MEH mapping), got {tag!r}")
        drivers = g["drivers"]
        if not isinstance(drivers, (list, tuple)) or not drivers:
            raise ConfigError(f"{where}.groups.{name}.drivers must be a non-empty list of stems")
        stems = []
        for stem in drivers:
            if not isinstance(stem, str) or not stem.strip():
                raise ConfigError(f"{where}.groups.{name}.drivers must contain non-empty strings, "
                                  f"got {stem!r}")
            stems.append(stem)
        if name == "cd" and len(stems) != 1:
            raise ConfigError(f"{where}.groups.cd.drivers must name exactly one CD file, "
                              f"got {len(stems)}")
        clean = {"tag": int(tag), "drivers": stems}
        if name == "mid":
            count = g["count"]
            if isinstance(count, bool) or not isinstance(count, int) or count < 1:
                raise ConfigError(f"{where}.groups.mid.count must be an integer >= 1, got {count!r}")
            clean["count"] = int(count)
        clean_groups[name] = clean

    hp_hz = _meh_number(block["hp_hz"], f"{where}.hp_hz", 60.0, 250.0)
    xo_hz = _meh_range(block, "xo_hz", where, 300.0, 3000.0, strict=True)

    orders = block["xo_orders"]
    if not isinstance(orders, (list, tuple)) or not orders:
        raise ConfigError(f"{where}.xo_orders must be a non-empty list of Linkwitz-Riley orders")
    clean_orders = []
    for order in orders:
        if isinstance(order, bool) or not isinstance(order, int) or order not in MEH_XO_ORDERS:
            raise ConfigError(f"{where}.xo_orders must be a subset of {list(MEH_XO_ORDERS)}, "
                              f"got {order!r}")
        if order in clean_orders:
            raise ConfigError(f"{where}.xo_orders contains duplicate order {order}")
        clean_orders.append(int(order))

    delay = _meh_range(block, "delay_ms", where, -3.0, 3.0)
    fill = _meh_range(block, "v_front_fill", where, 0.0, 0.9)
    rear = _meh_range(block, "v_rear_l", where, 0.2, 20.0)
    amp = _meh_number(block["amp_v_rms"], f"{where}.amp_v_rms", 5.0, 200.0)
    port_air = _meh_number(block["port_air_mps_max"], f"{where}.port_air_mps_max", 5.0, 40.0)
    boost = _meh_number(block["max_boost_db"], f"{where}.max_boost_db", 0.0, 12.0)

    spl = block["spl_target"]
    if not isinstance(spl, (list, tuple)) or len(spl) < 2:
        raise ConfigError(f"{where}.spl_target must be a list of at least two [Hz, dB] points")
    clean_spl = []
    for i, point in enumerate(spl):
        if not isinstance(point, (list, tuple)) or len(point) != 2:
            raise ConfigError(f"{where}.spl_target[{i}] must be a [Hz, dB] pair, got {point!r}")
        f_hz = _meh_number(point[0], f"{where}.spl_target[{i}][0]", 1e-9, None)
        db = _meh_number(point[1], f"{where}.spl_target[{i}][1]", 80.0, 140.0)
        if clean_spl and f_hz <= clean_spl[-1][0]:
            raise ConfigError(f"{where}.spl_target must be strictly increasing in frequency, "
                              f"got {clean_spl[-1][0]:g} then {f_hz:g} Hz")
        clean_spl.append([f_hz, db])

    window = block["listening_window"]
    if not isinstance(window, dict):
        raise ConfigError(f"{where}.listening_window must be a mapping with h_deg and v_deg")
    unknown = set(window) - {"h_deg", "v_deg"}
    if unknown:
        raise ConfigError(f"{where}.listening_window unknown key(s) {sorted(unknown)} "
                          f"(allowed: h_deg, v_deg)")
    clean_window = {}
    for axis in ("h_deg", "v_deg"):
        if axis not in window:
            raise ConfigError(f"{where}.listening_window missing required key '{axis}'")
        angles = window[axis]
        if not isinstance(angles, (list, tuple)) or not angles:
            raise ConfigError(f"{where}.listening_window.{axis} must be a non-empty list of degrees")
        clean_window[axis] = [
            _meh_number(a, f"{where}.listening_window.{axis}") for a in angles
        ]

    _meh_driver_files(clean_groups, where, drivers_dir)

    return {
        "groups": clean_groups,
        "hp_hz": hp_hz,
        "xo_hz": xo_hz,
        "xo_orders": clean_orders,
        "delay_ms": delay,
        "v_front_fill": fill,
        "v_rear_l": rear,
        "amp_v_rms": amp,
        "port_air_mps_max": port_air,
        "max_boost_db": boost,
        "spl_target": clean_spl,
        "listening_window": clean_window,
    }


# ------------------------------------------------------------------ WP5/WP7/WP8 blocks

def _validate_rear_res_factor(value, where: str) -> float:
    """WP7: ``mesh.rear_res_factor`` scales ONLY the rear/outer-shell resolution. Any positive
    finite factor is legal (values > 1 coarsen); 1.0 is today's mesh."""
    if isinstance(value, bool) or not isinstance(value, (int, float)) \
            or not np.isfinite(float(value)) or float(value) <= 0.0:
        raise ConfigError(f"{where}: rear_res_factor must be a finite positive number, got {value!r}")
    return float(value)


def _validate_band_split(block, where: str, band_lo: float, band_hi: float) -> dict | None:
    """WP8: ``mesh.band_split: {edges_hz: [...]}``. Edges are strictly increasing and lie strictly
    inside the target band; at least one edge. Absent/None keeps today's single-mesh policy."""
    if block is None:
        return None
    if not isinstance(block, dict):
        raise ConfigError(f"{where}: band_split must be a mapping")
    unknown = set(block) - {"edges_hz"}
    if unknown:
        raise ConfigError(f"{where}: band_split unknown key(s) {sorted(unknown)} (allowed: edges_hz)")
    edges = block.get("edges_hz")
    if not isinstance(edges, (list, tuple)) or not edges:
        raise ConfigError(f"{where}: band_split.edges_hz must be a non-empty list of numbers")
    vals = []
    for e in edges:
        if isinstance(e, bool) or not isinstance(e, (int, float)) or not np.isfinite(float(e)):
            raise ConfigError(f"{where}: band_split.edges_hz must contain finite numbers, got {e!r}")
        vals.append(float(e))
    if any(b <= a for a, b in zip(vals, vals[1:])):
        raise ConfigError(f"{where}: band_split.edges_hz must be strictly increasing, got {vals}")
    for e in vals:
        if not (band_lo < e < band_hi):
            raise ConfigError(
                f"{where}: band_split edge {e:g} Hz is outside the open target band "
                f"({band_lo:g}, {band_hi:g}) Hz")
    return {"edges_hz": vals}


def _validate_restarts(block, where: str) -> dict | None:
    """WP11a: ``search.restarts: {mode: ipop|bipop, max: N}`` runs CMA-ES with pycma's own
    IPOP/BIPOP restart schedule (``max`` restarts after the initial attempt). It is a SEARCH-ONLY
    key: it never enters the solve-spec hash, and absent/None keeps today's single-ES behaviour
    bit-for-bit. Unknown sub-keys and missing ones are refused so a YAML typo is never silent."""
    if block is None:
        return None
    if not isinstance(block, dict):
        raise ConfigError(f"{where}: restarts must be a mapping with keys mode and max")
    unknown = set(block) - {"mode", "max"}
    if unknown:
        raise ConfigError(f"{where}: unknown key(s) {sorted(unknown)} (allowed: mode, max)")
    for key in ("mode", "max"):
        if key not in block:
            raise ConfigError(f"{where}: missing required key '{key}'")
    mode = block["mode"]
    if not isinstance(mode, str) or mode not in ("ipop", "bipop"):
        raise ConfigError(f"{where}: mode must be 'ipop' or 'bipop', got {mode!r}")
    mx = block["max"]
    if isinstance(mx, bool) or not isinstance(mx, int) or not (0 <= mx <= 64):
        raise ConfigError(f"{where}: max must be an integer in [0, 64], got {mx!r}")
    return {"mode": mode, "max": int(mx)}


def _validate_qd(block, where: str) -> dict | None:
    """WP11b: ``search.qd`` selects the two CMA-ME descriptors and the archive's bin counts.

    Exact sub-keys: ``descriptor_h``, ``descriptor_v`` (each a name from ``QD_DESCRIPTORS``) and
    ``bins_h``, ``bins_v`` (integers in [2, 64]). ALL FOUR are required when the block is present;
    there is deliberately no silent default. It is a SEARCH-ONLY key: it never enters the
    solve-spec hash. Unknown sub-keys, unknown descriptor names and mis-typed bins are refused with
    a ``search.qd`` prefix so a YAML typo is never silent.

    The descriptor pair selects ONE archive identity and must not be mixed: any pair drawn from
    the legacy ``mean_bw_h_deg`` / ``mean_bw_v_deg`` names keeps the existing legacy archive
    (protocol ``cma-me-archive-v3``, 0-180 deg ranges); the ordered pair
    ``w1_h_mean_deg`` / ``w1_v_mean_deg`` selects the opt-in W1 Home archive (protocol
    ``cma-me-archive-v4-w1``, inclusive H 75-85 / V 45-55 deg ranges). One legacy + one W1 name,
    a swapped W1 pair or any other combination is refused here so a run can never be resumed under
    a different descriptor identity by accident.

    B.8 (day 2026-11-12): the optional sub-block ``maes: {learning_rate, j_threshold}`` opts the
    CMA-ME run into CMA-MAE (Fontaine & Nikolaidis 2023): GridArchive(learning_rate in
    [0.01, 0.1], threshold_min = -j_threshold as the MAXIMISED objective), emitter ranker
    "imp" and no emitter bounds (candidates are clipped in DesignSpace.denormalize, like plain
    CMA). Absent ``maes`` = today's CMA-ME (learning_rate 1.0, threshold_min -inf, ranker
    "2imp", emitter bounds resampling)."""
    if block is None:
        return None
    if not isinstance(block, dict):
        raise ConfigError(f"{where}: qd must be a mapping with keys "
                          f"descriptor_h, descriptor_v, bins_h, bins_v")
    unknown = set(block) - {"descriptor_h", "descriptor_v", "bins_h", "bins_v", "maes"}
    if unknown:
        raise ConfigError(f"{where}: unknown key(s) {sorted(unknown)} "
                          f"(allowed: descriptor_h, descriptor_v, bins_h, bins_v)")
    names = {}
    for key in ("descriptor_h", "descriptor_v"):
        if key not in block:
            raise ConfigError(f"{where}: missing required key '{key}'")
        v = block[key]
        if not isinstance(v, str) or v not in QD_DESCRIPTORS:
            raise ConfigError(f"{where}: {key} must be one of {list(QD_DESCRIPTORS)}, got {v!r}")
        names[key] = v
    legacy = {"mean_bw_h_deg", "mean_bw_v_deg"}
    w1 = {"w1_h_mean_deg", "w1_v_mean_deg"}
    h_name, v_name = names["descriptor_h"], names["descriptor_v"]
    if h_name in legacy and v_name in legacy:
        pass                                   # legacy pair: any H/V assignment stays legacy
    elif (h_name, v_name) != ("w1_h_mean_deg", "w1_v_mean_deg"):
        if (h_name in legacy) != (v_name in legacy) or (h_name in w1 or v_name in w1):
            raise ConfigError(
                f"{where}: mixed or mis-ordered descriptor identity "
                f"({h_name!r}, {v_name!r}); use either the legacy pair "
                f"('mean_bw_h_deg', 'mean_bw_v_deg') or the W1 pair "
                f"('w1_h_mean_deg', 'w1_v_mean_deg'); the pair selects the archive protocol")
    out = dict(names)
    for key in ("bins_h", "bins_v"):
        if key not in block:
            raise ConfigError(f"{where}: missing required key '{key}'")
        v = block[key]
        if isinstance(v, bool) or not isinstance(v, int) or not (2 <= v <= 64):
            raise ConfigError(f"{where}: {key} must be an integer in [2, 64], got {v!r}")
        out[key] = int(v)
    if "maes" in block and block["maes"] is not None:
        m = block["maes"]
        if not isinstance(m, dict):
            raise ConfigError(f"{where}.maes: must be a mapping with keys "
                              f"learning_rate, j_threshold")
        unknown = set(m) - {"learning_rate", "j_threshold"}
        if unknown:
            raise ConfigError(f"{where}.maes: unknown key(s) {sorted(unknown)} "
                              f"(allowed: learning_rate, j_threshold)")
        lr = m.get("learning_rate")
        if isinstance(lr, bool) or not isinstance(lr, (int, float)) \
                or not (0.01 <= float(lr) <= 0.1):
            raise ConfigError(f"{where}.maes.learning_rate must be a number in [0.01, 0.1], "
                              f"got {lr!r}")
        jt = m.get("j_threshold")
        # F0 safety cap: the CMA-MAE threshold_min = -j_threshold is the refusal-penalty boundary.
        # A non-finite value or one at/above PENALTY_INVALID (1000) would treat a real refusal
        # penalty as a feasible archive target. This is a validation ceiling, not a new default.
        from .objective.terms import PENALTY_INVALID
        if isinstance(jt, bool) or not isinstance(jt, (int, float)) \
                or not math.isfinite(float(jt)) or not (0.0 < float(jt) < PENALTY_INVALID):
            raise ConfigError(f"{where}.maes.j_threshold must be a finite positive number below "
                              f"{PENALTY_INVALID:g} (the refusal penalty J cap; archive "
                              f"threshold_min = -j_threshold), got {jt!r}")
        out["maes"] = {"learning_rate": float(lr), "j_threshold": float(jt)}
    return out


def _validate_budget_counts(value, where: str) -> str:
    """B.4 (day 2026-11-12): ``search.budget_counts`` selects what consumes the budget.

    ``new`` (default) is today's semantics: every NON-CACHED evaluation consumes one budget
    unit, refusals included (cache hits are free in both modes). ``valid`` makes the budget count only VALID evaluations: the
    deterministic refusals (invalid_geometry / invalid_envelope / mesh_too_large) do not
    consume budget, and a hard ceiling ``search.max_attempts`` (default 4 x budget) stops an
    all-refusing box. Exact tokens; anything else is a typo and is refused."""
    if not isinstance(value, str) or value not in ("new", "valid"):
        raise ConfigError(f"{where}: budget_counts must be 'new' or 'valid', got {value!r}")
    return value


def _validate_error_policy(value, where: str) -> str:
    """F0 (day 2026-11-12): ``search.error_policy`` isolates machine failures from learning.

    ``legacy`` (default/absent) is today's behaviour: a transient/metric/unknown failure is
    scored/told exactly as before. ``retry_same_then_stop`` retries the SAME candidate/spec at
    most twice total backend calls, then stops resumably before any contaminated ``tell``.
    Exact tokens; anything else is a typo and is refused."""
    if value is None:
        return "legacy"
    if not isinstance(value, str) or value not in ("legacy", "retry_same_then_stop"):
        raise ConfigError(f"{where}: error_policy must be 'legacy' or 'retry_same_then_stop', "
                          f"got {value!r}")
    return value


def _validate_max_attempts(value, where: str) -> int | None:
    """B.4 (day 2026-11-12): ``search.max_attempts`` is a positive integer ceiling on NEW
    (non-cached) attempts of one search invocation. Its main use is with
    ``search.budget_counts: valid`` (default there: 4 x budget, applied by the search loop);
    unset (None) with the default budget_counts leaves today's behaviour untouched. Bool /
    float / <= 0 are refused so a YAML typo is never silent."""
    if value is None:
        return None
    if isinstance(value, bool) or not isinstance(value, int) or value < 1:
        raise ConfigError(f"{where}: max_attempts must be a positive integer, got {value!r}")
    return int(value)


def _validate_search_links(value, where: str, bounds_raw: dict) -> dict | None:
    """B.2 (day 2026-11-12): ``search.links: {<knob>: {from, scale, offset, min, max}}``.

    The linked knob is removed from the CMA dimension and computed from its parent before
    meshing (search.links.apply_links), then clipped to ``[min, max]`` — defaults: the knob's
    own bound lo/hi. ``scale`` (default 1.0) and ``offset`` (default 0.0) are finite numbers.
    Exact allowed keys per entry so a YAML typo is never silent; unknown knobs and unknown
    parents are a ConfigError; ONE LEVEL ONLY (a parent that is itself linked is refused, which
    also excludes every cycle). Returns the RESOLVED block (scale/offset/min/max filled in)."""
    if value is None:
        return None
    if not isinstance(value, dict) or not value:
        raise ConfigError(f"{where}: must be a mapping of knob -> specs")
    allowed = {"from", "scale", "offset", "min", "max"}

    def _num(spec, key, dflt, knob):
        v = spec.get(key, dflt)
        if isinstance(v, bool) or not isinstance(v, (int, float)) or not math.isfinite(v):
            raise ConfigError(f"{where}.{knob}.{key} must be a finite number, got {v!r}")
        return float(v)

    resolved: dict[str, dict] = {}
    for knob, spec in value.items():
        if not isinstance(knob, str) or not isinstance(spec, dict):
            raise ConfigError(f"{where}: {knob!r}: specs must be a mapping with a string knob name")
        unknown = set(spec) - allowed
        if unknown:
            raise ConfigError(f"{where}.{knob}: unknown key(s) {sorted(unknown)} "
                              f"(allowed: {sorted(allowed)})")
        if not isinstance(spec.get("from"), str):
            raise ConfigError(f"{where}.{knob}.from must be a knob name (string), "
                              f"got {spec.get('from')!r}")
        if knob not in bounds_raw:
            raise ConfigError(f"{where}.{knob}: knob is not a searched bound (bounds: "
                              f"{sorted(bounds_raw)})")
        parent = spec["from"]
        if parent not in bounds_raw:
            raise ConfigError(f"{where}.{knob}.from: knob {parent!r} is not a searched bound "
                              f"(bounds: {sorted(bounds_raw)})")
        if parent in value:
            raise ConfigError(f"{where}.{knob}.from: one level only — the parent {parent!r} is "
                              f"itself a linked knob (chains and cycles are refused)")
        scale = _num(spec, "scale", 1.0, knob)
        offset = _num(spec, "offset", 0.0, knob)
        try:
            lo = float(bounds_raw[knob]["lo"])
            hi = float(bounds_raw[knob]["hi"])
        except (KeyError, TypeError, ValueError):
            raise ConfigError(f"{where}.{knob}: the knob's bounds are not a lo/hi pair "
                              f"({bounds_raw[knob]!r})") from None
        mn = _num(spec, "min", lo, knob)
        mx = _num(spec, "max", hi, knob)
        if not (lo <= mn <= mx <= hi):
            raise ConfigError(f"{where}.{knob}: min/max [{mn}, {mx}] must lie inside the "
                              f"knob's bounds [{lo}, {hi}]")
        resolved[knob] = {"from": parent, "scale": scale, "offset": offset, "min": mn, "max": mx}
    return resolved


def _validate_warm_start_covariance(value, where: str) -> dict | bool:
    """P1b (senior optimizer audit, 2026-11-21): opt-in covariance transfer.

    ``search.warm_start.covariance`` is ``true``/``false`` or a mapping with ``blend`` (0..1,
    default 0.25), ``eig_floor`` (> 0), ``eig_cap`` (>= eig_floor), ``max_dim`` (1..16, default
    16) and ``scale_sigma`` (bool, default true). ``false`` is kept as ``false`` so the absent
    and explicitly disabled cases both add no run.json keys. Unknown keys are refused.
    """
    if value is None or value is False:
        return False
    if value is True:
        return dict(warmstart_covariance_defaults())
    if not isinstance(value, dict):
        raise ConfigError(f"{where}: must be true, false or a mapping of options, got {value!r}")
    allowed = {"blend", "eig_floor", "eig_cap", "max_dim", "scale_sigma"}
    unknown = set(value) - allowed
    if unknown:
        raise ConfigError(f"{where}: unknown key(s) {sorted(unknown)} (allowed: {sorted(allowed)})")
    out = warmstart_covariance_defaults()
    out.update(value)

    def _number(key):
        v = out[key]
        if isinstance(v, bool) or not isinstance(v, (int, float)):
            raise ConfigError(f"{where}.{key} must be a number, got {v!r}")
        v = float(v)
        if not np.isfinite(v):
            raise ConfigError(f"{where}.{key} must be finite, got {out[key]!r}")
        return v

    blend = _number("blend")
    if not (0.0 <= blend <= 1.0):
        raise ConfigError(f"{where}.blend must be in [0, 1], got {out['blend']!r}")
    eig_floor = _number("eig_floor")
    if eig_floor <= 0.0:
        raise ConfigError(f"{where}.eig_floor must be > 0, got {out['eig_floor']!r}")
    eig_cap = _number("eig_cap")
    if eig_cap < eig_floor:
        raise ConfigError(f"{where}.eig_cap must be >= eig_floor ({eig_floor}), "
                          f"got {out['eig_cap']!r}")
    max_dim = out["max_dim"]
    if isinstance(max_dim, bool) or not isinstance(max_dim, int) or not (1 <= max_dim <= 16):
        raise ConfigError(f"{where}.max_dim must be an integer in [1, 16], got {max_dim!r}")
    scale_sigma = out["scale_sigma"]
    if not isinstance(scale_sigma, bool):
        raise ConfigError(f"{where}.scale_sigma must be true or false, got {scale_sigma!r}")
    out.update({"blend": blend, "eig_floor": eig_floor, "eig_cap": eig_cap,
                "max_dim": int(max_dim), "scale_sigma": scale_sigma})
    return out


def warmstart_covariance_defaults() -> dict:
    """The P1b defaults, imported lazily to keep config.py free of a search import cycle."""
    from .search.warmstart import COVARIANCE_DEFAULTS
    return dict(COVARIANCE_DEFAULTS)


def _validate_warm_start(value, where: str, cfg_path: Path) -> dict | None:
    """B.1 (day 2026-11-12): ``search.warm_start: {from_runs, top_k, sigma_from_spread,
    allow_cross_brief}``. ``from_runs`` (required, non-empty) lists run DIRECTORIES whose
    search.ndjson/run.json provide the warm-start mean; relative paths are resolved against the
    config's directory (then the repo root), like ``brief_file``. ``top_k`` (default 10), a
    positive integer; ``sigma_from_spread`` (default true) and ``allow_cross_brief``
    (default false) are strict booleans; unknown keys are refused. The resolved paths are stored
    back so run.json records them."""
    if value is None:
        return None
    if not isinstance(value, dict):
        raise ConfigError(f"{where}: must be a mapping of options")
    allowed = {"from_runs", "top_k", "sigma_from_spread", "allow_cross_brief", "covariance"}
    unknown = set(value) - allowed
    if unknown:
        raise ConfigError(f"{where}: unknown key(s) {sorted(unknown)} (allowed: {sorted(allowed)})")
    runs = value.get("from_runs")
    if not isinstance(runs, list) or not runs or \
            not all(isinstance(r, str) and r for r in runs):
        raise ConfigError(f"{where}.from_runs must be a non-empty list of run-directory paths")
    base = Path(__file__).resolve().parents[1]
    try:
        resolved = [str(Path(_resolve_path(r, cfg_path.parent, base))) for r in runs]
    except (TypeError, ValueError):
        raise ConfigError(f"{where}.from_runs: unresolvable path(s) {runs!r}") from None
    top_k = value.get("top_k", 10)
    if isinstance(top_k, bool) or not isinstance(top_k, int) or top_k < 1:
        raise ConfigError(f"{where}.top_k must be a positive integer, got {top_k!r}")
    for b in ("sigma_from_spread", "allow_cross_brief"):
        if b in value and not isinstance(value[b], bool):
            raise ConfigError(f"{where}.{b} must be true or false, got {value[b]!r}")
    cov_resolved = _validate_warm_start_covariance(
        value["covariance"], f"{where}.covariance") if "covariance" in value else None
    missing = [r for r in resolved if not Path(r).is_dir()]
    if missing:
        raise ConfigError(f"{where}.from_runs: run directory does not exist: {missing[0]}")
    out = dict(value)
    out["from_runs"] = resolved
    out["top_k"] = int(top_k)
    if "covariance" in value:
        out["covariance"] = cov_resolved
    return out


def _validate_surrogate(value, where: str) -> str | None:
    """B.7 (day 2026-11-12): ``search.surrogate: lq`` opts the plain-CMA algorithm into pycma's
    lq-CMA-ES surrogate (SurrogatePopulation / fmin_lq_surr2). Exact token; cma_me and the
    restarts/prefetch paths are refused at the call site."""
    if value is None:
        return None
    if value != "lq":
        raise ConfigError(f"{where}: surrogate must be 'lq' or omitted, got {value!r}")
    return str(value)


def _validate_near_correction(solve, where: str) -> None:
    """WP14: validate ``solve.near_correction*`` / ``solve.solve_precision`` BEFORE the library
    sees them. The bounds mirror hornlab_beat_bem's own SolveConfig (near_correction_cutoff finite
    and > 0; near_correction_order an integer >= 4; solve_precision in {'single','double'}), so a
    typo is refused here with a clear message instead of after a worker/host is built. ``None``
    (key absent) leaves today's behaviour byte-for-byte untouched.

    near-singular correction and double precision are BEAT features: only the CPU device path
    implements them. A non-beat backend with a non-default value is refused loudly, exactly like
    ``source_motion`` below."""
    nc = solve.near_correction
    if nc is not None and not isinstance(nc, bool):
        raise ConfigError(f"{where}: near_correction must be a boolean, got {nc!r}")
    cutoff = solve.near_correction_cutoff
    if cutoff is not None:
        try:
            cutoff = float(cutoff)
        except (TypeError, ValueError, OverflowError):
            raise ConfigError(
                f"{where}: near_correction_cutoff must be a finite number > 0, got {cutoff!r}") from None
        if not np.isfinite(cutoff) or cutoff <= 0.0:
            raise ConfigError(
                f"{where}: near_correction_cutoff must be finite and greater than zero "
                f"(hornlab_beat_bem's own SolveConfig requires it), got {cutoff!r}")
        solve.near_correction_cutoff = cutoff
    order = solve.near_correction_order
    if order is not None:
        ok = not isinstance(order, bool) and isinstance(order, (int, float)) and float(order).is_integer()
        if not ok or int(order) < 4:
            raise ConfigError(
                f"{where}: near_correction_order must be an integer >= 4 "
                f"(hornlab_beat_bem's own minimum; it validates too), got {order!r}")
        solve.near_correction_order = int(order)
    precision = solve.solve_precision
    if precision is not None and precision not in ("single", "double"):
        raise ConfigError(
            f"{where}: solve_precision must be 'single' or 'double', got {precision!r}")
    backend = str(solve.backend)
    near_requested = (bool(nc) or solve.near_correction_cutoff is not None
                      or solve.near_correction_order is not None)
    precision_requested = precision is not None and precision != "single"
    if (near_requested or precision_requested) and not backend.startswith("beat_"):
        raise ConfigError(
            f"{where}: near_correction/solve_precision are only implemented for the beat backends "
            f"(beat_cpu/beat_cuda), got backend {backend!r} (near-singular correction and double "
            f"precision are BEAT CPU features)")


def _validate_source_profile_alpha(solve, where: str) -> None:
    """WP16: validate ``solve.source_profile_alpha`` BEFORE the library sees it.

    The only rule mirrored here is the library's own: the value must be a finite float. Any finite
    value is accepted -- 0.0 is an explicit no-op, and a negative angle is meaningful (the sign
    flips the J0 source profile's phase); no magnitude cap is invented. The library validates the
    remainder (fused-CUDA-only refusal) and ``BeatBackend.make_config`` surfaces that refusal
    early. ``None`` (key absent) leaves today's behaviour byte-for-byte untouched.

    The knob is a BEAT feature (the fused CUDA path): a non-beat backend with a non-zero value is
    refused loudly, in the same tone as ``near_correction``/``solve_precision`` above."""
    alpha = solve.source_profile_alpha
    if alpha is None:
        return
    if isinstance(alpha, bool):
        raise ConfigError(f"{where}: source_profile_alpha must be a finite number, got {alpha!r}")
    try:
        alpha = float(alpha)
    except (TypeError, ValueError, OverflowError):
        raise ConfigError(
            f"{where}: source_profile_alpha must be a finite number, got {alpha!r}") from None
    if not np.isfinite(alpha):
        raise ConfigError(
            f"{where}: source_profile_alpha must be finite "
            f"(hornlab_beat_bem's own SolveConfig requires it), got {alpha!r}")
    solve.source_profile_alpha = alpha
    backend = str(solve.backend)
    if alpha != 0.0 and not backend.startswith("beat_"):
        raise ConfigError(
            f"{where}: source_profile_alpha is only implemented for the beat backends "
            f"(beat_cuda, fused path), got backend {backend!r} (the profile source is a "
            f"fused-CUDA feature)")


def _validate_julia_threads(value, where: str) -> int:
    """CPU second lane: ``solve.julia_threads`` is a positive integer (host scheduling only).

    It must be a real integer, not ``True``/``3.0``/``"12"``; a typo must be refused here rather
    than silently becoming a different host. ``None`` (key absent) keeps the library's "auto".
    """
    if isinstance(value, bool) or not isinstance(value, int) or value < 1:
        raise ConfigError(
            f"{where}: julia_threads must be a positive integer, got {value!r}")
    return int(value)


def _validate_freq_batch_size(value, where: str) -> int:
    """C3 (speed program E8): ``solve.freq_batch_size`` is a positive integer or omitted.

    It mirrors ``BeatBackend.freq_batch_size`` (a typo is refused here before any worker/host is
    built). ``None`` (key absent) keeps today's grouping and lets HORNLAB_FREQ_BATCH_SIZE govern.
    """
    if isinstance(value, bool) or not isinstance(value, int) or value < 1:
        raise ConfigError(
            f"{where}: freq_batch_size must be a positive integer or omitted, got {value!r}")
    return int(value)


def _validate_source_motion(value, backend: str, where: str) -> str:
    """WP5: ``solve.source_motion`` is 'normal' (today) or 'axial' (rigid piston). Only the beat
    adapter implements it; a non-beat backend with a non-default value is refused loudly."""
    if not isinstance(value, str) or value not in ("normal", "axial"):
        raise ConfigError(f"{where}: source_motion must be 'normal' or 'axial', got {value!r}")
    if value != "normal" and not str(backend).startswith("beat_"):
        raise ConfigError(
            f"{where}: source_motion={value!r} is only implemented for the beat backends "
            f"(beat_cuda/beat_metal/beat_cpu), got backend {backend!r}")
    return value


# ------------------------------------------------------------------ WP2 driver fairness

_PIN_FAMILIES = ("OSSE", "R-OSSE", "ICW")
_DRIVER_PIN_TOL = 0.01


def _force_pin(key: str, value: float, seed: dict, bounds: dict, where: str, unit: str,
               nested: bool = False) -> None:
    """WP2: force one design parameter onto the brief's driver value.

    A config that already PINS the parameter (``search: false``) at a different value raises
    ConfigError — silently rescaling a horn is worse. A searching bound is replaced by
    lo=hi=value, search: false, and the seed param is set to the same value so the seed design
    matches the brief's driver. For nested FREEFORM keys (``profileH.throatAngleDeg``) the bound
    keeps its flat dotted-path form and the seed param is set inside its plane node."""
    b = bounds.get(key)
    if isinstance(b, dict) and not b.get("search", True):
        lo, hi = float(b.get("lo", value)), float(b.get("hi", value))
        if abs(lo - value) > _DRIVER_PIN_TOL or abs(hi - value) > _DRIVER_PIN_TOL:
            raise ConfigError(
                f"{where}: bounds.{key} is pinned at [{lo}, {hi}] {unit} but the applied brief "
                f"pins the driver at {value} {unit}; rescale the horn explicitly or drop the pin "
                f"(WP2 driver fairness, senior pass 2026-10-24)")
        return
    bounds[key] = {"lo": value, "hi": value, "search": False}
    if nested:
        plane, _, leaf = key.partition(".")
        node = seed.get(plane)
        if isinstance(node, dict):
            node[leaf] = value
    else:
        seed[key] = value


def _positive_number(v) -> bool:
    """True for a finite number > 0 (bools excluded)."""
    return isinstance(v, (int, float)) and not isinstance(v, bool) \
        and np.isfinite(float(v)) and float(v) > 0.0


def _declares_positive_throat_extension(seed: dict, bounds: dict) -> bool:
    """Does this native OSSE/R-OSSE config search/seed a POSITIVE throat extension?

    The mesher's extension tapers the MAIN throat ``r0`` back to the driven plane at
    ``r0 - L*tan(theta)``. When L can be > 0 the coupling plane belongs at the driver exit, so
    ``r0`` must be derived per design (``search/evaluate.py:_derive_throat_coupling``) and must
    NOT be pinned to the brief's exit radius here. A zero/absent extension keeps today's pin
    (bit-for-bit).
    """
    if _positive_number(seed.get("throat_ext_length_mm")):
        return True
    b = bounds.get("throat_ext_length_mm")
    return isinstance(b, dict) and _positive_number(b.get("hi"))


def _apply_brief_driver_pins(raw: dict, brief_d: dict | None, where: str,
                             embedded: bool = False) -> None:
    """WP2 (senior pass 2026-10-24, fairness): when a brief is applied to a NATIVE family config
    (no ``generator:``), pin the horn's throat to the brief's driver, so every family competes on
    the same objective instead of each searching its own throat. Generator typologies already do
    this inside registry.materialize; their configs are untouched here.

    - OSSE / R-OSSE / ICW: ``r0_mm`` is pinned to ``driver.exit_radius_mm`` (always; the brief
      defines the throat size a design is allowed to use), and ``a0_deg`` is pinned to
      ``driver.exit_angle_deg`` ONLY when the brief says ``driver.throat_angle_policy: pin``.
      ICW keeps its throat in the nested ``icw_seed`` block (``icw_seed.r0_mm`` in seed_params,
      the flat dotted key in bounds), so that path is pinned by the same rule too.
    - Native FREEFORM: under ``pin``, ``profileH/V.throatAngleDeg`` are pinned to the exit angle.
    - A brief WITHOUT the policy key behaves exactly as before on throat angles, so every
      existing run reproduces bit-for-bit.
    - Oracle M1 ruling: ``embedded=True`` (a run directory's own merged config.yaml, the
      resume/verify/report path) SKIPS the pins entirely — a pre-WP2 run whose embedded brief
      conflicts with its pinned throat must stay loadable (bit-for-bit contract on old runs);
      fairness is enforced where the brief is applied fresh (``--brief`` or ``brief_file:``,
      including a NEW run's subprocess, which passes the brief freshly).
    - 2026-10-28 (C0, extended-throat coupling plane): when a NATIVE OSSE/R-OSSE config declares
      ``throat_ext_length_mm`` with a positive seed or a positive ``hi`` bound, the driven plane is
      the extension's driver end (r0 - L*tan(theta)), so neither ``r0_mm`` nor ``a0_deg`` is pinned
      to the brief: ``search/evaluate.py`` derives r0 = exit_r + L*tan(theta) and a0 = theta per
      design (L and theta are searched). Zero-length/absent extension = today's pins, bit-for-bit.
    """
    if brief_d is None or embedded or raw.get("generator") is not None:
        return
    drv = brief_d.get("driver") or {}
    if not isinstance(drv.get("exit_radius_mm"), (int, float)):
        return  # a malformed driver was already refused inside load_brief
    exit_r = float(drv["exit_radius_mm"])
    exit_a = float(drv["exit_angle_deg"])
    policy = drv.get("throat_angle_policy")
    family = str(raw.get("family", ""))
    seed = raw.setdefault("seed_params", {})
    bounds = raw.setdefault("bounds", {})
    extended = family in ("OSSE", "R-OSSE") \
        and _declares_positive_throat_extension(seed, bounds)
    if family in _PIN_FAMILIES and ("r0_mm" in seed or "r0_mm" in bounds) and not extended:
        _force_pin("r0_mm", exit_r, seed, bounds, where, "mm")
        if policy == "pin" and ("a0_deg" in seed or "a0_deg" in bounds):
            _force_pin("a0_deg", exit_a, seed, bounds, where, "deg")
    if family == "ICW":
        # Campaign 2026-10-26 Phase 0: ICW's throat is nested (seed icw_seed.r0_mm; bounds
        # carries the flat dotted key), so the root-only check above silently missed it.
        icw_seed = seed.get("icw_seed")
        if ((isinstance(icw_seed, dict) and "r0_mm" in icw_seed)
                or "icw_seed.r0_mm" in bounds):
            _force_pin("icw_seed.r0_mm", exit_r, seed, bounds, where, "mm", nested=True)
    if family == "FREEFORM" and policy == "pin":
        for plane in ("profileH", "profileV"):
            node = seed.get(plane)
            if isinstance(node, dict) and "throatAngleDeg" in node:
                _force_pin(f"{plane}.throatAngleDeg", exit_a, seed, bounds, where, "deg",
                           nested=True)


def _build(cls, section: dict, where: str, optional: tuple[str, ...] = ()):
    kwargs = {}
    for name in cls.__dataclass_fields__:
        if name in optional:
            if name in section:
                kwargs[name] = section[name]
            continue
        kwargs[name] = _require(section, name, where)
    unknown = set(section) - set(cls.__dataclass_fields__)
    if unknown:
        raise ConfigError(f"{where}: unknown key(s) {sorted(unknown)}")
    return cls(**kwargs)


def load_config(path, *, brief=None, cma_seed: int | None = None, backend: str | None = None,
                input_hashes: dict[Path, str | None] | None = None) -> Config:
    """YAML -> Config. ``brief`` (a path; or the config's own ``brief:`` key) replaces the target
    and weights with the brief's and records the brief in ``raw`` so ``config_sha`` covers it.
    ``cma_seed`` overrides ``search.seed``. A ``generator:`` block makes this a typology config
    (family must be FREEFORM; ``seed_params``/``bounds`` then hold generator knobs).

    ``backend`` applies a CLI ``--backend`` override BEFORE validation and records it in ``raw`` so
    ``config_sha`` and the run snapshot match what actually ran. ``cuda_fused`` is CUDA-only and is
    dropped from ``raw`` when the effective backend is not ``beat_cuda`` (it must not survive an
    override and then trip ``solve.beat._assert_cuda_fused_path`` at the first solve).

    If supplied, ``input_hashes`` receives the exact YAML file hashes and the absent paths
    checked before selecting an external brief. An embedded brief is covered by its YAML."""
    path = Path(path)
    raw = _load_yaml_extends(path, input_hashes=input_hashes)
    if not isinstance(raw, dict):
        raise ConfigError(f"{path}: top level must be a mapping")
    where = path.name

    if backend is not None:
        solve_raw = raw.get("solve")
        if not isinstance(solve_raw, dict):
            raise ConfigError(f"{where}: solve block must be a mapping to apply the backend override")
        solve_raw["backend"] = str(backend)
        if str(solve_raw["backend"]) != "beat_cuda":
            solve_raw.pop("cuda_fused", None)

    brief_path = brief if brief is not None else raw.get("brief_file")
    brief_d = None
    embedded_brief = False
    if brief is None and isinstance(raw.get("brief"), dict):
        # A run directory's config.yaml already holds the merged brief (target/weights applied and
        # the brief embedded); use it as is, so resume/verify/report reproduce the run exactly.
        brief_d = dict(raw["brief"])
        env = brief_d.get("envelope")
        if isinstance(env, dict) and {"enforce", "sanity_max_mm", "max_utilization"} & env.keys():
            _validate_envelope(env, where)
        brief_path = None
        embedded_brief = True
    obj_cfg = None
    if raw.get("objective") is not None:
        obj_cfg = _validate_objective_block(raw["objective"], where)
    if brief_path is not None:
        bp = _resolve_path(brief_path, path.parent, Path(__file__).resolve().parents[1],
                           input_hashes=input_hashes)
        if not Path(bp).exists():
            raise ConfigError(
                f"{where}: brief_file {brief_path!r} could not be found; "
                f"tried relative to config dir ({path.parent}) and repo root. "
                f"Use an absolute path or a path relative to the config file."
            )
        brief_d = load_brief(bp, input_hashes=input_hashes)
        raw["target"] = dict(brief_d["target"])
        raw["weights"] = dict(brief_d["weights"])
        raw["brief"] = {k: v for k, v in brief_d.items() if k != "path"}
    if brief_d is not None and brief_d.get("objective") is not None:
        # A brief's objective version wins over the config's own block (the brief replaces the
        # target/weights pair it belongs to); recorded in raw so config_sha covers it.
        raw["objective"] = dict(brief_d["objective"])
    elif obj_cfg is not None:
        raw["objective"] = obj_cfg
    if brief_d is not None and brief_d.get("grid") is not None:
        raw["grid"] = dict(brief_d["grid"])
    grid_cfg = _validate_grid_block(raw["grid"], where) if raw.get("grid") is not None else None
    # WP12: a brief's mounting block is re-validated here (a run directory's embedded brief goes
    # through this path too) and normalized into raw so config_sha covers it; absent = freestanding.
    mounting_cfg = None
    if brief_d is not None and brief_d.get("mounting") is not None:
        mounting_cfg = _validate_mounting_block(brief_d["mounting"], f"{where}:mounting")
        raw["mounting"] = dict(mounting_cfg)
    # B.5: an embedded run-directory brief's gates go through the same validator here (a resume
    # cannot smuggle an unvalidated gate); a fresh brief was already validated by load_brief.
    if brief_d is not None and brief_d.get("gates") is not None and embedded_brief:
        _validate_gates_block(brief_d["gates"], f"{where}:gates")
    # C10: the MEH block lives in the brief.  A fresh brief was already validated by load_brief;
    # an embedded run-directory brief goes through the same validator here (so a resume cannot
    # smuggle an unvalidated block), and the normalized form is stored in raw for config_sha.
    if brief_d is not None and brief_d.get("meh") is not None:
        meh_cfg = (_validate_meh_block(brief_d["meh"], f"{where}:meh")
                   if embedded_brief else dict(brief_d["meh"]))
        raw["brief"] = dict(raw.get("brief") or brief_d)
        raw["brief"]["meh"] = meh_cfg
    if cma_seed is not None:
        raw.setdefault("search", {})
        raw["search"] = dict(raw["search"], seed=int(cma_seed))
    gen = raw.get("generator")
    if gen is not None:
        if not isinstance(gen, dict) or "name" not in gen:
            raise ConfigError(f"{where}: generator must be a mapping with a 'name'")
        if raw.get("family") != "FREEFORM":
            raise ConfigError(f"{where}: a generator config must have family: FREEFORM")
        if brief_d is None:
            raise ConfigError(f"{where}: a generator config needs a brief (brief_file: or --brief)")
        # Opt-out from the f0 seed derivation (campaign 2026-10-26). ABSENT stays "derive",
        # which is exactly today's behaviour and leaves config_sha byte-identical.
        policy = gen.get("seed_policy", "derive")
        if policy not in ("derive", "explicit"):
            raise ConfigError(
                f"{where}: generator.seed_policy must be 'derive' or 'explicit', got {policy!r}")

    _apply_brief_driver_pins(raw, brief_d, where, embedded=embedded_brief)
    if not embedded_brief:
        raw = _brief_preflight_and_derive(raw, brief_d, where)

    mesh = _build(MeshSettings, _require(raw, "mesh", where), f"{where}:mesh",
                  optional=("max_triangle_slack", "rear_res_factor", "band_split", "curvature_npts", "dof_cap_finalist"))
    solve_section = dict(_require(raw, "solve", where))
    _has_freq_grid = solve_section.get("freq_grid") is not None
    if _has_freq_grid:
        _validate_freq_grid(solve_section["freq_grid"], f"{where}:solve")
        solve_section.pop("freq_grid")
    if solve_section.get("screen_grid") is not None:
        try:
            _band_hi = float(raw["target"]["band_hi_hz"])
        except (KeyError, TypeError, ValueError):
            raise ConfigError(f"{where}: target.band_hi_hz is required to size a screen grid") \
                from None
        _validate_screen_grid(solve_section["screen_grid"], f"{where}:solve", _band_hi)
        if _has_freq_grid:
            raise ConfigError(
                f"{where}: solve.screen_grid and solve.freq_grid cannot both be set — freq_grid "
                f"replaces EVERY mode's grid (legacy), screen_grid replaces only screen; pick one")
        if (raw.get("grid") or {}).get("screen_extra_hz"):
            raise ConfigError(
                f"{where}: solve.screen_grid replaces the screen grid, so the brief's "
                f"grid.screen_extra_hz would be silently ignored; remove one of the two")
        solve_section.pop("screen_grid")
    if "worker_restart_every" in solve_section:
        try:
            _restart = int(solve_section["worker_restart_every"])
        except (TypeError, ValueError):
            raise ConfigError(f"{where}:solve: worker_restart_every must be an integer") from None
        if _restart < 1:
            raise ConfigError(f"{where}:solve: worker_restart_every must be >= 1 (got {_restart})")
        solve_section.pop("worker_restart_every")
    solve = _build(SolveSettings, solve_section, f"{where}:solve",
                   optional=("cuda_fused", "source_motion", "near_correction",
                             "near_correction_cutoff", "near_correction_order",
                             "solve_precision", "source_profile_alpha", "julia_threads",
                             "freq_batch_size"))
    if solve.julia_threads is not None:
        solve.julia_threads = _validate_julia_threads(solve.julia_threads, f"{where}:solve")
    if solve.freq_batch_size is not None:
        solve.freq_batch_size = _validate_freq_batch_size(
            solve.freq_batch_size, f"{where}:solve")
        if str(solve.backend) == "bempp_cpu":
            raise ConfigError(f"{where}: solve.freq_batch_size only applies to the BEAT backends "
                              f"(beat_cuda/beat_metal/beat_cpu); got backend bempp_cpu")
    if solve.cuda_fused and str(solve.backend) != "beat_cuda":
        raise ConfigError(f"{where}: solve.cuda_fused is only implemented for backend: beat_cuda "
                          f"(got {solve.backend!r})")
    mesh.rear_res_factor = _validate_rear_res_factor(mesh.rear_res_factor, f"{where}:mesh")
    try:
        mesh.curvature_npts = float(mesh.curvature_npts)
        _cn_ok = math.isfinite(mesh.curvature_npts) and 0.0 <= mesh.curvature_npts <= 100.0
    except (TypeError, ValueError):
        _cn_ok = False
    if not _cn_ok:
        raise ConfigError(f"{where}:mesh: curvature_npts must be a number in [0, 100] "
                          f"(0 = off, 8-20 typical), got {mesh.curvature_npts!r}")
    if mesh.band_split is not None:                    # absent = today, no target keys touched
        try:
            band_lo = float(raw["target"]["band_lo_hz"])
            band_hi = float(raw["target"]["band_hi_hz"])
        except (KeyError, TypeError, ValueError):
            raise ConfigError(f"{where}: target.band_lo_hz/band_hi_hz are required numbers") from None
        mesh.band_split = _validate_band_split(mesh.band_split, f"{where}:mesh", band_lo, band_hi)
    solve.source_motion = _validate_source_motion(
        solve.source_motion, str(solve.backend), f"{where}:solve")
    _validate_near_correction(solve, f"{where}:solve")
    _validate_source_profile_alpha(solve, f"{where}:solve")
    search = _build(SearchSettings, _require(raw, "search", where), f"{where}:search",
                    optional=("popsize", "infeasible_penalty", "restarts", "qd", "pipeline_prefetch",
                              "budget_counts", "max_attempts", "links", "warm_start",
                              "surrogate", "error_policy", "record_gate", "fitness",
                              "speaker_placement"))
    if "popsize" not in raw["search"]:
        search.popsize = None
    if "budget_counts" not in raw["search"]:
        search.budget_counts = "new"
    if "error_policy" not in raw["search"]:
        search.error_policy = "legacy"
    else:
        search.error_policy = _validate_error_policy(search.error_policy,
                                                      f"{where}:search.error_policy")
    if search.infeasible_penalty not in ("flat", "graded", "resample", "resample_strict"):
        raise ConfigError(f"{where}: search.infeasible_penalty must be 'flat', 'graded', "
                          f"'resample' or 'resample_strict', got {search.infeasible_penalty!r}")
    if search.infeasible_penalty == "resample_strict" and search.algorithm != "cma":
        # F0: strict deterministic replacement is a plain-CMA policy. The ribs QD scheduler binds
        # one result per asked solution, so only the legacy QD path exists until F1.
        raise ConfigError(f"{where}: search.infeasible_penalty: resample_strict is only "
                          f"supported with search.algorithm: cma (got {search.algorithm!r})")
    if search.infeasible_penalty == "resample" and search.algorithm == "cma_me":
        # B.6: ribs 0.12 scheduler.tell slices one results slice per emitter by its own
        # _num_emitted (.venv .../ribs/schedulers/_scheduler.py:401-411), so a CMA-ME batch
        # cannot drop its refused solutions: resampling is a plain-CMA behaviour. Tell the
        # config owner loudly instead of silently degrading the atlas run.
        raise ConfigError(f"{where}: search.infeasible_penalty: resample is not supported with "
                          f"search.algorithm: cma_me (ribs scheduler.tell needs one result per "
                          f"asked solution; refusals there keep today's seed-cell fallback)")
    # WP 3.3 (2026-11-17): opt-in pre-mesh record gate. Absent/empty keeps today's behaviour
    # byte-identically; 'shadow' only adds two ndjson row keys, 'resample' replaces a candidate
    # whose surface record lies outside the brief envelope BEFORE ``run_one``.
    gate = "" if search.record_gate is None else str(search.record_gate).strip()
    if gate not in ("", "shadow", "resample"):
        raise ConfigError(f"{where}: search.record_gate must be 'shadow' or 'resample' "
                          f"(or empty/absent), got {search.record_gate!r}")
    if gate == "resample" and search.algorithm != "cma":
        # Mirror of the infeasible_penalty resample/cma_me precedent above: the ribs QD
        # scheduler needs one result per asked solution, so pre-evaluation replacement is a
        # plain-CMA behaviour only.
        raise ConfigError(f"{where}: search.record_gate: resample is only supported with "
                          f"search.algorithm: cma (got {search.algorithm!r})")
    search.record_gate = gate
    fitness = "" if search.fitness is None else str(search.fitness).strip()
    # Rev 6.2 owner decision (OD-8): speaker_v1 is a sanctioned opt-in research fitness. It is not an
    # objective version and is never ranked against J or F; the allowlist is the only gate here.
    # Owner gate 2026-12-14: home_w1_12k7_v1 is home_w1_v1 with both W1 bands judged to 12.7 kHz.
    if fitness not in ("", "home_w1_v1", "home_w1_12k7_v1", "speaker_v1"):
        raise ConfigError(f"{where}: search.fitness must be 'home_w1_v1', 'home_w1_12k7_v1', 'speaker_v1' "
                          f"(or empty/absent), got {search.fitness!r}")
    search.fitness = fitness
    search.budget_counts = _validate_budget_counts(search.budget_counts, f"{where}:search")
    search.max_attempts = _validate_max_attempts(search.max_attempts, f"{where}:search")
    if "links" not in raw["search"]:
        search.links = None
    else:   # WP 0.2 (2026-11-17): generator blocks link in knob space (GeneratedSpace)
        search.links = _validate_search_links(search.links, f"{where}:search.links",
                                              raw.get("bounds") or {})
    if "warm_start" not in raw["search"]:
        search.warm_start = None
    else:
        search.warm_start = _validate_warm_start(search.warm_start, f"{where}:search.warm_start",
                                                 path)
    if "surrogate" not in raw["search"]:
        search.surrogate = None
    else:
        search.surrogate = _validate_surrogate(search.surrogate, f"{where}:search.surrogate")
        if search.algorithm == "cma_me":
            raise ConfigError(f"{where}:search.surrogate: the lq surrogate is only implemented "
                              f"for search.algorithm: cma (got cma_me; the atlas keeps today's "
                              f"emitters)")
        if search.restarts is not None:
            raise ConfigError(f"{where}:search.surrogate: the lq surrogate is not supported with "
                              f"search.restarts (B.7)")
        if search.pipeline_prefetch and search.pipeline_prefetch > 0:
            raise ConfigError(f"{where}:search.surrogate: the lq surrogate is not supported with "
                              f"search.pipeline_prefetch (B.7)")
    if search.algorithm not in SEARCH_ALGORITHMS:
        raise ConfigError(f"{where}: search.algorithm must be one of {list(SEARCH_ALGORITHMS)}, "
                          f"got {search.algorithm!r}")
    try:
        search.pipeline_prefetch = int(search.pipeline_prefetch)
    except (TypeError, ValueError):
        raise ConfigError(f"{where}:search: pipeline_prefetch must be an integer >= 0") from None
    if search.pipeline_prefetch < 0:
        raise ConfigError(f"{where}:search: pipeline_prefetch must be >= 0 (got "
                          f"{search.pipeline_prefetch})")
    search.restarts = _validate_restarts(search.restarts, f"{where}:search.restarts")
    search.qd = _validate_qd(search.qd, f"{where}:search.qd")
    if search.algorithm == "cma_me":
        if search.qd is None:
            raise ConfigError(f"{where}:search.qd: search.qd is required for "
                              f"search.algorithm: cma_me (bins_h/bins_v have no default)")
        if search.restarts is not None:
            raise ConfigError(f"{where}:search.restarts: search.restarts is not supported with "
                              f"search.algorithm: cma_me")
    elif search.qd is not None:
        raise ConfigError(f"{where}:search.qd: search.qd is only used with "
                          f"search.algorithm: cma_me")
    warm_cov = (search.warm_start or {}).get("covariance") if search.warm_start else None
    if warm_cov:
        # P1b: the covariance transfer is implemented only for the plain single-ES CMA path.
        # Refuse a silent no-op (CMA-ME has no covariance start) or a recorded-but-not-injected
        # transfer (restarts build fresh ES instances after the mean-only warm start).
        if search.algorithm == "cma_me":
            raise ConfigError(f"{where}:search.warm_start.covariance: the covariance-transfer "
                              f"warm start is only implemented for search.algorithm: cma (got "
                              f"cma_me; the atlas keeps today's emitters)")
        if search.restarts is not None:
            raise ConfigError(f"{where}:search.warm_start.covariance: the covariance-transfer "
                              f"warm start is not supported with search.restarts (it applies to "
                              f"the single-ES initial distribution only)")
    # F0 strict-mode cross-checks (only when a new key was actually opted into; absent keys leave
    # every legacy configuration byte-for-byte identical). Strict chronology is only tested for the
    # single-ES serial path, so restarts/lq/prefetch are refused until that work lands. Prefetch is
    # deliberately rejected here (not "safely drained") so a strict stop cannot hide an in-flight
    # dispatch; the serial loop still closes the (inert) pipeline on every exit.
    strict_resample = search.infeasible_penalty == "resample_strict"
    retry_infra = search.error_policy == "retry_same_then_stop"
    if strict_resample:
        if not retry_infra:
            raise ConfigError(f"{where}:search.infeasible_penalty: resample_strict requires "
                              f"search.error_policy: retry_same_then_stop (got "
                              f"{search.error_policy!r})")
        if search.budget_counts != "valid":
            raise ConfigError(f"{where}:search.infeasible_penalty: resample_strict requires "
                              f"search.budget_counts: valid (got {search.budget_counts!r}) so the "
                              f"resolved draw/attempt cap is bounded")
    if retry_infra or strict_resample:
        if search.restarts is not None:
            raise ConfigError(f"{where}:search: search.restarts is not supported with "
                              f"search.error_policy: retry_same_then_stop / resample_strict until "
                              f"strict chronology is tested")
        if search.surrogate == "lq":
            raise ConfigError(f"{where}:search: the lq surrogate is not supported with "
                              f"search.error_policy: retry_same_then_stop / resample_strict")
        if search.pipeline_prefetch and search.pipeline_prefetch > 0:
            raise ConfigError(f"{where}:search: search.pipeline_prefetch is not supported with "
                              f"search.error_policy: retry_same_then_stop / resample_strict")
        if retry_infra and search.budget_counts != "valid" and search.max_attempts is None:
            raise ConfigError(f"{where}:search.error_policy: retry_same_then_stop needs a bounded "
                              f"policy: set search.budget_counts: valid or an explicit "
                              f"search.max_attempts draw cap")
    objective_version = int((raw.get("objective") or {}).get("version", 1))
    # v9 is profile-driven: the target block (brief or embedded) must carry coverage_profile.
    _require_v9_coverage_profile(raw.get("objective"), raw.get("target"), where)
    objective_params = None
    if objective_version == 4:
        # Penalty-ordering invariant (plan 3d.2 / 3f): a valid design with every term unmeasurable
        # must still score far below the refusal penalty. Checked per brief, at load.
        from .objective.scalar_v4 import V4Params, worst_valid_j
        from .objective.terms import PENALTY_INVALID
        objective_params = _validate_objective_block(raw["objective"], where)
        worst = worst_valid_j(V4Params.from_block(objective_params), raw.get("weights"))
        if worst > 0.5 * PENALTY_INVALID:
            raise ConfigError(
                f"{where}: objective v4 tolerances/weights let an all-unmeasurable valid design score "
                f"J = {worst:.0f}, above half the refusal penalty ({PENALTY_INVALID:g}); raise the "
                f"tolerances or lower the weights so refused designs always rank below valid ones")
    elif objective_version == 5:
        # Same penalty-ordering invariant as v4, with the v5 term set and C11 defaults.
        from .objective.scalar_meh import MehParams, worst_valid_meh_j
        from .objective.terms import PENALTY_INVALID
        objective_params = _validate_objective_block(raw["objective"], where)
        worst = worst_valid_meh_j(MehParams.from_block(objective_params), raw.get("weights"))
        if worst > 0.5 * PENALTY_INVALID:
            raise ConfigError(
                f"{where}: objective v5 tolerances/weights let an all-unmeasurable valid design score "
                f"J = {worst:.0f}, above half the refusal penalty ({PENALTY_INVALID:g}); raise the "
                f"tolerances or lower the weights so refused designs always rank below valid ones")
    elif objective_version == 6:
        from .objective.scalar_v6 import V6Params, worst_valid_v6_j
        from .objective.terms import PENALTY_INVALID
        objective_params = _validate_objective_block(raw["objective"], where)
        worst = worst_valid_v6_j(V6Params.from_block(objective_params), raw.get("weights"))
        if worst > 0.5 * PENALTY_INVALID:
            raise ConfigError(
                f"{where}: objective v6 tolerances/weights let an all-unmeasurable valid design score "
                f"J = {worst:.0f}, above half the refusal penalty ({PENALTY_INVALID:g}); raise the "
                f"tolerances or lower the weights so refused designs always rank below valid ones")
    elif objective_version == 7:
        # Same penalty-ordering invariant as v4 (plan 3d.2 / 3f), on the v7 term set.
        from .objective.scalar_v7 import V7Params, worst_valid_j
        from .objective.terms import PENALTY_INVALID
        objective_params = _validate_objective_block(raw["objective"], where)
        worst = worst_valid_j(V7Params.from_block(objective_params), raw.get("weights"))
        if worst > 0.5 * PENALTY_INVALID:
            raise ConfigError(
                f"{where}: objective v7 tolerances/weights let an all-unmeasurable valid design score "
                f"J = {worst:.0f}, above half the refusal penalty ({PENALTY_INVALID:g}); raise the "
                f"tolerances or lower the weights so refused designs always rank below valid ones")
    elif objective_version == 9:
        # Same penalty-ordering invariant, on the v9 term set (hf_floor only when declared).
        from .objective.scalar_v9 import V9Params, worst_valid_v9_j
        from .objective.terms import PENALTY_INVALID
        objective_params = _validate_objective_block(raw["objective"], where)
        worst = worst_valid_v9_j(V9Params.from_block(objective_params), raw.get("weights"))
        if worst > 0.5 * PENALTY_INVALID:
            raise ConfigError(
                f"{where}: objective v9 tolerances/weights let an all-unmeasurable valid design score "
                f"J = {worst:.0f}, above half the refusal penalty ({PENALTY_INVALID:g}); raise the "
                f"tolerances or lower the weights so refused designs always rank below valid ones")
    elif objective_version == 10:
        from .objective.scalar_v10 import V10Params, worst_valid_v10_j
        from .objective.terms import PENALTY_INVALID
        objective_params = _validate_objective_block(raw["objective"], where)
        worst = worst_valid_v10_j(V10Params.from_block(objective_params), raw.get("weights"))
        if worst > 0.5 * PENALTY_INVALID:
            raise ConfigError(
                f"{where}: objective v10 tolerances/weights let an all-unmeasurable valid design score "
                f"J = {worst:.0f}, above half the refusal penalty ({PENALTY_INVALID:g}); raise the "
                f"tolerances or lower the weights so refused designs always rank below valid ones")
    elif objective_version == 11:
        from .objective.scalar_v11 import V11Params, worst_valid_v11_j
        from .objective.terms import PENALTY_INVALID
        objective_params = _validate_objective_block(raw["objective"], where)
        worst = worst_valid_v11_j(V11Params.from_block(objective_params), raw.get("weights"))
        if worst > 0.5 * PENALTY_INVALID:
            raise ConfigError(
                f"{where}: objective v11 tolerances/weights let an all-unmeasurable valid design score "
                f"J = {worst:.0f}, above half the refusal penalty ({PENALTY_INVALID:g}); raise the "
                f"tolerances or lower the weights so refused designs always rank below valid ones")

    if mesh.quadrants not in QUADRANT_FACTOR:
        raise ConfigError(f"{where}: mesh.quadrants must be one of {list(QUADRANT_FACTOR)}")
    if solve.angle_count % 2 != 1:
        raise ConfigError(f"{where}: solve.angle_count must be odd (exact on-axis sample)")

    bounds = _require(raw, "bounds", where)
    for k, b in bounds.items():
        if "lo" not in b or "hi" not in b:
            raise ConfigError(f"{where}: bounds.{k} needs lo and hi")
    for k in categorical_searched_keys(bounds, gen is None):
        log.warning("%s: bounds.%s is a CATEGORICAL key searched inside a continuous box "
                    "(values are rounded; the optimizer sees a staircase). Prefer one config "
                    "per category (senior plan WP 5.2).", where, k)

    # 2026-10-29 owner retarget: surface the applied brief's driver exit radius on the TYPED target
    # only (not on ``raw``), so the objective can derive the DRIVER-EXIT f11 when the brief has no
    # explicit target.loaded_hi_hz. Keeping ``raw`` untouched preserves config_sha for every
    # existing brief-based run; gate_audit reads the same value from run.json's brief.driver.
    target_raw = dict(_require(raw, "target", where))
    applied_brief = raw.get("brief") if isinstance(raw.get("brief"), dict) else None
    brief_driver = brief_d.get("driver") if isinstance(brief_d, dict) else None
    applied_drv = ((applied_brief or {}).get("driver") or brief_driver or {})
    exit_r = applied_drv.get("exit_radius_mm") if isinstance(applied_drv, dict) else None
    if isinstance(exit_r, (int, float)) and not isinstance(exit_r, bool) and float(exit_r) > 0.0:
        target_raw.setdefault("driver_exit_radius_mm", float(exit_r))

    return Config(
        name=str(_require(raw, "name", where)),
        family=str(_require(raw, "family", where)),
        seed_params=dict(_require(raw, "seed_params", where)),
        bounds_raw=dict(bounds),
        target_raw=target_raw,
        weights=dict(_require(raw, "weights", where)),
        mesh=mesh,
        solve=solve,
        search=search,
        raw=raw,
        brief=brief_d,
        generator=None if gen is None else {
            k: v for k, v in gen.items() if k != "seed_policy"},
        objective_version=objective_version,
        grid=grid_cfg,
        mounting=mounting_cfg,
        objective_params=objective_params,
    )


#: Native-family integer keys whose values are CATEGORIES, not quantities (WP 5.2, 2026-11-17).
CATEGORICAL_KEYS = frozenset({"morph_target", "morph_allow_shrinkage", "gcurve_type"})


def categorical_searched_keys(bounds: dict, native: bool = True) -> list[str]:
    """Searched bounds on categorical keys (native families only; generator knobs are floats)."""
    if not native:
        return []
    return sorted(k for k, b in (bounds or {}).items()
                  if k in CATEGORICAL_KEYS and isinstance(b, dict) and b.get("search", True)
                  and float(b.get("hi", 0)) > float(b.get("lo", 0)))


# ------------------------------------------------------------------ specs

def _validate_freq_grid(block, where: str) -> tuple[float, float, float]:
    """``solve.freq_grid`` -> (lo_hz, hi_hz, points_per_octave). Opt-in, additive."""
    if not isinstance(block, dict):
        raise ConfigError(f"{where}: freq_grid must be a mapping {{lo_hz, hi_hz, points_per_octave}}")
    unknown = set(block) - {"lo_hz", "hi_hz", "points_per_octave"}
    if unknown:
        raise ConfigError(f"{where}: freq_grid has unknown key(s) {sorted(unknown)} "
                          f"(allowed: lo_hz, hi_hz, points_per_octave)")
    try:
        lo = float(block["lo_hz"]); hi = float(block["hi_hz"]); ppo = float(block["points_per_octave"])
    except (KeyError, TypeError, ValueError):
        raise ConfigError(f"{where}: freq_grid.lo_hz, hi_hz and points_per_octave are required numbers") from None
    if not (np.isfinite(lo) and np.isfinite(hi) and np.isfinite(ppo)):
        raise ConfigError(f"{where}: freq_grid values must be finite")
    if lo <= 0.0 or hi <= lo:
        raise ConfigError(f"{where}: freq_grid needs 0 < lo_hz < hi_hz (got {lo} -> {hi})")
    if not (1.0 <= ppo <= 48.0):
        raise ConfigError(f"{where}: freq_grid.points_per_octave must be in 1..48 (got {ppo})")
    return lo, hi, ppo


def _merge_screen_extra(base: list[float], extra, hi: float) -> tuple[float, ...]:
    """Frozen screen grid PLUS the brief's explicit ``screen_extra_hz`` points.

    The top clip to ``band_hi`` has already been applied to ``base`` (``hi``); extra points above
    it are dropped. The bottom is never clipped: 250 Hz is deliberately below ``band_lo`` (the
    LFP/loading gate solves it, J does not score it). Sorted, rounded to 2 decimals; the tuple is
    the solve spec's ``freqs_hz``, so the solve hash changes automatically.
    """
    pts = {round(float(f), 2) for f in extra if float(f) <= float(hi)}
    return tuple(sorted(set(base) | pts))


def _screen_grid_freqs(block: dict, band_hi: float | None) -> tuple[float, ...]:
    """Expand a validated ``solve.screen_grid`` block into the SCREEN solve frequencies.

    Precedence inside the block: ``profile`` (a frozen list) > ``freqs_hz`` (explicit) >
    ``lo_hz``/``hi_hz``/``points_per_octave``. Validation has already run at load time, so this
    only does arithmetic; a 12 kHz top edge is never clipped to ``band_hi`` (the loader refuses
    that combination instead of silently dropping the frequencies the profile exists to solve).
    """
    if "profile" in block:
        return tuple(float(f) for f in SCREEN_GRID_PROFILES[str(block["profile"])]["freqs_hz"])
    if "freqs_hz" in block:
        return tuple(round(float(f), 2) for f in block["freqs_hz"])
    lo = float(block["lo_hz"]); hi = float(block["hi_hz"]); ppo = float(block["points_per_octave"])
    if band_hi is not None:
        hi = min(hi, float(band_hi))
    n_pts = max(2, int(round(float(np.log2(hi / lo)) * ppo)) + 1)
    return tuple(round(float(f), 2) for f in np.geomspace(lo, hi, n_pts))


def _validate_screen_grid(block, where: str, band_hi: float | None) -> tuple[float, ...]:
    """Validate ``solve.screen_grid`` and return the SCREEN frequencies it will solve.

    Schema (exactly one form per block):
      * ``{profile: hf12k_screen_v1}`` — a frozen named list in :data:`SCREEN_GRID_PROFILES`;
      * ``{lo_hz, hi_hz, points_per_octave}`` — the same arithmetic as ``solve.freq_grid``;
      * ``{freqs_hz: [..]}`` — an explicit list (>= 2, strictly increasing, no duplicates).

    Refusals are deliberate and never silent:
      * a top edge above ``target.band_hi_hz`` (the objective would mask those samples out);
      * ``profile`` combined with any explicit key (ambiguous policy record);
      * together with ``solve.freq_grid`` or a brief ``grid.screen_extra_hz`` (two screen policies).
    """
    if not isinstance(block, dict):
        raise ConfigError(f"{where}: screen_grid must be a mapping "
                          f"({{profile}} or {{lo_hz, hi_hz, points_per_octave}} or {{freqs_hz}})")
    allowed = {"profile", "lo_hz", "hi_hz", "points_per_octave", "freqs_hz"}
    unknown = set(block) - allowed
    if unknown:
        raise ConfigError(f"{where}: screen_grid has unknown key(s) {sorted(unknown)} "
                          f"(allowed: {sorted(allowed)})")
    forms = (int("profile" in block) + int("freqs_hz" in block)
             + int(any(k in block for k in ("lo_hz", "hi_hz", "points_per_octave"))))
    if forms != 1:
        raise ConfigError(f"{where}: screen_grid needs exactly one form: "
                          f"profile | freqs_hz | lo_hz+hi_hz+points_per_octave (got {sorted(block)})")
    if "profile" in block:
        name = block["profile"]
        if name not in SCREEN_GRID_PROFILES:
            raise ConfigError(f"{where}: screen_grid.profile {name!r} is not a known screen "
                              f"policy (known: {sorted(SCREEN_GRID_PROFILES)})")
        prof = SCREEN_GRID_PROFILES[str(name)]
        need = float(prof["min_band_hi_hz"])
        if band_hi is None or float(band_hi) < need:
            raise ConfigError(
                f"{where}: screen_grid.profile {name!r} solves to {need:g} Hz but "
                f"target.band_hi_hz is {band_hi!r}; extend the brief's band (a new identity) or "
                f"drop the profile — the extra samples would never be scored")
        freqs = tuple(float(f) for f in prof["freqs_hz"])
    elif "freqs_hz" in block:
        raw = block["freqs_hz"]
        if not isinstance(raw, (list, tuple)) or len(raw) < 2:
            raise ConfigError(f"{where}: screen_grid.freqs_hz must be a list of >= 2 frequencies")
        try:
            freqs = tuple(round(float(f), 2) for f in raw)
        except (TypeError, ValueError):
            raise ConfigError(f"{where}: screen_grid.freqs_hz must be numbers") from None
        if any(not np.isfinite(f) or f <= 0.0 for f in freqs):
            raise ConfigError(f"{where}: screen_grid.freqs_hz must be positive finite numbers")
        if len(set(freqs)) != len(freqs):
            raise ConfigError(f"{where}: screen_grid.freqs_hz has duplicate points")
        if list(freqs) != sorted(freqs):
            raise ConfigError(f"{where}: screen_grid.freqs_hz must be ascending")
    else:
        lo, hi, ppo = _validate_freq_grid(
            {k: block[k] for k in ("lo_hz", "hi_hz", "points_per_octave")}, f"{where}:screen_grid")
        freqs = _screen_grid_freqs({"lo_hz": lo, "hi_hz": hi, "points_per_octave": ppo}, None)
    if band_hi is not None and max(freqs) > float(band_hi):
        raise ConfigError(
            f"{where}: screen_grid top edge {max(freqs):g} Hz exceeds target.band_hi_hz "
            f"{float(band_hi):g} Hz; the objective masks samples above band_hi, so extend the "
            f"brief band (a new identity) or lower the screen grid")
    return freqs


def mode_freqs(mode: str, cfg: Config) -> tuple[float, ...]:
    """The mode's frozen log grid, with its top edge clipped to the target band's upper
    edge so the mesh is never asked to resolve frequencies the objective ignores.

    WP4 (senior pass 2026-10-24): a brief with ``grid: {verify_points_per_octave: N}`` extends the
    VERIFY grid with extra log points in [5 kHz, band_hi] at that density. That is a NEW grid
    group — records carry it through their own solve.freqs_hz (and the solve-spec hash), so a
    comparison against runs on the frozen grid refuses rather than mixing grids.

    2026-10-28 (B2): ``grid: {screen_extra_hz: [...]}`` merges explicit extra points into the
    SCREEN grid (see ``_merge_screen_extra``); the bottom edge is never clipped. Absent keys leave
    the screen grid byte-identical, and the verify/final grids are never touched by them."""
    lo, hi, n = FREQ_GRIDS[mode]
    band_hi = cfg.target_raw.get("band_hi_hz")
    if band_hi is not None and float(band_hi) < hi:
        hi = float(band_hi)
    # 2026-11-23: a SCREEN-only override (``solve.screen_grid``) takes precedence over the frozen
    # grid and the brief's ``screen_extra_hz``; verify/final/finalist are untouched by it. The
    # loader has already validated the block and refused a top edge above ``band_hi``.
    screen_override = ((getattr(cfg, "raw", None) or {}).get("solve") or {}).get("screen_grid")
    if mode == "screen" and screen_override is not None:
        return _screen_grid_freqs(screen_override, band_hi)
    override = (getattr(cfg, "raw", None) or {}).get("solve", {}).get("freq_grid") \
        if isinstance((getattr(cfg, "raw", None) or {}).get("solve"), dict) else None
    if override is not None:
        o_lo, o_hi, ppo = _validate_freq_grid(override, "solve.freq_grid")
        hi_eff = min(o_hi, float(band_hi)) if band_hi is not None else o_hi
        if hi_eff > o_lo:
            n_pts = max(2, int(round(float(np.log2(hi_eff / o_lo)) * ppo)) + 1)
            return tuple(round(float(f), 2) for f in np.geomspace(o_lo, hi_eff, n_pts))
    base = [round(float(f), 2) for f in freq_grid(lo, hi, n)]
    grid_cfg = cfg.grid or {}
    if mode == "screen":
        extra = grid_cfg.get("screen_extra_hz")
        if extra:
            return _merge_screen_extra(base, extra, hi)
    if mode == "verify":
        ppo = (grid_cfg.get("verify_points_per_octave"))
        if ppo is not None and hi > HF_VERIFY_LO_HZ:
            n_oct = float(np.log2(hi / HF_VERIFY_LO_HZ))
            n_pts = max(1, int(round(n_oct * float(ppo))))
            extra = [round(float(f), 2) for f in np.geomspace(HF_VERIFY_LO_HZ, hi, n_pts + 1)]
            return tuple(sorted(set(base) | set(extra)))
    return tuple(base)


def mesh_spec(mode: Mode, cfg: Config) -> MeshSpec:
    if mode not in MODES:
        raise ConfigError(f"unknown mode {mode!r}")
    cap = cfg.mesh.dof_cap(mode)
    # Single source of truth for the triangle ceiling (senior ruling 2026-10-13): the section-6
    # literal ceil(2*cap*qf*slack) assumes dof_per_triangle == 0.5; the measured value is 0.51
    # (quarter), so use sizing.max_triangles_for to honour it instead of drifting 2% away.
    max_tri = sizing.max_triangles_for(
        cap, cfg.mesh.quadrants, cfg.mesh.dof_per_triangle, cfg.mesh.max_triangle_slack)
    return MeshSpec(
        epw=float(cfg.mesh.epw),
        f_max_hz=float(max(mode_freqs(mode, cfg))),
        quadrants=cfg.mesh.quadrants,
        max_triangles=max_tri,
        allow_large_mesh=False,
        curvature_npts=float(getattr(cfg.mesh, "curvature_npts", 0.0) or 0.0),
        source_cap_mm=_brief_source_cap_mm(cfg),
        driver_exit=_brief_driver_exit(cfg),
    )


#: The exit every stored mesh hash was written for; only other exits enter the mesh identity.
_LEGACY_DRIVER_EXIT = (18.0, 2.0)


def resolved_driver_exit(cfg) -> dict:
    """Canonical resolved driver exit from the loaded brief (never a silent legacy default).

    Returns ``{"radius_mm", "angle_deg", "legacy", "source"}``. Raises :class:`ConfigError` when
    the resolved config has no brief/driver exit or the numbers are missing, malformed, non-finite
    or out of range.  A missing/malformed exit is NOT the legacy 18 mm / 2 deg exit.
    """
    brief = getattr(cfg, "brief", None)
    if not isinstance(brief, dict):
        raise ConfigError("resolved config has no brief; a driver exit is required for physical identity")
    driver = brief.get("driver")
    if not isinstance(driver, dict):
        raise ConfigError("resolved brief lacks driver.exit_radius_mm/exit_angle_deg")
    values = {}
    for key in ("exit_radius_mm", "exit_angle_deg"):
        raw = driver.get(key)
        if isinstance(raw, bool) or not isinstance(raw, (int, float)):
            raise ConfigError(f"resolved brief driver.{key} must be a number, got {raw!r}")
        value = float(raw)
        if not math.isfinite(value):
            raise ConfigError(f"resolved brief driver.{key} must be finite, got {raw!r}")
        values[key] = round(value, 9)
    radius, angle = values["exit_radius_mm"], values["exit_angle_deg"]
    if not (0.0 < radius < 100.0) or not (0.0 <= angle < 45.0):
        raise ConfigError(
            f"resolved driver exit must have radius in (0, 100) mm and angle in [0, 45) deg; "
            f"got radius={radius!r}, angle={angle!r}")
    return {"status": "resolved", "radius_mm": radius, "angle_deg": angle,
            "legacy": (radius, angle) == _LEGACY_DRIVER_EXIT,
            "source": "brief.driver"}


def resolved_source_definition(cfg) -> dict:
    """Canonical resolved brief source cap from the loaded config (never guessed)."""
    brief = getattr(cfg, "brief", None)
    if not isinstance(brief, dict):
        raise ConfigError("resolved config has no brief; a source definition is required for physical identity")
    source = brief.get("source")
    if source is None:
        cap = "auto"
    elif not isinstance(source, dict):
        raise ConfigError("resolved brief source must be a mapping")
    else:
        cap = source.get("cap", "auto")
    if cap == "auto" or cap is None:
        return {"cap": "auto", "radius_mm": None, "source": "auto_angle"}
    if isinstance(cap, bool) or not isinstance(cap, (int, float)):
        raise ConfigError(f"resolved brief source.cap must be 'auto' or a positive radius, got {cap!r}")
    radius = float(cap)
    if not math.isfinite(radius) or radius <= 0.0:
        raise ConfigError(f"resolved brief source.cap must be finite and positive, got {cap!r}")
    return {"cap": round(radius, 9), "radius_mm": round(radius, 9), "source": "brief.source.cap"}


def _brief_driver_exit(cfg) -> tuple[float, float] | None:
    """``(exit_radius_mm, exit_angle_deg)`` from the brief, or None for the explicit legacy exit.

    A config without any brief keeps the historical non-brief mesh hash (``None``); it is not a
    claim that a missing brief exit is the legacy exit.  A brief whose driver exit is missing or
    malformed raises :class:`ConfigError` instead of silently colliding with the legacy key.
    """
    brief = getattr(cfg, "brief", None)
    if brief is None:
        return None
    exit_ = resolved_driver_exit(cfg)
    if exit_["legacy"]:
        return None
    return (exit_["radius_mm"], exit_["angle_deg"])


def _brief_source_cap_mm(cfg) -> float:
    """The brief's explicit ``source.cap`` radius in mm, or 0.0 for ``auto``/absent.

    ``load_brief`` validates ``source.cap`` as ``"auto"`` or a positive radius in mm. 0.0 is the
    "auto" sentinel and leaves ``MeshSpec.hash()`` byte-identical to every stored mesh; a positive
    value enters the hash, so the mesh and the solve cache cannot hand back the auto response.
    """
    brief = getattr(cfg, "brief", None)
    if brief is None:
        return 0.0
    info = resolved_source_definition(cfg)
    return 0.0 if info["radius_mm"] is None else float(info["radius_mm"])


def solve_spec(mode: Mode, cfg: Config) -> SolveSpec:
    if mode not in MODES:
        raise ConfigError(f"unknown mode {mode!r}")
    s = cfg.solve
    obs = ObservationSpec(
        distance_m=float(s.distance_m),
        angle_count=int(s.angle_count),
        balloon=bool(s.balloon),
        balloon_points=s.balloon_points(mode),
    )
    # WP15: cuda_fused rides in `extra` so the solve-spec hash (cache key, dataset provenance)
    # changes ONLY when the opt-in is actually set; absent leaves every old hash untouched.
    extra: dict = {"cuda_fused": True} if bool(getattr(s, "cuda_fused", False)) else {}
    _restart_every = (getattr(cfg, "raw", None) or {}).get("solve", {}).get("worker_restart_every") \
        if isinstance((getattr(cfg, "raw", None) or {}).get("solve"), dict) else None
    if _restart_every is not None:
        extra["worker_restart_every"] = int(_restart_every)
    # WP5: 'normal' is today's beat source and must NOT enter `extra` (old hashes unchanged).
    if str(getattr(s, "source_motion", "normal")) != "normal":
        extra["source_motion"] = str(s.source_motion)
    # WP14: CPU-validation knobs. They ride in `extra` under the library's OWN field names and
    # ONLY when non-None, so every old solve-spec hash is untouched (absent = today).
    for _key in ("near_correction", "near_correction_cutoff", "near_correction_order",
                 "solve_precision"):
        _val = getattr(s, _key, None)
        if _val is not None:
            extra[_key] = _val
    # WP16: J0 source-profile angle rides in `extra` under the library's OWN field name and ONLY
    # when explicitly set, so every old solve-spec hash is untouched (absent = today).
    _alpha = getattr(s, "source_profile_alpha", None)
    if _alpha is not None:
        extra["source_profile_alpha"] = float(_alpha)
    # WP8: band-split rides in `extra` too (solve hash + Response.meta provenance via beat).
    band_split = getattr(cfg.mesh, "band_split", None)
    if band_split is not None:
        extra["mesh_policy"] = "band_split_v1"
        extra["band_edges_hz"] = [float(e) for e in band_split["edges_hz"]]
    # WP7: a non-1.0 rear_res_factor changes the MESH, so it must change the solve-spec hash too
    # (solve cache + failure markers + resume memo key off it); absent/1.0 leaves old hashes untouched.
    if float(getattr(cfg.mesh, "rear_res_factor", 1.0)) != 1.0:
        extra["rear_res_factor"] = float(cfg.mesh.rear_res_factor)
    return SolveSpec(
        mode=mode,
        freqs_hz=mode_freqs(mode, cfg),
        backend=str(s.backend),
        observation=obs,
        gmres_tol=float(s.gmres_tol),
        extra=extra,
    )


# ------------------------------------------------------------------ S1a brief preflight + derivation

_KEELE_MM_DEG_HZ = 25400.0 * 1000.0     # KEELE_K (m-deg-Hz) -> mm-deg-Hz
_ROWS_MOUTH_FC_INVARIANT = 1.88e5       # W * fc ~= 1.88e5 mm-Hz (lib-2 s4.3, both throat sizes)


def _keele_required_mouth_mm(f0_hz: float, coverage_deg: float) -> float:
    """``d = KEELE_K / (f0 * coverage)`` in mm: the mouth the K-law needs to hold a
    coverage angle down to f0 (the same rule targets/venue.required_mouth_m applies)."""
    return _KEELE_MM_DEG_HZ / (float(f0_hz) * float(coverage_deg))


def _first_profile_preferred_deg(target: dict, plane: str) -> float | None:
    """The plane's FIRST ANCHOR ``preferred_deg`` from a raw target block, or None.

    Amendment section D: v9 feasibility uses the owner-declared onset anchor's preferred angle,
    not the scalar ``coverage_*_deg``. Handles both the YAML ``coverage_profile`` mapping and
    the flattened ``coverage_profile_h`` / ``coverage_profile_v`` attribute names.
    """
    profile = target.get("coverage_profile") if isinstance(target, dict) else None
    if isinstance(profile, dict):
        anchors = profile.get(plane)
        if isinstance(anchors, (list, tuple)) and anchors:
            first = anchors[0]
            if isinstance(first, dict):
                value = first.get("preferred_deg")
                try:
                    return float(value)
                except (TypeError, ValueError):
                    return None
    flat = target.get(f"coverage_profile_{plane}") if isinstance(target, dict) else None
    if isinstance(flat, (list, tuple)) and flat:
        try:
            return float(flat[0][1])
        except (TypeError, ValueError, IndexError):
            return None
    return None


def _clamp_to_bounds(key: str, value: float, bounds: dict) -> tuple[float, bool]:
    """Clamp ``value`` into the key's EXISTING bounds (never widen). (value, clamped)"""
    b = bounds.get(key)
    if not isinstance(b, dict) or "lo" not in b or "hi" not in b:
        return float(value), False
    lo, hi = float(b["lo"]), float(b["hi"])
    v = min(max(float(value), lo), hi)
    return v, abs(v - float(value)) > 1e-12


def _derive_generator_geometry(raw: dict, target: dict, feas: dict) -> list:
    """Per-family seed/bounds derivation from the brief's coverage (CLAMP-ONLY).

    Applies when a generator typology/grid config meets an f0_hz-carrying brief: the
    seed's mouth knobs are set from the K-law requirement (d = KEELE_K/(f0*cov)), first
    clamped to the BRIEF ENVELOPE (a target larger than the envelope cannot be built)
    and then to each knob's EXISTING bounds (a clamp hitting a bound is flagged as
    "clamped_to_bound" - widening stays owner-gated and is never automatic).
    Formula and native-family configs get an honest no-rule note; the feasibility
    record itself is family-independent.

    ``generator.seed_policy: explicit`` skips the derivation entirely (the campaign uses
    hand-measured seeds): seed_params and bounds are left untouched and one note records
    the opt-out. Absent (or ``derive``) is the behaviour above, byte-for-byte.
    """
    notes: list = []
    gen = raw.get("generator")
    if isinstance(gen, dict) and str(gen.get("seed_policy", "derive")) == "explicit":
        notes.append({"knob": "-", "note": "seed_policy explicit: derivation skipped"})
        return notes
    seed = raw.setdefault("seed_params", {})
    bounds = raw.setdefault("bounds", {})
    env_w = float(feas["envelope_mouth_w_mm"])
    env_h = float(feas["envelope_mouth_h_mm"])
    req_w = float(feas["required_mouth_w_mm"])
    req_h = float(feas["required_mouth_h_mm"])
    # S1a repair (2026-10-25, owner-directed driver pass): the derived mouth is capped at
    # the envelope MINUS the two wall thicknesses (the generator block's own
    # wall_thickness_mm, mesher default 3.0). registry.envelope_overshoot_estimate counts
    # the freestanding shell, so a derived mouth AT the envelope made the seed
    # invalid_envelope by 2*wt - 0.5 mm whenever the envelope was the binding side
    # (measured on this pass). An envelope too small to hold its own shell falls back to
    # the bare envelope (the overshoot is then honest grading, never a refusal).
    wt = float(gen.get("wall_thickness_mm", 3.0)) if isinstance(gen, dict) else 3.0

    def _env_cap(env_mm: float, req_mm: float) -> float:
        if env_mm <= 0.0:
            return req_mm
        capped = env_mm - 2.0 * wt
        return min(req_mm, capped) if capped > 0.0 else min(req_mm, env_mm)

    target_w = _env_cap(env_w, req_w)
    target_h = _env_cap(env_h, req_h)

    def set_seed(key: str, value, note: str) -> None:
        if value is None:
            notes.append({"knob": key, "note": "no target (zero envelope axis?)", "applied": None})
            return
        v, clamped = _clamp_to_bounds(key, value, bounds)
        seed[key] = float(v)
        notes.append({"knob": key, "derived_mm": float(value), "applied": float(v),
                      "clamped_to_bound": bool(clamped), "note": note})

    def cov_of(axis: str) -> float:
        return float(target["coverage_h_deg" if axis == "w" else "coverage_v_deg"])

    if isinstance(gen, dict):
        name = gen.get("name")
        if name == "typology":
            prof_h = gen.get("profile_h")
            prof_v = gen.get("profile_v", "same")
            explicit_v = prof_v != "same"
            for prefix, prof, axis in (("h", prof_h, "w"), ("v", prof_v, "h")):
                if not explicit_v and prefix == "v":
                    continue                      # profile_v: same -> the H derivation rules
                if not isinstance(prof, dict):
                    continue
                ptype = prof.get("type")
                if ptype == "biradial":
                    # S1a repair (2026-10-25, owner-directed driver pass): the biradial
                    # contour law REFUSES rm < r0 + tan(a)*L (the power-series term would
                    # need c < 0; design/generators/profiles.py biradial_contour), and the
                    # K-law mouth alone can sit far below that line (measured under
                    # axi_2in_large: derived rm 141.1 vs the 192 mm closure need at r0
                    # 25.4). The derived rm is therefore the MAX of the K-law mouth and
                    # the closure line; when the knob's own hi bound cannot hold the
                    # closure value the bound WIDENS to exactly it (note flag
                    # "widened_to_closure") - a clamped-only rule would re-create the
                    # un-closeable seed this repair removes. This widening is the one
                    # owner-directed exception (dated here) to the clamp-only contract.
                    # The seed's initial wall angle follows the patent's own sizing
                    # sentence ("empirically on the order of ninety percent" of the half
                    # coverage; US4308932A) - quoted in the config headers, never a new
                    # constant.
                    a_key = f"{prefix}_a_deg"
                    a_patent = 0.9 * cov_of(axis) / 2.0
                    a_val, a_clamped = _clamp_to_bounds(a_key, a_patent, bounds)
                    seed[a_key] = float(a_val)
                    notes.append({"knob": a_key, "derived_deg": float(a_patent),
                                  "applied": float(a_val),
                                  "clamped_to_bound": bool(a_clamped),
                                  "note": "US4308932A: a ~ 0.9 x half-coverage"})
                    L_seed = float(seed.get(
                        "L_mm", (bounds.get("L_mm") or {}).get("hi", 190.0)))
                    r0 = float(((raw.get("brief") or {}).get("driver") or {})
                               .get("exit_radius_mm", 0.0))
                    closure = r0 + float(np.tan(np.radians(float(a_val)))) * L_seed
                    rm_key = f"{prefix}_rm_mm"
                    rm_k = (target_w if axis == "w" else target_h) / 2.0
                    rm_derived = max(rm_k, closure)
                    b = bounds.get(rm_key)
                    widened = False
                    if isinstance(b, dict) and float(b.get("hi", rm_derived)) < rm_derived - 1e-9:
                        b["hi"] = float(rm_derived)
                        widened = True
                    v, clamped = _clamp_to_bounds(rm_key, rm_derived, bounds)
                    seed[rm_key] = float(v)
                    note = {"knob": rm_key, "derived_mm": float(rm_derived),
                            "applied": float(v), "clamped_to_bound": bool(clamped),
                            "note": "K-law mouth radius (d/2), floored at the closure "
                                    "line rm = r0 + tan(a)*L (the biradial refusal guard)"}
                    if widened:
                        note["widened_to_closure"] = True
                    notes.append(note)
                elif ptype in ("conical", "exponential", "hypex"):
                    set_seed(f"{prefix}_rm_mm", (target_w if axis == "w" else target_h) / 2.0,
                             "K-law mouth radius (d/2)")
                elif ptype == "osse":
                    set_seed(f"{prefix}_a_deg", min(cov_of(axis) / 2.0, 45.0),
                             "OSSE a_deg is a HALF-angle: coverage/2")
                elif ptype == "qtw_waveguide":
                    set_seed(f"{prefix}_a_deg", cov_of(axis) / 2.0,
                             "the arc rule: arc turn == half the dispersion angle")
                else:
                    notes.append({"knob": f"{prefix}_* {ptype}",
                                  "note": "no derivation rule for this profile type (v1)"})
        elif name == "grid" and isinstance(gen.get("rows"), dict):
            rtype = gen["rows"].get("type")
            fc_w = _ROWS_MOUTH_FC_INVARIANT / target_w if target_w > 0 else None
            fc_v = _ROWS_MOUTH_FC_INVARIANT / target_h if target_h > 0 else None
            geo = (target_w * target_h) ** 0.5 if target_w * target_h > 0 else 0.0
            if rtype in ("salmon_elliptical", "salmon_axisym"):
                set_seed("g_fc_h_hz", fc_w, "K-law inverse of the W*fc invariant")
                if rtype == "salmon_elliptical":
                    set_seed("g_fc_v_hz", fc_v, "K-law inverse of the H*fc invariant")
            elif rtype in ("lecleach", "lecleach_asym", "toroidal_rollback"):
                set_seed("g_fc_hz", _ROWS_MOUTH_FC_INVARIANT / geo if geo > 0 else None,
                         "K-law inverse at the geometric-mean mouth")
            elif rtype == "iwata_ar":
                set_seed("g_fc_hz", _ROWS_MOUTH_FC_INVARIANT / geo if geo > 0 else None,
                         "K-law inverse at the geometric-mean mouth")
                if target_h > 0 and target_w > 0:
                    set_seed("g_ar_m", target_w / target_h, "AR target = W/H")
            else:
                notes.append({"knob": f"rows {rtype}", "note": "no derivation rule (v1)"})
        else:
            notes.append({"knob": "-", "note":
                          "no generator block (formula/native family): feasibility "
                          "recorded; derivation lands with the baseline-settings pass"})
    else:
        notes.append({"knob": "-", "note": "no generator block in this config"})
    return notes


def _brief_preflight_and_derive(raw: dict, brief_d: dict | None, where: str) -> dict:
    """S1a (2026-10-25, owner-approved full-repair pass): when the brief's target carries
    ``target.f0_hz``, (a) record the K-law feasibility (required vs envelope mouth per
    axis, the held coverage at the envelope's limit, the per-mode screen-frequency count
    below f0 - the part the objective can never honestly control) and (b) derive the
    typology's seed/bounds mouth from the coverage (clamped to the envelope and to the
    config's own bounds; every clamp flagged).  Briefs without f0_hz are untouched:
    absent = byte-for-byte (the embedded-brief resume path never calls this)."""
    if brief_d is None:
        return raw
    t = dict(brief_d.get("target") or {})
    f0 = t.get("f0_hz")
    if f0 is None:
        return raw
    f0 = float(f0)
    cov_h = float(t["coverage_h_deg"])
    cov_v = float(t["coverage_v_deg"])
    env = brief_d.get("envelope") or {}
    env_w = float(env.get("max_mouth_w_mm", 0.0))
    env_h = float(env.get("max_mouth_h_mm", 0.0))
    band_hi = float(t["band_hi_hz"])
    # Amendment section D: a coverage profile's first anchor IS the owner-declared onset, so the
    # required-mouth K-law check uses its preferred angle. Without a profile this is byte-identical.
    first_h = _first_profile_preferred_deg(t, "h")
    first_v = _first_profile_preferred_deg(t, "v")
    req_w = _keele_required_mouth_mm(f0, first_h if first_h is not None else cov_h)
    req_h = _keele_required_mouth_mm(f0, first_v if first_v is not None else cov_v)
    feas = {
        "rule": "d = KEELE_K / (f0 * coverage) mm (KEELE_K = 25,400 m-deg-Hz)",
        "f0_hz": f0,
        "required_mouth_w_mm": req_w,
        "required_mouth_h_mm": req_h,
        "envelope_mouth_w_mm": env_w,
        "envelope_mouth_h_mm": env_h,
        "held_coverage_w_deg": (_KEELE_MM_DEG_HZ / (f0 * env_w)) if env_w > 0 else None,
        "held_coverage_v_deg": (_KEELE_MM_DEG_HZ / (f0 * env_h)) if env_h > 0 else None,
        "feasible_w": bool(env_w > 0.0 and req_w <= env_w + 1e-9),
        "feasible_v": bool(env_h > 0.0 and req_h <= env_h + 1e-9),
    }
    # 2026-10-26 objective v3 amendment: only emitted when the brief opts in, so a brief
    # without f0_v_hz keeps its pre-amendment feasibility-record bytes.
    if t.get("f0_v_hz") is not None:
        feas["f0_v_hz"] = float(t["f0_v_hz"])
    for mode in ("screen", "verify"):
        lo, hi, n = FREQ_GRIDS[mode]
        hi_eff = min(hi, band_hi)
        if hi_eff <= lo:
            continue
        freqs = np.geomspace(lo, hi_eff, n)
        feas[f"{mode}_freqs_below_f0"] = int(np.count_nonzero(freqs < f0))
        feas[f"{mode}_freqs_total"] = int(n)
    raw["feasibility"] = feas
    feas["derivation"] = _derive_generator_geometry(raw, t, feas)
    return raw
