<#
Rev 6.2 protocol §3.A.3: one smoke run plus one kill/resume, inside a single pause.

Runs S's exact smoke command, waits until the run has produced at least -KillAfterRows results,
kills only that process tree (started here), cleans the GPU hosts, then resumes the same run to
completion and prints the evidence lines the receipt needs.

  powershell -NoProfile -ExecutionPolicy Bypass -File docs\evidence\campaign_rev6_2026-12-12\queue\smoke_kill_resume.ps1

Exit codes: 0 = smoke finished after the resume; 2 = a launch or resume step failed; 3 = GPU busy.
#>
param(
    [string]$Config = "docs\evidence\campaign_rev6_2026-12-12\speaker\spk_smoke_10.yaml",
    [string]$RunsDir = "runs\smoke_speaker_v1",
    [int]$Budget = 10,
    [int]$KillAfterRows = 2,
    [int]$RowTimeoutS = 900,
    [int]$ResumeTimeoutS = 3600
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
$env:HORNLAB_GPU_LOCK = "refuse"; $env:HORNLAB_SPEAKER_BOX = "12in"
# Pin the lane (see pause_and_run.ps1): no HORNLAB_BEAT_WORKER_DIR means the all-hosts shutdown
# sweep, which can force-kill another lane's host.
$env:HORNLAB_BEAT_WORKER_DIR = Join-Path $repo "runs\lanes\gpu\workers"
$py = ".venv\Scripts\python.exe"

if (Test-Path runs\.gpu.lock) { "GPU BUSY: runs\.gpu.lock exists; refusing"; exit 3 }

$started = Get-Date
"=== smoke start $(Get-Date -Format o)"
$proc = Start-Process -FilePath $py -ArgumentList @(
    "-m", "hornlab_search.cli", "search", "--config", $Config,
    "--runs-dir", $RunsDir, "--budget", "$Budget"
) -NoNewWindow -PassThru -RedirectStandardOutput "$env:TEMP\rev6_smoke.out" -RedirectStandardError "$env:TEMP\rev6_smoke.err"
"smoke pid $($proc.Id)"

$deadline = (Get-Date).AddSeconds($RowTimeoutS)
$runDir = $null
$rows = 0
while ((Get-Date) -lt $deadline -and -not $proc.HasExited) {
    if (-not $runDir -and (Test-Path $RunsDir)) {
        $cand = Get-ChildItem $RunsDir -Directory | Sort-Object LastWriteTime -Descending | Select-Object -First 1
        if ($cand) { $runDir = $cand.FullName }
    }
    if ($runDir) {
        $nd = Join-Path $runDir "search.ndjson"
        if (Test-Path $nd) { $rows = (Get-Content $nd | Measure-Object -Line).Lines }
    }
    if ($rows -ge $KillAfterRows) { break }
    Start-Sleep -Seconds 5
}
$proc.Refresh()
if ($proc.HasExited) {
    "smoke exited before the kill point (exit $($proc.ExitCode)) after $([math]::Round(((Get-Date)-$started).TotalSeconds,1)) s; rows=$rows"
    exit 2
}
"=== kill point: rows=$rows run=$runDir $(Get-Date -Format o)"
& taskkill /PID $proc.Id /T /F | Out-Null
Start-Sleep -Seconds 5
$killedAt = Get-Date
"killed pid $($proc.Id) tree at $($killedAt.ToString('o'))"
& "$py" -m hornlab_search.cli gpu-clean --lane gpu 2>&1 | Select-Object -First 3
$partial = Get-ChildItem $runDir -Recurse -Filter "fields.partial.npz" -ErrorAction SilentlyContinue | Measure-Object
"partial field files left: $($partial.Count)"

"=== resume $(Get-Date -Format o)"
$resumeStart = Get-Date
$rp = Start-Process -FilePath $py -ArgumentList @(
    "-m", "hornlab_search.cli", "search", "--resume", $runDir, "--budget", "$Budget"
) -NoNewWindow -Wait -PassThru -RedirectStandardOutput "$env:TEMP\rev6_smoke_resume.out" -RedirectStandardError "$env:TEMP\rev6_smoke_resume.err"
"resume exit $($rp.ExitCode) after $([math]::Round(((Get-Date)-$resumeStart).TotalSeconds,1)) s"
"final rows: $((Get-Content (Join-Path $runDir 'search.ndjson') | Measure-Object -Line).Lines)"
"speaker cache hit lines: $((Select-String -Path (Join-Path $runDir 'search.ndjson') -Pattern 'speaker_cache.: .hit' | Measure-Object).Count)"
"speaker cache miss lines: $((Select-String -Path (Join-Path $runDir 'search.ndjson') -Pattern 'speaker_cache.: .miss' | Measure-Object).Count)"
"speaker cases on disk: $((Get-ChildItem (Join-Path $runDir 'speaker') -Directory -ErrorAction SilentlyContinue | Measure-Object).Count)"
"total wall: $([math]::Round(((Get-Date)-$started).TotalSeconds,1)) s"
exit $(if ($rp.ExitCode -eq 0) { 0 } else { 2 })
