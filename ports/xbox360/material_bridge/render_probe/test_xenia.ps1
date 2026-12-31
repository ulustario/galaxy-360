# Run on an ephemeral Windows standard runner; no game data is used.
param(
    [Parameter(Mandatory=$true)][string]$Xex,
    [Parameter(Mandatory=$true)][string]$Archive,
    [Parameter(Mandatory=$true)][string]$Output,
    [switch]$RealFrame,
    [switch]$Glyph,
    [switch]$FramePass,
    [switch]$CapturePicture,
    [switch]$NlytDraw,
    [switch]$BootFrame
)
if ((@($RealFrame,$Glyph,$FramePass,$CapturePicture,$NlytDraw,$BootFrame) | Where-Object { $_ }).Count -gt 1) { throw "Choose one render gate" }
$ErrorActionPreference = 'Stop'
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
$baseName = if ($BootFrame) { 'galaxy_boot_frame' } elseif ($NlytDraw) { 'galaxy_nlyt_draw' } elseif ($CapturePicture) { 'galaxy_capture_picture' } elseif ($FramePass) { 'galaxy_game_frame' } elseif ($Glyph) { 'galaxy_nfnt_gpu' } elseif ($RealFrame) { 'galaxy_real_frame_gpu' } else { 'galaxy_material_render' }
$marker = if ($BootFrame) { 'GALAXY_BOOT_FRAME_GPU PASS original BootScene frame clear-draw-depth-show vertices=6 negative=3 fence_before_release=1' } elseif ($NlytDraw) { 'GALAXY_NLYT_DRAW_GPU PASS actual Layout Picture Material Frame two forms, 12 vertices, source texture, GPU fence before release' } elseif ($CapturePicture) { 'GALAXY_CAPTURE_PICTURE_GPU PASS original MR::drawScreenPicture target=1 draw=1 vertices=6 rows=5 capture=1 show=1 freed=1' } elseif ($FramePass) { 'GALAXY_GAME_FRAME_GPU PASS defaults=1 clear=3 copy=2 show=1 targets=2 freed=2' } elseif ($Glyph) { 'GALAXY_NFNT_GPU PASS' } elseif ($RealFrame) { 'GALAXY_REAL_FRAME_GPU PASS' } else { 'GALAXY_MATERIAL_RENDER PASS' }
$bundleMarker = if ($Glyph -or $CapturePicture) { 'GALAXY_MATERIAL_BUNDLE entries=2 matched=2' } else { 'GALAXY_MATERIAL_BUNDLE entries=4 matched=4' }
$pixelMarker = if ($BootFrame) { 'GALAXY_BOOT_FRAME checked=4096 errors=0 occlusion=1 alpha=165 raw=1 ppm=1 runtime_compiled=0 runtime_read=0' } elseif ($NlytDraw) { 'GALAXY_NLYT_DRAW checked=4096 errors=0 coverage=90,90 raw=1 ppm=1 runtime_compiled=0 runtime_read=0' } elseif ($CapturePicture) { 'GALAXY_CAPTURE_PICTURE checked=8192 errors=0 raw=1 ppm=1 runtime_compiled=0 runtime_read=0' } elseif ($FramePass) { 'GALAXY_GAME_FRAME checked=12288 errors=0 raw=1 ppm=1 runtime_compiled=0 runtime_read=0' } elseif ($Glyph) { 'GALAXY_NFNT_GPU checked=4096 errors=0 ppm=1 runtime_compiled=0 runtime_read=0' } else { 'runtime_compiled=0 runtime_read=0' }
# Il solo gate Boot con profilo Xenia viene richiesto dal manifest CI.
# L'archivio emulator ha già SHA256 esatto; nessuna opzione degli altri gate cambia.
$required = if ($BootFrame) { @($env:GATE_MARKERS | ConvertFrom-Json) } else { @() }
if ($BootFrame -and (!$required.Count -or @($required | Where-Object { !$_.Length }).Count)) { throw 'Required original BootStart markers missing' }
$vizUnsupported = 'GALAXY_BOOT_FRAME_XENIA_VIZ_UNSUPPORTED pin=1abdb0b observed=0 coverage=draw_replay'
$xeniaViz = $BootFrame -and ($required -contains $vizUnsupported)
if ($xeniaViz) {
    $pixelMarker = $pixelMarker.Replace('occlusion=1','occlusion=0')
    if ($required -notcontains $pixelMarker -or ($required -join ' ') -match 'occlusion=1') { throw 'Conflicting BootFrame visibility profile' }
}
$guest = Join-Path $game "$baseName.xex"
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
        '--allow_game_relative_writes=true','--gpu=d3d12','--d3d12_adapter=-2',
        '--readback_resolve=full','--async_shader_compilation=false',
        "--log_file=`"$log`"", "`"$guest`"")
    $process = Start-Process -FilePath $exe.FullName -ArgumentList $flags -WorkingDirectory $exe.DirectoryName -PassThru
    $timeout = if ($BootFrame -and $env:GATE_TIMEOUT) { [int]$env:GATE_TIMEOUT } else { 120 }
    if ($timeout -lt 1 -or $timeout -gt 480) { throw 'Invalid guest timeout' }
    $until = [DateTime]::UtcNow.AddSeconds($timeout)
    $success = $false
    while ([DateTime]::UtcNow -lt $until) {
        if (Test-Path $log) {
            $lines=Get-Content -Path $log -Raw -ErrorAction SilentlyContinue
            if ($lines -match 'exit: status [1-9][0-9]*(?:\D|$)') { throw 'Guest returned nonzero status' }
            if ($lines -match $marker -and $lines -match $bundleMarker -and $lines -match $pixelMarker -and $lines -match 'exit: status 0(?:\D|$)' -and !(@($required | Where-Object { !$lines.Contains($_) }).Count)) {
                $success = $true; break
            }
        }
        if ($process.HasExited) { break }
        Start-Sleep -Milliseconds 500
    }
    if (!$success) { throw 'Xenia failed to prove guest PASS and exit status 0' }
    $ppm = Join-Path $game "$baseName.ppm"
    if (!(Test-Path $ppm)) { throw 'Guest readback PPM missing' }
    if ($BootFrame) {
        $raw = Join-Path $game "$baseName.bgra"
        if (!(Test-Path $raw)) { throw 'Guest BootScene readback missing' }
        $drawRaw = Join-Path $game 'galaxy_boot_frame_draw.bgra'
        $drawPpm = Join-Path $game 'galaxy_boot_frame_draw.ppm'
        if (!(Test-Path $drawRaw) -or !(Test-Path $drawPpm)) { throw 'Independent poisoned draw replay missing' }
        $vizArgs = @()
        if ($xeniaViz) { $vizArgs += '--xenia-viz-diagnostic' }
        & python (Join-Path $PSScriptRoot '../boot_frame/pixel_oracle.py') --raw $raw --ppm $ppm --draw-raw $drawRaw --draw-ppm $drawPpm --guest-log $log @vizArgs
    } elseif ($NlytDraw) {
        $raw = Join-Path $game "$baseName.bgra"
        if (!(Test-Path $raw)) { throw 'Guest NLYT draw BGRA readback missing' }
        $tpl = Join-Path $Output 'tpl-fixture'
        $nlyt = Join-Path $Output 'nlyt-fixture'
        & python (Join-Path $PSScriptRoot '../../tpl/generate_tpl.py') --out-dir $tpl
        if ($LASTEXITCODE -ne 0) { throw 'TPL fixture generation failed' }
        & python (Join-Path $PSScriptRoot '../../nlyt_picture/oracle.py') --fixture-hex (Join-Path $PSScriptRoot '../../nlyt_picture/cooked_picture_fixture.hex') --out-dir $nlyt
        if ($LASTEXITCODE -ne 0) { throw 'Actual cooker NLYT fixture oracle failed' }
        & python (Join-Path $PSScriptRoot '../nlyt_draw/pixel_oracle.py') --nlyt (Join-Path $nlyt 'synthetic_picture.nlyt') --tpl (Join-Path $tpl 'synthetic.tpl') --raw $raw --ppm $ppm
    } elseif ($CapturePicture) {
        $raw = Join-Path $game "$baseName.bgra"
        if (!(Test-Path $raw)) { throw 'Guest BGRA capture picture missing' }
        & python (Join-Path $PSScriptRoot '../capture_probe/verify_picture_pixels.py') --raw $raw --ppm $ppm
    } elseif ($FramePass) {
        $raw = Join-Path $game "$baseName.bgra"
        if (!(Test-Path $raw)) { throw 'Guest BGRA readback missing' }
        & python (Join-Path $PSScriptRoot '../pass_probe/verify_pass_pixels.py') --raw $raw --ppm $ppm
    } elseif ($Glyph) {
        # Rigenera gli stessi byte LE sintetici, fuori dalla cartella guest.
        $fixture = Join-Path $Output 'MessageFont26.brfnt'
        & python (Join-Path $PSScriptRoot '../../nfnt/generate_nfnt_fixture.py') --out $fixture
        if ($LASTEXITCODE -ne 0 -or !(Test-Path $fixture)) { throw 'NFNT fixture generation failed' }
        if ((Get-FileHash $fixture -Algorithm SHA256).Hash.ToLowerInvariant() -ne '1aa00d332776fe88f3711c74353f30d6669703123419338d7121be7233baaafe') { throw 'NFNT fixture SHA256 mismatch' }
        & python (Join-Path $PSScriptRoot '../font_probe/verify_nfnt_ppm.py') --font $fixture --code 0x3f 0x41 --ppm $ppm
    } else {
        $oracle = if ($RealFrame) { Join-Path $PSScriptRoot '../frame_consumer/verify_frame_ppm.py' } else { Join-Path $PSScriptRoot 'verify_ppm.py' }
        & python $oracle $ppm
    }
    if ($LASTEXITCODE -ne 0) { throw 'Host PPM oracle failed' }
} finally {
    if ($process -and !$process.HasExited) { Stop-Process -Id $process.Id }
    if ($had) { New-ItemProperty -Path $key -Name XEFLAGS -Value $old.XEFLAGS -PropertyType QWord -Force | Out-Null }
    else { Remove-ItemProperty -Path $key -Name XEFLAGS -ErrorAction SilentlyContinue }
    # Keep the key if Xenia populated other values; never delete the user's config.
}
