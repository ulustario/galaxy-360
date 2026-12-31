param(
    [Parameter(Mandatory=$true)][string]$Xex,
    [Parameter(Mandatory=$true)][string]$Archive,
    [Parameter(Mandatory=$true)][string]$Output
)
$ErrorActionPreference = 'Stop'
& (Join-Path $PSScriptRoot '../render_probe/test_xenia.ps1') -Xex $Xex -Archive $Archive -Output $Output -CapturePicture
