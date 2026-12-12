<#
Rev 6.2 protocol §3.A.3: wait for the armed pause, then run one GPU session inside it.

Order inside the pause (S's GPU_REQUEST v2 + SMOKE v2):
  1. parity FAV-001__12in   (fresh process, ~5-6 min)
  2. parity LEAD-500__12in  (fresh process, ~5-6 min)
  3. smoke + one kill/resume (smoke_kill_resume.ps1, ~20-40 min)
  4. remove only the night's PAUSE file and confirm the queue resumed

Exit codes: 0 = all steps done and the queue resumed; 2 = a step failed (PAUSE is still removed so
the queue never stays parked); 4 = the pause never arrived within -WaitMinutes.
#>
param(
    [string]$Night = "rev6_queue1b_2026-12-12",
    [int]$WaitMinutes = 120,
    [switch]$SkipSmoke
)
$ErrorActionPreference = "Stop"
Set-Location (Split-Path (Split-Path (Split-Path $PSScriptRoot)))
$env:OMP_NUM_THREADS = "1"; $env:OPENBLAS_NUM_THREADS = "1"; $env:MKL_NUM_THREADS = "1"
$env:NUMEXPR_NUM_THREADS = "1"; $env:VECLIB_MAXIMUM_THREADS = "1"
$env:HORNLAB_GPU_LOCK = "refuse"

$nightDir = "runs\nights\$Night"
$statePath = Join-Path $nightDir "queue_state.json"
$pausePath = Join-Path $nightDir "PAUSE"
$deadline = (Get-Date).AddMinutes($WaitMinutes)
"=== waiting for the pause boundary $(Get-Date -Format o)"
while ((Get-Date) -lt $deadline) {
    $state = $null
    if (Test-Path $statePath) { $state = (Get-Content $statePath -Raw | ConvertFrom-Json).state }
    if ($state -eq "paused" -and -not (Test-Path runs\.gpu.lock)) {
        "paused and GPU lock free at $(Get-Date -Format o)"
        break
    }
    Start-Sleep -Seconds 30
}
if (-not ((Test-Path $statePath) -and ((Get-Content $statePath -Raw | ConvertFrom-Json).state -eq "paused"))) {
    "TIMEOUT: no pause within $WaitMinutes min (state=$(if (Test-Path $statePath) { (Get-Content $statePath -Raw | ConvertFrom-Json).state } else { 'absent' })); leaving the queue alone"
    exit 4
}

$fail = $false
$py = ".venv\Scripts\python.exe"

foreach ($case in @("FAV-001__12in", "LEAD-500__12in")) {
    "=== parity $case $(Get-Date -Format o)"
    & $py tools\system\speaker_solve_parity.py run --case $case 2>&1 |
        Tee-Object -FilePath "docs\evidence\campaign_rev6_2026-12-12\queue\parity\$case.v2.out"
    if ($LASTEXITCODE -ne 0) { "parity $case exit $LASTEXITCODE"; $fail = $true }
}

if (-not $SkipSmoke) {
    "=== smoke + kill/resume $(Get-Date -Format o)"
    & powershell -NoProfile -ExecutionPolicy Bypass -File docs\evidence\campaign_rev6_2026-12-12\queue\smoke_kill_resume.ps1
    if ($LASTEXITCODE -ne 0) { "smoke/kill-resume exit $LASTEXITCODE"; $fail = $true }
}

"=== removing PAUSE $(Get-Date -Format o)"
if (Test-Path $pausePath) { Remove-Item $pausePath -Force }
$resumeDeadline = (Get-Date).AddMinutes(10)
while ((Get-Date) -lt $resumeDeadline) {
    Start-Sleep -Seconds 15
    $state = (Get-Content $statePath -Raw | ConvertFrom-Json)
    if ($state.state -ne "paused") { "resumed: state=$($state.state) running=$($state.running)"; break }
}
if ($fail) { exit 2 }
exit 0
