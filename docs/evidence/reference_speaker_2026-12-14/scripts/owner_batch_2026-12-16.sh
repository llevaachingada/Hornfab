# Owner-authorised in chat 2026-12-16 00:34 ET. Strictly sequential, GPU lock respected, nothing overwritten.
cd /c/Users/hunte/Hrns/hornlab-search; export HORNLAB_GPU_LOCK=refuse PYTHONPATH=C:/Users/hunte/Hrns/hornlab-search OMP_NUM_THREADS=1 OPENBLAS_NUM_THREADS=1 MKL_NUM_THREADS=1 NUMEXPR_NUM_THREADS=1
R=docs/evidence/reference_speaker_2026-12-14; C=docs/evidence/crowex_1in_loading_2026-12-14/configs; H=.venv/Scripts/hornlab-search.exe; P=.venv/Scripts/python.exe; OUT=runs/analysis/owner_batch_2026-12-16; mkdir -p $OUT; M=$OUT/map.txt; : > $M
$H gpu-clean
for c in $R/configs/asym_x08/E1_D80.yaml $R/configs/asym_x08/D60_F3.yaml $R/configs/asym_x08/F_dav-5.yaml $C/X09_hourglass_a40.yaml $C/X09_hourglass_a30.yaml; do
  n=$(basename $c .yaml); $H run --config $c --mode screen > $OUT/$n.log 2>&1; e=$?; r=$(grep -l "name: .*$(grep -m1 '^name:' $c | cut -d' ' -f2)" $(ls -td runs/2026*/config.yaml | head -3) | head -1 | xargs dirname); h=$(ls $r/designs | head -1); echo "$n $e $r $h" | tee -a $M; done
$H gpu-clean
while read n e r h; do [ "$e" = 0 ] || continue
  $P tools/hf/hf_band_audit.py --run $r --designs $h --profile ext --epw-a 6 --epw-b 6 --runs-root runs --cache-dir cache --out $OUT/hf_$n > $OUT/hf_$n.log 2>&1; echo "hf $n exit $?"; done < $M
$H gpu-clean
for n in X09_hourglass_a40 X09_hourglass_a30; do set -- $(grep "^$n " $M); x=--no-control; [ $n = X09_hourglass_a40 ] && x=--control
  $P -B tools/analysis/oneinch_installed_pair.py --design-dir $3/designs/$4 --box 10in_28L --spacing-mm 220 --projections 70 $x --solve --authorized-by owner-chat-2026-12-16T0034 > $OUT/installed_$n.log 2>&1; echo "installed $n exit $?"; done
$H gpu-clean; date; echo BATCHDONE
