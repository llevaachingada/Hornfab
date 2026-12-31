#!/bin/bash
# horn.sh NAME: horn alone, four parts in two balanced lanes
cd /tmp/claude-0/s/914143562866/scratchpad/work/wrap; source ../venv/bin/activate; export OPENBLAS_NUM_THREADS=2 OMP_NUM_THREADS=2 NUMBA_NUM_THREADS=2; n=$1; rm -f sweeps/${n}_?.npz
( for k in a c; do python hsweep2.py $n $k > log/${n}_$k.log 2>&1; done ) & ( for k in d b; do python hsweep2.py $n $k > log/${n}_$k.log 2>&1; done ) & wait
grep -h "total\|Error\|error" log/${n}_[abcd].log; python hmodel.py $n 2>&1 | grep -v "^$"
