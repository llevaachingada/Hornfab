"""Every registered horn family must be findable in the knowledge library (CPU only)."""
import json
import re
from pathlib import Path

from hornlab_search.design.generators import family_registry, grid

ROOT = Path(__file__).resolve().parents[1]
KNOWLEDGE = ROOT / "docs" / "knowledge"
ROUTES = ("grid_families", "mesh_build_families", "generated_space_families", "generated_knobs_families")


def _registered_kinds():
    kinds = set()
    for route in ROUTES:
        for module in getattr(family_registry, route)():
            kinds.update(getattr(module, "KINDS", ()) or ())
            kinds.update(k for k in (getattr(module, "KIND", None),) if k)
    return kinds


def _map():
    return (KNOWLEDGE / "FAMILY_MAP.md").read_text(encoding="utf-8")


def test_every_registered_family_has_a_map_row():
    text = _map()
    missing = sorted(k for k in _registered_kinds() | set(grid.ROWS_TYPES) if f"`{k}`" not in text)
    assert not missing, f"add a row (card + source) to docs/knowledge/FAMILY_MAP.md for: {missing}"


def test_every_card_is_reachable_and_map_links_resolve():
    reachable = _map() + (KNOWLEDGE / "README.md").read_text(encoding="utf-8")
    assert not [p.name for p in (KNOWLEDGE / "typologies").glob("*.md") if f"typologies/{p.name}" not in reachable]
    links = re.findall(r"\]\(([^)#\s]+)", _map())
    assert not [link for link in links if not (KNOWLEDGE / link).exists()]


def test_geometry_agents_carry_the_grounding_skills():
    need = {"hornlab-acoustic-grounding", "hornlab-generator-family", "hornlab-shape-check"}
    config = json.loads((ROOT / ".opencode" / "oh-my-opencode-slim.json").read_text(encoding="utf-8"))
    for agent in ("orchestrator", "fixer", "horn-geometry", "horn-verifier"):
        assert need <= set(config["agents"][agent]["skills"]), agent
    for agent in ("horn-geometry", "horn-verifier"):
        text = (ROOT / ".claude" / "agents" / f"{agent}.md").read_text(encoding="utf-8")
        assert all(skill in text for skill in need), agent
