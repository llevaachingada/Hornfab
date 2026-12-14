"""Write the audit input and evidence manifests (SHA-256, sizes, roles).

Run from the repo root with the project venv. CPU-only, read-only against inputs; writes only
input_manifest.csv and evidence_manifest.csv inside docs/evidence/acoustic_progress_audit_2026-12-14/data/.
"""
from __future__ import annotations

import csv
import hashlib
from pathlib import Path

ROOT = Path(__file__).resolve().parents[4]
OUT = Path(__file__).resolve().parents[1]

INPUTS = [
    ("docs/handoffs/HORNFAB_14_DAY_ACOUSTIC_PROGRESS_AND_PROTOTYPE_AUDIT_2026-12-14.md",
     "assignment and output contract"),
    ("dataset/index.jsonl",
     "unique-solve registry; LIVE, hashed at delivery (row count filtered to cutoff at read)"),
    ("dataset_cpu/index.jsonl",
     "CPU solve registry (2026-11-12..11-18 only)"),
    ("docs/evidence/campaign_rev6_2026-12-12/build/FINALIST_REVIEW.md",
     "Home/Compact finalist table and gates (prose)"),
    ("docs/evidence/campaign_rev6_2026-12-12/selection/SEED_SHORTLIST_B2.md",
     "B2 seed shortlist and 700-900 Hz loading definition"),
    ("docs/evidence/campaign_rev6_2026-12-12/selection/shortlist.json",
     "machine-readable B2 shortlist"),
    ("docs/evidence/campaign_rev6_2026-12-12/queue/CHECKIN_2026-12-14_0730.md",
     "8-case installed L_spk table (lines 76-95) and queue state"),
    ("docs/evidence/campaign_rev6_2026-12-12/speaker/S2_readout_v2.md",
     "stored S2 v2 speaker scores and F-vs-L_spk correlation"),
    ("docs/evidence/home_goal_2026-12-08/README.md",
     "owner Home goal: one constant angle, XO 800-1100 Hz"),
    ("docs/knowledge/SCORING_REFERENCE.md",
     "objective versions and identity changes (6552 example)"),
    ("hornlab_search/search/home_fitness.py",
     "home_w1_v1 definition, LOAD band 900-5600 Hz"),
    ("hornlab_search/metrics/home_measurement.py",
     "HOME_POLICY_V1 measurement (planes, bins, statistics)"),
    ("hornlab_search/system/speaker_score.py",
     "score_case implementation, SYS-18, splice, normalisation"),
    ("hornlab_search/system/speaker_solve.py",
     "BOXES, driver proxies, unit-acceleration drive"),
    ("tools/analysis/rev6_w1_replay.py",
     "official W1 replay used for the 455-response scan"),
    ("runs/20261211T144842Z-screen-f95f7c/run.json",
     "winning run config/seed/rows (best field is stale)"),
    ("runs/20261211T144842Z-screen-f95f7c/best.json",
     "authoritative winning-run best (e914, F 0.5896)"),
    ("runs/20261211T160728Z-screen-b0a825/best.json",
     "live run best (F 1.9711) for the seed-probe/waste finding"),
    ("runs/20261211T160728Z-screen-b0a825/run.json",
     "live run state; run.json best lagged best.json at snapshot"),
    ("runs/20261211T144842Z-screen-f95f7c/designs/e914a2d42736/design.json",
     "finalist geometry identity/knobs"),
    ("runs/20261211T144842Z-screen-f95f7c/designs/e914a2d42736/metrics.json",
     "stored DI/loading metrics for the finalist"),
    ("runs/20261211T144842Z-screen-f95f7c/designs/e914a2d42736/response.npz",
     "finalist response replayed by this audit"),
    ("runs/20261211T144842Z-screen-f95f7c/designs/e914a2d42736/status.json",
     "finalist solve timing (screen tier)"),
    ("runs/20261116T145634Z-screen-e4c778/verify/designs/570c5fce85a0/response.npz",
     "best pre-window design (verify tier)"),
    ("runs/20261201T002755Z-screen-4fbb0f/designs/34c1edbce8ec/response.npz",
     "best pre-December RX design"),
    ("runs/20261203T023110Z-screen-a1df06/verify/designs/099892745abd/response.npz",
     "FAV008 v2 (J 3.9683 verify)"),
    ("system_runs/campaign_home_2026-12-11_epw8/cases/e914a2d42736__12in/case.json",
     "installed-case identity for the finalist"),
    ("system_runs/campaign_home_2026-12-11_epw8/cases/e914a2d42736__12in/fields.npz",
     "installed complex fields; SYS-18 audit recompute"),
    ("system_runs/campaign_home_2026-12-11_epw8/cases/a6b3a35c9367__10in/case.json",
     "best EPW8 installed case after audit replay (10-inch)"),
    ("docs/evidence/campaign_rev6_2026-12-12/build/GEOMETRY_PACKAGES.md",
     "CAD/export/section plan and Home overhang"),
    ("docs/evidence/campaign_rev6_2026-12-12/build/MEASUREMENT_PLAN.md",
     "bench measurement plan and compact gate"),
]

SKIP = {"evidence_manifest.csv"}


def sha256(p: Path) -> str:
    h = hashlib.sha256()
    with p.open("rb") as fh:
        for chunk in iter(lambda: fh.read(1 << 20), b""):
            h.update(chunk)
    return h.hexdigest()


def main() -> None:
    data = OUT / "data"
    data.mkdir(parents=True, exist_ok=True)
    rows = []
    for rel, role in INPUTS:
        p = ROOT / rel
        if not p.exists():
            rows.append({"path": rel, "sha256": "MISSING", "size_bytes": "", "role": role})
            continue
        rows.append({"path": rel, "sha256": sha256(p), "size_bytes": p.stat().st_size,
                     "role": role})
    lock = ROOT / "runs" / ".gpu.lock"
    if lock.exists():
        rows.append({"path": "runs/.gpu.lock", "sha256": sha256(lock),
                     "size_bytes": lock.stat().st_size,
                     "role": "live GPU lock at snapshot (not touched)"})
    with (data / "input_manifest.csv").open("w", newline="", encoding="utf-8") as fh:
        w = csv.DictWriter(fh, fieldnames=["path", "sha256", "size_bytes", "role"])
        w.writeheader()
        w.writerows(rows)
    print(f"input rows {len(rows)}; missing {sum(1 for r in rows if r['sha256'] == 'MISSING')}")

    ev = []
    for p in sorted(OUT.rglob("*")):
        if not p.is_file():
            continue
        rel = p.relative_to(OUT).as_posix()
        if p.name in SKIP:
            continue
        ev.append({"path": rel, "sha256": sha256(p), "size_bytes": p.stat().st_size,
                   "kind": p.suffix.lstrip(".") or "file"})
    with (data / "evidence_manifest.csv").open("w", newline="", encoding="utf-8") as fh:
        w = csv.DictWriter(fh, fieldnames=["path", "sha256", "size_bytes", "kind"])
        w.writeheader()
        w.writerows(ev)
    print(f"evidence files {len(ev)}")


if __name__ == "__main__":
    main()
