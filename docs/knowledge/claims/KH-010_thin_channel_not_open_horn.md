---
id: KH-010
short_title: A thin-channel or phase-plug model is not a general open-horn law
status: supported_with_scope
kind: physical_principle
statement: >
  A short lossless channel model (phase plug, ESP-style thin domain, corrugated lens) describes a
  confined-domain path-length problem; its metrics and thresholds do not transfer to an open horn
  wall, and an open horn's wall corrugation is not the same object as an internal channel.
scope:
  sources: [SRC-GP-GB2588142A, SRC-GP-US11626098B2]
  mounting: [internal_to_driver_or_lens]
  conditions: [confined_channel, stated_clearance, stated_reference_plane]
does_not_apply_when:
  contexts: [applying_a_thin_domain_metric_to_an_open_horn, equating_a_phase_plug_with_a_horn_wall_feature, attributing_a_patent_construction_to_this_repo]
evidence:
  - relation: supports
    ref: hornlab_search/driver/compression.py
    locator: "short lossless channels / phase_plug_model"
  - relation: supports
    ref: hornlab_search/driver/coupling.py
    locator: phase_plug_model
  - relation: qualifies
    ref: hornlab_search/design/generators/grid.py
    locator: "corrugated-horn mouth-ripple note: no published audio mouth-ripple construction exists"
  - relation: qualifies
    ref: docs/knowledge/research_routes.yaml
    locator: "route thin_channel_esp, coverage: partial"
  - relation: supports
    ref: docs/evidence/lensguide_checks_2026-12-30/README.md
    locator: "checks 10 and 11"
    note: "[calculated against stored solves] two thin-channel style metrics tried on open horns, neither ranks them (KH-063)"
review: {by: parent, on: 2026-12-01, level: not_independently_checked}
code_anchors:
  - {path: hornlab_search/driver/compression.py, symbol: phase_plug_model}
  - {path: hornlab_search/driver/coupling.py, symbol: phase_plug_model}
supersedes: []
---

# KH-010: state the domain before quoting the metric

Three distinct objects get collapsed in discussion:

1. an internal driver channel (phase plug / annular path) — confined, short, lossless-assumed;
2. a thin corrugated acoustic lens — confined but extended;
3. an open horn wall with a ridge, ripple or corrugation — radiating.

Mode cut-on in (1) is not a directive result for (3). Geometry source and excitation must be
named separately, and a stated clearance and reference plane are prerequisites, not details.

## Limit

This claim records a category boundary, not a patent finding.

**Updated 2026-12-30:** the patent text has now been read in full. Its construction, numbers and limits are in the
[Lensguide dossier](../../research/typologies/lensguide_1p_2026-12-30/README.md), with locators. The drawings are still not stored
here. The boundary above held up when it was tested ([KH-063](KH-063_cheap_launch_metrics_do_not_rank_open_horns.md)).
