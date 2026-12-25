#!/bin/bash
# usage: run_link.sh OUT RUN LIMIT_S [KNOB FRACTION]
P=<test folder>; O=$1; mkdir -p $O; PORT=8790
timeout $(( $3 + 25 )) $P/scripts/run_link_gui.sh $PORT > $O/service.log 2>&1 & S=$!
( export JULIA_DEPOT_PATH=$P/depot: PATH=$P/julia-1.12.6/bin:$PATH PLUGIN_ROOT=${PLUG:-$P/plugin_link} BL_PLUGINS=$P/bl_checkout/geometry_providers HORNFAB_URL=http://127.0.0.1:$PORT HORNFAB_PYTHON=$P/hf_env/bin/python HORNFAB_ROOT=$P/hf_copy PYTHONDONTWRITEBYTECODE=1 LIBGL_ALWAYS_SOFTWARE=1 QT_SCALE_FACTOR=${SCALE:-1}; cd $P/out && exec timeout $(( $3 + 20 )) xvfb-run -a -s "-screen 0 3600x2200x24" $P/bl_env/bin/python ${GUI:-$P/scripts/gui_link.py} $O $3 $4 $5 > $O/window.log 2>&1 ) & G=$!
cd $P/scripts && timeout $(( $3 + 20 )) node link_browser.js $PORT $2 $O $([ -n "$4" ] && echo 1 || echo 0) > $O/browser.log 2>&1; wait $G; kill $S 2>/dev/null; wait $S 2>/dev/null; for f in browser window service; do echo "--- $f"; grep -v "^\[hornlab\|^$" $O/$f.log | cut -c1-330; done
