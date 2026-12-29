#!/bin/bash
# addspk.sh NAME PROJECTION [0 = full version]: queue the complete speaker with maps, then its score (needs the horn alone solved)
cd /tmp/claude-0/s/914143562866/scratchpad/work/wrap; n=$1; rm -f cases/$n/part?.npz
echo "python inst.py build $n $2 > log/${n}_build.log 2>&1" >> q/jobs.txt
for k in 0 1 2 3; do echo "until [ -f cases/$n/mesh.msh ]; do sleep 1; done; RECIP=${3:-1} python inst.py solve $n $k > log/${n}_i$k.log 2>&1" >> q/jobs.txt; done
echo "until [ -f cases/$n/part0.npz -a -f cases/$n/part1.npz -a -f cases/$n/part2.npz -a -f cases/$n/part3.npz ]; do sleep 1; done; python mkcase.py $n > log/${n}_case.log 2>&1; OPENBLAS_NUM_THREADS=1 OMP_NUM_THREADS=1 NUMBA_NUM_THREADS=1 python spk.py cases/$n cases/$n/horn_alone 4 > log/${n}_score.log 2>&1" >> q/jobs.txt
