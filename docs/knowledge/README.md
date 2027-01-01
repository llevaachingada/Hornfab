# Acoustic knowledge hub

This is the canonical **navigation and applicability guidance** for acoustic, geometry,
scoring and optimization decisions. It does not replace frozen contracts or establish
that a research proposal is implemented. Read the relevant family card and its linked
research before changing a physical assumption or target.

**Never generalize acoustic formulas, heuristics, design targets or assumptions across
horn typologies without checking applicability.** Keele mouth sizing is a scoped
Bi-Radial heuristic, not a universal geometric limit. JMLC, OSSE, biradial and MEH have
different constructions and constraints. Do not silently impose constant-directivity
scoring on intentionally non-CD horns. Check the actual brief, objective version and
resolved targets; a DI slope target does not itself define sloping beamwidth targets.

For new scored v11+ campaigns, read [SIZE_POLICY.md](SIZE_POLICY.md) before authoring a brief or generator.

## Reading path

1. Choose a compact family reference below; follow its detailed dossier and corrections.
2. Consult the [source catalog](SOURCES.md), [source metadata](sources.yaml), and
   [Keele applicability claim](claims/KH-001_keele_mouth_heuristic.md).
3. Check current code/config and relevant measured evidence for an implementation decision.
   Research labels describe their original evidence, not a new verification by this cleanup.

For a question rather than a browse — "does this apply here?", "which metric is that?", "what
contradicts this?" — resolve it against the registry instead of grepping dossiers:

```
.venv\Scripts\python.exe -m hornlab_search.research literature query "<the request>"
```

That returns a packet with the required sources, the contrary evidence, the code anchors, the
`Do NOT conflate` list, and an explicit NOT-FOUND when nothing local exists. Contract and field
semantics: [RESEARCH_BASIS_SCHEMA_2026-12-01.md](RESEARCH_BASIS_SCHEMA_2026-12-01.md). A packet is
not evidence and not an authorization.

| Family | Compact reference |
|---|---|
| JMLC / Le Cleac'h / Iwata | [Family card](typologies/lecleach_iwata.md) |
| OSSE / R-OSSE / ATH | [Family card](typologies/osse_ath.md) |
| Keele / biradial | [Family card](typologies/biradial.md) |
| Conical / exponential / tractrix | [Family card](typologies/classical.md) |
| Salmon / X-shape | [Family card](typologies/salmon.md) |
| Multicell | [Family card](typologies/multicell.md) |
| Thin corrugated channels, waveshapers, Lensguide, 1P waves (not a horn type here) | [Research](../research/typologies/lensguide_1p_2026-12-30/README.md), [design method](../handoffs/waveshaper_and_plates_2026-12-30/03_DISSERTATION_FINDINGS.md), claims KH-010 and KH-060 to KH-067. Delay between horn and woofer: KH-068 |
| MEH / multiple-entry, SAWMOD, Solana, JMOD | [Family card](typologies/meh.md), skill `hornlab-meh`, claim KH-069 |
| Derived morphs / rolled and experimental forms | [Family card](typologies/experimental_morphs.md) |
| Directional sculpt, RX-style free-standing (HF throat sculpts) | [Family card](typologies/directional_sculpt_rx.md) |
| Sculpted R-OSSE (v2p and add-ons), FAV-008, Crowe-inspired | [Family card](typologies/sculpted_rosse_crowe.md) |
| favL / `osse_rollback` | [Family card](typologies/favl_canonical.md) |
| Rolled rectangle and section | [Family card](typologies/rolled.md) |
| CD backbone hybrids | [Family card](typologies/cd_backbone.md) |
| Rim beak | [Family card](typologies/rim_beak.md) |
| Waveguide round the woofer, one-surface speakers (provisional) | [Card](typologies/woofer_waveguide.md) |
| Klangfilm-Lamé | [Family card](typologies/klangfilm_lame.md) |
| Wide 80 x 50-60 horns: design rules learned from our solved horns (provisional) | [Rules](typologies/wide_horn_design_rules.md) |
| Fewer knobs, each with a measured job (provisional) | [Lean parameters](typologies/lean_parameters.md) |
| How many lines a horn needs for handles, and where the diagonal goes (provisional) | [Guide](typologies/handle_lines_guide.md) |
| Throat constriction: correct build, known wrong builds, evidence (provisional) | [Guide](typologies/throat_constriction.md) |
| Throat sculpting | [Family card](typologies/throat_sculpt.md) |
| **Method, any horn with rigid walls:** search, handles or adjoint ("send the wave back")? Decision tree, math, limits, sources | [Adjoint method](ADJOINT_METHOD.md) |

**Queueing a horn?** Slice it with `tools/horn_sections.py` and look: corners never ahead of the top, centrelines never bulging out (owner, 2026-12-17).

**Changing a shape or making a hybrid?** Read the [geometry log](GEOMETRY_LOG.md) first and add your choices and results to it.

**Not sure which card, or adding/changing a type? Start at [FAMILY_MAP.md](FAMILY_MAP.md):** every type in the code, its card, its source and the steps to follow.

Hybrid and new-law **construction contracts** (draft, 2026-11-18): [contracts/](contracts/README.md).

## Authority and history

- [Research basis](../plan/12_RESEARCH_BASIS.md): existing plan basis, preserved in place.
- [Detailed typology research](../research/typologies),
  [senior-pass guide](../research/senior_pass_2026-10-24/README.md), and
  [full docs index](../INDEX.md): historical dossiers, corrections, proposals and evidence.
  Read status/correction headers; historical guidance is not blanket current policy.
- [Imported 2026-11-16 compilation](imported/HornFab_Research_Knowledge_Base_2026-11-16.md):
  supplied synthesis preserved verbatim, including source links and uncertainty labels.
  Its proposed actions, old code references and verification statements are historical
  source material, not new implementation requirements or newly checked findings.
- [Master plan: acoustic truth, typology and optimization (2026-11-17)](../research/HORNFAB_ACOUSTIC_TRUTH_MASTER_PLAN_2026-11-17.md):
  prioritized WP0–WP6 implementation handoff (owner-supplied proposal). Distinct from the
  implemented v9 code and the still-open FABLE scoring menu; WP5/WP6 remain owner-gated.
- [Claim template](templates/claim.md) and [family template](templates/typology.md):
  optional small notes for genuinely new knowledge; link existing research rather than copy it.

## Agent workflows

Use `hornlab-acoustic-grounding` for a short applicability check. Use the existing
`hornlab-typology-research` only when its new construction/objective scope applies;
reuse existing dossiers and fetch only missing evidence. No full audit is required
for ordinary library maintenance. Claude and OpenCode use the canonical skill at
`.claude/skills/hornlab-acoustic-grounding/SKILL.md`; Codex has a thin entrypoint in
`.agents/skills/`. OpenCode fixer/designer grants include the grounding skill.
