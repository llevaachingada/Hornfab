<#
Rev 6.2 S3 smoke v1c: fresh run -> snapshot -> kill at <=2 rows -> gpu-clean -> resume -> checker.

One GPU session inside this script; it refuses to start if the GPU lock is held by anyone else.
Kills only the process tree it started.

  powershell -NoProfile -ExecutionPolicy Bypass -File `
    docs\evidence\campaign_rev6_2026-12-12\queue\smoke_v1c_driver.ps1

Exit codes: 0 = smoke finished and the checker ran; 3 = GPU busy (nothing started);
            2 = a step failed; 4 = no run dir / no rows within the row timeout.
#>
param(
    [string]$RunsDir = "runs\smoke_speaker_v1c",
    [int]$Budget = 10,
    [int]$KillAfterRows = 2,
    [int]$RowTimeoutS = 1200,
    [int]$ResumeTimeoutS = 7200
)
$ErrorActionPreference = "Continue"
$repo = Split-Path (Split-Path (Split-Path (Split-Path $PSScriptRoot)))
if (-not (Test-Path (Join-Path $repo "hornlab_search"))) { "BAD REPO ROOT: $repo"; exit 2 }
Set-Location $repo
"cwd $((Get-Location).Path)"
$env:OMP_NUM_THREADS = "1"; $env:OPENBLAS_NUM_THREADS = "1"; $env:MKL_NUM_THREADS = "1"
$env:NUMEXPR_NUM_THREADS = "1"; $env:VECLIB_MAXIMUM_THREADS = "1"
$env:HORNLAB_GPU_LOCK = "refuse"; $env:HORNLAB_SPEAKER_BOX = "12in"
$py = ".venv\Scripts\python.exe"
$cfg = "docs\evidence\campaign_rev6_2026-12-12\speaker\spk_smoke_10.yaml"
$evidence = "docs\evidence\campaign_rev6_2026-12-12\speaker"
$preKill = Join-Path $evidence "pre_kill.json"

if (Test-Path runs\.gpu.lock) { "GPU BUSY: runs\.gpu.lock exists; refusing to start"; exit 3 }

$started = Get-Date
"=== smoke v1c start $(Get-Date -Format o)"
$proc = Start-Process -FilePath $py -ArgumentList @(
    "-m", "hornlab_search.cli", "search", "--config", $cfg,
    "--runs-dir", $RunsDir, "--budget", "$Budget"
) -NoNewWindow -PassThru -RedirectStandardOutput "$env:TEMP\rev6_smoke_v1c.out" -RedirectStandardError "$env:TEMP\rev6_smoke_v1c.err"
"smoke pid $($proc.Id)"

$deadline = (Get-Date).AddSeconds($RowTimeoutS)
$runDir = $null
$rows = 0
while ((Get-Date) -lt $deadline) {
    if (-not $runDir -and (Test-Path $RunsDir)) {
        $cand = Get-ChildItem $RunsDir -Directory | Sort-Object LastWriteTime -Descending | Select-Object -First 1
        if ($cand) { $runDir = $cand.FullName }
    }
    if ($runDir) {
        $nd = Join-Path $runDir "search.ndjson"
        if (Test-Path $nd) { $rows = (Get-Content $nd | Measure-Object -Line).Lines }
        if ($rows -ge $KillAfterRows) { break }
    }
    if ($proc.HasExited) { break }
    Start-Sleep -Seconds 5
}
$proc.Refresh()
if ($proc.HasExited) {
    "smoke exited before the kill point (exit $($proc.ExitCode)) after $([math]::Round(((Get-Date)-$started).TotalSeconds,1)) s; rows=$rows"
    "see $env:TEMP\rev6_smoke_v1c.err"; exit 2
}
if (-not $runDir -or $rows -lt $KillAfterRows) {
    "no run dir or fewer than $KillAfterRows rows within $RowTimeoutS s (runDir=$runDir rows=$rows)"
    if (-not $proc.HasExited) { & taskkill /PID $proc.Id /T /F | Out-Null }
    exit 4
}
"=== kill point: rows=$rows run=$runDir $(Get-Date -Format o)"

& $py (Join-Path $evidence "smoke_check.py") snapshot --run $runDir --out $preKill
"snapshot exit $LASTEXITCODE -> $preKill"
$rowsAtKill = $rows
& taskkill /PID $proc.Id /T /F | Out-Null
Start-Sleep -Seconds 5
"killed pid $($proc.Id) tree at $(Get-Date -Format o)"
"partial field files left: $((Get-ChildItem $runDir -Recurse -Filter 'fields.partial.npz' -ErrorAction SilentlyContinue | Measure-Object).Count)"
& "$py" -m hornlab_search.cli gpu-clean --lane gpu 2>&1 | Select-Object -First 3

"=== resume $(Get-Date -Format o)  expect-hit=$rowsAtKill"
$resumeStart = Get-Date
$rp = Start-Process -FilePath $py -ArgumentList @(
    "-m", "hornlab_search.cli", "search", "--resume", $runDir, "--budget", "$Budget"
) -NoNewWindow -Wait -PassThru -RedirectStandardOutput "$env:TEMP\rev6_smoke_v1c_resume.out" -RedirectStandardError "$env:TEMP\rev6_smoke_v1c_resume.err"
"resume exit $($rp.ExitCode) after $([math]::Round(((Get-Date)-$resumeStart).TotalSeconds,1)) s"
"final rows: $((Get-Content (Join-Path $runDir 'search.ndjson') | Measure-Object -Line).Lines)"

"=== checker"
& $py (Join-Path $evidence "smoke_check.py") --run $runDir --expect-hit $rowsAtKill --pre-kill $preKill 2>&1 | Select-Object -Last 40
$checkExit = $LASTEXITCODE
"checker exit $checkExit"
"total wall: $([math]::Round(((Get-Date)-$started).TotalSeconds,1)) s"
"RUNDIR=$runDir"
"ROWS_AT_KILL=$rowsAtKill"
exit 0
