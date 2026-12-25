#!/bin/bash
# usage: run_reopen.sh FILE.blab OUT.png DOCKS
P=<test folder>
export JULIA_DEPOT_PATH=$P/depot: PATH=$P/julia-1.12.6/bin:$PATH PLUGIN_ROOT=$P/plugin_link BL_PLUGINS=$P/bl_checkout/geometry_providers HORNFAB_URL=http://127.0.0.1:8790 HORNFAB_PYTHON=$P/hf_env/bin/python HORNFAB_ROOT=$P/hf_copy PYTHONDONTWRITEBYTECODE=1 LIBGL_ALWAYS_SOFTWARE=1 QT_SCALE_FACTOR=${SCALE:-1}
cd $P/out && exec timeout 50 xvfb-run -a -s "-screen 0 3600x2200x24" $P/bl_env/bin/python $P/scripts/gui_reopen.py "$@"
