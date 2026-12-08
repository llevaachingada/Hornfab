"""Agent C (DI3a) GUI contract test: the Explorer's Improve/History render functions.

The node harness drives the real ``explorer.js`` against the frozen contract examples in
``tests/data/di/contract_examples/`` and checks the fixed wording, the capability gating of every
control, the URL plumbing and that nothing reaches a job endpoint. This module runs it exactly the
way ``tests/test_gui_hw_lifecycle.py`` runs its harness, and adds a source-level check that every
new UI-only URL name is in ``FIELDS`` (so ``viewExplorer`` never drops it at entry).
"""

from pathlib import Path
import re
import shutil
import subprocess

import pytest

ROOT = Path(__file__).resolve().parents[1]
HARNESS = Path(__file__).with_name("explorer_improve.mjs")
EXPLORER = ROOT / "hornlab_search" / "gui" / "static" / "explorer.js"

# The UI-only names of 05_AGENT_C_GUI_BRIEF.md section 2, restated here independently of the
# JavaScript constant so that dropping a name from both places still fails.
UI_ONLY_NAMES = (
    "tab", "goal", "inv", "pr",
    "g_band_lo", "g_band_hi", "g_h_lo", "g_h_hi", "g_v_lo", "g_v_hi",
    "g_max_gap_oct", "g_width_basis", "g_load_threshold", "g_di_slope", "g_di_slope_tol",
)


def _js_array(name: str) -> list[str]:
    source = EXPLORER.read_text(encoding="utf-8")
    match = re.search(rf"const {name} = \[(.*?)\];", source, re.S)
    assert match is not None, f"explorer.js must declare {name}"
    return re.findall(r'"([^"]+)"', match.group(1))


def test_explorer_improve_render_dom_stub():
    """Every Improve/History render function uses the fixed wording, gates each control on the
    capabilities payload and the item's `actions` flags, renders negative precedents and every plan
    arm, keeps the UI-only names out of serverQuery and out of hornHref, and never starts a job."""
    node = shutil.which("node")
    if node is None:
        pytest.skip("node is not available; run `node tests/explorer_improve.mjs` where it is")
    result = subprocess.run(
        [node, str(HARNESS)],
        capture_output=True, text=True, timeout=180, cwd=str(ROOT),
    )
    assert result.returncode == 0, result.stdout + result.stderr
    assert "explorer improve GUI ok" in result.stdout


def test_explorer_improve_ui_names_are_in_fields():
    """Every UI-only URL name survives viewExplorer's FIELDS whitelist, and the stripper list and
    FIELDS agree (a name in one but not the other is a silent navigation bug)."""
    fields = _js_array("FIELDS")
    ui_fields = _js_array("DI_UI_FIELDS")
    for name in UI_ONLY_NAMES:
        assert name in fields, f"FIELDS must carry the UI-only name {name!r}"
        assert name in ui_fields, f"DI_UI_FIELDS must strip the UI-only name {name!r}"
    assert set(ui_fields) <= set(fields), (
        "every name serverQuery strips must also be in FIELDS: "
        f"{sorted(set(ui_fields) - set(fields))}"
    )
    # The render functions the brief names must be exported, not merely defined.
    source = EXPLORER.read_text(encoding="utf-8")
    di_source = EXPLORER.with_name("explorer_di.js").read_text(encoding="utf-8")
    assert 'export * from "./explorer_di.js"' in source
    for name in ("diTabsHtml", "goalBarHtml", "goalFormHtml", "summaryHtml", "findingHtml",
                 "hypothesesHtml", "evidenceChipHtml", "diCurveSvg", "numbersTableHtml",
                 "investigationHtml", "investigationsHtml", "omittedHtml", "precedentsHtml",
                 "geometryDiffHtml", "planHtml", "historyHtml", "statusPill", "serverQuery",
                 "hornHref"):
        owner = source if name in {"serverQuery", "hornHref"} else di_source
        assert re.search(rf"export function {name}\(", owner), f"module must export {name}()"


def test_results_detail_does_not_mount_horn_page_controller():
    """The quick results detail has no horn-page tab host or DI observation context."""
    source = EXPLORER.read_text(encoding="utf-8")
    quick_detail = source.split("    const open = async key => {", 1)[1].split(
        "\n    };\n    for (const tr of right.querySelectorAll", 1
    )[0]
    assert "mountDI(" not in quick_detail
    assert "load3d(host," in quick_detail
