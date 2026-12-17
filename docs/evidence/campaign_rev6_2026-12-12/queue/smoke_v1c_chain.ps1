<#
Rev 6.2 S3 smoke v1c chain: wait for every other GPU user (the foreign hf_band_audit research job,
the rev6c campaign runner and its search, the lock), run the smoke driver, add the fresh-dir replay
proof, then the checker.

SUPERSEDED for the clean rerun by the night job runs/nights/rev6_s3_smoke_2026-12-13.yaml, because
the v1c replay ran beside rev6c's live g4 search: this script waited only for hf_band_audit and the
lock file, both of which were clear while the campaign runner was between jobs, so the replay
started inside rev6c's g4 window. The in-loop speaker solve then hit rev6c's repo lock
(GpuBusyError), the row was scored as a design (J=1000, speaker_invalid), and the replay stopped
with strict_uneligible_seed. Root cause and fix:
docs/evidence/campaign_rev6_2026-12-12/speaker/S3_REPLAY_ROOT_CAUSE_2026-12-13.md

This script is kept hardened for manual/interactive use. It now:
  (a) refuses to start unless no `run_campaign_night`, no other `hornlab-search ... search` process
      and no `runs\.gpu.lock` exist (it waits for all three, then re-checks once before starting);
  (b) never removes a PAUSE file it did not create (it never creates one);
  (c) treats a GpuBusyError / installed_solve_failed row in the replay as an infrastructure abort
      (exit 4) and does not run the checker on a contaminated run.

Never kills another process, never deletes runs\.gpu.lock.

  powershell -NoProfile -ExecutionPolicy Bypass -File `
    docs\evidence\campaign_rev6_2026-12-12\queue\smoke_v1c_chain.ps1

Exit: 0 = smoke ran (checker verdict printed), 1 = timed out waiting, 2 = smoke step failed,
      4 = a run was contaminated by a GPU-lock/infrastructure failure.
#>
param(
    [int]$WaitMinutes = 240,
    [int]$Budget = 10
)
$ErrorActionPreference = "Continue"
$repo = Split-Path (Split-Path (Split-Path (Split-Path $PSScriptRoot)))
if (-not (Test-Path (Join-Path $repo "hornlab_search"))) { "BAD REPO ROOT: $repo"; exit 2 }
Set-Location $repo
$queue = Join-Path $repo "docs\evidence\campaign_rev6_2026-12-12\queue"
$evidence = Join-Path $repo "docs\evidence\campaign_rev6_2026-12-12\speaker"
$py = ".venv\Scripts\python.exe"
$cfg = "docs\evidence\campaign_rev6_2026-12-12\speaker\spk_smoke_10.yaml"
$log = Join-Path $env:TEMP "rev6_smoke_v1c_chain.log"
# (b) this script never parks or releases the rev6c queue: it neither sets nor removes a PAUSE file.

function Get-GpuUsers {
    # Every process that can own the GPU: the foreign research job, the campaign runner, any
    # solving search. Token-matched so `hornlab-search gui` / the repo path never match.
    $procs = @(Get-CimInstance Win32_Process -ErrorAction SilentlyContinue)
    $ours = @($procs | Where-Object { $_.ProcessId -eq $PID })
    $hf = @($procs | Where-Object {
        $_.ProcessId -ne $PID -and $_.CommandLine -and
        ($_.CommandLine -match 'hf_band_audit|run_with_memwatch')
    })
    $runner = @($procs | Where-Object {
        $_.ProcessId -ne $PID -and $_.CommandLine -and
        ($_.CommandLine -match 'run_campaign_night')
    })
    $solving = @($procs | Where-Object {
        $_.ProcessId -ne $PID -and $_.CommandLine -and
        ($_.CommandLine -match 'hornlab_search\.cli"?\s+search|hornlab-search(\.exe)?\s+search')
    })
    return [pscustomobject]@{ hf = $hf; runner = $runner; solving = $solving }
}

function Test-InfrastructureFailure {
    # (c) A GpuBusyError / installed_solve_failed row is an infrastructure abort, not a design.
    param([string]$RunDir)
    if (-not $RunDir) { return $null }
    $runJson = Join-Path $RunDir "run.json"
    $ndjson = Join-Path $RunDir "search.ndjson"
    $hits = @()
    if (Test-Path $ndjson) {
        foreach ($line in Get-Content $ndjson) {
            if ($line -match 'GpuBusyError|GPU busy|installed_solve_failed|score_failed') {
                $hits += "row: " + $line.Substring(0, [Math]::Min(300, $line.Length))
            }
        }
    }
    if (Test-Path $runJson) {
        $meta = Get-Content $runJson -Raw | ConvertFrom-Json
        if ($meta.stop_reason -match 'strict_infrastructure|strict_metric_error|strict_unknown_error') {
            $hits += "run.json stop_reason=$($meta.stop_reason)"
        }
    }
    if ($hits.Count -gt 0) { return $hits }
    return $null
}

"=== chain start $(Get-Date -Format o) ===" | Tee-Object -FilePath $log
$deadline = (Get-Date).AddMinutes($WaitMinutes)
$users = $null
while ((Get-Date) -lt $deadline) {
    $users = Get-GpuUsers
    $lock = Test-Path runs\.gpu.lock
    if ($users.hf.Count -eq 0 -and $users.runner.Count -eq 0 -and $users.solving.Count -eq 0 -and -not $lock) {
        "GPU FREE $(Get-Date -Format o)" | Tee-Object -FilePath $log -Append
        break
    }
    "waiting: hf=$($users.hf.Count) runner=$($users.runner.Count) search=$($users.solving.Count) lock=$lock" |
        Tee-Object -FilePath $log -Append
    Start-Sleep -Seconds 60
}
# (a) re-check once, immediately before any work: a process that appeared during the sleep ends the wait.
$users = Get-GpuUsers
if ($users.hf.Count -gt 0 -or $users.runner.Count -gt 0 -or $users.solving.Count -gt 0 -or
    (Test-Path runs\.gpu.lock)) {
    $busy = "TIMEOUT/BUSY after $WaitMinutes min; hf=$($users.hf.Count) " +
            "runner=$($users.runner.Count) search=$($users.solving.Count) " +
            "lock=$(Test-Path runs\.gpu.lock)"
    $busy | Tee-Object -FilePath $log -Append
    $users.runner | ForEach-Object { "  runner pid $($_.ProcessId): $($_.CommandLine)" } |
        Tee-Object -FilePath $log -Append
    $users.solving | ForEach-Object { "  search pid $($_.ProcessId): $($_.CommandLine)" } |
        Tee-Object -FilePath $log -Append
    exit 1
}

"=== smoke driver $(Get-Date -Format o)" | Tee-Object -FilePath $log -Append
$driverOut = Join-Path $env:TEMP "rev6_smoke_v1c_driver.out"
& powershell -NoProfile -ExecutionPolicy Bypass -File (Join-Path $queue "smoke_v1c_driver.ps1") 2>&1 |
    Tee-Object -FilePath $driverOut
$driverExit = $LASTEXITCODE
"driver exit $driverExit" | Tee-Object -FilePath $log -Append
Get-Content $driverOut | Tee-Object -FilePath $log -Append

$runLine = (Get-Content $driverOut | Select-String -Pattern '^RUNDIR=' | Select-Object -Last 1)
$killLine = (Get-Content $driverOut | Select-String -Pattern '^ROWS_AT_KILL=' | Select-Object -Last 1)
if (-not $runLine) { "no RUNDIR in driver output; stopping" | Tee-Object -FilePath $log -Append; exit 2 }
$runDir = $runLine.Line.Substring("RUNDIR=".Length)
$rowsAtKill = if ($killLine) { $killLine.Line.Substring("ROWS_AT_KILL=".Length) } else { "0" }
"main run dir: $runDir (rows at kill $rowsAtKill)" | Tee-Object -FilePath $log -Append

$mainProblems = Test-InfrastructureFailure $runDir
if ($mainProblems) {
    "INFRASTRUCTURE ABORT: the main run is contaminated; the replay would prove nothing" |
        Tee-Object -FilePath $log -Append
    $mainProblems | ForEach-Object { "  $_" } | Tee-Object -FilePath $log -Append
    exit 4
}

# fresh-dir replay of the same config and seed: every design must come back as a cache hit
$replayDir = "runs\smoke_speaker_v1c_replay"
"=== replay $(Get-Date -Format o)" | Tee-Object -FilePath $log -Append
$env:OMP_NUM_THREADS = "1"; $env:OPENBLAS_NUM_THREADS = "1"; $env:MKL_NUM_THREADS = "1"
$env:NUMEXPR_NUM_THREADS = "1"; $env:VECLIB_MAXIMUM_THREADS = "1"
$env:HORNLAB_GPU_LOCK = "refuse"; $env:HORNLAB_SPEAKER_BOX = "12in"
& $py -m hornlab_search.cli search --config $cfg --runs-dir $replayDir --budget $Budget 2>&1 |
    Select-Object -Last 12 | Tee-Object -FilePath $log -Append
$replayExit = $LASTEXITCODE
"replay exit $replayExit" | Tee-Object -FilePath $log -Append
$replayRun = (Get-ChildItem $replayDir -Directory | Sort-Object LastWriteTime -Descending | Select-Object -First 1)
$replayRunPath = if ($replayRun) { $replayRun.FullName } else { $null }
"replay run dir: $replayRunPath" | Tee-Object -FilePath $log -Append

# (c) never run the checker on a replay that an infrastructure failure contaminated.
$replayProblems = Test-InfrastructureFailure $replayRunPath
if ($replayExit -ne 0 -or $replayProblems) {
    "INFRASTRUCTURE ABORT: replay exit $replayExit; a GPU-lock/pipeline failure is not a design row" |
        Tee-Object -FilePath $log -Append
    if ($replayProblems) { $replayProblems | ForEach-Object { "  $_" } | Tee-Object -FilePath $log -Append }
    exit 4
}

"=== final checker (expect-hit + pre-kill + replay)" | Tee-Object -FilePath $log -Append
$checkArgs = @((Join-Path $evidence "smoke_check.py"), "--run", $runDir, "--expect-hit", $rowsAtKill,
               "--pre-kill", (Join-Path $evidence "pre_kill.json"))
if ($replayRunPath) { $checkArgs += @("--replay", $replayRunPath) }
& $py @checkArgs 2>&1 | Tee-Object -FilePath $log -Append
$checkExit = $LASTEXITCODE
"checker exit $checkExit" | Tee-Object -FilePath $log -Append

"=== chain end $(Get-Date -Format o) ===" | Tee-Object -FilePath $log -Append
if ($driverExit -ne 0) { exit 2 }
exit 0
