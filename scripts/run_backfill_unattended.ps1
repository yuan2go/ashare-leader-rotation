[CmdletBinding()]
param(
    [ValidateRange(2017, 2026)][int]$StartYear = 2017,
    [ValidateRange(2017, 2026)][int]$EndYear = 2026,
    [ValidateRange(0, [int]::MaxValue)][int]$MaxPasses = 0,
    [ValidatePattern('^20(?:1[7-9]|2[0-6])-(?:0[1-9]|1[0-2])$')][string]$ThroughMonth,
    [switch]$ContinueOnBlock
)

if ($ThroughMonth) {
    $lastYear = [int]$ThroughMonth.Substring(0, 4)
    if ($lastYear -gt $EndYear) {
        Write-Error 'ThroughMonth exceeds EndYear.'
        exit 2
    }
    $EndYear = $lastYear
}
if ($StartYear -gt $EndYear) {
    Write-Error 'StartYear must be less than or equal to EndYear.'
    exit 2
}

$uv = Get-Command uv -CommandType Application -ErrorAction SilentlyContinue | Select-Object -First 1
if ($uv) {
    $uvPath = $uv.Source
} elseif ($env:LOCALAPPDATA) {
    $bootstrap = Join-Path $env:LOCALAPPDATA 'ashare-alpha-lake-tools'
    $uvPath = Join-Path $bootstrap 'bootstrap/bin/uv.exe'
    $embeddedPython = Join-Path $bootstrap 'psf-embed311/python.exe'
    if (-not $env:UV_PYTHON -and (Test-Path -LiteralPath $embeddedPython -PathType Leaf)) {
        $env:UV_PYTHON = $embeddedPython
    }
}
if (-not $uvPath -or -not (Test-Path -LiteralPath $uvPath -PathType Leaf)) {
    Write-Error 'uv was not found. Install uv and add it to PATH.'
    exit 2
}

$PSNativeCommandUseErrorActionPreference = $false
Push-Location -LiteralPath (Split-Path -Parent $PSScriptRoot)
try {
    $logs = Join-Path (Get-Location) 'data/raw/step1b/backfill_logs'
    New-Item -ItemType Directory -Path $logs -Force -ErrorAction Stop | Out-Null
    $passes = 0
    $blocked = @()
    for ($year = $StartYear; $year -le $EndYear; $year++) {
        $log = Join-Path $logs "backfill_$year.log"
        $options = @('--start-year', $year, '--end-year', $year)
        $until = "$year-12"
        if ($ThroughMonth -and $year -eq $EndYear) {
            $until = $ThroughMonth
            $options += @('--through-month', $until)
        }
        if ($ContinueOnBlock) { $options += '--continue-on-month-block' }
        if ($until -ge ([DateTime]::UtcNow.AddHours(8)).ToString('yyyy-MM')) {
            "Deferred $until until the natural month closes in Asia/Shanghai." |
                Tee-Object -FilePath $log -Append -ErrorAction Stop
            exit 75
        }
        $rateDelay = 10
        while ($true) {
            if ($MaxPasses -ne 0 -and $passes -ge $MaxPasses) {
                "MaxPasses reached ($passes). Restart with the same dates to resume." |
                    Tee-Object -FilePath $log -Append -ErrorAction Stop
                exit 75
            }
            $passes += 1
            $rateLimited = $false
            $unresolved = $null
            "$([DateTimeOffset]::Now.ToString('o')) year=$year pass=$passes" |
                Tee-Object -FilePath $log -Append -ErrorAction Stop
            & $uvPath run python -B -X utf8 scripts/backfill_step1b.py @options --max-requests 1500 --rate-limit-sec 0.35 --fetch --resume 2>&1 |
                ForEach-Object {
                    $line = $_.ToString()
                    if ($line -match '^Step 1B backfill paused \(rate_limited\):') {
                        $rateLimited = $true
                    }
                    if ($line -match '^Step 1B unresolved months: (\d{4}-\d{2}(?:,\d{4}-\d{2})*)$') {
                        $unresolved = $Matches[1]
                    }
                    $line
                } | Tee-Object -FilePath $log -Append -ErrorAction Stop
            $status = $LASTEXITCODE
            if ($status -eq 0) { break }
            if ($ContinueOnBlock -and $status -eq 2 -and $unresolved) {
                $blocked += $unresolved.Split(',')
                break
            }
            if ($status -ne 75) {
                Write-Host "Backfill stopped for $year with exit $status. Log $log" -ForegroundColor Red
                "Backfill stopped with exit $status." | Add-Content -LiteralPath $log -ErrorAction Stop
                exit $status
            }
            if ($MaxPasses -ne 0 -and $passes -ge $MaxPasses) {
                "MaxPasses reached ($passes). Restart with the same dates to resume." |
                    Tee-Object -FilePath $log -Append -ErrorAction Stop
                exit 75
            }
            $delay = 10
            if ($rateLimited) {
                $delay = $rateDelay
                $rateDelay = [Math]::Min(60, 2 * $rateDelay)
            } else {
                $rateDelay = 10
            }
            "Paused for $delay seconds before resuming $year." | Tee-Object -FilePath $log -Append -ErrorAction Stop
            Start-Sleep -Seconds $delay
        }
    }
    if ($blocked.Count) {
        "Pending offline verification: $($blocked -join ', ') (reports/backfill_blocked_months.json)" |
            Tee-Object -FilePath $log -Append -ErrorAction Stop
        exit 2
    }
} catch {
    Write-Host 'Backfill stopped while writing logs or starting the collector.' -ForegroundColor Red
    exit 2
} finally {
    Pop-Location
}
exit 0
