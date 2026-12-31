#!/bin/bash
# chain.sh AFTER NAME [SUB]: wait until the sweep of AFTER is finished, then solve NAME
cd /tmp/claude-0/s/914143562866/scratchpad/work/three; while pgrep -f "sweep4.py $1 " >/dev/null || ! ls ../sweeps/$1_lo.npz ../sweeps/$1_hi.npz >/dev/null 2>&1; do sleep 2; done; SUB=$3 bash sweep4.sh $2
