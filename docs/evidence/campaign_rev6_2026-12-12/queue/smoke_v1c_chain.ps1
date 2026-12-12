<#
Rev 6.2 S3 smoke v1c chain: wait for the foreign hf_band_audit research job to release the GPU,
run the smoke driver (fresh -> snapshot -> kill -> resume -> checker), add the fresh-dir replay
proof, then release the parked rev6c queue.

Never kills the hf job, never deletes runs\.gpu.lock. The smoke driver itself refuses when the lock
is held, so a race with the research lane cannot start a second solve.

  powershell -NoProfile -ExecutionPolicy Bypass -File `
    docs\evidence\campaign_rev6_2026-12-12\queue\smoke_v1c_chain.ps1

Exit: 0 = smoke ran (checker verdict printed), 1 = timed out waiting, 2 = smoke step failed.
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

"=== chain start $(Get-Date -Format o) ===" | Tee-Object -FilePath $log
$deadline = (Get-Date).AddMinutes($WaitMinutes)
while ((Get-Date) -lt $deadline) {
    $hf = @(Get-CimInstance Win32_Process | Where-Object { $_.CommandLine -match 'hf_band_audit|run_with_memwatch' -and $_.ProcessId -ne $PID })
    $lock = Test-Path runs\.gpu.lock
    if ($hf.Count -eq 0 -and -not $lock) { "GPU FREE $(Get-Date -Format o)" | Tee-Object -FilePath $log -Append; break }
    Start-Sleep -Seconds 60
}
if ($hf.Count -gt 0 -or (Test-Path runs\.gpu.lock)) {
    "TIMEOUT after $WaitMinutes min; hf procs=$($hf.Count) lock=$(Test-Path runs\.gpu.lock)" | Tee-Object -FilePath $log -Append
    # Never leave the campaign GPU parked while a foreign job holds it: release the queue instead.
    $pause = "runs\nights\rev6_queue1c_2026-12-12\PAUSE"
    if (Test-Path $pause) { Remove-Item $pause -Force; "PAUSE removed on timeout; rev6c continues" | Tee-Object -FilePath $log -Append }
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

# fresh-dir replay of the same config and seed: every design must come back as a cache hit
$replayDir = "runs\smoke_speaker_v1c_replay"
"=== replay $(Get-Date -Format o)" | Tee-Object -FilePath $log -Append
$env:OMP_NUM_THREADS = "1"; $env:OPENBLAS_NUM_THREADS = "1"; $env:MKL_NUM_THREADS = "1"
$env:NUMEXPR_NUM_THREADS = "1"; $env:VECLIB_MAXIMUM_THREADS = "1"
$env:HORNLAB_GPU_LOCK = "refuse"; $env:HORNLAB_SPEAKER_BOX = "12in"
& $py -m hornlab_search.cli search --config $cfg --runs-dir $replayDir --budget $Budget 2>&1 |
    Select-Object -Last 12 | Tee-Object -FilePath $log -Append
"replay exit $LASTEXITCODE" | Tee-Object -FilePath $log -Append
$replayRun = (Get-ChildItem $replayDir -Directory | Sort-Object LastWriteTime -Descending | Select-Object -First 1)
$replayRunPath = if ($replayRun) { $replayRun.FullName } else { $null }
"replay run dir: $replayRunPath" | Tee-Object -FilePath $log -Append

"=== final checker (expect-hit + pre-kill + replay)" | Tee-Object -FilePath $log -Append
$checkArgs = @((Join-Path $evidence "smoke_check.py"), "--run", $runDir, "--expect-hit", $rowsAtKill,
               "--pre-kill", (Join-Path $evidence "pre_kill.json"))
if ($replayRunPath) { $checkArgs += @("--replay", $replayRunPath) }
& $py @checkArgs 2>&1 | Tee-Object -FilePath $log -Append
$checkExit = $LASTEXITCODE
"checker exit $checkExit" | Tee-Object -FilePath $log -Append

"=== releasing rev6c $(Get-Date -Format o)" | Tee-Object -FilePath $log -Append
$pause = "runs\nights\rev6_queue1c_2026-12-12\PAUSE"
if (Test-Path $pause) { Remove-Item $pause -Force; "PAUSE removed" | Tee-Object -FilePath $log -Append }
else { "no PAUSE file" | Tee-Object -FilePath $log -Append }
Start-Sleep -Seconds 30
Get-Content "runs\nights\rev6_queue1c_2026-12-12\queue_state.json" -Raw | Tee-Object -FilePath $log -Append
"=== chain end $(Get-Date -Format o) ===" | Tee-Object -FilePath $log -Append
if ($driverExit -ne 0) { exit 2 }
exit 0
