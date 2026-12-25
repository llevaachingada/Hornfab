"""Ranked speaker list: grouping of solves, summaries and ranking. CPU only, synthetic store."""
import json
import math
import shutil
import subprocess
from pathlib import Path

import pytest

from hornlab_search.gui import data_speakers as S
from hornlab_search.gui.data_installed_directivity import CROSSOVERS, SCHEMA


def _case(root, folder, freqs, score=None, solved=True, **summary):
    d = root / "system_runs" / "camp" / "cases" / folder / "case"
    d.mkdir(parents=True)
    (d / "case.json").write_text(json.dumps({
        "title": "speaker_v1 abc", "design_hash": "abc", "box": "10in_28L", "status": "solved" if solved else "built",
        "physical_identity": "x", "physical_inputs": {"design": {"family": "FREEFORM"}, "numerical": {"frequencies_hz": freqs}},
        "n_frequencies": len(freqs)}))
    (d / "mesh.msh").write_text("")
    if solved:
        (d / "fields.npz").write_bytes(b"")
    if score is not None:
        (d.parent / CROSSOVERS).write_text(json.dumps({"schema": SCHEMA, "summary": {"score": score, "series": "A", **summary}, "settings": [
            {"name": "882 Hz", "ref_hz": 900, "crossing_hz": 882, "horn_hz": 900, "woofer_hz": 1000, "horn_slope": "LR2", "woofer_slope": "LR8",
             "delay_ms": 0, "horn_gain_db": 0, "polarity": 1, "loss": 1.5}]}))


def test_two_solves_of_one_speaker_are_one_row_with_the_full_range_first(tmp_path):
    _case(tmp_path, "sloop_a1", [300, 4000], score=2.0, horn_w_mm=440, h_deg=math.nan, horn_run="../evil")
    _case(tmp_path, "sloop_a1_full8k", [200, 4000, 8000], score=2.0)
    _case(tmp_path, "sloop_a2", [300, 4000], score=1.5)
    _case(tmp_path, "old", [300, 4000])
    _case(tmp_path, "sloop_a3", [300, 4000], score=1.0, solved=False)
    d = S.speakers(tmp_path)
    assert [s["name"] for s in d["speakers"]] == ["a2", "a1", "old"] and d["ranked"] == 2
    a1 = d["speakers"][1]
    assert (a1["rank"], a1["ranked_of"], a1["loss_near_900"], a1["woofer_in"]) == (2, 2, 1.5, 10)
    assert [x["full_range"] for x in a1["solves"]] == [True, False]
    assert "h_deg" not in a1 and "horn_run" not in a1
    json.dumps(d, allow_nan=False)


@pytest.mark.skipif(shutil.which("node") is None, reason="node not installed")
def test_list_filter_and_width_statistics_in_the_browser_module(tmp_path):
    src = (Path(S.__file__).parent / "static" / "speakers.js").read_text(encoding="utf8")
    body = "\n".join(line for line in src.splitlines() if not line.startswith("import "))
    (tmp_path / "m.mjs").write_text(body + """
const L = [{name:"b",score:2,solves:[{full_range:true}],woofer_in:10,loss_near_900:1},{name:"a",score:1,solves:[{}],woofer_in:12,loss_near_900:3},{name:"c",solves:[{}]}];
const n = o => filterSpeakers(L, o).map(s => s.name).join("");
const w = widthStats([1000,2000,4000,8000],[null,80,80,80],1000,8000);
console.log(JSON.stringify([n({}), n({sort:"loss"}), n({show:"full"}), n({show:"all",woofer:"12"}), n({q:"B"}), listQuery({q:"wrap 05",show:"ranked",woofer:"",sort:"width"}), listQuery({}), w.mean, w.rms, widthStats([1000,2000],[null,80],500,3000)]));
""", encoding="utf8")
    out = subprocess.run(["node", str(tmp_path / "m.mjs")], capture_output=True, text=True, timeout=60)
    assert out.returncode == 0, out.stderr
    assert json.loads(out.stdout) == ["ab", "ba", "b", "a", "b", "q=wrap+05&sort=width", "", 80, 0, None]
