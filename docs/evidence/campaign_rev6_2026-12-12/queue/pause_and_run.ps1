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
# <repo>\docs\evidence\<campaign>\queue -> <repo> is FOUR levels up, not three.
$repo = Split-Path (Split-Path (Split-Path (Split-Path $PSScriptRoot)))
if (-not (Test-Path (Join-Path $repo "pyproject.toml"))) {
    throw "repo root not found from $PSScriptRoot (resolved '$repo'; no pyproject.toml there)"
}
Set-Location $repo
$env:OMP_NUM_THREADS = "1"; $env:OPENBLAS_NUM_THREADS = "1"; $env:MKL_NUM_THREADS = "1"
$env:NUMEXPR_NUM_THREADS = "1"; $env:VECLIB_MAXIMUM_THREADS = "1"
$env:HORNLAB_GPU_LOCK = "refuse"
# Pin the lane: without HORNLAB_BEAT_WORKER_DIR, worker.shutdown() falls back to the historical
# all-hosts sweep, so a parity/smoke run can force-kill a host belonging to another lane (the
# queue already pins runs\lanes\gpu\workers).  2026-12-12.
$env:HORNLAB_BEAT_WORKER_DIR = Join-Path $repo "runs\lanes\gpu\workers"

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

# PS 5.1 turns a native command's stderr into a terminating ErrorRecord while
# $ErrorActionPreference is "Stop"; every python tool here writes progress to stderr, so the
# first such line used to abort the session and leave PAUSE in place (2026-12-12).  Native calls
# run under "Continue" and their exit code is what decides success; the whole body sits in
# try/finally so PAUSE is removed even when a step throws, as the header promises.
$nativeEap = "Continue"
try {
    foreach ($case in @("FAV-001__12in", "LEAD-500__12in")) {
        "=== parity $case $(Get-Date -Format o)"
        $ErrorActionPreference = $nativeEap
        & $py tools\system\speaker_solve_parity.py run --case $case 2>&1 |
            Tee-Object -FilePath "docs\evidence\campaign_rev6_2026-12-12\queue\parity\$case.v2.out"
        $rc = $LASTEXITCODE
        $ErrorActionPreference = "Stop"
        if ($rc -ne 0) { "parity $case exit $rc"; $fail = $true }
    }

    if (-not $SkipSmoke) {
        "=== smoke + kill/resume $(Get-Date -Format o)"
        $ErrorActionPreference = $nativeEap
        & powershell -NoProfile -ExecutionPolicy Bypass -File docs\evidence\campaign_rev6_2026-12-12\queue\smoke_kill_resume.ps1
        $rc = $LASTEXITCODE
        $ErrorActionPreference = "Stop"
        if ($rc -ne 0) { "smoke/kill-resume exit $rc"; $fail = $true }
    }
}
catch {
    "STEP ERROR: $($_ | Out-String)"
    $fail = $true
}
finally {
    "=== removing PAUSE $(Get-Date -Format o)"
    if (Test-Path $pausePath) { Remove-Item $pausePath -Force }
    $resumeDeadline = (Get-Date).AddMinutes(10)
    while ((Get-Date) -lt $resumeDeadline) {
        Start-Sleep -Seconds 15
        $state = (Get-Content $statePath -Raw | ConvertFrom-Json)
        if ($state.state -ne "paused") { "resumed: state=$($state.state) running=$($state.running)"; break }
    }
}
if ($fail) { exit 2 }
exit 0
