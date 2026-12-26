#!/bin/bash
# HornFab's real browser app (scratch copy) with the test endpoints added from outside.  usage: run_link_gui.sh PORT
P=<test folder>
export JULIA_DEPOT_PATH=$P/depot_hf: PATH=$P/julia-1.12.6/bin:$PATH PYTHONPATH=$P/hf_copy PYTHONDONTWRITEBYTECODE=1 HORNLAB_BEAT_FORCE_CPU=1 HOME=$P/out/link/home; mkdir -p $HOME
cd $P/hf_copy && exec $P/hf_env/bin/python "${LINK:-$P/scripts/link_service.py}" "$1" $P/out/link/runs $P/out/link/system
