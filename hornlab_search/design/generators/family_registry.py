"""Versioned rows-family dispatch lists (single source; 2026-11-29 owner decision "registry + replay allow-list").

Before this module the same family tuples were spelled out inline at seven dispatch sites in ``grid.py``,
``mesh/build.py`` and ``design/generated.py``. ``rows_bb_v1`` hashes the whole of ``grid.py`` into its
implementation digest, so registering ANY new family there orphaned every saved ``rows_bb_v1`` design. The lists
now live here; adding a family edits only this file (no digest covers it).

Each function returns the exact tuple its call site used before the move (membership, order, and the historical
duplicate ``rolled_terminal_family`` in the grid list are preserved verbatim), plus families registered after
the move, appended at the end. Imports stay lazy (call time) as they were at the sites, which avoids import cycles.
"""
from __future__ import annotations


def _base():
    from . import (rolled_family, rolled_cd_family, cd_backbone_family, cd_backbone_rows_family, rim_beak_family,
                   rolled_terminal_family, klangfilm_lame_family, klangfilm_lame_hv_family,
                   klangfilm_lame_hv_core_family, lecleach_swept_hv, sculpted_rosse_family)
    return (rolled_family, rolled_cd_family, cd_backbone_family, cd_backbone_rows_family, rim_beak_family,
            rolled_terminal_family, klangfilm_lame_family, klangfilm_lame_hv_family, klangfilm_lame_hv_core_family,
            lecleach_swept_hv, sculpted_rosse_family)


def _added():
    """Families registered after the 2026-11-29 move (all four site lists)."""
    from . import directional_throat_family, sculpted_rosse_throat_family, directional_throat_v2_family, fav008_roll_family, directional_throat_v3_family, directional_throat_v4_family, directional_throat_v5_family, directional_parent_family, directional_throat_v5g_family, sculpted_rosse_dir_v2_family, sculpted_rosse_dir_v2f_family, sculpted_rosse_dir_v2p_family, sculpted_rosse_dir_v2p_throat_family, sculpted_rosse_dir_v2p_midbody_family, sculpted_rosse_dir_v2p_entry_family, directional_throat_v5gd_family, directional_parent_v4_family, fav008_roll_v2_family, fav008_roll_v3_family, sculpted_rosse_dir_v2p_wall_family, keele_sweep_family, rolled_family_rect_v2, rolled_family_section_v3, rolled_family_rect_pinch_v1, fav008_roll_v4_family, record_handles_family, record_handles_lip_family, record_handles_corner_family
    return (directional_throat_family, sculpted_rosse_throat_family, directional_throat_v2_family, fav008_roll_family, directional_throat_v3_family, directional_throat_v4_family, directional_throat_v5_family, directional_parent_family, directional_throat_v5g_family, sculpted_rosse_dir_v2_family, sculpted_rosse_dir_v2f_family, sculpted_rosse_dir_v2p_family, sculpted_rosse_dir_v2p_throat_family, sculpted_rosse_dir_v2p_midbody_family, sculpted_rosse_dir_v2p_entry_family, directional_throat_v5gd_family, directional_parent_v4_family, fav008_roll_v2_family, fav008_roll_v3_family, sculpted_rosse_dir_v2p_wall_family, keele_sweep_family, rolled_family_rect_v2, rolled_family_section_v3, rolled_family_rect_pinch_v1, fav008_roll_v4_family, record_handles_family, record_handles_lip_family, record_handles_corner_family,)


def grid_families():
    """``grid.rows_grid_points`` / ``design_params`` / ``validate_grid_params`` / ``envelope_extents``."""
    from . import (rolled_family, rolled_cd_family, cd_backbone_family, cd_backbone_rows_family, rim_beak_family,
                   rolled_terminal_family, klangfilm_lame_family, klangfilm_lame_hv_family,
                   klangfilm_lame_hv_core_family, lecleach_swept_hv, sculpted_rosse_family, record_body)
    return (rolled_family, rolled_cd_family, cd_backbone_family, cd_backbone_rows_family, rim_beak_family,
            rolled_terminal_family, rolled_terminal_family, klangfilm_lame_family, klangfilm_lame_hv_family,
            klangfilm_lame_hv_core_family, lecleach_swept_hv, sculpted_rosse_family, record_body) + _added()


def mesh_build_families():
    """``mesh/build.py`` grid route."""
    from . import record_body
    return _base() + (record_body,) + _added()


def generated_space_families():
    """``design/generated.GeneratedSpace.__init__`` (search-config validation)."""
    from . import crowe_hv_area_aspect_v1, record_body
    return _base() + (crowe_hv_area_aspect_v1, record_body) + _added()


def generated_knobs_families():
    """``design/generated.GeneratedSpace.knobs_for`` (recover knobs of a saved family design)."""
    return _base() + _added()


def bo_surface_families():
    """Explicitly validated BO closed-surface capability, separate from mesh registration."""
    from . import directional_throat_v4_family
    return (directional_throat_v4_family,)
