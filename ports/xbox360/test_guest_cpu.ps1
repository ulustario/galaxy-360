# Generic CPU-only synthetic guest gate on an ephemeral Windows runner.
# Marker list comes from the manifest, not from host process exit.
param(
    [Parameter(Mandatory=$true)][string]$Xex,
    [Parameter(Mandatory=$true)][string]$Archive,
    [Parameter(Mandatory=$true)][string]$Output
)
$ErrorActionPreference = 'Stop'
$markers = @($env:GATE_MARKERS | ConvertFrom-Json)
if (!$markers.Count -or @($markers | Where-Object { !$_.Length }).Count) { throw 'Required guest markers missing' }
$timeout = if ($env:GATE_TIMEOUT) { [int]$env:GATE_TIMEOUT } else { 120 }
if ($timeout -lt 1 -or $timeout -gt 480) { throw 'Invalid guest timeout' }
$Expected = '43204eb2fcf12c8e0ffaca3c2fa9f399f4f00bc8ef689b8c30f1d4d5ab18c3b3'
if ((Get-FileHash -Algorithm SHA256 $Archive).Hash.ToLowerInvariant() -ne $Expected) {
    throw 'Xenia archive SHA256 mismatch'
}
if (Test-Path $Output) { throw 'Output directory must not already exist' }
$Output = [IO.Path]::GetFullPath($Output)
New-Item -ItemType Directory -Path $Output | Out-Null
$emu = Join-Path $Output 'emulator'
$game = Join-Path $Output 'game'
New-Item -ItemType Directory -Path $emu,$game | Out-Null
$seven = (Get-Command 7z.exe -ErrorAction SilentlyContinue)
$sevenPath = if ($seven) { $seven.Source } else { 'C:\Program Files\7-Zip\7z.exe' }
& $sevenPath x $Archive "-o$emu" -y | Out-Null
if ($LASTEXITCODE -ne 0) { throw 'Xenia extraction failed' }
$exe = Get-ChildItem -Path $emu -Filter xenia_canary.exe -Recurse | Select-Object -First 1
if (!$exe) { throw 'Xenia executable missing' }
New-Item -ItemType File -Path (Join-Path $exe.DirectoryName 'portable.txt') | Out-Null
$guest = Join-Path $game 'galaxy_cpu_probe.xex'
Copy-Item $Xex $guest
New-Item -ItemType File -Path (Join-Path $game 'dbgprint.txt') | Out-Null
$log = Join-Path $Output 'xenia.log'
# Save/restore the original registry flags; bypass the first-startup UI.
$key = 'HKCU:\Software\Xenia'
$old = Get-ItemProperty -Path $key -Name XEFLAGS -ErrorAction SilentlyContinue
$had = $null -ne $old -and $null -ne $old.XEFLAGS
$flags = if ($had) { [long]$old.XEFLAGS } else { [long]0 }
New-Item -Path $key -Force | Out-Null
New-ItemProperty -Path $key -Name XEFLAGS -Value ($flags -bor 1) -PropertyType QWord -Force | Out-Null
$process = $null
try {
    $flags = @('--headless=true','--flush_log=true','--mount_cache=true',
        '--allow_game_relative_writes=true','--gpu=null',
        "--log_file=`"$log`"", "`"$guest`"")
    if ($env:GATE_APU -eq 'true') { $flags += '--apu=xaudio2' }
    $process = Start-Process -FilePath $exe.FullName -ArgumentList $flags -WorkingDirectory $exe.DirectoryName -PassThru
    $until = [DateTime]::UtcNow.AddSeconds($timeout)
    $success = $false
    while ([DateTime]::UtcNow -lt $until) {
        if (Test-Path $log) {
            $lines=Get-Content -Path $log -Raw -ErrorAction SilentlyContinue
            if ($lines -match 'exit: status [1-9][0-9]*(?:\D|$)') { throw 'Guest returned nonzero status' }
            $missing=@($markers | Where-Object { !$lines -or !$lines.Contains($_) })
            if (!$missing.Count -and $lines -match 'exit: status 0(?:\D|$)') {
                $success = $true; break
            }
        }
        if ($process.HasExited) { break }
        Start-Sleep -Milliseconds 500
    }
    if (!$success) { throw 'Xenia failed to prove guest PASS and exit status 0' }
    Write-Host "PASS: all guest markers and exit status 0 verified."
} finally {
    if ($process -and !$process.HasExited) { Stop-Process -Id $process.Id }
    if ($had) { New-ItemProperty -Path $key -Name XEFLAGS -Value $old.XEFLAGS -PropertyType QWord -Force | Out-Null }
    else { Remove-ItemProperty -Path $key -Name XEFLAGS -ErrorAction SilentlyContinue }
    # Keep the key if Xenia populated other values; never delete the user's config.
}
