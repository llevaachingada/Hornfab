#!/bin/bash
# spk.sh NAME [PROJECTION]: complete speaker with maps (needs sweeps of the horn alone), then the project's own speaker score
cd /tmp/claude-0/s/914143562866/scratchpad/work/wrap; source ../venv/bin/activate; export OPENBLAS_NUM_THREADS=2 OMP_NUM_THREADS=2 NUMBA_NUM_THREADS=2; n=$1; rm -f cases/$n/part?.npz; python inst.py build $n $2 > log/${n}_build.log 2>&1
( for k in 0 1; do python inst.py solve $n $k > log/${n}_i$k.log 2>&1; done ) & ( for k in 2 3; do python inst.py solve $n $k > log/${n}_i$k.log 2>&1; done ) & wait
python mkcase.py $n > log/${n}_case.log 2>&1; OPENBLAS_NUM_THREADS=1 OMP_NUM_THREADS=1 NUMBA_NUM_THREADS=1 python spk.py cases/$n cases/$n/horn_alone 4 > log/${n}_score.log 2>&1
grep -h "total\|Error\|error" log/${n}_i?.log log/${n}_build.log log/${n}_case.log; grep -E '"J"|"L833"|"L882"|"L980"|"pen"' log/${n}_score.log
