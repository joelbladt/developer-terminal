#Requires -Version 7.0
param([switch]$Packages, [switch]$Check, [string]$Restore)
$ErrorActionPreference = 'Stop'
$root = Split-Path $PSScriptRoot
. "$PSScriptRoot/preflight.ps1"
if (($Packages -and $Check) -or ($Restore -and ($Packages -or $Check))) { Write-Error 'Choose only one of -Packages, -Check or -Restore.' -ErrorAction Continue; exit 2 }
if ($Restore) {
    & python -B "$PSScriptRoot/configure.py" --home "$HOME" --platform windows --profile "$PROFILE" --restore "$Restore"
    exit $LASTEXITCODE
}
try {
    Assert-Preflight -Root $root -Packages:$Packages
    if (-not $Packages) { Assert-InstalledTools -Root $root }
} catch { Write-Error "[PREFLIGHT] $_" -ErrorAction Continue; exit 3 }
if ($Check) { Write-Host '[PREFLIGHT] PASS (config-only mode; no files modified).'; exit 0 }
function Invoke-NativeChecked {
    param([string]$Executable, [string[]]$Arguments)
    & $Executable @Arguments
    if ($LASTEXITCODE -ne 0) { throw "$Executable failed: $LASTEXITCODE" }
}
function Refresh-Path {
    $paths = @($env:Path -split ';') + @([Environment]::GetEnvironmentVariable('Path','Machine') -split ';') + @([Environment]::GetEnvironmentVariable('Path','User') -split ';')
    $env:Path = ($paths | Where-Object { $_ } | ForEach-Object { [Environment]::ExpandEnvironmentVariables($_) } | Select-Object -Unique) -join ';'
}
if ($Packages) {
    $packagesToInstall = [ordered]@{'git'='Git.Git'; 'starship'='Starship.Starship'; 'bat'='sharkdp.bat'; 'delta'='dandavison.delta'; 'fzf'='junegunn.fzf'; 'zoxide'='ajeetdsouza.zoxide'}
    foreach ($cmd in $packagesToInstall.Keys) {
        if (-not (Get-Command $cmd -ErrorAction SilentlyContinue)) {
            Invoke-NativeChecked winget @('install','--exact','--id',$packagesToInstall[$cmd],'--source','winget','--accept-package-agreements','--accept-source-agreements')
            Refresh-Path
        }
    }
    if (-not (Get-Module -ListAvailable PSFzf)) { Install-Module PSFzf -Scope CurrentUser -Force }
    Invoke-NativeChecked python @('-m','pip','install','--user','pipx')
    Invoke-NativeChecked python @('-m','pipx','ensurepath')
    Refresh-Path
    Invoke-NativeChecked python @('-m','pipx','install','tldr')
}
if ($Packages) {
    try { Assert-InstalledTools -Root $root } catch { Write-Error "[PREFLIGHT] $_" -ErrorAction Continue; exit 3 }
}
& python -B "$PSScriptRoot/configure.py" --home "$HOME" --platform windows --profile "$PROFILE"
if ($LASTEXITCODE -ne 0) { exit $LASTEXITCODE }
if (Get-Command tldr -ErrorAction SilentlyContinue) { & tldr --update; if ($LASTEXITCODE -ne 0) { Write-Warning 'Retry tldr --update manually.' } }
Write-Host 'Restart Windows Terminal. Apply the terminal JSON snippets manually (see docs).'
exit 0
