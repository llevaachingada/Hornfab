---
id: KH-008
short_title: The objective version is resolved from the config, never from a filename
status: supported_with_scope
kind: implementation_behavior
statement: >
  The objective version that actually scores a run is read from the resolved config and is
  validated against the supported-version tuple; a filename, folder name, or YAML key that looks
  like a version is not evidence of the version, and J values from different versions are not
  comparable.
scope:
  conditions: [any_scored_run]
  units: n/a
does_not_apply_when:
  contexts: [inferring_a_version_from_a_path, ranking_J_across_versions]
evidence:
  - relation: supports
    ref: hornlab_search/config.py
    locator: "objective_version = int(raw.get('objective',{}).get('version', 1)) and per-version parsing"
  - relation: supports
    ref: hornlab_search/objective/versions.py
    locator: SUPPORTED_OBJECTIVE_VERSIONS
    note: "the tuple is the authority; there is no version 8"
  - relation: supports
    ref: hornlab_search/search/evaluate.py
    locator: "_OBJECTIVE_SCORERS dispatch and the import-time equality check"
  - relation: supports
    ref: docs/knowledge/SCORING_REFERENCE.md
    locator: "section 1 identity rules"
review: {by: parent, on: 2026-12-01, level: not_independently_checked}
code_anchors:
  - {path: hornlab_search/config.py, symbol: "objective_version resolution"}
  - {path: hornlab_search/objective/versions.py, symbol: SUPPORTED_OBJECTIVE_VERSIONS}
  - {path: hornlab_search/search/evaluate.py, symbol: _OBJECTIVE_SCORERS}
supersedes: []
---

# KH-008: read the resolved config, not the name

This is the single most common cross-identity error. A file called `..._v9.yaml` can point at a
v7 brief; the resolved config is the truth.

## Protocol for any comparison

1. Resolve both sides (embedded brief + CLI overrides included).
2. Record version, brief, mesh and score identity.
3. Only then compare, and only inside one identity.

A raw J comparison across versions is not a comparison; it is a category error.
