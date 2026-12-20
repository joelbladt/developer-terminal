#Requires -Version 7.0
param([switch]$Packages, [switch]$Check, [string]$Restore, [switch]$DryRun)
$ErrorActionPreference = 'Stop'
$root = Split-Path $PSScriptRoot
. "$PSScriptRoot/preflight.ps1"
$selectedModes = @($Packages.IsPresent, $Check.IsPresent, [bool]$Restore, $DryRun.IsPresent)
if (@($selectedModes | Where-Object { $_ }).Count -gt 1) { Write-Error 'Choose only one installer mode.' -ErrorAction Continue; exit 2 }
if ($Restore) {
    & python -B "$PSScriptRoot/configure.py" --home "$HOME" --platform windows --profile "$PROFILE" --restore "$Restore"
    exit $LASTEXITCODE
}
try {
    Assert-Preflight -Root $root -Packages:$Packages
    if (-not $Packages) { Assert-InstalledTools -Root $root -Check:$Check }
} catch { Write-Error "[PREFLIGHT] $_" -ErrorAction Continue; exit 3 }
if ($Check) { Write-Host '[PREFLIGHT] PASS (config-only mode; no files modified).'; exit 0 }
if ($DryRun) {
    & python -B "$PSScriptRoot/configure.py" --home "$HOME" --platform windows --profile "$PROFILE" --dry-run
    exit $LASTEXITCODE
}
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
    & python -c 'import pipx' 2>$null
    if ($LASTEXITCODE -ne 0) {
        Invoke-NativeChecked python @('-m','pip','install','--user','pipx')
    }
    if (-not (Get-Command tldr -ErrorAction SilentlyContinue)) {
        & python -m pipx runpip tldr show tldr 2>$null | Out-Null
        if ($LASTEXITCODE -ne 0) {
            Invoke-NativeChecked python @('-m','pipx','install','tldr')
        }
        Invoke-NativeChecked python @('-m','pipx','ensurepath')
        Refresh-Path
    }
}
if ($Packages) {
    try { Assert-InstalledTools -Root $root } catch { Write-Error "[PREFLIGHT] $_" -ErrorAction Continue; exit 3 }
}
& python -B "$PSScriptRoot/configure.py" --home "$HOME" --platform windows --profile "$PROFILE"
if ($LASTEXITCODE -ne 0) { exit $LASTEXITCODE }
Write-Host 'Restart Windows Terminal. Apply the terminal JSON snippets manually (see docs). Run tldr --update manually if needed.'
exit 0
