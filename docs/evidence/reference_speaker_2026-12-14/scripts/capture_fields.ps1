# After full_band_batch.ps1: add the best three wrapped horns (alone) to the Acoustic fields page. One GPU job at a time.
param([int]$WaitLines = 13)
Set-Location C:/Users/hunte/Hrns/hornlab-search
$env:HORNLAB_GPU_LOCK="refuse"; $env:PYTHONIOENCODING="utf-8"; $env:PYTHONPATH=(Get-Location).Path
foreach ($k in "OMP_NUM_THREADS","OPENBLAS_NUM_THREADS","MKL_NUM_THREADS","NUMEXPR_NUM_THREADS") { Set-Item "env:$k" 1 }
$log = "runs\wrap_speakers_2026-12-17\wide_batch.log"; $end = (Get-Date).AddHours(2)
while ((Get-Date) -lt $end -and (@(Get-Content $log -ErrorAction SilentlyContinue).Count -lt $WaitLines)) { Start-Sleep 15 }
$E = Get-Content runs\wrap_speakers_2026-12-17\evals.ndjson | ForEach-Object { $_ | ConvertFrom-Json }
foreach ($i in "wrap051","wrap054","wrap052") {
  $d = ($E | Where-Object { $_.id -eq $i }).standalone; $h = Split-Path $d -Leaf; $r = Split-Path (Split-Path (Split-Path $d)) -Leaf
  cmd /c ".venv\Scripts\python.exe -m hornlab_search.gui.field_backfill --run $r --design $h --execute > runs\wrap_speakers_2026-12-17\spec\$i.field.log 2>&1"
  "$(Get-Date -Format s) $i field exit $LASTEXITCODE" | Out-File -Append -Encoding utf8 runs\wrap_speakers_2026-12-17\fields.log
}
