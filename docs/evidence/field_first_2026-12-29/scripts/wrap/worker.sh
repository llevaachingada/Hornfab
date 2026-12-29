#!/bin/bash
# worker.sh ID: takes jobs from q/jobs.txt, one line each, until the line "stop". Jobs run in the scratch folder with two threads.
cd /tmp/claude-0/s/914143562866/scratchpad/work/wrap; source ../venv/bin/activate; export OPENBLAS_NUM_THREADS=2 OMP_NUM_THREADS=2 NUMBA_NUM_THREADS=2
while true; do
  job=$( ( flock 9; head -n 1 q/jobs.txt; sed -i 1d q/jobs.txt ) 9> q/lock )
  if [ "$job" = "stop" ]; then exit 0; fi
  if [ -z "$job" ]; then sleep 1; continue; fi
  t=$(date +%s); bash -c "$job"; echo "$(date +%H:%M:%S) $(( $(date +%s) - t )) s | $job" >> q/done.txt
done
