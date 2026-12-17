Set-Location C:/Users/hunte/Hrns/hornlab-search
$env:HORNLAB_GPU_LOCK="refuse"; $env:PYTHONIOENCODING="utf-8"; $env:PYTHONPATH=(Get-Location).Path
foreach ($k in "OMP_NUM_THREADS","OPENBLAS_NUM_THREADS","MKL_NUM_THREADS","NUMEXPR_NUM_THREADS","VECLIB_MAXIMUM_THREADS") { Set-Item "env:$k" 1 }
if (Test-Path "runs/nights/pair21_20261216/summary.jsonl") { throw "Already attempted" }
Add-Type -Namespace W -Name P -MemberDefinition '[DllImport("kernel32.dll")] public static extern uint SetThreadExecutionState(uint f);'
[void][W.P]::SetThreadExecutionState([uint32]2147483649)
cmd /c ".venv\Scripts\python.exe -B docs\evidence\reference_speaker_2026-12-14\scripts\paired21.py run_campaign_night --night runs\nights\pair21_20261216.yaml >> runs\nest21_2026-12-16\pair_dispatch.log 2>&1"
