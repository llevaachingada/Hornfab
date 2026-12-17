"""Owner policy for NEW v11+ scored campaigns; preserve historical brief semantics."""
from __future__ import annotations

import hashlib
import json
from ..config import ConfigError, envelope_policy, load_config
from ..objective.size_penalty import soft_penalty_block

BASELINE = {"weight": 1.0, "tolerance": 0.05}
BASELINE_CAP = 1.30
BASELINE_SANITY_MM = 1200.0
CORRIDOR_OVERRIDE = "HORNLAB_OWNER_ALLOWS_WANDERING_BEAM"


def describe(cfg):
    """Resolved size-policy identity plus the brief identities, kept separate.

    ``admission_id`` covers only the size admission policy (envelope + soft penalty).
    ``resolved_brief_sha256`` is the legacy path-inclusive diagnostic and must not be used as a
    content identity. ``brief_content_hash`` (Phase 3.2 / D-15) is the location-independent
    identity of the fully resolved brief; ``brief_source_*`` records where it was read.
    """
    brief = cfg.brief or {}
    policy = envelope_policy(brief)
    soft = soft_penalty_block(brief)
    payload = {"envelope": policy.as_dict(), "soft_penalty": soft}
    digest = hashlib.sha256(json.dumps(payload, sort_keys=True, allow_nan=False).encode()).hexdigest()
    from ..objective.replay import (BRIEF_CONTENT_SCHEMA, brief_content_hash,
                                    brief_source_provenance)
    source = brief_source_provenance(brief)
    return {**payload, "admission_id": digest, "brief_name": brief.get("name"),
            "objective_version": cfg.objective_version,
            # LEGACY, path-inclusive diagnostic (kept for existing evidence readers). It hashes the
            # brief dict including its loader "path"; do not use it as a content identity.
            "resolved_brief_sha256": hashlib.sha256(
                json.dumps(brief, sort_keys=True, default=str).encode()).hexdigest(),
            "resolved_brief_sha256_schema": "legacy-path-inclusive-v1",
            # Corrections (Phase 3.2 / D-15), additive and location-independent.
            "brief_content_hash": brief_content_hash(brief),
            "brief_content_hash_schema": BRIEF_CONTENT_SCHEMA,
            "brief_source_path": source.get("path"),
            "brief_source_sha256": source.get("sha256"),
            "brief_source_reason": source.get("reason")}


def require_new_campaign(cfg, *, exception=None, optimizer=None):
    """Return resolved policy or refuse before compute. Nonbaseline experiments need a reason."""
    info = describe(cfg)
    env, soft = info["envelope"], info["soft_penalty"]
    if soft is not None and optimizer in {"metric_composite_v1", "pareto"}:
        raise ConfigError(f"{optimizer} has no validated size5 objective contract; use CMA or scalar")
    if optimizer == "metric_composite_v1_size5_exp":
        # Explicit experimental successor route (C9): conditional admission only when the
        # required size5 soft-penalty block is resolved.  Legacy metric_composite_v1/Pareto
        # refusals above remain intact.
        from ..bo.metric_lifecycle import LifecycleRefusal, experimental_policy_admitted
        try:
            experimental_policy_admitted(cfg, optimizer)
        except LifecycleRefusal as exc:
            raise ConfigError(f"{optimizer}: {exc.reason}: {exc.detail or ''}".strip()) from exc
    if cfg.objective_version < 11:
        return info
    baseline = (env["mode"] == "exploration" and env["max_utilization"] == BASELINE_CAP
                and env["sanity_max_mm"] == BASELINE_SANITY_MM and soft == BASELINE
                and (cfg.brief or {}).get("envelope", {}).get("sanity_max_mm") == BASELINE_SANITY_MM)
    if not baseline and not (isinstance(exception, str) and exception.strip()):
        raise ConfigError("new v11+ campaign requires explicit size5 "
                          "(enforce:false, max_utilization:1.30, sanity_max_mm:1200, "
                          "soft_penalty weight:1 tolerance:0.05); "
                          "use --size-policy-exception REASON only for an owner-approved "
                          f"experiment. Resolved policy: {json.dumps(info, sort_keys=True)}")
    return info


def require_constant_angle(cfg):
    """OWNER RULE (2026-11-25, repeated 2026-12-08): a horn must hold ONE constant angle inside the window.

    A coverage corridor alone charges nothing for a beam that wanders inside it. Every new search with a
    corridor therefore needs ``objective.constancy``. Do not remove or weaken this: see AGENTS.md.
    """
    import os
    profile = ((getattr(cfg, "target_raw", None) or {}).get("coverage_profile") or {})
    if cfg.objective_version < 9 or profile.get("mode") != "corridor":
        return
    constancy = (getattr(cfg, "objective_params", None) or {}).get("constancy") or {}
    if float(constancy.get("weight") or 0) > 0:
        return
    reason = os.environ.get(CORRIDOR_OVERRIDE, "").strip()
    if reason:
        print(f"WARNING: searching with the wandering-beam corridor rule. Owner's stated reason: {reason}")
        return
    raise ConfigError("OWNER RULE: this brief accepts any beam width inside its corridor, so a wandering beam scores like a "
                      "constant one. Add objective.constancy, or use --brief examples/briefs/home_two_way_2026-12-08/"
                      "home_two_way_80x50_xo900_w500_steady.yaml. Only if the owner asked for the corridor rule in this "
                      f"conversation, set {CORRIDOR_OVERRIDE} to their words.")


def require_resume_policy(cfg, run_dir):
    """Even allow-config-change may not mix size objectives in a run."""
    frozen = load_config(run_dir / "config.yaml")
    if describe(frozen)["admission_id"] != describe(cfg)["admission_id"]:
        raise ConfigError("cannot resume with a changed size scoring/admission policy; start a new run")


def report(info, exception=None):
    return "size-policy: " + json.dumps({**info, "exception": exception}, sort_keys=True)


def main(argv=None):
    """CPU-only preflight of an individual resolved config; no workers or run directories."""
    import argparse
    ap = argparse.ArgumentParser(description=main.__doc__)
    ap.add_argument("--config", required=True)
    ap.add_argument("--brief")
    ap.add_argument("--size-policy-exception")
    ap.add_argument("--optimizer")
    args = ap.parse_args(argv)
    try:
        cfg = load_config(args.config, **({"brief": args.brief} if args.brief else {}))
        info = require_new_campaign(cfg, exception=args.size_policy_exception, optimizer=args.optimizer)
    except (ValueError, OSError) as exc:
        ap.exit(2, f"size-policy refused: {exc}\n")
    print(report(info, args.size_policy_exception))
    return 0


if __name__ == "__main__":
    raise SystemExit(main())
