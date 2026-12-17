$ErrorActionPreference="Stop"
Set-Location C:/Users/hunte/Hrns/hornlab-search
$env:HORNLAB_GPU_LOCK="refuse"
$env:PYTHONIOENCODING="utf-8"
$env:PYTHONPATH=(Get-Location).Path
foreach ($key in "OMP_NUM_THREADS","OPENBLAS_NUM_THREADS","MKL_NUM_THREADS","NUMEXPR_NUM_THREADS","VECLIB_MAXIMUM_THREADS") { Set-Item "env:$key" 1 }
$hold="runs/variants25_2026-12-16/PAUSE"
$log="runs/nest21_2026-12-16/dispatch.log"
$marker="p3_saddle21_20261216 $PID"
$py=".venv/Scripts/python.exe"
$runner="docs/evidence/reference_speaker_2026-12-14/scripts/p3_cma21.py"
$night="runs/nights/p3_saddle21_20261216.yaml"
if (Test-Path "runs/nights/p3_saddle21_20261216/summary.jsonl") {throw "Already attempted"}
if (!(Get-Process -Id 31928 -ErrorAction SilentlyContinue)) {throw "Queue changed"}
New-Item -Path $hold -ItemType File -Value $marker -ErrorAction Stop | Out-Null
try {
    "Waiting for existing speaker job to finish $(Get-Date -Format s)" | Add-Content $log
    $deadline=(Get-Date).AddMinutes(45)
    do {
        $active=Get-CimInstance Win32_Process -Filter "Name='python.exe'" | Where-Object {$_.CommandLine -match 'speaker_loop\.py.*--one|hornlab-search.exe.* (run|search) |run_campaign_night.py|installed_case_solve.py'}
        if ((Get-Date) -gt $deadline) {throw "Previous job still active"}
        if ($active) {Start-Sleep -Seconds 8}
    } while ($active)
    if ((Get-Content $hold -Raw) -ne $marker) {throw "Pause ownership changed"}
    if (Test-Path "runs/.gpu.lock") {
        $owner=(Get-Content runs/.gpu.lock -Raw | ConvertFrom-Json).pid
        if ($owner -and (Get-Process -Id $owner -ErrorAction SilentlyContinue)) {throw "GPU still held"}
    }
    "Starting P3 $(Get-Date -Format s)" | Add-Content $log
    $ErrorActionPreference="Continue"
    & $py -B $runner run_campaign_night --night $night >> $log 2>&1
    "Night exit $LASTEXITCODE at $(Get-Date -Format s)" | Add-Content $log
} finally {
    if ((Test-Path $hold) -and (Get-Content $hold -Raw) -eq $marker) {Remove-Item -LiteralPath $hold}
    "Released P3 pause $(Get-Date -Format s)" | Add-Content $log
}

