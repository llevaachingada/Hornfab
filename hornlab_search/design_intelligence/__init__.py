"""HornLab Design Intelligence (DI): diagnosis, evidence, memory and planning for the Explorer.

A thin pure-Python layer between the Explorer snapshot and the existing geometry, metrics,
research and Launchpad code. Given one pinned horn (``generation`` + ``key``) and an explicit
goal (the run's own historical brief, the user's Explorer filters, or typed requirements), it
diagnoses target-relative symptoms from stored arrays only, attaches candidate mechanisms as
labelled hypotheses, finds precedents in a generation-pinned companion index, ranks concrete
investigations by an explicit lexicographic key, and drafts reproducible digest-pinned
experiment plans that it never launches.

Read-only guarantees: HTTP GETs never build, train, mesh, write a config or start a job; the
companion index is written only by the explicit ``build-index`` CLI; no GPU, solver, mesher,
gmsh or BEM import anywhere on the HTTP path. Contracts are frozen in
``docs/plan/design_intelligence_2026-12-02/01_ARCHITECTURE_AND_CONTRACTS.md`` sections 3-4.
"""
