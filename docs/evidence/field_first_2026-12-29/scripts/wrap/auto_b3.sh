#!/bin/bash
# auto_b3.sh: when the long throat's step 2 is scored as a complete speaker, take step 3 with that map, then queue: horn alone, complete speaker (full version), both scores, fine check
cd /tmp/claude-0/s/914143562866/scratchpad/work/wrap; source ../venv/bin/activate; export OPENBLAS_NUM_THREADS=2 OMP_NUM_THREADS=2
./wait_for.sh cases/b2/speaker_score_horn_eq.json; sleep 2
python sstep.py b2 b3 load=.4,wload=5,mm=1.2,rel=.04,reg=.35,zmax=1.6,all=3,wall=1.5,lead=.7,th=3.5,tv=2.2,w=2,eq=1 > log/b3_step.txt 2>&1 || exit 1
P=$(python -c "
import numpy as np; m=lambda n: np.load(n+'_wall.npy')[...,2].max(); print(round(70+m('b3')-m('long40'),2))")
./addhorn.sh b3; ./addspk.sh b3 $P 0; echo "until [ -f cases/b3/speaker_score.json ]; do sleep 1; done; python spk_eq.py b3 > log/b3_eq.txt 2>&1" >> q/jobs.txt
for k in g e f; do echo "python hdense.py b3 $k > log/b3_d$k.log 2>&1" >> q/jobs.txt; done
echo "step 3 queued, projection $P"
