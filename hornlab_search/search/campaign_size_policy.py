"""Owner policy for NEW v11+ scored campaigns; preserve historical brief semantics."""
from __future__ import annotations

import hashlib
import json
from ..config import ConfigError, envelope_policy, load_config
from ..objective.size_penalty import soft_penalty_block

BASELINE = {"weight": 1.0, "tolerance": 0.05}
BASELINE_CAP = 1.30
BASELINE_SANITY_MM = 1200.0


def describe(cfg):
    brief = cfg.brief or {}
    policy = envelope_policy(brief)
    soft = soft_penalty_block(brief)
    payload = {"envelope": policy.as_dict(), "soft_penalty": soft}
    digest = hashlib.sha256(json.dumps(payload, sort_keys=True, allow_nan=False).encode()).hexdigest()
    return {**payload, "admission_id": digest, "brief_name": brief.get("name"),
            "objective_version": cfg.objective_version,
            "resolved_brief_sha256": hashlib.sha256(json.dumps(brief, sort_keys=True, default=str).encode()).hexdigest()}


def require_new_campaign(cfg, *, exception=None, optimizer=None):
    """Return resolved policy or refuse before compute. Nonbaseline experiments need a reason."""
    info = describe(cfg)
    env, soft = info["envelope"], info["soft_penalty"]
    if soft is not None and optimizer in {"metric_composite_v1", "pareto"}:
        raise ConfigError(f"{optimizer} has no validated size5 objective contract; use CMA or scalar")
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
