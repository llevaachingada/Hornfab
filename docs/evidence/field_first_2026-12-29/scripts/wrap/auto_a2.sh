#!/bin/bash
# auto_a2.sh: when the short horn's step 1 is scored as a complete speaker, take step 2 for the archive score, then queue horn alone, complete speaker (full version), both scores, fine check
cd /tmp/claude-0/s/914143562866/scratchpad/work/wrap; source ../venv/bin/activate; export OPENBLAS_NUM_THREADS=2 OMP_NUM_THREADS=2
./wait_for.sh cases/a1/speaker_score_horn_eq.json; sleep 2
python sstep.py a1 a2 mm=1.2,rel=.04,reg=.35,all=3,wall=1.5,lead=.7,tv=2.4,w=2,eq=0 > log/a2_step.txt 2>&1 || exit 1
P=$(python -c "
import numpy as np; m=lambda n: np.load(n+'_wall.npy')[...,2].max(); print(round(70+m('a2')-m('parent'),2))")
./addhorn.sh a2; ./addspk.sh a2 $P 0; echo "until [ -f cases/a2/speaker_score.json ]; do sleep 1; done; python spk_eq.py a2 > log/a2_eq.txt 2>&1" >> q/jobs.txt
for k in g e f; do echo "python hdense.py a2 $k > log/a2_d$k.log 2>&1" >> q/jobs.txt; done
echo "short horn, step 2 queued, projection $P"
