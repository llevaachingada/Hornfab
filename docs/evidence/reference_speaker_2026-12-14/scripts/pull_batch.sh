# Owner chat 2026-12-16 00:57 ET ("12-inch solves as well", pull-up horns). Waits for the running batch, then strictly sequential.
cd /c/Users/hunte/Hrns/hornlab-search; export HORNLAB_GPU_LOCK=refuse PYTHONPATH=C:/Users/hunte/Hrns/hornlab-search OMP_NUM_THREADS=1 OPENBLAS_NUM_THREADS=1 MKL_NUM_THREADS=1 NUMEXPR_NUM_THREADS=1
R=docs/evidence/reference_speaker_2026-12-14; L=$R/data/xo220/pull_batch.log; echo "start $(date) pid $$" > $L
until grep -q HFDONE $R/data/xo220/owner_batch.log; do sleep 10; done
.venv/Scripts/hornlab-search.exe gpu-clean >> $L 2>&1
.venv/Scripts/python.exe -B $R/scripts/pull_cases.py --solve >> $L 2>&1; echo "INSTALLED_DONE $(date)" >> $L
.venv/Scripts/hornlab-search.exe gpu-clean >> $L 2>&1
for d in runs/pull_*; do n=$(basename $d); h=$(ls $d/designs | head -1); [ -f $d/designs/$h/response.npz ] && continue
  .venv/Scripts/hornlab-search.exe run --config $d/config.yaml --mode screen > $d/standalone.log 2>&1; e=$?
  r=$(ls -td runs/2026*/designs/$h 2>/dev/null | head -1); [ -n "$r" ] && cp $r/response.npz $r/metrics.json $d/designs/$h/ ; echo "standalone $n exit $e from $r" >> $L; done
.venv/Scripts/hornlab-search.exe gpu-clean >> $L 2>&1; echo "PULLDONE $(date)" >> $L
