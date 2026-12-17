Set-Location C:\Users\hunte\Hrns\hornlab-search
$env:HORNLAB_GPU_LOCK='refuse'; $env:PYTHONPATH='C:/Users/hunte/Hrns/hornlab-search'; $env:PYTHONIOENCODING='utf-8'
foreach ($v in 'OMP_NUM_THREADS','OPENBLAS_NUM_THREADS','MKL_NUM_THREADS','NUMEXPR_NUM_THREADS') { Set-Item "env:$v" 1 }
cmd /c ".venv\Scripts\python.exe -B docs\evidence\reference_speaker_2026-12-14\scripts\wall_night.py >> runs\wall_law_2026-12-16\loop.log 2>&1"
Remove-Item -ErrorAction SilentlyContinue runs\variants25_2026-12-16\PAUSE
