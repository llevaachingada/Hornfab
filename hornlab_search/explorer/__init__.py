"""Horn Explorer: a read-only, rebuildable read model over already-solved horn observations.

Retrieval, not optimisation: nothing in this package imports a solver, mesher or ``DatasetStore``,
writes to a source artifact, or starts a job. The derived snapshot lives under ``runs/explorer/``
(gitignored) and can always be rebuilt from its sources. See
``docs/plan/HORN_EXPLORER_ADR_2026-12-01.md``.

v2 (2026-12-02): observations come from every stored design occurrence under ``runs/`` (CMA,
CMA-ME/MAE, Bayesian study packages, BO pipelines, verification and manual runs); the V11 ledger
is a score overlay; study predictions are separate proposal records.
"""

SNAPSHOT_SCHEMA = "horn_explorer_snapshot_v2"
QUERY_SCHEMA = "horn_explorer_query_v2"
#: Content identity includes the snapshot schema, the metric-digest convention and the source
#: identities; it changes when metric bytes change even if the artifact path stays the same.
METRIC_CONTENT_SCHEMA = "metric-content-sha256-v1"
SNAPSHOT_SCHEMA_VERSION = 2
