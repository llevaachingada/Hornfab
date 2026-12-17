"""Search knobs for the NATIVE pinch (directional_parent_v1: BLD-type R-OSSE, signed H start angle + H flare delay), registered in this process only.
The pinch is part of the meridian law itself: the side walls turn inward right after the driver and recover by the same formula; nothing is added to or returned to a finished horn. V never turns inward (rule D-1 stays enforced by the generator).
Knobs (36 mm units): g_dp_amp pinch strength deg (side-wall start angle = a0 - amp), g_dp_a0 base start angle, g_dp_delay_h / _v flare delay mm, g_dp_recover mm, g_dp_a_h / _d / _v wall angles, g_dp_k, g_dp_q, g_dp_rx / _ry mouth half-sizes, g_dp_ridge deg (side-wall centre opens slower than its neighbours, so the ridge runs out to the mouth), g_dp_corner deg (corner walls open faster, so corners sweep back). Both act through the smooth even cos(2k psi) anchor law: no crease on the symmetry planes."""
import copy; from hornlab_search.design.generators import directional_parent_family as D
K = ("g_dp_amp", "g_dp_a0", "g_dp_delay_h", "g_dp_delay_v", "g_dp_recover", "g_dp_a_h", "g_dp_a_d", "g_dp_a_v", "g_dp_k", "g_dp_q", "g_dp_rx", "g_dp_ry", "g_dp_ridge", "g_dp_corner")
_model, _valid, _search = D.continuous_model, D.validate_grid_params, D.validate_search_config
def spec_of(p, k):
    s = copy.deepcopy(p); L = s["laws"]; g = lambda n: float(k["g_dp_"+n]); h, d, v = g("a_h"), g("a_d"), g("a_v"); c = g("corner"); L["a"]["anchors"] = [h-g("ridge"), h+.37*(d-h)+.8*c, d+c, d+.63*(v-d)+.35*c, v]; L["a0"]["anchors"] = [g("a0")]*5; L["a0"]["pinch"]["amp"] = g("amp"); L["k"], L["q"] = g("k"), g("q"); L["R"]["superellipse"].update(a=g("rx"), b=g("ry")); s["slot"].update(depth_h_mm=g("delay_h"), depth_v_mm=g("delay_v"), recover_mm=g("recover")); return s
def knobs_of(s): L = s["laws"]; a = L["a"]["anchors"]; e = L["R"]["superellipse"]; return dict(zip(K, (L["a0"]["pinch"]["amp"], L["a0"]["anchors"][0], s["slot"]["depth_h_mm"], s["slot"]["depth_v_mm"], s["slot"]["recover_mm"], a[0], a[2], a[4], L["k"], L["q"], e["a"], e["b"], 0., 0.)))
def plain(b):
    if not b.get("knobs"): return b
    b = copy.deepcopy(b); b["rows"]["parent_spec"] = spec_of(b["rows"]["parent_spec"], b["knobs"]); b["knobs"] = {}; return b
D.continuous_model = lambda block, brief: _model(plain(block), brief)
_build = D.build; D.build = lambda block, brief: _build(plain(block), brief)
def valid(block):
    k = block.get("knobs") or {}
    if k and set(k) != set(K): raise D.GeneratorError("native pinch needs the exact knob set")
    _valid(dict(block, knobs={}))
D.validate_grid_params = valid
def search(spec, seed, bounds, brief):
    if not seed: return _search(spec, seed, bounds, brief)
    if set(seed) != set(K) or set(bounds) != set(K): raise D.GeneratorError("native pinch needs the exact seed and bounds")
    D.build({**spec, "knobs": seed}, brief)
D.validate_search_config = search
