Set-Location C:\Users\hunte\Hrns\hornlab-search
$env:HORNLAB_GPU_LOCK='refuse'; $env:PYTHONPATH='C:/Users/hunte/Hrns/hornlab-search'; $env:PYTHONIOENCODING='utf-8'
foreach ($v in 'OMP_NUM_THREADS','OPENBLAS_NUM_THREADS','MKL_NUM_THREADS','NUMEXPR_NUM_THREADS') { Set-Item "env:$v" 1 }
New-Item -ItemType Directory -Force runs\speaker_loop_2026-12-16 | Out-Null
# Restart the loop if it ever exits before its deadline (crash); STOP or the deadline ends it.
while ($true) {
  & .venv\Scripts\python.exe -B docs\evidence\reference_speaker_2026-12-14\scripts\speaker_loop.py 48 *>> runs\speaker_loop_2026-12-16\loop.log
  $d = Get-Content runs\speaker_loop_2026-12-16\deadline.txt -ErrorAction SilentlyContinue
  if ((Test-Path runs\speaker_loop_2026-12-16\STOP) -or ($d -and ([DateTimeOffset]::UtcNow.ToUnixTimeSeconds() -gt [double]$d))) { break }
  Start-Sleep 30
}
