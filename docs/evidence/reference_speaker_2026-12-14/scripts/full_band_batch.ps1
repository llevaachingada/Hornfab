param([string]$Ids = "wrap051,wrap054,wrap052,wrap061,wrap027")
Set-Location C:/Users/hunte/Hrns/hornlab-search
$env:HORNLAB_GPU_LOCK="refuse"; $env:PYTHONIOENCODING="utf-8"; $env:PYTHONPATH=(Get-Location).Path
foreach ($k in "OMP_NUM_THREADS","OPENBLAS_NUM_THREADS","MKL_NUM_THREADS","NUMEXPR_NUM_THREADS") { Set-Item "env:$k" 1 }
Add-Type -Namespace W -Name P -MemberDefinition '[DllImport("kernel32.dll")] public static extern uint SetThreadExecutionState(uint f);'
[void][W.P]::SetThreadExecutionState([uint32]2147483649)
foreach ($i in $Ids.Split(",")) {
  cmd /c ".venv\Scripts\python.exe -B docs\evidence\reference_speaker_2026-12-14\scripts\full_band.py $i > runs\wrap_speakers_2026-12-17\spec\$i.wide.log 2>&1"
  "$(Get-Date -Format s) $i exit $LASTEXITCODE" | Out-File -Append -Encoding utf8 runs\wrap_speakers_2026-12-17\wide_batch.log
}
