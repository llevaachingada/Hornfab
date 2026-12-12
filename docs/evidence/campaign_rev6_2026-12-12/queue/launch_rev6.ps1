<#
Rev 6.2 launch wrapper (Lane A). Two jobs:

1. set PYTHONPATH to the frozen runtime copy, so every child python - including the
   ``hornlab-search.exe`` console script, whose sys.path[0] is Scripts\ and not the cwd - imports
   ``hornlab_search`` from the runtime folder and not from this checkout (§5.1 step 3 and 4);
2. hand off to the existing keep-awake controller ``tools/night_queue/queue.ps1`` unchanged
   (one night, sequential jobs, GPU lock default ``refuse``).

Run it detached, never from an interactive shell:

  powershell -NoProfile -ExecutionPolicy Bypass -File tools\night_queue\launch_detached.ps1 `
    -Script docs\evidence\campaign_rev6_2026-12-12\queue\launch_rev6.ps1 `
    -ScriptArgs "-Nights rev6_queue1_2026-12-12 -Log runs\nights\queue_rev6.log" `
    -Repo C:\Users\hunte\Hrns\hornlab-runtime-rev6a

The WMI launcher starts the new process with the USER environment, which is why PYTHONPATH is set
here and not in the calling shell.
#>
param(
    [Parameter(Mandatory = $true)][string]$Nights,
    [string]$Log = "runs\nights\queue_rev6.log",
    [string]$Runtime = "C:\Users\hunte\Hrns\hornlab-runtime-rev6a",
    # A hand-off between two frozen copies: wait for the previous runner to exit before starting,
    # so the GPU never has two controllers and no time is lost. Both must be given together.
    [int]$WaitPid = 0,
    [string]$WaitMatch = ""
)
$ErrorActionPreference = "Stop"
$entry = Join-Path $Runtime "hornlab_search\__init__.py"
if (-not (Test-Path $entry)) { Write-Error "runtime copy missing: $entry"; exit 2 }
$env:PYTHONPATH = $Runtime
$env:HORNLAB_GPU_LOCK = "refuse"
Set-Location $Runtime
$queueArgs = @{ Nights = $Nights; Log = $Log; Repo = $Runtime }
if ($WaitPid -gt 0) {
    if (-not $WaitMatch) { Write-Error "-WaitPid needs -WaitMatch"; exit 2 }
    $queueArgs.WaitPid = $WaitPid
    $queueArgs.WaitMatch = $WaitMatch
}
& (Join-Path $Runtime "tools\night_queue\queue.ps1") @queueArgs
exit $LASTEXITCODE
