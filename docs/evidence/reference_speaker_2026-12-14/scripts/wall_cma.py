"""hornlab-search with the directional_wall_v1 wall law and the handoff scores registered (this process only). Usage: wall_cma.py <hornlab-search arguments>   |   wall_cma.py check <config> ...  (CPU: geometry + mesh)"""
import sys; from pathlib import Path; sys.path.insert(0, str(Path(__file__).resolve().parent)); import handoff_cma, wall_law_family as WL, proven_family as PF; WL.register(); PF.register()
if __name__ == "__main__":
    if sys.argv[1] == "check":
        import runpy; sys.path.insert(0, str(handoff_cma.ROOT)); sys.argv = [str(handoff_cma.ROOT/"tools/shape_check.py")]+sys.argv[2:]; runpy.run_path(sys.argv[0], run_name="__main__")
    else: from hornlab_search.cli import main; sys.exit(main(sys.argv[1:]))
