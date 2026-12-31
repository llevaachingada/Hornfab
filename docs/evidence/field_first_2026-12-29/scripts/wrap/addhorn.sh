#!/bin/bash
# addhorn.sh NAME: queue the horn alone (longest part first)
cd /tmp/claude-0/s/914143562866/scratchpad/work/wrap; n=$1; rm -f sweeps/${n}_?.npz
for k in d c a b; do echo "python hsweep2.py $n $k > log/${n}_$k.log 2>&1" >> q/jobs.txt; done
